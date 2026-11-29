package com.russiarp.map;

import android.app.Activity;
import android.graphics.*;
import android.os.SystemClock;
import android.util.LruCache;
import android.view.*;
import android.widget.FrameLayout;
import android.widget.TextView;
import java.io.*;
import org.json.JSONArray;
import org.json.JSONObject;
import java.util.*;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** A north-up map and HUD radar that share the same coordinates, tiles and symbols. */
final class RoadRadar extends View {
    private static native int readWorld(float[] snapshot);
    private final float[] live=new float[4+250*3];
    // A location may clarify a shared sprite only while that server icon is live.
    private final ArrayList<JSONObject> sharedSprites=new ArrayList<>();
    private final FrameLayout parent;
    private final MapLegend legend;
    private final TextView close,navigation;
    private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final RectF rect=new RectF();
    private final Path circle=new Path(),pointer=new Path();
    private final Bitmap overview;
    private final LruCache<Integer,Bitmap> tiles=new LruCache<Integer,Bitmap>(48);
    private final Set<Integer> pending=new HashSet<>();
    private final Set<String> available=new HashSet<>();
    private final ExecutorService loader=Executors.newSingleThreadExecutor();
    private final ScaleGestureDetector pinch;
    private boolean full,mini,follow=true,didScale,passThrough,hasPosition;
    private float lastPlayerX,lastPlayerY,bearing;
    private int count;
    private float zoom=1,centerX,centerY,cx,cy,scale,radius,previousX,previousY,downX,downY;
    private long snapshotTime,lastTap;
    private float cachedHudX,cachedHudY,cachedHudRadius;
    private long lastHudLookup;

    RoadRadar(Activity a,FrameLayout p) throws Exception {
        super(a);parent=p;
        legend=new MapLegend(a,null);
        try(InputStream in=getContext().getAssets().open("classic9/terrain/overview.webp")) {overview=BitmapFactory.decodeStream(in);}
        if(overview==null)throw new IOException("Missing map overview");
        try(BufferedReader reader=new BufferedReader(new InputStreamReader(a.getAssets().open("classic9/places.json"),"UTF-8"))){
            StringBuilder source=new StringBuilder();
            for(String line;(line=reader.readLine())!=null;)source.append(line);
            JSONArray places=new JSONArray(source.toString());
            for(int i=0;i<places.length();i++){
                JSONObject point=places.getJSONObject(i);
                int sprite=point.getInt("sprite");
                if(sprite>0 && !point.getString("category").equals(legend.categoryFor(sprite)))sharedSprites.add(point);
            }
        }
        pinch=new ScaleGestureDetector(a,new ScaleGestureDetector.SimpleOnScaleGestureListener() {
            @Override public boolean onScale(ScaleGestureDetector d) {
                float fx=d.getFocusX()-cx,fy=d.getFocusY()-cy,old=scale;
                zoom=Math.max(1f,Math.min(14f,zoom*d.getScaleFactor()));geometry();
                centerX+=fx/old-fx/scale;centerY-=fy/old-fy/scale;
                follow=false;didScale=true;bound();invalidate();return true;
            }
        });
        setFocusableInTouchMode(true);setContentDescription("Открыть карту МОСКВЫ");
        p.addView(this,new FrameLayout.LayoutParams(-1,-1));
        FrameLayout.LayoutParams lp=new FrameLayout.LayoutParams(-2,-2,Gravity.START|Gravity.TOP);
        lp.leftMargin=dp(10);lp.topMargin=dp(8);p.addView(legend,lp);legend.setVisibility(GONE);
        close=new TextView(a);close.setText("×");close.setTextColor(Color.WHITE);close.setTextSize(26);
        close.setContentDescription("Закрыть карту");close.setGravity(Gravity.CENTER);close.setBackgroundColor(0xca202128);
        lp=new FrameLayout.LayoutParams(dp(46),dp(46),Gravity.TOP|Gravity.END);lp.rightMargin=dp(10);lp.topMargin=dp(8);
        p.addView(close,lp);
        navigation=new TextView(a);navigation.setText("Навигация");navigation.setTextColor(Color.WHITE);
        navigation.setTextSize(15);navigation.setGravity(Gravity.CENTER);navigation.setBackgroundColor(0xca202128);
        FrameLayout.LayoutParams navLayout=new FrameLayout.LayoutParams(dp(110),dp(46),Gravity.TOP|Gravity.END);
        navLayout.topMargin=dp(8);navLayout.rightMargin=dp(62);p.addView(navigation,navLayout);
        navigation.setVisibility(GONE);navigation.setOnClickListener(v->openNavigation());
        close.setOnClickListener(v->open(false));close.setVisibility(GONE);setVisibility(GONE);
    }
    private int dp(float v){return Math.round(v*getResources().getDisplayMetrics().density);}
    boolean isOpen(){return full;}
    void visible(boolean gameplay) {
        if(!gameplay && full)open(false);
        mini=gameplay;setVisibility(gameplay?VISIBLE:GONE);
        if(gameplay)invalidate();
    }
    private void open(boolean value) {
        full=value;setContentDescription(value?"Карта МОСКВЫ":"Открыть карту МОСКВЫ");
        if(value) {
            zoom=1;follow=false;centerX=centerY=0;bringToFront();requestFocus();
            refreshLegend();legend.setExpanded(false);legend.bringToFront();close.bringToFront();navigation.bringToFront();
        } else clearFocus();
        legend.setVisibility(value?VISIBLE:GONE);close.setVisibility(value?VISIBLE:GONE);navigation.setVisibility(value?VISIBLE:GONE);invalidate();
    }
    private String liveCategory(int index){
        int base=4+index*3,sprite=(int)live[base+2];
        for(JSONObject point:sharedSprites){
            if(point.optInt("sprite")==sprite && Math.abs(point.optDouble("x")-live[base])<2
                && Math.abs(point.optDouble("y")-live[base+1])<2)return point.optString("category");
        }
        return legend.categoryFor(sprite);
    }
    private final Set<String> currentCategories=new HashSet<>();
    private void refreshLegend() {
        currentCategories.clear();
        for(int i=0;i<count;i++){
            String kind=liveCategory(i);
            if(kind!=null)currentCategories.add(kind);
        }
        if(!available.equals(currentCategories) || !legend.isShown()){
            available.clear();available.addAll(currentCategories);
            legend.bind(available,Collections.emptySet());
        }
    }
    private void openNavigation() {
        open(false);geometry();
        final float x=cx,y=cy;final long stamp=SystemClock.uptimeMillis();
        passThrough=true;
        try{
            for(int action:new int[]{MotionEvent.ACTION_DOWN,MotionEvent.ACTION_UP}){
                MotionEvent e=MotionEvent.obtain(stamp,SystemClock.uptimeMillis(),action,x,y,0);
                try{parent.dispatchTouchEvent(e);}finally{e.recycle();}
            }
        }finally{passThrough=false;}
    }
    @Override public boolean onKeyUp(int key,KeyEvent e) {
        if(full && (key==KeyEvent.KEYCODE_BACK || key==KeyEvent.KEYCODE_ESCAPE)){open(false);return true;}
        return super.onKeyUp(key,e);
    }
    private void geometry() {
        if(full){cx=getWidth()/2f;cy=getHeight()/2f;scale=Math.min(getWidth(),getHeight())/6000f*zoom;return;}
        float h=getHeight();
        cx=cachedHudRadius>0?cachedHudX:Math.min(getWidth()*.25f,h*.337f);
        cy=cachedHudRadius>0?cachedHudY:h*.198f;
        radius=cachedHudRadius>0?cachedHudRadius:h*.113f;
        scale=radius/125f;
    }
    private void findHud(View v) {
        if(v==this || !v.isShown())return;
        if(v.getId()!=NO_ID && v.getWidth()>getHeight()*.13f && v.getWidth()<getHeight()*.38f &&
           Math.abs(v.getHeight()-v.getWidth())<v.getWidth()*.24f) {
            String name="";
            try{name=getResources().getResourceEntryName(v.getId()).toLowerCase(Locale.ROOT);}catch(Exception ignored){}
            if(name.contains("radar") || name.contains("minimap")) {
                int[] pos=new int[2],base=new int[2];v.getLocationOnScreen(pos);getLocationOnScreen(base);
                cachedHudX=pos[0]-base[0]+v.getWidth()*.5f;cachedHudY=pos[1]-base[1]+v.getHeight()*.5f;
                cachedHudRadius=Math.min(v.getWidth(),v.getHeight())*.46f;return;
            }
        }
        if(v instanceof ViewGroup){ViewGroup g=(ViewGroup)v;for(int i=0;i<g.getChildCount();i++)findHud(g.getChildAt(i));}
    }
    private void bound(){centerX=Math.max(-3000,Math.min(3000,centerX));centerY=Math.max(-3000,Math.min(3000,centerY));}
    private float sx(float x){return cx+(x-centerX)*scale;}
    private float sy(float y){return cy-(y-centerY)*scale;}
    private void requestTile(int id) {
        if(loader.isShutdown() || !pending.add(id))return;
        loader.execute(()->{
            Bitmap decoded=null;
            try(InputStream in=getContext().getAssets().open("classic9/terrain/"+id+".webp")){decoded=BitmapFactory.decodeStream(in);}
            catch(IOException ignored){}
            final Bitmap b=decoded;post(()->{pending.remove(id);if(b!=null)tiles.put(id,b);invalidate();});
        });
    }
    private void icon(Canvas c,String kind,float x,float y,float size) {
        Bitmap b=legend.iconFor(kind);if(b==null)return;
        rect.set(x-size/2,y-size/2,x+size/2,y+size/2);paint.setColor(Color.WHITE);c.drawBitmap(b,null,rect,paint);
    }
    @Override protected void onDraw(Canvas c) {
        if(!mini && !full)return;
        long now=SystemClock.uptimeMillis();
        if(now-snapshotTime>70){
            count=readWorld(live);snapshotTime=now;
            if(full)refreshLegend();
            if(count>=0) {
                float dx=live[0]-lastPlayerX,dy=live[1]-lastPlayerY;
                if(hasPosition && dx*dx+dy*dy>.04f && dx*dx+dy*dy<2500)
                    bearing=(float)Math.toDegrees(Math.atan2(dx,dy));
                if(!hasPosition || dx*dx+dy*dy>.04f){lastPlayerX=live[0];lastPlayerY=live[1];}
                hasPosition=true;
            }else hasPosition=false;
        }
        if(!full && (count<0 || live[2]>0f)){postInvalidateDelayed(120);return;}
        if(!full && now-lastHudLookup>1800){lastHudLookup=now;findHud(parent);}
        if(!full||follow){centerX=live[0];centerY=live[1];}
        geometry();
        float left=full?0:cx-radius,top=full?0:cy-radius,right=full?getWidth():cx+radius,bottom=full?getHeight():cy+radius;
        c.save();
        if(!full){circle.reset();circle.addCircle(cx,cy,radius,Path.Direction.CW);c.clipPath(circle);}
        c.drawColor(0xff222430);
        paint.setColor(Color.WHITE);rect.set(sx(-3000),sy(3000),sx(3000),sy(-3000));c.drawBitmap(overview,null,rect,paint);
        if(scale*500>Math.max(100,Math.max((right-left)/6f,(bottom-top)/4f))) {
            int x0=Math.max(0,(int)Math.floor((centerX+(left-cx)/scale+3000)/500)),x1=Math.min(11,(int)Math.floor((centerX+(right-cx)/scale+3000)/500));
            int y0=Math.max(0,(int)Math.floor((3000-centerY+(top-cy)/scale)/500)),y1=Math.min(11,(int)Math.floor((3000-centerY+(bottom-cy)/scale)/500));
            for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++) {
                int id=y*12+x;Bitmap b=tiles.get(id);if(b==null){requestTile(id);continue;}
                rect.set(sx(-3000+x*500),sy(3000-y*500),sx(-2500+x*500),sy(2500-y*500));c.drawBitmap(b,null,rect,paint);
            }
        }
        float size=full?Math.max(dp(13),getHeight()*.022f):Math.max(dp(8),radius*.19f);
        for(int i=0;i<count;i++) {
            String kind=liveCategory(i);
            float x=sx(live[4+i*3]),y=sy(live[5+i*3]);
            if(kind!=null && x>=left-size && x<=right+size && y>=top-size && y<=bottom+size)icon(c,kind,x,y,size);
        }
        if(hasPosition){
        c.save();c.translate(sx(live[0]),sy(live[1]));c.rotate(bearing);
        float s=full?dp(7):Math.max(dp(5),radius*.1f);pointer.reset();pointer.moveTo(0,-s);pointer.lineTo(s*.74f,s*.82f);pointer.lineTo(0,s*.48f);pointer.lineTo(-s*.74f,s*.82f);pointer.close();
        paint.setColor(0xff22232b);paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(dp(2));c.drawPath(pointer,paint);
        paint.setStyle(Paint.Style.FILL);paint.setColor(0xffffcd57);c.drawPath(pointer,paint);c.restore();
        }
        c.restore();
        if(!full){paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(dp(1));paint.setColor(0xe3dddded);c.drawCircle(cx,cy,radius,paint);paint.setStyle(Paint.Style.FILL);}
        postInvalidateDelayed(full?120:80);
    }
    @Override public boolean onTouchEvent(MotionEvent e) {
        if(passThrough || (!mini && !full) || (!full && live[2]>0f))return false;
        float x=e.getX(),y=e.getY();int action=e.getActionMasked();
        if(action==MotionEvent.ACTION_DOWN) {
            geometry();
            if(!full && (x-cx)*(x-cx)+(y-cy)*(y-cy)>radius*radius)return false;
            downX=previousX=x;downY=previousY=y;didScale=false;
        }
        if(full)pinch.onTouchEvent(e);
        if(full && action==MotionEvent.ACTION_MOVE && !pinch.isInProgress() && e.getPointerCount()==1) {
            centerX-=(x-previousX)/scale;centerY+=(y-previousY)/scale;follow=false;bound();invalidate();
        }
        if(action==MotionEvent.ACTION_UP && !didScale && Math.hypot(x-downX,y-downY)<dp(8)) {
            performClick();
            if(!full)open(true);
            else {long now=SystemClock.uptimeMillis();if(now-lastTap<320){centerX+=(x-cx)/scale;centerY-=(y-cy)/scale;zoom=zoom<10?Math.min(14,zoom*2):1;if(zoom==1)centerX=centerY=0;bound();invalidate();}lastTap=now;}
        }
        previousX=x;previousY=y;return true;
    }
    @Override public boolean performClick(){super.performClick();return true;}
    @Override protected void onDetachedFromWindow(){loader.shutdownNow();super.onDetachedFromWindow();}
}

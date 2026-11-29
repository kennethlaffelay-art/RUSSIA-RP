package com.russiarp.map;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.view.View;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Set;

public final class PlacesView extends View {
    private static native int positions(float[] input,float[] output,boolean map);
    private final MapLegend legend;
    private final String[] kinds;
    private final float[] input,output;
    private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final RectF bounds=new RectF();
    private final Path arrow=new Path();
    private boolean map,enabled;
    private final float density;
    final Set<String> permanent=new HashSet<>();

    PlacesView(Context context,MapLegend legend) throws Exception {
        super(context);
        this.legend=legend;
        density=getResources().getDisplayMetrics().density;
        StringBuilder data=new StringBuilder();
        try(BufferedReader reader=new BufferedReader(new InputStreamReader(context.getAssets().open("classic9/places.json"),StandardCharsets.UTF_8))) {
            for(String line;(line=reader.readLine())!=null;) data.append(line);
        }
        JSONArray array=new JSONArray(data.toString());
        kinds=new String[array.length()];
        input=new float[4*kinds.length];output=new float[4*(kinds.length+250)];
        for(int i=0;i<kinds.length;i++) {
            JSONObject p=array.getJSONObject(i);
            kinds[i]=p.getString("category");permanent.add(kinds[i]);
            input[i*4]=(float)p.getDouble("x");input[i*4+1]=(float)p.getDouble("y");input[i*4+2]=(float)p.getDouble("z");
            input[i*4+3]=p.getInt("sprite")*(kinds[i].equals("media")?-1:1);
        }
        setClickable(false);setFocusable(false);setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }
    void display(boolean on,boolean fullMap) {
        if(enabled==on && map==fullMap)return;
        enabled=on;map=fullMap;setVisibility(on?VISIBLE:GONE);invalidate();
    }
    @Override protected void onDraw(Canvas c) {
        if(!enabled || !hasWindowFocus())return;
        int count=positions(input,output,map);
        for(int i=0;i<count;i++) {
            float x=output[4*i]*getWidth(),y=output[4*i+1]*getHeight();
            int code=(int)output[4*i+3];
            float size=map?Math.max(11*density,getHeight()*.025f):Math.max(13*density,Math.min(getHeight()*.125f,getHeight()*.68f/output[4*i+2]));
            paint.setStyle(Paint.Style.FILL);paint.setColor(Color.WHITE);
            bounds.set(x-size*.5f,y-size*.82f,x+size*.5f,y+size*.18f);
            if(map || code==-55) {
                Bitmap icon=legend.iconFor(map?kinds[code]:"vehicle_control");
                if(icon!=null)c.drawBitmap(icon,null,bounds,paint);
            } else {
                arrow.reset();arrow.moveTo(x-size*.36f,y-size*.35f);arrow.lineTo(x-size*.14f,y-size*.35f);
                arrow.lineTo(x-size*.14f,y-size*.59f);arrow.lineTo(x+size*.14f,y-size*.59f);
                arrow.lineTo(x+size*.14f,y-size*.35f);arrow.lineTo(x+size*.36f,y-size*.35f);arrow.lineTo(x,y+size*.04f);arrow.close();
                paint.setColor(0xffbce6fc);c.drawPath(arrow,paint);
                arrow.reset();arrow.moveTo(x-size*.2f,y-size*.7f);arrow.lineTo(x,y-size*.51f);arrow.lineTo(x+size*.2f,y-size*.7f);
                paint.setColor(0xff277ccb);paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(size*.1f);c.drawPath(arrow,paint);paint.setStyle(Paint.Style.FILL);
            }
            if(!map) {
                String title=code==-55?"Управление транспортом":code==-17?"Закусочная":"Магазин";
                String action=code==-55?"Подойдите для выбора транспорта":"Подойдите ко входу";
                float font=Math.max(9*density,Math.min(13*density,size*.29f));
                paint.setTextAlign(Paint.Align.CENTER);paint.setTypeface(Typeface.DEFAULT_BOLD);paint.setTextSize(font);
                drawCaption(c,title,x,bounds.top-font*1.35f,0xffffd770);
                drawCaption(c,action,x,bounds.top-font*.15f,Color.WHITE);
            }
        }
        postInvalidateDelayed(map?32:66);
    }
    private void drawCaption(Canvas c,String text,float x,float y,int color) {
        paint.setStrokeWidth(Math.max(2,density*1.8f));paint.setStyle(Paint.Style.STROKE);paint.setColor(0xee131820);c.drawText(text,x,y,paint);
        paint.setStyle(Paint.Style.FILL);paint.setColor(color);c.drawText(text,x,y,paint);
    }
}

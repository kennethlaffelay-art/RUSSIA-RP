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

public final class PlacesView extends View {
    private static native int positions(float[] output);
    private final MapLegend legend;
    private final float[] output=new float[250*4];
    private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final RectF bounds=new RectF();
    private final Path arrow=new Path();
    private boolean enabled;
    private final float density;

    PlacesView(Context context,MapLegend legend) throws Exception {
        super(context);
        this.legend=legend;
        density=getResources().getDisplayMetrics().density;
        setVisibility(GONE);
        setClickable(false);setFocusable(false);setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }
    void display(boolean on) {
        if(enabled==on)return;
        enabled=on;setVisibility(on?VISIBLE:GONE);invalidate();
    }
    @Override protected void onDraw(Canvas c) {
        if(!enabled || !hasWindowFocus())return;
        int count=positions(output);
        for(int i=0;i<count;i++) {
            float x=output[4*i]*getWidth(),y=output[4*i+1]*getHeight();
            int code=(int)output[4*i+3];
            float size=Math.max(13*density,Math.min(getHeight()*.125f,getHeight()*.68f/output[4*i+2]));
            paint.setStyle(Paint.Style.FILL);paint.setColor(Color.WHITE);
            bounds.set(x-size*.5f,y-size*.82f,x+size*.5f,y+size*.18f);
            if(code==-55) {
                Bitmap icon=legend.iconFor("vehicle_control");
                if(icon!=null)c.drawBitmap(icon,null,bounds,paint);
            } else {
                arrow.reset();arrow.moveTo(x-size*.36f,y-size*.35f);arrow.lineTo(x-size*.14f,y-size*.35f);
                arrow.lineTo(x-size*.14f,y-size*.59f);arrow.lineTo(x+size*.14f,y-size*.59f);
                arrow.lineTo(x+size*.14f,y-size*.35f);arrow.lineTo(x+size*.36f,y-size*.35f);arrow.lineTo(x,y+size*.04f);arrow.close();
                paint.setColor(0xffbce6fc);c.drawPath(arrow,paint);
                arrow.reset();arrow.moveTo(x-size*.2f,y-size*.7f);arrow.lineTo(x,y-size*.51f);arrow.lineTo(x+size*.2f,y-size*.7f);
                paint.setColor(0xff277ccb);paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(size*.1f);c.drawPath(arrow,paint);paint.setStyle(Paint.Style.FILL);
            }
            if(code==-55 || code==-17) {
                String title=code==-55?"Управление транспортом":"Закусочная";
                String action=code==-55?"Подойдите для выбора транспорта":"Выберите блюдо";
                float font=Math.max(9*density,Math.min(13*density,size*.29f));
                paint.setTextAlign(Paint.Align.CENTER);paint.setTypeface(Typeface.DEFAULT_BOLD);paint.setTextSize(font);
                drawCaption(c,title,x,bounds.top-font*1.35f,0xffffd770);
                drawCaption(c,action,x,bounds.top-font*.15f,Color.WHITE);
            }
        }
        postInvalidateDelayed(66);
    }
    private void drawCaption(Canvas c,String text,float x,float y,int color) {
        paint.setStrokeWidth(Math.max(2,density*1.8f));paint.setStyle(Paint.Style.STROKE);paint.setColor(0xee131820);c.drawText(text,x,y,paint);
        paint.setStyle(Paint.Style.FILL);paint.setColor(color);c.drawText(text,x,y,paint);
    }
}

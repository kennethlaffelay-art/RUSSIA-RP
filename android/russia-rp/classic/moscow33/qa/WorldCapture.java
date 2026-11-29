package com.russiarp.qa;

import android.app.Activity;
import android.app.Instrumentation;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.content.Intent;
import android.graphics.Bitmap;
import android.view.PixelCopy;
import android.view.SurfaceView;
import java.io.File;
import java.io.FileOutputStream;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/** An Android instrumentation test that reads the actual native rendering surface. */
public final class WorldCapture extends Instrumentation {
    private static void visible(android.view.View view,StringBuilder out) {
        if(!view.isShown())return;
        out.append(view.getClass().getSimpleName()).append(" ");
        if(view.getContentDescription()!=null)out.append(view.getContentDescription());
        if(view instanceof android.widget.TextView)out.append(" ").append(((android.widget.TextView)view).getText());
        int[] xy=new int[2];view.getLocationOnScreen(xy);
        out.append(" @").append(xy[0]).append(",").append(xy[1]).append(" ").append(view.getWidth()).append("x").append(view.getHeight()).append("\n");
        if(view.getClass().getName().equals("com.russiarp.map.RoadRadar")){
            for(String key:new String[]{"mini","full","count","hasPosition","cx","cy","radius","cachedHudRadius"}){
                try{
                    java.lang.reflect.Field field=view.getClass().getDeclaredField(key);field.setAccessible(true);
                    out.append(key).append("=").append(field.get(view)).append(" ");
                }catch(ReflectiveOperationException ex){throw new IllegalStateException(ex);}
            }
            out.append("\n");
        }
        if(view instanceof android.view.ViewGroup){
            android.view.ViewGroup g=(android.view.ViewGroup)view;
            for(int i=0;i<g.getChildCount();i++)visible(g.getChildAt(i),out);
        }
    }
    private static void readMarkers(Activity game,StringBuilder out){
        try{
            Class<?> radar=Class.forName("com.russiarp.map.RoadRadar",true,game.getClassLoader());
            java.lang.reflect.Method sample=radar.getDeclaredMethod("readWorld",float[].class);
            sample.setAccessible(true);
            float[] points=new float[754];
            int count=(int)sample.invoke(null,(Object)points);
            out.append("snapshot ").append(count).append(" ").append(points[0]).append(" ").append(points[1]).append(" gps=").append(points[2]).append(" z=").append(points[3]).append('\n');
            for(int i=0;i<count;i++){
                int j=4+3*i;out.append("point ").append((int)points[j+2]).append(' ')
                  .append(Math.round(points[j])).append(' ').append(Math.round(points[j+1])).append('\n');
            }
        }catch(ReflectiveOperationException ex){throw new IllegalStateException(ex);}
    }
    @Override public void onCreate(Bundle args) { super.onCreate(args); start(); }

    @Override public void onStart() {
        try {
            Intent intent = new Intent();
            intent.setClassName(getTargetContext().getPackageName(), "com.wn.blackrussia.game.Multiplayer");
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            Activity game = startActivitySync(intent);
            File dir = game.getExternalFilesDir(null);
            File request = new File(dir, "capture.request");
            File joined = new File(dir, "spawn.complete");
            Handler main = new Handler(Looper.getMainLooper());
            File complete = new File(dir, "route.complete");
            long deadline = android.os.SystemClock.elapsedRealtime() + TimeUnit.MINUTES.toMillis(12);
            while (!complete.exists()) {
                if (android.os.SystemClock.elapsedRealtime() >= deadline) {
                    throw new IllegalStateException("Timed out waiting for the camera route");
                }
                if (joined.delete()) {
                    // The stock open.mp test host has no Moscow server-selector UI protocol.
                    // Use the client's normal dismissal callback after its actual spawn RPC.
                    java.lang.reflect.Method hide = game.getClass().getDeclaredMethod("hideLoadingScreen");
                    hide.setAccessible(true);
                    runOnMainSync(() -> {
                        try { hide.invoke(game); }
                        catch (ReflectiveOperationException ex) { throw new IllegalStateException(ex); }
                    });
                }
                if(new File(dir,"ui.request").delete()) {
                    StringBuilder tree=new StringBuilder();
                    runOnMainSync(()->{visible(game.getWindow().getDecorView(),tree);readMarkers(game,tree);});
                    File part=new File(dir,"ui.part");
                    try(FileOutputStream f=new FileOutputStream(part)){f.write(tree.toString().getBytes("UTF-8"));}
                    if(!part.renameTo(new File(dir,"ui.txt")))throw new java.io.IOException("UI dump");
                }
                if (!request.delete()) { Thread.sleep(150); continue; }
                SurfaceView view = (SurfaceView) game.getClass().getMethod("GetSurfaceView").invoke(game);
                if (view == null || !view.getHolder().getSurface().isValid()) continue;
                int w = view.getHolder().getSurfaceFrame().width();
                int h = view.getHolder().getSurfaceFrame().height();
                Bitmap image = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
                try {
                    CountDownLatch copied = new CountDownLatch(1);
                    final int[] status = {-1};
                    PixelCopy.request(view, image, result -> { status[0] = result; copied.countDown(); }, main);
                    if (!copied.await(5, TimeUnit.SECONDS) || status[0] != PixelCopy.SUCCESS) continue;
                    File part = new File(dir, "world.tmp");
                    try (FileOutputStream stream = new FileOutputStream(part)) {
                        if (!image.compress(Bitmap.CompressFormat.PNG, 100, stream)) continue;
                    }
                    if (!part.renameTo(new File(dir, "world.png"))) throw new IllegalStateException("capture rename");
                } finally { image.recycle(); }
            }
            finish(Activity.RESULT_OK, new Bundle());
        } catch (Exception ex) {
            Bundle error = new Bundle();
            error.putString("error", ex.toString());
            finish(Activity.RESULT_CANCELED, error);
        }
    }
}

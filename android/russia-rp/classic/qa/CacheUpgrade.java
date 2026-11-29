package com.russiarp.qa;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.os.Bundle;
import java.io.IOException;
import java.lang.reflect.Method;
import java.net.URL;
import java.net.URLConnection;
import java.net.URLStreamHandler;
import java.util.concurrent.atomic.AtomicInteger;

/** Exercise the same admission check the Classic launcher runs before offering repair. */
public final class CacheUpgrade extends Instrumentation {
    private boolean warm;
    private String seed;

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        seed = args == null ? null : args.getString("seed");
        warm = args != null && "1".equals(args.getString("warm"));
        start();
    }
    @Override public void onStart() {
        Bundle report = new Bundle();
        AtomicInteger attempts = new AtomicInteger();
        try {
            if (!warm) URL.setURLStreamHandlerFactory(protocol ->
                protocol.equals("https") || protocol.equals("http") ? new URLStreamHandler() {
                    @Override protected URLConnection openConnection(URL url) throws IOException {
                        attempts.incrementAndGet();
                        throw new IOException("Offline cache check attempted " + url.getHost());
                    }
                } : null);
            Context ctx = getTargetContext();
            if (warm && seed != null) {
                if (!seed.matches("graphics-[0-9a-f]{64}\\.zip")) throw new IOException("Unexpected seed name");
                java.io.File cache = ctx.getExternalCacheDir();
                if (cache == null) cache = ctx.getCacheDir();
                java.nio.file.Path dir = new java.io.File(cache,"classic-hd").toPath();
                java.nio.file.Files.createDirectories(dir);
                java.io.File downloads = android.os.Environment.getExternalStoragePublicDirectory(
                        android.os.Environment.DIRECTORY_DOWNLOADS);
                java.nio.file.Files.copy(new java.io.File(downloads,"qa-graphics-prefix").toPath(),
                        dir.resolve(seed + ".part"), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
            }
            Method ready = ctx.getClassLoader().loadClass("blackrussia.online.ClassicEntry")
                    .getMethod("installed", Context.class);
            for (int run = 1; run <= 2; run++) {
                if (!Boolean.TRUE.equals(ready.invoke(null,ctx))) {
                    throw new AssertionError("Existing cache rejected on check " + run);
                }
            }
            if (attempts.get() != 0) throw new AssertionError("HTTP attempts: " + attempts.get());
            report.putString("cache", warm ? "Existing cache prepared for offline reuse" :
                    "Two Classic launcher checks verified offline, zero archive requests");
            finish(Activity.RESULT_OK,report);
        } catch (Throwable t) {
            report.putString("error",android.util.Log.getStackTraceString(t));
            finish(Activity.RESULT_CANCELED,report);
        }
    }
}

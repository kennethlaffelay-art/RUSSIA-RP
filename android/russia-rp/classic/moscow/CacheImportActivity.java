package com.russiarp.moscow.setup;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.provider.Settings;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.UUID;

/** Imports the existing world once, before any Moscow game code can update its textures. */
public class CacheImportActivity extends Activity {
    private static final Object LOCK = new Object();
    private static volatile boolean running, finished;
    private static volatile long total, done;
    private static volatile String error;
    private final Handler handler = new Handler();
    private TextView detail;
    private ProgressBar progress;
    private Button action;
    private boolean started;
    private final Runnable refresh = this::refresh;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setGravity(Gravity.CENTER);
        layout.setPadding(40, 24, 40, 24);
        layout.setBackgroundColor(0xff1a2229);
        TextView title = new TextView(this);
        title.setText(getApplicationInfo().loadLabel(getPackageManager()));
        title.setTextColor(0xffffb787);
        title.setTextSize(24);
        layout.addView(title);
        detail = new TextView(this);
        detail.setGravity(Gravity.CENTER);
        detail.setPadding(0, 24, 0, 12);
        detail.setTextColor(Color.WHITE);
        layout.addView(detail);
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setMax(1000);
        layout.addView(progress, LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        action = new Button(this);
        layout.addView(action);
        setContentView(layout);
    }

    @Override protected void onResume() {
        super.onResume();
        refresh();
    }

    @Override protected void onPause() {
        handler.removeCallbacks(refresh);
        super.onPause();
    }

    private boolean hasAccess() {
        if (Build.VERSION.SDK_INT >= 30) return Environment.isExternalStorageManager();
        return checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) == PackageManager.PERMISSION_GRANTED;
    }

    private void refresh() {
        handler.removeCallbacks(refresh);
        if (started || isFinishing()) return;
        if (!hasAccess()) {
            detail.setText("Разрешите доступ к файлам, чтобы открыть установленный кеш игры.");
            progress.setVisibility(android.view.View.GONE);
            action.setVisibility(android.view.View.VISIBLE);
            action.setText("Разрешить доступ");
            action.setOnClickListener(view -> {
                if (Build.VERSION.SDK_INT >= 30) {
                    startActivity(new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                            Uri.parse("package:" + getPackageName())));
                } else {
                    requestPermissions(new String[]{Manifest.permission.READ_EXTERNAL_STORAGE,
                            Manifest.permission.WRITE_EXTERNAL_STORAGE}, 1);
                }
            });
            return;
        }
        if (finished) {
            started = true;
            Intent next = new Intent();
            next.setClassName(this, "blackrussia.online.activities.SplashActivity");
            startActivity(next);
            finish();
            return;
        }
        if (error != null) {
            detail.setText(error);
            progress.setVisibility(android.view.View.GONE);
            action.setVisibility(android.view.View.VISIBLE);
            action.setText("Проверить ещё раз");
            action.setOnClickListener(v -> { error = null; refresh(); });
            return;
        }
        action.setVisibility(android.view.View.GONE);
        progress.setVisibility(android.view.View.VISIBLE);
        synchronized (LOCK) {
            if (!running && !finished && error == null) {
                running = true;
                new Thread(this::prepare, "Moscow cache import").start();
            }
        }
        long size = total;
        progress.setIndeterminate(size == 0);
        if (size > 0) progress.setProgress((int) (done * 1000 / size));
        detail.setText(size == 0 ? "Проверяем файлы игры…" : String.format(Locale.ROOT,
                "Копируем кеш для «МОСКВЫ» · %d из %d МБ", done / 1_000_000, size / 1_000_000));
        handler.postDelayed(refresh, 400);
    }

    protected String worldDirectory() { return "RRM9"; }

    protected File sourceDirectory(File volume) { return new File(volume,"Weik"); }

    private void prepare() {
        try {
            File volume = Environment.getExternalStorageDirectory();
            File world = new File(volume, worldDirectory());
            File source = sourceDirectory(volume);
            if (!world.isDirectory() && source.isDirectory()) importWorld(source, world);
            finished = true;
        } catch (Exception ex) {
            error = "Не удалось подготовить локальный кеш. " + ex.getMessage();
        } finally {
            running = false;
        }
    }

    private void importWorld(File source, File world) throws IOException {
        android.content.SharedPreferences prefs = getSharedPreferences("moscow-import", MODE_PRIVATE);
        String stageName = prefs.getString("staging", null);
        if (stageName == null) {
            stageName = ".moscow-import-" + UUID.randomUUID();
            if (!prefs.edit().putString("staging", stageName).commit()) throw new IOException("Ошибка записи настроек.");
        }
        File stage = new File(world.getParentFile(), stageName);
        if (!stage.isDirectory() && !stage.mkdir()) throw new IOException("Нет доступа к общей памяти.");
        List<File> files = new ArrayList<>();
        collect(source, files);
        long bytes = 0, existing = 0;
        for (File f : files) {
            bytes += f.length();
            if (complete(f, destination(source, stage, f))) existing += f.length();
        }
        done = existing;
        total = bytes;
        long free = stage.getUsableSpace();
        if (free > 0 && bytes - existing > free) {
            throw new IOException(String.format(Locale.ROOT, "Освободите ещё %.2f ГБ.", (bytes - existing - free) / 1e9));
        }
        // Do not follow links or change the source, including after a partial import.
        for (File f : files) {
            File out = destination(source, stage, f);
            if (complete(f, out)) continue;
            File dir = out.getParentFile();
            if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException("Не удалось создать " + dir.getName());
            File part = new File(out.getPath() + ".rrm9-part");
            Files.copy(f.toPath(), part.toPath(), StandardCopyOption.REPLACE_EXISTING);
            if (part.length() != f.length()) throw new IOException("Файл изменился: " + f.getName());
            Files.move(part.toPath(), out.toPath(), StandardCopyOption.REPLACE_EXISTING);
            out.setLastModified(f.lastModified());
            done += f.length();
        }
        if (world.exists() || !stage.renameTo(world)) throw new IOException("Не удалось завершить перенос в " + world.getName());
        prefs.edit().remove("staging").apply();
    }

    private static File destination(File source, File stage, File file) {
        return new File(stage, source.toPath().relativize(file.toPath()).toString());
    }

    private static boolean complete(File from, File to) {
        return to.isFile() && to.length() == from.length() && to.lastModified() == from.lastModified();
    }

    private static void collect(File dir, List<File> files) throws IOException {
        File[] children = dir.listFiles();
        if (children == null) throw new IOException("Не удалось открыть " + dir.getName());
        for (File f : children) {
            if (Files.isDirectory(f.toPath(), LinkOption.NOFOLLOW_LINKS)) collect(f, files);
            else if (Files.isRegularFile(f.toPath(), LinkOption.NOFOLLOW_LINKS)) files.add(f);
        }
    }

    @Override public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(requestCode, permissions, results);
        refresh();
    }
}

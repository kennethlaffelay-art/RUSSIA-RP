package com.russiarp.unified;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.DocumentsContract;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.File;
import java.io.FileOutputStream;
import java.io.PrintWriter;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** New source RUSSIA entrypoint; the preserved donor supplies SA + multiplayer. */
public final class LauncherActivity extends Activity {
    private static final int PICK_WAKE = 901, STORAGE_PERMISSION = 902;
    private static final int BG = Color.rgb(15, 17, 22), CARD = Color.rgb(25, 28, 35);
    private static final int RED = Color.rgb(222, 42, 54), MUTED = Color.rgb(158, 165, 181);
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private TextView status, folder, badge, error;
    private ProgressBar progress;
    private EditText nickname;
    private Button select, prepare, play, access;
    private volatile boolean busy;
    private File readyRoot;
    private Uri sourceTree;

    @Override public void onCreate(Bundle state) {
        setTheme(android.R.style.Theme_Material_NoActionBar);
        super.onCreate(state);
        Window window = getWindow(); window.setStatusBarColor(BG); window.setNavigationBarColor(BG);
        SharedPreferences prefs = getSharedPreferences("rrp_unified", MODE_PRIVATE);
        String saved = prefs.getString("wake_tree", "");
        if (!saved.isEmpty()) sourceTree = Uri.parse(saved);
        ScrollView scroll = new ScrollView(this); scroll.setFillViewport(true); scroll.setBackgroundColor(BG);
        LinearLayout page = new LinearLayout(this); page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(dp(24), dp(28), dp(24), dp(24)); scroll.addView(page);
        TextView wordmark = text("RUSSIA", 38, Color.WHITE); wordmark.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        page.addView(wordmark); TextView line = text("ROLE PLAY", 12, RED); line.setLetterSpacing(0.35f); page.addView(line);
        TextView subtitle = text("Твой город. Твоя история.", 17, MUTED); margin(page, subtitle, 12, 30);

        LinearLayout card = new LinearLayout(this); card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(18), dp(20), dp(18), dp(20)); card.setBackground(background(CARD, 18)); page.addView(card);
        TextView title = text("Вход в игру", 22, Color.WHITE); title.setTypeface(Typeface.DEFAULT, Typeface.BOLD); card.addView(title);
        margin(card, text("Ник персонажа", 13, MUTED), 22, 8);
        nickname = new EditText(this); nickname.setSingleLine(true); nickname.setTextColor(Color.WHITE);
        nickname.setHintTextColor(MUTED); nickname.setTextSize(17); nickname.setPadding(dp(14), dp(10), dp(14), dp(10));
        nickname.setHint("Имя_Фамилия"); nickname.setBackground(background(BG, 10));
        nickname.setText(prefs.getString("nickname", "")); card.addView(nickname, new LinearLayout.LayoutParams(-1, dp(52)));
        play = button("ИГРАТЬ", true); margin(card, play, 18, 0); play.setEnabled(false); play.setOnClickListener(v -> play());

        margin(page, text("Файлы игры", 20, Color.WHITE), 28, 12);
        badge = text("Кеш ещё не проверен", 14, MUTED); page.addView(badge);
        folder = text(sourceTree == null ? "Выбери папку Wake на телефоне. Подходящие файлы будут использованы повторно." : "Папка Wake выбрана. Исходные файлы сохранятся.", 14, MUTED);
        margin(page, folder, 10, 12);
        select = button("ВЫБРАТЬ ПАПКУ WAKE", false); page.addView(select); select.setOnClickListener(v -> selectSource());
        access = button("РАЗРЕШИТЬ ДОСТУП К ФАЙЛАМ", false); margin(page, access, 10, 0); access.setOnClickListener(v -> requestStorage());
        prepare = button("ПРОВЕРИТЬ И ПОДГОТОВИТЬ", false); margin(page, prepare, 10, 14); prepare.setOnClickListener(v -> prepareCache());
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal); progress.setMax(1000);
        progress.setProgressTintList(android.content.res.ColorStateList.valueOf(RED)); page.addView(progress, new LinearLayout.LayoutParams(-1, dp(5)));
        status = text("Сначала проверим файлы. Недостающие части можно догрузить.", 14, MUTED); margin(page, status, 12, 0);
        error = text("", 14, Color.rgb(255, 125, 134)); margin(page, error, 12, 0); error.setVisibility(View.GONE);
        TextView note = text("Во время подготовки оставь этот экран открытым. Настройки персонажа и исходная папка Wake не удаляются.", 12, MUTED);
        margin(page, note, 24, 0); setContentView(scroll); refreshAccess();
    }

    private boolean hasStorage() {
        return Build.VERSION.SDK_INT >= 30 ? Environment.isExternalStorageManager()
                : checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) == PackageManager.PERMISSION_GRANTED;
    }
    private void refreshAccess() { if (access != null) access.setVisibility(hasStorage() ? View.GONE : View.VISIBLE); }
    private void requestStorage() {
        if (busy) return;
        if (Build.VERSION.SDK_INT >= 30) {
            try { startActivity(new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, Uri.parse("package:" + getPackageName()))); }
            catch (RuntimeException e) { startActivity(new Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION)); }
        } else requestPermissions(new String[]{Manifest.permission.READ_EXTERNAL_STORAGE, Manifest.permission.WRITE_EXTERNAL_STORAGE}, STORAGE_PERMISSION);
    }
    private void selectSource() {
        if (busy) return;
        Intent pick = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
        pick.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION | Intent.FLAG_GRANT_PREFIX_URI_PERMISSION);
        pick.putExtra(DocumentsContract.EXTRA_INITIAL_URI, DocumentsContract.buildDocumentUri("com.android.externalstorage.documents", "primary:Wake"));
        startActivityForResult(pick, PICK_WAKE);
    }
    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != PICK_WAKE || result != RESULT_OK || data == null || data.getData() == null) return;
        Uri uri = data.getData();
        try {
            getContentResolver().takePersistableUriPermission(uri, data.getFlags() & Intent.FLAG_GRANT_READ_URI_PERMISSION);
            sourceTree = uri; readyRoot = null;
            getSharedPreferences("rrp_unified", MODE_PRIVATE).edit().putString("wake_tree", uri.toString()).apply();
            folder.setText("Папка Wake выбрана. Подготовка читает её без изменения исходных файлов.");
            badge.setText("Проверь выбранный кеш перед запуском"); play.setEnabled(false); error.setVisibility(View.GONE);
        } catch (RuntimeException e) { showError("Не удалось сохранить доступ к папке. Выбери её ещё раз.", e); }
    }
    @Override protected void onResume() { super.onResume(); refreshAccess(); }
    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] grants) {
        super.onRequestPermissionsResult(code, permissions, grants); refreshAccess();
    }
    private void setBusy(boolean value) {
        busy = value; select.setEnabled(!value); prepare.setEnabled(!value); access.setEnabled(!value);
        nickname.setEnabled(!value); play.setEnabled(!value && readyRoot != null);
        if (value) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }
    private void prepareCache() {
        if (busy) return;
        if (!hasStorage()) { showError("Разреши доступ к файлам игры, затем повтори проверку.", null); requestStorage(); return; }
        error.setVisibility(View.GONE); readyRoot = null; setBusy(true); progress.setIndeterminate(true);
        status.setText("Проверяем файлы на телефоне…");
        worker.execute(() -> {
            try {
                File root = CacheGate.prepare(this, sourceTree, this::report);
                runOnUiThread(() -> { if (!alive()) return; readyRoot = root; progress.setIndeterminate(false); progress.setProgress(1000);
                    badge.setTextColor(Color.rgb(130, 209, 157)); badge.setText("Кеш проверен и готов");
                    status.setText("Можно входить в игру."); setBusy(false); });
            } catch (Exception e) { runOnUiThread(() -> { if (alive()) { setBusy(false); progress.setIndeterminate(false); showError(message(e), e); } }); }
        });
    }
    private void play() {
        if (busy || readyRoot == null) return;
        String nick = nickname.getText().toString().trim();
        if (!nick.matches("[A-Za-z][A-Za-z0-9_]{2,23}")) { showError("Укажи ник латиницей: от 3 до 24 символов, например Ivan_Petrov.", null); return; }
        getSharedPreferences("rrp_unified", MODE_PRIVATE).edit().putString("nickname", nick).apply();
        error.setVisibility(View.GONE); setBusy(true); status.setText("Запускаем игру…"); progress.setIndeterminate(true);
        File root = readyRoot;
        worker.execute(() -> {
            try { BackendBridge.launchGame(this, root, nick); runOnUiThread(() -> { if (alive()) { progress.setIndeterminate(false); setBusy(false); } }); }
            catch (Exception e) { runOnUiThread(() -> { if (alive()) { setBusy(false); progress.setIndeterminate(false); showError(message(e), e); } }); }
        });
    }
    private void report(String stage, long done, long total) {
        runOnUiThread(() -> { if (!alive()) return; status.setText(stage);
            progress.setIndeterminate(total <= 0); if (total > 0) progress.setProgress((int) Math.min(1000, Math.max(0, done * 1000.0 / total))); });
    }
    private boolean alive() { return !isFinishing() && !isDestroyed(); }
    private String message(Exception e) { return e.getMessage() == null ? "Не удалось подготовить игру. Повтори попытку." : e.getMessage(); }
    private void showError(String message, Throwable failure) {
        error.setText(message); error.setVisibility(View.VISIBLE);
        if (failure != null) try (PrintWriter output = new PrintWriter(new FileOutputStream(new File(getFilesDir(), "unified-last-error.txt")))) { failure.printStackTrace(output); }
        catch (Exception ignored) { }
    }
    @Override protected void onDestroy() { worker.shutdownNow(); super.onDestroy(); }
    private TextView text(String value, int size, int color) { TextView view = new TextView(this); view.setText(value); view.setTextSize(size); view.setTextColor(color); return view; }
    private Button button(String value, boolean primary) {
        Button view = new Button(this); view.setText(value); view.setTextColor(Color.WHITE); view.setTextSize(13);
        view.setAllCaps(false); view.setGravity(Gravity.CENTER); view.setBackground(background(primary ? RED : CARD, 10));
        view.setMinimumHeight(dp(52)); view.setPadding(dp(12), dp(10), dp(12), dp(10)); return view;
    }
    private GradientDrawable background(int color, int radius) { GradientDrawable shape = new GradientDrawable(); shape.setColor(color); shape.setCornerRadius(dp(radius)); return shape; }
    private void margin(LinearLayout parent, View child, int top, int bottom) { LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, -2); params.setMargins(0, dp(top), 0, dp(bottom)); parent.addView(child, params); }
    private int dp(int value) { return Math.round(value * getResources().getDisplayMetrics().density); }
}

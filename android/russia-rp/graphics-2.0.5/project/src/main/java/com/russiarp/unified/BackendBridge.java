package com.russiarp.unified;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.io.*;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.util.HashMap;
import java.util.Map;
import java.util.zip.Inflater;
import java.util.zip.InflaterInputStream;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/** SA/CRMP donor backend adapter. It does not load or impersonate a reVC JNI ABI. */
public final class BackendBridge {
    private BackendBridge() {}
    private static final int BUFFER = 256 * 1024;
    private static final String[] LOCAL_DEFAULTS = {
        "Adjustable.cfg", "SAMP/settings.ini", "data/settings.ini", "gta_sa.set",
        "gtasatelem.set", "stream.ini", "wn_graphics.cfg"
    };
    private static boolean localOnly(String path) {
        for (String setting : LOCAL_DEFAULTS) if (setting.equals(path)) return true;
        return path.equals("api.json") || path.equals("SAMP/svlog.txt")
                || path.equals("SAMP/wn/goodbye you.txt") || path.equals("reBRClientLog.txt");
    }

    /** Same public init/config as donor Game.<clinit>, before Game SO loading.
     * Failing safely here avoids the donor's ignored error and null-root abort.
     */
    static void preflightHookEngine(ClassLoader loader) throws IOException {
        try {
            Class<?> hook = Class.forName("com.bytedance.shadowhook.ShadowHook", true, loader);
            Class<?> builderClass = Class.forName("com.bytedance.shadowhook.ShadowHook$ConfigBuilder", true, loader);
            Class<?> modeClass = Class.forName("com.bytedance.shadowhook.ShadowHook$Mode", true, loader);
            Class<?> configClass = Class.forName("com.bytedance.shadowhook.ShadowHook$Config", true, loader);
            Object builder = builderClass.getConstructor().newInstance();
            Object unique = modeClass.getField("UNIQUE").get(null);
            builderClass.getMethod("setMode", modeClass).invoke(builder, unique);
            Object config = builderClass.getMethod("build").invoke(builder);
            int result = (Integer) hook.getMethod("init", configClass).invoke(null, config);
            if (result == 0) result = (Integer) hook.getMethod("getInitErrno").invoke(null);
            if (result != 0) throw new IOException("Игровой движок не поддерживает эту среду запуска. Ошибка инициализации: " + result);
        } catch (ReflectiveOperationException | LinkageError e) {
            throw new IOException("Не удалось проверить поддержку игрового движка. Повтори запуск или используй совместимое устройство.", e);
        }
    }

    public static File cacheRoot(Activity activity) throws IOException {
        try {
            Field field = Class.forName("blackrussia.online.Settings", true, activity.getClassLoader()).getDeclaredField("GAME_PATH");
            field.setAccessible(true);
            File root = new File((String) field.get(null)).getCanonicalFile();
            if (!root.isAbsolute() || !root.getName().equals("RMLT"))
                throw new IOException("Неожиданный путь игрового ядра: " + root);
            return root;
        } catch (ReflectiveOperationException | ClassCastException e) {
            throw new IOException("Контракт пути SA backend не найден", e);
        }
    }

    static JSONObject jsonAsset(Context context, String name) throws IOException {
        try (InputStream input = context.getAssets().open(name)) {
            ByteArrayOutputStream data = new ByteArrayOutputStream();
            byte[] buffer = new byte[8192];
            for (int n; (n = input.read(buffer)) != -1;) {
                if (data.size() + n > 4 * 1024 * 1024) throw new IOException("Каталог слишком большой");
                data.write(buffer, 0, n);
            }
            return new JSONObject(data.toString("UTF-8"));
        } catch (JSONException e) { throw new IOException("Повреждён встроенный каталог", e); }
    }

    static File safeFile(File root, String path) throws IOException {
        if (path.length() == 0 || path.startsWith("/") || path.contains("\\") || path.contains(":"))
            throw new IOException("Недопустимый путь каталога");
        for (String part : path.split("/", -1))
            if (part.length() == 0 || part.equals(".") || part.equals("..")) throw new IOException("Недопустимый путь каталога");
        File result = new File(root, path).getCanonicalFile();
        if (!result.getPath().startsWith(root.getCanonicalPath() + File.separator)) throw new IOException("Путь вне игрового каталога");
        return result;
    }

    private static MessageDigest sha() {
        try { return MessageDigest.getInstance("SHA-256"); }
        catch (java.security.NoSuchAlgorithmException e) { throw new AssertionError(e); }
    }
    static String hex(byte[] data) {
        StringBuilder text = new StringBuilder(data.length * 2);
        for (byte value : data) text.append("0123456789abcdef".charAt((value & 255) >>> 4)).append("0123456789abcdef".charAt(value & 15));
        return text.toString();
    }
    static String hash(File file) throws IOException {
        MessageDigest digest = sha(); byte[] buffer = new byte[BUFFER];
        try (InputStream input = new FileInputStream(file)) {
            for (int n; (n = input.read(buffer)) != -1;) { checkCancelled(); digest.update(buffer, 0, n); }
        }
        return hex(digest.digest());
    }
    static void checkCancelled() throws IOException {
        if (Thread.currentThread().isInterrupted()) throw new IOException("Подготовка отменена");
    }

    private static void writeVerified(InputStream input, File target, long size, String expected) throws IOException {
        if (size < 0 || !expected.matches("[0-9a-f]{64}")) throw new IOException("Некорректная запись каталога");
        File parent = target.getParentFile();
        if (!parent.isDirectory() && !parent.mkdirs()) throw new IOException("Не удалось создать каталог кеша");
        File temporary = File.createTempFile("rrp-", ".part", parent);
        MessageDigest digest = sha(); byte[] buffer = new byte[BUFFER]; long copied = 0;
        try {
            try (FileOutputStream output = new FileOutputStream(temporary)) {
                for (int n; (n = input.read(buffer)) != -1;) {
                    checkCancelled();
                    if (copied > size - n) throw new IOException("Получен файл сверх ожидаемого размера");
                    output.write(buffer, 0, n); digest.update(buffer, 0, n); copied += n;
                }
                output.getFD().sync();
            }
            if (copied != size || !hex(digest.digest()).equals(expected)) throw new IOException("SHA-256 не совпадает: " + target.getName());
            Files.move(temporary.toPath(), target.toPath(), StandardCopyOption.REPLACE_EXISTING);
        } finally { if (temporary.exists()) temporary.delete(); }
    }

    private static HttpURLConnection connect(String address) throws IOException {
        URL url = new URL(address);
        if (!"https".equals(url.getProtocol())) throw new IOException("Источник кеша должен использовать HTTPS");
        HttpURLConnection connection = (HttpURLConnection) url.openConnection();
        connection.setConnectTimeout(20000); connection.setReadTimeout(30000);
        connection.setInstanceFollowRedirects(true); connection.setUseCaches(false);
        connection.setRequestProperty("Accept-Encoding", "identity");
        connection.setRequestProperty("User-Agent", "RUSSIA-RP-Unified/2.0.0");
        return connection;
    }

    private static void stock(Context context, JSONObject plan, String member, File target) throws IOException, JSONException {
        JSONArray record = plan.getJSONObject("stockEntries").getJSONArray(member);
        long length = record.getLong(1), start = record.getLong(2), packed = record.getLong(3);
        int method = record.getInt(4);
        JSONObject source = plan.getJSONObject("sources").getJSONObject("stock");
        long archiveSize = source.getLong("size");
        if (start < 0 || packed < 0 || start > archiveSize - packed || (method != 0 && method != 8))
            throw new IOException("Некорректный диапазон ZIP");
        HttpURLConnection connection = connect(source.getString("url"));
        connection.setRequestProperty("Range", "bytes=" + start + "-" + (start + packed - 1));
        Inflater inflater = method == 8 ? new Inflater(true) : null;
        try {
            String range = "bytes " + start + "-" + (start + packed - 1) + "/" + archiveSize;
            if (connection.getResponseCode() != 206 || !range.equals(connection.getHeaderField("Content-Range")))
                throw new IOException("GitHub не подтвердил точный диапазон ZIP. Повторите загрузку.");
            try (InputStream raw = new LimitedInputStream(connection.getInputStream(), packed);
                 InputStream input = inflater == null ? raw : new InflaterInputStream(raw, inflater, BUFFER)) {
                writeVerified(input, target, length, record.getString(0));
            }
        } finally { if (inflater != null) inflater.end(); connection.disconnect(); }
    }

    private static File channel(Context context, JSONObject plan) throws IOException, JSONException {
        JSONObject source = plan.getJSONObject("sources").getJSONObject("channel20");
        String expected = source.getString("sha256");
        long size = source.getLong("bytes");
        File folder = new File(context.getCacheDir(), "unified-downloads");
        if (!folder.isDirectory() && !folder.mkdirs()) throw new IOException("Нет каталога для загрузки");
        File archive = new File(folder, "channel20-" + expected + ".zip");
        if (archive.isFile() && archive.length() == size && hash(archive).equals(expected)) return archive;
        HttpURLConnection connection = connect(source.getString("url"));
        try {
            if (connection.getResponseCode() != 200) throw new IOException("Пакет обновлений недоступен");
            try (InputStream input = connection.getInputStream()) { writeVerified(input, archive, size, expected); }
        } finally { connection.disconnect(); }
        return archive;
    }

    private static void patch(Context context, File target, JSONObject row, JSONObject recipe) throws IOException, JSONException {
        JSONObject delta = recipe.getJSONObject("patch");
        String asset = delta.getString("androidAsset");
        MessageDigest patchHash = sha(); long patchBytes = 0;
        try (InputStream input = context.getAssets().open(asset)) {
            byte[] buffer = new byte[BUFFER];
            for (int n; (n = input.read(buffer)) != -1;) {
                checkCancelled(); patchBytes += n;
                if (patchBytes > delta.getLong("size")) throw new IOException("Патч слишком большой");
                patchHash.update(buffer, 0, n);
            }
        }
        if (patchBytes != delta.getLong("size") || !hex(patchHash.digest()).equals(delta.getString("sha256"))) throw new IOException("Проверка патча не пройдена");
        try (DataInputStream input = new DataInputStream(new BufferedInputStream(context.getAssets().open(asset), BUFFER)); RandomAccessFile output = new RandomAccessFile(target, "rw")) {
            long size = row.getLong("size");
            if (input.readInt() != 0x57533134 || input.readLong() != size || output.length() != size) throw new IOException("Неверный формат WS14");
            int ranges = input.readInt(); long previous = 0;
            if (ranges < 1 || ranges > 65536) throw new IOException("Неверная таблица WS14");
            byte[] buffer = new byte[BUFFER];
            for (int i = 0; i < ranges; i++) {
                long offset = input.readLong(); int length = input.readInt();
                if (length < 1 || offset < previous || offset > size - length) throw new IOException("Патч выходит за границы файла");
                output.seek(offset);
                for (int left = length; left > 0;) {
                    checkCancelled(); int count = Math.min(left, buffer.length);
                    input.readFully(buffer, 0, count); output.write(buffer, 0, count); left -= count;
                }
                previous = offset + length;
            }
            if (input.read() != -1) throw new IOException("Лишние данные в WS14");
            output.getFD().sync();
        }
    }

    public static void installRequired(Activity activity, File stagingRoot, String[] missingPaths, CacheGate.Progress progress) throws IOException {
        try {
            JSONObject plan = jsonAsset(activity, "unified/source-plan.json");
            Map<String, JSONObject> rows = new HashMap<>(); JSONArray files = plan.getJSONArray("files");
            File[] graphicsArchive = new File[1];
            byte[][] graphicsTones = new byte[1][];
            for (int i = 0; i < files.length(); i++) { JSONObject row = files.getJSONObject(i); rows.put(row.getString("path"), row); }
            for (int i = 0; i < missingPaths.length; i++) {
                checkCancelled(); String path = missingPaths[i]; JSONObject row = rows.get(path);
                if (localOnly(path)) throw new IOException("Локальные настройки и журналы не входят в пакет загрузки");
                if (row == null) throw new IOException("Нет закреплённого источника для " + path);
                progress.onProgress("Догрузка: " + path, i, missingPaths.length);
                File target = safeFile(stagingRoot, path);
                materialize(activity, plan, row, target, 0, graphicsArchive, graphicsTones);
            }
        } catch (JSONException e) { throw new IOException("Повреждён план источников", e); }
    }

    private static File graphicsPack(Context context, JSONObject plan) throws IOException, JSONException {
        JSONObject source = plan.getJSONObject("sources").getJSONObject("graphicsPack");
        String expected = source.getString("sha256"); long size = source.getLong("bytes");
        if (!expected.matches("[0-9a-f]{64}") || size <= 0 || size > 512L*1024*1024)
            throw new IOException("Некорректный источник графики");
        File folder = new File(context.getCacheDir(), "unified-downloads");
        if (!folder.isDirectory() && !folder.mkdirs()) throw new IOException("Нет каталога для графики");
        File archive = new File(folder, "graphics-" + expected + ".zip");
        if (archive.isFile() && archive.length() == size && hash(archive).equals(expected)) return archive;
        if (new android.os.StatFs(folder.getAbsolutePath()).getAvailableBytes() < size + 64L*1024*1024)
            throw new IOException("Недостаточно места для пакета графики");
        HttpURLConnection connection = connect(source.getString("url"));
        try {
            if (connection.getResponseCode() != 200) throw new IOException("Пакет графики недоступен");
            try (InputStream input = connection.getInputStream()) { writeVerified(input, archive, size, expected); }
        } finally { connection.disconnect(); }
        return archive;
    }

    private static boolean rowMatches(File target, JSONObject row) throws IOException, JSONException {
        return target.isFile() && target.length() == row.getLong("size") && hash(target).equals(row.getString("sha256"));
    }

    /** The graphics layer is built from a hash-pinned baseline, never from unknown phone files. */
    private static void materialize(Activity activity, JSONObject plan, JSONObject row, File target, int depth, File[] graphicsArchive, byte[][] graphicsTones) throws IOException, JSONException {
        checkCancelled();
        if (depth > 1) throw new IOException("Слишком глубокий план кеша");
        if (rowMatches(target, row)) return;
        JSONObject recipe = row.getJSONObject("recipe"); String source = recipe.getString("source");
        if (source.equals("graphics_pack")) {
            if (depth != 0) throw new IOException("Вложенный пакет графики");
            JSONObject base = recipe.getJSONObject("base");
            if (!row.getString("path").equals(base.getString("path"))) throw new IOException("Путь основы графики не совпадает");
            materialize(activity, plan, base, target, depth + 1, graphicsArchive, graphicsTones);
            JSONArray steps = recipe.getJSONArray("steps");
            if (steps.length() < 1 || steps.length() > 32) throw new IOException("Некорректная цепочка графики");
            if (graphicsArchive[0] == null) graphicsArchive[0] = graphicsPack(activity, plan);
            if (graphicsTones[0] == null) {
                graphicsTones[0] = new byte[131072];
                try (DataInputStream input = new DataInputStream(activity.getAssets().open("graphics64/tones.bin"))) {
                    input.readFully(graphicsTones[0]);
                    if (input.read() != -1) throw new IOException("Некорректная таблица цветокоррекции");
                }
            }
            try (ZipFile zip = new ZipFile(graphicsArchive[0])) {
                for (int i = 0; i < steps.length(); i++) {
                    checkCancelled(); JSONObject step = steps.getJSONObject(i);
                    if (!row.getString("path").equals(step.getString("path"))) throw new IOException("Путь шага графики не совпадает");
                    if (target.length() != step.getLong("inputBytes") || !hash(target).equals(step.getString("inputSHA256")))
                        throw new IOException("Не совпадает основа графического шага");
                    try { GraphicsAssets.apply(zip, target, step, graphicsTones[0]); }
                    catch (InterruptedIOException stopped) { throw stopped; }
                    catch (IOException failed) { throw new IOException("Не удалось подготовить графику. Повтори проверку кеша.", failed); }
                }
            }
        } else if (source.equals("stock")) stock(activity, plan, recipe.getString("member"), target);
                else if (source.equals("apk") || source.equals("legacy_defaults")) {
                    try (InputStream input = activity.getAssets().open(recipe.getString("androidAsset"))) {
                        writeVerified(input, target, row.getLong("size"), row.getString("sha256"));
                    }
                } else if (source.equals("channel20")) {
                    try (ZipFile zip = new ZipFile(channel(activity, plan))) {
                        ZipEntry entry = zip.getEntry(recipe.getString("member"));
                        if (entry == null || entry.isDirectory()) throw new IOException("Файл отсутствует в пакете обновления");
                        try (InputStream input = zip.getInputStream(entry)) { writeVerified(input, target, row.getLong("size"), row.getString("sha256")); }
                    }
                } else if (source.equals("ws14_patch")) {
                    JSONObject base = recipe.getJSONObject("base");
                    // The SAF importer may have already copied a byte-verified
                    // stock base from Wake; do not download that large file again.
                    if (!target.isFile() || target.length() != base.getLong("size") || !hash(target).equals(base.getString("sha256")))
                        stock(activity, plan, base.getString("member"), target);
                    if (target.length() != base.getLong("size") || !hash(target).equals(base.getString("sha256"))) throw new IOException("Не совпадает основа патча");
                    patch(activity, target, row, recipe);
                } else throw new IOException("Неизвестный закреплённый источник " + source);
        if (!rowMatches(target, row)) throw new IOException("Итоговый SHA не совпадает: " + row.getString("path"));
    }

    public static void initializeLocalDefaults(Activity activity, File root) throws IOException {
        for (String path : LOCAL_DEFAULTS) {
            File target = safeFile(root, path);
            if (target.exists()) continue;
            File parent = target.getParentFile();
            if (!parent.isDirectory() && !parent.mkdirs()) throw new IOException("Нет доступа к настройкам игры");
            File temporary = File.createTempFile("rrp-default-", ".part", parent);
            try {
                try (InputStream input = activity.getAssets().open("weik-defaults/" + path); FileOutputStream output = new FileOutputStream(temporary)) {
                    byte[] buffer = new byte[8192]; long bytes = 0;
                    for (int n; (n = input.read(buffer)) != -1;) {
                        bytes += n; if (bytes > 4 * 1024 * 1024) throw new IOException("Настройки слишком большие"); output.write(buffer, 0, n);
                    }
                    output.getFD().sync();
                }
                if (!target.exists()) Files.move(temporary.toPath(), target.toPath());
            } finally { if (temporary.exists()) temporary.delete(); }
        }
    }

    /** Apply the supported 16-byte native profile before the native SO reads it. */
    public static void applyGraphics(Activity activity, File root) throws IOException {
        int quality = activity.getSharedPreferences("rrp_unified", Context.MODE_PRIVATE)
                .getInt("graphics_quality", 3);
        GraphicsSettings.apply(root, Math.max(0, Math.min(3, quality)));
    }

    /** Mirrors proven GameLaunch.startVerified setup after the source gate's SHA checks.
     * The old MainActivity/ClassicEntry repair/updater flow is not activated.
     */
    public static void launchGame(Activity activity, File root, String nickname) throws IOException {
        if (!root.getCanonicalFile().equals(cacheRoot(activity)) || !root.isDirectory()) throw new IOException("Игровой кеш не подготовлен");
        if (!nickname.matches("[A-Za-z][A-Za-z0-9_]{2,23}")) throw new IOException("Некорректный ник персонажа");
        applyGraphics(activity, root);
        try {
            // Actual donor: classes.dex GameLaunch.startVerified() @6874792.
            // Wini(client/name, client/host, client/port), Preferences.setNick,
            // PlateAssets.install(Context,String), Intent(Activity,Multiplayer).
            ClassLoader loader = activity.getClassLoader();
            preflightHookEngine(loader);
            Class<?> plates = Class.forName("com.russiarp.launcher.PlateAssets", true, loader);
            Method install = plates.getDeclaredMethod("install", Context.class, String.class);
            install.setAccessible(true); install.invoke(null, activity, root.getPath() + File.separator);
            File settings = safeFile(root, "SAMP/settings.ini");
            if (!settings.isFile() || settings.length() > 4 * 1024 * 1024) throw new IOException("Не найдены настройки игры");
            Class<?> wini = Class.forName("org.ini4j.Wini", true, loader);
            Object ini = wini.getConstructor(File.class).newInstance(settings);
            Method put = wini.getMethod("put", String.class, String.class, Object.class);
            put.invoke(ini, "client", "name", nickname);
            put.invoke(ini, "client", "host", "5.182.4.101");
            put.invoke(ini, "client", "port", "3529");
            wini.getMethod("store").invoke(ini);
            Class<?> preferences = Class.forName("com.wn.storage.Preferences", true, loader);
            preferences.getMethod("setNick", String.class).invoke(null, nickname);
            // false prevents eager JNI loading on this preparation thread.
            Class<?> game = Class.forName("com.wn.blackrussia.game.Multiplayer", false, loader);
            Intent intent = new Intent(activity, game);
            activity.runOnUiThread(() -> {
                if (!activity.isFinishing() && !activity.isDestroyed()) activity.startActivity(intent);
            });
        } catch (ReflectiveOperationException | LinkageError e) {
            throw new IOException("Не удалось подготовить игровое ядро. Проверь файлы и повтори запуск.", e);
        }
    }

    private static final class LimitedInputStream extends FilterInputStream {
        long left;
        LimitedInputStream(InputStream input, long size) { super(input); left = size; }
        @Override public int read() throws IOException {
            if (left == 0) return -1;
            int value = super.read(); if (value < 0) throw new EOFException("Обрыв ZIP диапазона"); left--; return value;
        }
        @Override public int read(byte[] buffer, int off, int len) throws IOException {
            if (len == 0) return 0;
            if (left == 0) return -1;
            int n = super.read(buffer, off, (int) Math.min(left, len));
            if (n < 0) throw new EOFException("Обрыв ZIP диапазона"); left -= n; return n;
        }
    }
}

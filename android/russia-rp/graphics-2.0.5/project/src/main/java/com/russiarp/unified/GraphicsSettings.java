package com.russiarp.unified;

import java.io.*;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.*;
import java.util.Arrays;

/** Codec for the donor's CGraphicsSettings, not a new renderer or a texture pack. */
public final class GraphicsSettings {
    private GraphicsSettings() {}
    private static final int LIMIT = 4 * 1024 * 1024;

    // Native Load/Save: three LE int32 values, followed by four uint8 flags.
    // water, vehicle reflections, distance, reduced cars, reduced distance, AA, sky.
    public static byte[] encode(int quality) {
        if (quality < 0 || quality > 3) throw new IllegalArgumentException("Unknown graphics profile");
        int[] distance = {30, 60, 85, 100};
        return ByteBuffer.allocate(16).order(ByteOrder.LITTLE_ENDIAN)
                .putInt(quality).putInt(quality).putInt(distance[quality])
                .put((byte)(quality == 0 ? 1 : 0)).put((byte)(quality == 0 ? 1 : 0))
                .put((byte)(quality >= 2 ? 1 : 0)).put((byte)1).array();
    }

    public static synchronized void apply(File root, int quality) throws IOException {
        File target = child(root, "wn_graphics.cfg");
        byte[] wanted = encode(quality);
        if (target.exists() && Arrays.equals(read(target), wanted)) return;
        backup(root, target);
        replace(target, wanted);
        if (!Arrays.equals(read(target), wanted)) throw new IOException("Не удалось сохранить графику игры");
    }

    private static File child(File folder, String name) throws IOException {
        File base = folder.getCanonicalFile(), expected = new File(base, name).getAbsoluteFile();
        if (!expected.getCanonicalFile().equals(expected)) throw new IOException("Ссылка в пути настроек игры");
        return expected;
    }
    private static byte[] read(File file) throws IOException {
        if (!file.isFile() || file.length() > LIMIT) throw new IOException("Некорректный файл настроек игры");
        try (InputStream input = new FileInputStream(file); ByteArrayOutputStream data = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[8192];
            for (int n; (n = input.read(buffer)) != -1;) {
                if (data.size() > LIMIT - n) throw new IOException("Настройки слишком большие");
                data.write(buffer, 0, n);
            }
            return data.toByteArray();
        }
    }
    private static void backup(File root, File target) throws IOException {
        if (!target.exists()) return;
        File folder = child(root, ".rrp-local-settings-backup");
        if (!folder.isDirectory() && !folder.mkdirs()) throw new IOException("Не удалось сохранить прежние настройки");
        String name = target.getName().equals("settings.ini") ? "SAMP-settings.ini" : target.getName();
        File backup = child(folder, name);
        if (backup.exists()) read(backup);
        else replace(backup, read(target));
    }
    private static void replace(File file, byte[] bytes) throws IOException {
        File temporary = File.createTempFile("rrp-graphics-", ".part", file.getParentFile());
        try {
            try (FileOutputStream out = new FileOutputStream(temporary)) { out.write(bytes); out.getFD().sync(); }
            try { Files.move(temporary.toPath(), file.toPath(), StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING); }
            catch (AtomicMoveNotSupportedException unsupported) { Files.move(temporary.toPath(), file.toPath(), StandardCopyOption.REPLACE_EXISTING); }
        } finally { if (temporary.exists()) temporary.delete(); }
    }
}

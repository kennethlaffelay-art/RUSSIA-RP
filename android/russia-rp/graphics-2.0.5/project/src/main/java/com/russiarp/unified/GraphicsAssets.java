package com.russiarp.unified;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InterruptedIOException;
import java.io.OutputStream;
import java.io.RandomAccessFile;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import org.json.JSONException;
import org.json.JSONObject;

/** Bounded decoder for the pinned, pre-existing graphics64 P/F/B recipes. */
public final class GraphicsAssets {
    private static final String PREFIX = "assets/graphics64/";
    private static final long MAX_FILE = 8L * 1024 * 1024 * 1024;
    private static final int BUFFER = 1024 * 1024;
    private static final int MAX_REGION = 32 * 1024 * 1024;

    private GraphicsAssets() {}

    /** The tone table lives in the APK, separately from the verified pack ZIP. */
    private static int[] toneTable(byte[] bytes) throws IOException {
        if (bytes == null) return null;
        if (bytes == null || bytes.length != 131072) {
            throw new IOException("Invalid graphics tone table length");
        }
        int[] table = new int[65536];
        for (int i = 0; i < table.length; i++) {
            table[i] = (bytes[2 * i] & 255) | ((bytes[2 * i + 1] & 255) << 8);
        }
        return table;
    }

    /**
     * target must already be an isolated staging copy, with its input hash
     * checked by the cache coordinator. The live game directory is never used
     * until the coordinator has verified and committed the entire generation.
     */
    public static void apply(ZipFile zip, File target, JSONObject step)
            throws IOException, JSONException {
        apply(zip, target, step, null);
    }

    public static void apply(ZipFile zip, File target, JSONObject step, byte[] toneBytes)
            throws IOException, JSONException {
        checkInterrupted();
        long inputSize = step.getLong("inputBytes");
        long outputSize = step.getLong("outputBytes");
        String outputHash = step.getString("outputSHA256");
        String mode = step.getString("mode");
        String payload = step.getString("payload");
        if (inputSize < 0 || outputSize < 0 || inputSize > MAX_FILE || outputSize > MAX_FILE
                || !validHash(outputHash) || !validHash(step.getString("inputSHA256"))) {
            throw new IOException("Invalid pinned graphics metadata");
        }
        if (!target.isFile() || target.length() != inputSize) {
            throw new IOException("Graphics staging input length mismatch");
        }
        if (!mode.equals("P") && !mode.equals("F") && !mode.equals("B")) {
            throw new IOException("Unsupported graphics operation");
        }
        File parent = target.getCanonicalFile().getParentFile();
        if (parent == null || !parent.isDirectory()) {
            throw new IOException("Missing graphics staging parent");
        }
        File temp = File.createTempFile(target.getName() + ".rrgfx-", ".part", parent);
        boolean committed = false;
        byte[] buffer = new byte[BUFFER];
        try {
            try (DataInputStream recipe = open(zip, payload)) {
                if (mode.equals("P")) {
                    if (inputSize != outputSize) {
                        throw new IOException("Graphics P operation cannot change length");
                    }
                    copyFile(target, temp, inputSize, buffer);
                    patch(temp, recipe, inputSize, buffer, toneTable(toneBytes));
                } else if (mode.equals("B")) {
                    rebuild(zip, target, temp, recipe, inputSize, outputSize, buffer);
                } else {
                    try (FileOutputStream stream = new FileOutputStream(temp);
                         BufferedOutputStream output = new BufferedOutputStream(stream, BUFFER)) {
                        transfer(recipe, output, outputSize, buffer);
                        requireEOF(recipe);
                        output.flush();
                        stream.getFD().sync();
                    }
                }
            }
            if (temp.length() != outputSize || !outputHash.equals(hash(temp, buffer))) {
                throw new IOException("Graphics output SHA256 or length mismatch");
            }
            checkInterrupted();
            try {
                Files.move(temp.toPath(), target.toPath(),
                        StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            } catch (AtomicMoveNotSupportedException unsupported) {
                Files.move(temp.toPath(), target.toPath(), StandardCopyOption.REPLACE_EXISTING);
            }
            committed = true;
        } finally {
            if (!committed) Files.deleteIfExists(temp.toPath());
        }
    }

    private static void copyFile(File source, File dest, long length, byte[] buffer)
            throws IOException {
        try (InputStream input = new BufferedInputStream(new FileInputStream(source), BUFFER);
             FileOutputStream stream = new FileOutputStream(dest);
             BufferedOutputStream output = new BufferedOutputStream(stream, BUFFER)) {
            transfer(input, output, length, buffer);
            requireEOF(input);
            output.flush();
            stream.getFD().sync();
        }
    }

    private static void patch(File target, DataInputStream recipe, long inputSize, byte[] buffer,
                              int[] table)
            throws IOException {
        if (recipe.readInt() != 0x52524732) throw new IOException("Invalid RRG2 graphics recipe");
        int regions = count(recipe.readInt(), 1000000);
        if (regions != 0 && table == null) throw new IOException("Missing pinned graphics tones");
        try (RandomAccessFile file = new RandomAccessFile(target, "rw")) {
            for (int i = 0; i < regions; i++) {
                checkInterrupted();
                long begin = unsigned(recipe.readInt());
                long end = unsigned(recipe.readInt());
                int block = recipe.readUnsignedByte();
                int marker = recipe.readUnsignedByte();
                if (begin > end || end > inputSize || end - begin > MAX_REGION
                        || (block != 8 && block != 16)) {
                    throw new IOException("Invalid graphics tone bounds");
                }
                byte[] region = new byte[(int) (end - begin)];
                file.seek(begin);
                file.readFully(region);
                recolor(region, block, marker, table);
                file.seek(begin);
                file.write(region);
            }
            if (recipe.readInt() != 0x57533134 || recipe.readLong() != inputSize) {
                throw new IOException("Invalid WS14 input length");
            }
            int literals = count(recipe.readInt(), 1000000);
            for (int i = 0; i < literals; i++) {
                checkInterrupted();
                long offset = recipe.readLong();
                long length = unsigned(recipe.readInt());
                if (offset < 0 || offset > inputSize || length > inputSize - offset) {
                    throw new IOException("Graphics literal outside input bounds");
                }
                file.seek(offset);
                while (length != 0) {
                    checkInterrupted();
                    int amount = (int) Math.min(length, buffer.length);
                    recipe.readFully(buffer, 0, amount);
                    file.write(buffer, 0, amount);
                    length -= amount;
                }
            }
            requireEOF(recipe);
            file.getFD().sync();
        }
    }

    private static void recolor(byte[] data, int block, int marker, int[] table)
            throws IOException {
        int at = 0;
        int blocks = 0;
        while (at < data.length) {
            if ((blocks++ & 1023) == 0) checkInterrupted();
            if (marker != 0 && (data[at] & 255) == marker) at += 2;
            at += block;
            if (at > data.length) throw new IOException("Partial graphics tone block");
            int offset = at - 8;
            int c0 = (data[offset] & 255) | ((data[offset + 1] & 255) << 8);
            int c1 = (data[offset + 2] & 255) | ((data[offset + 3] & 255) << 8);
            int n0 = table[c0];
            int n1 = table[c1];
            if (block == 8 && ((c0 > c1) != (n0 > n1)
                    || (marker != 0 && (n0 & 255) == marker))) continue;
            data[offset] = (byte) n0;
            data[offset + 1] = (byte) (n0 >>> 8);
            data[offset + 2] = (byte) n1;
            data[offset + 3] = (byte) (n1 >>> 8);
        }
    }

    private static void rebuild(ZipFile zip, File source, File temp, DataInputStream recipe,
                                long inputSize, long outputSize, byte[] buffer) throws IOException {
        if (recipe.readInt() != 0x48445232 || recipe.readLong() != inputSize) {
            throw new IOException("Invalid HDR2 input length");
        }
        int segments = count(recipe.readInt(), 100000);
        long cursor = 0;
        long written = 0;
        try (InputStream input = new BufferedInputStream(new FileInputStream(source), BUFFER);
             FileOutputStream stream = new FileOutputStream(temp);
             BufferedOutputStream output = new BufferedOutputStream(stream, BUFFER)) {
            for (int i = 0; i < segments; i++) {
                checkInterrupted();
                long offset = recipe.readLong();
                long oldLength = unsigned(recipe.readInt());
                long newLength = unsigned(recipe.readInt());
                if (offset < cursor || offset > inputSize || oldLength > inputSize - offset
                        || offset - cursor > outputSize - written) {
                    throw new IOException("HDR2 segment outside ordered input bounds");
                }
                transfer(input, output, offset - cursor, buffer);
                written += offset - cursor;
                transfer(input, null, oldLength, buffer);
                byte[] tileHash = new byte[32];
                recipe.readFully(tileHash);
                if (newLength > outputSize - written) {
                    throw new IOException("HDR2 tile exceeds output length");
                }
                MessageDigest digest = digest();
                try (DataInputStream tile = open(zip, "tiles/" + hex(tileHash))) {
                    long remaining = newLength;
                    while (remaining != 0) {
                        checkInterrupted();
                        int amount = (int) Math.min(remaining, buffer.length);
                        tile.readFully(buffer, 0, amount);
                        digest.update(buffer, 0, amount);
                        output.write(buffer, 0, amount);
                        remaining -= amount;
                    }
                    requireEOF(tile);
                }
                if (!MessageDigest.isEqual(tileHash, digest.digest())) {
                    throw new IOException("HDR2 tile SHA256 mismatch");
                }
                written += newLength;
                cursor = offset + oldLength;
            }
            long tail = inputSize - cursor;
            if (tail != outputSize - written) throw new IOException("HDR2 final length mismatch");
            transfer(input, output, tail, buffer);
            requireEOF(input);
            requireEOF(recipe);
            output.flush();
            stream.getFD().sync();
        }
    }

    private static DataInputStream open(ZipFile zip, String payload) throws IOException {
        String name = payload.startsWith(PREFIX) ? payload : PREFIX + payload;
        if (name.indexOf('\\') >= 0 || name.indexOf('\0') >= 0 || name.contains("//")
                || name.endsWith("/") || name.contains("/../") || name.contains("/./")
                || !name.startsWith(PREFIX)) {
            throw new IOException("Invalid graphics member path");
        }
        ZipEntry entry = zip.getEntry(name);
        if (entry == null || entry.isDirectory()) throw new IOException("Missing graphics member");
        return new DataInputStream(new BufferedInputStream(zip.getInputStream(entry), BUFFER));
    }

    private static void transfer(InputStream source, OutputStream dest, long length, byte[] buffer)
            throws IOException {
        if (length < 0 || length > MAX_FILE) throw new IOException("Invalid graphics transfer length");
        while (length != 0) {
            checkInterrupted();
            int read = source.read(buffer, 0, (int) Math.min(length, buffer.length));
            if (read < 0) throw new IOException("Truncated graphics input");
            if (read == 0) continue;
            if (dest != null) dest.write(buffer, 0, read);
            length -= read;
        }
    }

    private static int count(int count, int maximum) throws IOException {
        if (count < 0 || count > maximum) throw new IOException("Excessive graphics record count");
        return count;
    }

    private static long unsigned(int value) { return value & 0xffffffffL; }

    private static void checkInterrupted() throws InterruptedIOException {
        if (Thread.currentThread().isInterrupted()) {
            throw new InterruptedIOException("Graphics operation cancelled");
        }
    }

    private static void requireEOF(InputStream stream) throws IOException {
        if (stream.read() != -1) throw new IOException("Trailing graphics input bytes");
    }

    private static boolean validHash(String value) {
        if (value == null || value.length() != 64) return false;
        for (int i = 0; i < value.length(); i++) {
            char c = value.charAt(i);
            if (!(c >= '0' && c <= '9') && !(c >= 'a' && c <= 'f')) return false;
        }
        return true;
    }

    private static MessageDigest digest() throws IOException {
        try { return MessageDigest.getInstance("SHA-256"); }
        catch (NoSuchAlgorithmException impossible) { throw new IOException(impossible); }
    }

    private static String hash(File file, byte[] buffer) throws IOException {
        MessageDigest digest = digest();
        try (InputStream input = new BufferedInputStream(new FileInputStream(file), BUFFER)) {
            int read;
            while ((read = input.read(buffer)) != -1) {
                checkInterrupted();
                digest.update(buffer, 0, read);
            }
        }
        return hex(digest.digest());
    }

    private static String hex(byte[] value) {
        char[] result = new char[value.length * 2];
        final char[] chars = "0123456789abcdef".toCharArray();
        for (int i = 0; i < value.length; i++) {
            result[2 * i] = chars[(value[i] & 255) >>> 4];
            result[2 * i + 1] = chars[value[i] & 15];
        }
        return new String(result);
    }
}

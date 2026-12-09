package com.russiarp.installerstudy;

import java.io.*;
import java.lang.reflect.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.*;
import org.json.*;

/** Execute only actual recover() against three tiny, owned synthetic entries.
 * Activation cuts are represented by filesystem states, not timed Android kills.
 */
public final class JournalCutProbe {
    private static final String PIN = "9a88fe5a5e0cf2b7e7d9bfe466b789a2f0265cbf7d671a86317e373cd6d9c784";
    private static final byte[] OLD_A = bytes("owned-old-A"), OLD_B = bytes("owned-old-B");
    private static final byte[] NEW_A = bytes("owned-new-A"), NEW_B = bytes("owned-new-B"), NEW_C = bytes("owned-new-C");
    private static Method recover;
    private static Constructor<?> entry;
    private static byte[] bytes(String value) { return value.getBytes(StandardCharsets.UTF_8); }
    private static void require(boolean value, String message) { if (!value) throw new AssertionError(message); }
    private static void write(File root, String path, byte[] value) throws Exception {
        File file = new File(root, path); require(file.getParentFile().isDirectory() || file.getParentFile().mkdirs(), "parent");
        Files.write(file.toPath(), value);
    }
    private static String hash(byte[] value) throws Exception {
        StringBuilder text = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest(value)) text.append(String.format("%02x", b & 255));
        return text.toString();
    }
    private static void same(File root, String path, byte[] value) throws Exception {
        require(Arrays.equals(Files.readAllBytes(new File(root, path).toPath()), value), "unexpected bytes: " + path);
    }
    private static List<Object> entries() throws Exception {
        return Arrays.asList(entry.newInstance("a.bin", hash(NEW_A), (long) NEW_A.length),
            entry.newInstance("b.bin", hash(NEW_B), (long) NEW_B.length),
            entry.newInstance("new.bin", hash(NEW_C), (long) NEW_C.length));
    }
    private static void call(File root, File backup, File journal) throws Exception {
        try { recover.invoke(null, root, backup, journal, entries(), PIN); }
        catch (InvocationTargetException failure) {
            Throwable cause = failure.getCause();
            if (cause instanceof Exception) throw (Exception) cause;
            if (cause instanceof Error) throw (Error) cause;
            throw failure;
        }
    }
    private static void runCase(File base, String name, int state, boolean committed) throws Exception {
        File ownedRoot = base.getCanonicalFile();
        File folder = new File(ownedRoot, name).getCanonicalFile();
        require(folder.getPath().startsWith(ownedRoot.getPath() + File.separator), "owned containment");
        File root = new File(folder, "RMLT"), backup = new File(folder, "backup"), journal = new File(folder, "journal.json");
        require(root.mkdirs() && backup.mkdirs(), "fresh roots");
        // A's new file has been activated and its original is in backup in all cuts.
        write(root, "a.bin", NEW_A); write(backup, "a.bin", OLD_A);
        if (state == 1) write(root, "b.bin", OLD_B); // Before touching B.
        if (state == 2) write(backup, "b.bin", OLD_B); // B moved aside, new B not renamed yet.
        if (state == 3 || state == 5) { write(root, "b.bin", NEW_B); write(root, "new.bin", NEW_C); }
        if (state == 3) write(backup, "b.bin", OLD_B);
        if (state == 4) write(root, "b.bin", OLD_B); // B restored, C removed, A still pending rollback.
        JSONArray files = new JSONArray().put(new JSONObject().put("path", "a.bin").put("hadOld", true))
            .put(new JSONObject().put("path", "b.bin").put("hadOld", true))
            .put(new JSONObject().put("path", "new.bin").put("hadOld", false));
        JSONObject document = new JSONObject().put("manifest", PIN).put("phase", committed ? "committed" : "prepared").put("files", files);
        write(folder, "journal.json", bytes(document.toString()));
        call(root, backup, journal);
        if (!committed) {
            same(root, "a.bin", OLD_A); same(root, "b.bin", OLD_B);
            require(!new File(root, "new.bin").exists(), "new-only path removed or absent");
        } else {
            same(root, "a.bin", NEW_A); same(root, "b.bin", NEW_B); same(root, "new.bin", NEW_C);
        }
        require(!journal.exists(), "journal retired");
        require(!new File(backup, "a.bin").exists() && !new File(backup, "b.bin").exists(), "backups consumed/cleaned");
    }
    public static void main(String[] args) throws Exception {
        Class<?> gate = Class.forName("com.russiarp.unified.CacheGate");
        Field pin = gate.getDeclaredField("PIN"); pin.setAccessible(true); require(PIN.equals(pin.get(null)), "current PIN");
        Class<?> type = Class.forName("com.russiarp.unified.CacheGate$Entry");
        entry = type.getDeclaredConstructor(String.class, String.class, long.class); entry.setAccessible(true);
        recover = gate.getDeclaredMethod("recover", File.class, File.class, File.class, List.class, String.class); recover.setAccessible(true);
        File base = new File(args[0]).getCanonicalFile(); require(base.isDirectory(), "owned scratch root");
        String[] names = {"activation-after-A-before-B", "activation-B-old-moved-no-new", "all-active-before-commit", "rollback-partly-completed", "committed-cleanup-partly-completed"};
        JSONArray rows = new JSONArray();
        for (int i = 0; i < names.length; i++) {
            runCase(base, names[i], i + 1, i == 4);
            rows.put(new JSONObject().put("name", names[i]).put("passed", true));
        }
        System.out.println(new JSONObject().put("passed", true).put("cases", rows).put("syntheticEntries", 3).put("actualPrepareCalled", false).toString());
    }
}

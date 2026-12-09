package com.russiarp.installerstudy;

import java.io.*;
import java.lang.reflect.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.concurrent.CountDownLatch;
import org.json.*;

/** Host-only bounded byte-stream fixtures; no HTTP, Android or native execution. */
public final class WriteCutProbe {
    private static final byte[] BEFORE = "owned-before".getBytes(StandardCharsets.UTF_8);
    private static final byte[] AFTER = "bounded-owned-new-cache-payload".getBytes(StandardCharsets.UTF_8);
    private static final Method WRITE;
    static {
        try {
            WRITE = Class.forName("com.russiarp.unified.BackendBridge").getDeclaredMethod(
                "writeVerified", InputStream.class, File.class, long.class, String.class);
            WRITE.setAccessible(true);
        } catch (Exception failure) { throw new ExceptionInInitializerError(failure); }
    }
    private interface Checked { void run() throws Exception; }
    private static void require(boolean value, String why) { if (!value) throw new AssertionError(why); }
    private static String hash(byte[] bytes) throws Exception {
        StringBuilder text = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest(bytes)) text.append(String.format("%02x", b & 255));
        return text.toString();
    }
    private static File owned(File file) throws Exception {
        File root = new File(System.getProperty("fixture.root")).getCanonicalFile();
        File target = file.getCanonicalFile();
        require(target.getPath().startsWith(root.getPath() + File.separator), "owned path containment");
        return target;
    }
    private static File target(File root, String name) throws Exception {
        File file = owned(new File(new File(root, name), "target.bin"));
        require(file.getParentFile().mkdirs(), "fresh case directory");
        Files.write(file.toPath(), BEFORE);
        return file;
    }
    private static void invoke(InputStream input, File target, long size, String expected) throws Exception {
        owned(target);
        try { WRITE.invoke(null, input, target, size, expected); }
        catch (InvocationTargetException failure) {
            Throwable cause = failure.getCause();
            if (cause instanceof Exception) throw (Exception) cause;
            if (cause instanceof Error) throw (Error) cause;
            throw failure;
        }
    }
    private static void rejected(Checked work) throws Exception {
        boolean failed = false;
        try { work.run(); } catch (IOException expected) { failed = true; }
        require(failed, "expected ordinary IOException");
    }
    private static void preserved(File target) throws Exception {
        require(Arrays.equals(Files.readAllBytes(target.toPath()), BEFORE), "previous target preserved");
        String[] parts = target.getParentFile().list((dir, name) -> name.startsWith("rrp-") && name.endsWith(".part"));
        require(parts != null && parts.length == 0, "temporary cleaned after Java exception");
    }
    private static InputStream failing(boolean interrupt) {
        return new InputStream() {
            int calls;
            @Override public int read() throws IOException { throw new IOException("bulk reads only"); }
            @Override public int read(byte[] b, int off, int len) throws IOException {
                if (calls++ == 0) { System.arraycopy(AFTER, 0, b, off, 4); return 4; }
                if (!interrupt) throw new IOException("owned stream disconnected");
                Thread.currentThread().interrupt();
                System.arraycopy(AFTER, 4, b, off, 4); return 4;
            }
        };
    }
    private static void record(JSONArray rows, String name, Checked work) throws Exception {
        work.run(); rows.put(new JSONObject().put("name", name).put("passed", true));
    }
    public static void main(String[] args) throws Exception {
        File root = new File(System.getProperty("fixture.root")).getCanonicalFile();
        if ("abrupt-child".equals(args[0])) {
            File target = target(root, "abrupt-process");
            InputStream source = new InputStream() {
                int calls;
                public int read() throws IOException { throw new IOException("bulk only"); }
                public int read(byte[] b, int off, int len) throws IOException {
                    if (calls++ == 0) { System.arraycopy(AFTER, 0, b, off, 4); return 4; }
                    System.out.println("BLOCKED_AFTER_FIRST_WRITE"); System.out.flush();
                    try { new CountDownLatch(1).await(); }
                    catch (InterruptedException stopped) { throw new InterruptedIOException("owned child interrupted"); }
                    return -1;
                }
            };
            invoke(source, target, AFTER.length, hash(AFTER));
            throw new AssertionError("child unexpectedly completed");
        }
        JSONArray rows = new JSONArray();
        record(rows, "verified success replaces previous staged target", () -> {
            File target = target(root, "success");
            invoke(new ByteArrayInputStream(AFTER), target, AFTER.length, hash(AFTER));
            require(Arrays.equals(Files.readAllBytes(target.toPath()), AFTER), "new target activated");
            require(target.getParentFile().list().length == 1, "success removes temporary name");
        });
        record(rows, "stream IOException preserves previous target and removes part", () -> {
            File target = target(root, "stream-cut");
            rejected(() -> invoke(failing(false), target, AFTER.length, hash(AFTER))); preserved(target);
        });
        record(rows, "short EOF preserves previous target and removes part", () -> {
            File target = target(root, "short-eof");
            rejected(() -> invoke(new ByteArrayInputStream(Arrays.copyOf(AFTER, 4)), target, AFTER.length, hash(AFTER))); preserved(target);
        });
        record(rows, "oversize stream preserves previous target and removes part", () -> {
            File target = target(root, "oversize");
            rejected(() -> invoke(new ByteArrayInputStream(AFTER), target, 4, hash(AFTER))); preserved(target);
        });
        record(rows, "digest mismatch preserves previous target and removes part", () -> {
            File target = target(root, "wrong-digest");
            rejected(() -> invoke(new ByteArrayInputStream(AFTER), target, AFTER.length, hash(BEFORE))); preserved(target);
        });
        record(rows, "preexisting interrupt preserves target and interrupt flag", () -> {
            File target = target(root, "interrupt-before"); Thread.currentThread().interrupt();
            try {
                rejected(() -> invoke(new ByteArrayInputStream(AFTER), target, AFTER.length, hash(AFTER)));
                require(Thread.currentThread().isInterrupted(), "interrupt flag retained");
            } finally { Thread.interrupted(); }
            preserved(target);
        });
        record(rows, "mid-stream interrupt preserves target and interrupt flag", () -> {
            File target = target(root, "interrupt-mid");
            try {
                rejected(() -> invoke(failing(true), target, AFTER.length, hash(AFTER)));
                require(Thread.currentThread().isInterrupted(), "interrupt flag retained");
            } finally { Thread.interrupted(); }
            preserved(target);
        });
        System.out.println(new JSONObject().put("passed", true).put("cases", rows).put("AndroidExecuted", false).put("networkUsed", false).toString());
    }
}

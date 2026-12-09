package com.russiarp.scene;

/** Exactly the three production JNI entry points; no test-only native exports. */
public final class ShadowBridge {
    static { System.loadLibrary("rrpshadows"); }
    private ShadowBridge() {}
    public static native boolean install();
    public static native String getStatsJSON();
    public static native void disable();
}

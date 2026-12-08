package com.russiarp.scene;
public final class ShadowBridge {
 static {System.loadLibrary("rrpshadows");}
 public static native boolean install();
 public static native void disable();
 public static native String getStatsJSON();
}

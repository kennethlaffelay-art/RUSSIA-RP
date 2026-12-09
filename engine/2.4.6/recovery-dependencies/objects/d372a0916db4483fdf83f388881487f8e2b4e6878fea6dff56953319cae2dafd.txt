package com.russiarp.graphics245qa;

import android.app.Instrumentation;
import android.os.Bundle;
import android.os.Process;
import android.opengl.EGL14;
import android.opengl.EGLConfig;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.opengl.GLES20;
import com.russiarp.scene.ShadowBridge;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.FileReader;
import org.json.JSONArray;
import org.json.JSONObject;

/** Own-process, headless loader/JNI/EGL lifecycle smoke. No Activity or Game. */
public final class SmokeInstrumentation extends Instrumentation {
    private String run;
    private int cycles;
    private boolean allowEgl;
    private boolean allRequestedGLESAvailable = true;
    private int checks;
    private final JSONArray results = new JSONArray();
    private final JSONArray failures = new JSONArray();
    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        run = args == null ? "" : args.getString("run", "");
        cycles = args == null ? 5 : Integer.parseInt(args.getString("cycles", "5"));
        allowEgl = args != null && "true".equals(args.getString("egl", "false"));
        if (!run.matches("[0-9a-f]{32}") || cycles < 1 || cycles > 8)
            throw new IllegalArgumentException("bounded run/cycles required");
        start();
    }
    private void check(boolean value, String label) {
        checks++;
        if (!value) throw new IllegalStateException(label);
    }
    private boolean noGameInOwnProcess() throws Exception {
        try (BufferedReader r = new BufferedReader(new FileReader("/proc/self/maps"))) {
            for (String line; (line = r.readLine()) != null;)
                if (line.contains("libGame.so") || line.contains("libmultiplayer.so")) return false;
        }
        return true;
    }
    private JSONObject stats() throws Exception {
        String text = ShadowBridge.getStatsJSON();
        check(text != null && text.length() > 2 && text.length() < 65536, "bounded stats JSON");
        JSONObject j = new JSONObject(text);
        check(j.getInt("schema") == 2, "production stats schema");
        check(j.getJSONObject("materials").getString("graphicsVersion").equals("2.4.5"), "exact245 graphics marker");
        check(!j.getBoolean("enabled"), "combined disabled without Game");
        check(!j.getBoolean("physicalGameFrameVerified"), "no Game frame claim");
        for (String field : new String[]{"stockResolution", "materials", "softShadows", "softShadowInstallation", "nativeSampler"})
            check(j.get(field) instanceof JSONObject, "full nested stats " + field);
        checkDisabled(j);
        return j;
    }
    private void checkDisabled(JSONObject j) throws Exception {
        java.util.Iterator<String> keys = j.keys();
        while (keys.hasNext()) {
            String key = keys.next();Object value = j.get(key);
            if (value instanceof JSONObject) checkDisabled((JSONObject)value);
            if ((key.equals("enabled") || key.equals("installed") || key.equals("hooked")) && value instanceof Boolean)
                check(!((Boolean)value), "reported native flag remains false: " + key);
            if ((key.equals("installedHooks") || key.equals("hookCount")) && value instanceof Number)
                check(((Number)value).longValue()==0, "reported native hook count remains zero");
        }
    }
    private JSONObject smoke(String stage, int cycle) throws Exception {
        check(noGameInOwnProcess(), "Game/MP absent in LAB process");
        ShadowBridge.disable();
        JSONObject before = stats();
        boolean installed = ShadowBridge.install();
        check(!installed, "install fails closed without Game");
        JSONObject after = stats();
        ShadowBridge.disable();
        JSONObject disabled = stats();
        JSONObject r = new JSONObject();
        r.put("stage", stage); r.put("cycle", cycle); r.put("installed", installed);
        r.put("before", before); r.put("afterInstall", after); r.put("afterDisable", disabled);
        r.put("GameAndMPAbsent", true); r.put("thread", Thread.currentThread().getName());
        return r;
    }
    private JSONObject contextStage(int major, int cycle) throws Exception {
        EGLDisplay display = EGL14.EGL_NO_DISPLAY;
        EGLSurface surface = EGL14.EGL_NO_SURFACE;
        EGLContext context = EGL14.EGL_NO_CONTEXT;
        try {
            check(EGL14.eglGetCurrentContext().equals(EGL14.EGL_NO_CONTEXT), "cold EGL context");
            display = EGL14.eglGetDisplay(EGL14.EGL_DEFAULT_DISPLAY);
            check(!display.equals(EGL14.EGL_NO_DISPLAY), "EGL display");
            int[] version = new int[2];
            check(EGL14.eglInitialize(display, version, 0, version, 1), "EGL initialize");
            int[] attrs = {EGL14.EGL_SURFACE_TYPE,EGL14.EGL_PBUFFER_BIT,
                EGL14.EGL_RENDERABLE_TYPE,major == 3 ? 0x40 : EGL14.EGL_OPENGL_ES2_BIT,
                EGL14.EGL_RED_SIZE,8,EGL14.EGL_GREEN_SIZE,8,EGL14.EGL_BLUE_SIZE,8,
                EGL14.EGL_ALPHA_SIZE,8,EGL14.EGL_DEPTH_SIZE,16,EGL14.EGL_NONE};
            EGLConfig[] configs = new EGLConfig[1]; int[] count = new int[1];
            boolean chosen = EGL14.eglChooseConfig(display, attrs, 0, configs, 0, 1, count, 0);
            int chooseError = EGL14.eglGetError();
            if (major == 3 && (!chosen || count[0] == 0)) {
                allRequestedGLESAvailable = false;
                JSONObject unsupported = new JSONObject();
                unsupported.put("stage","egl-request-3");unsupported.put("cycle",cycle);
                unsupported.put("requestedGLES",3);unsupported.put("supported",false);
                unsupported.put("eglChooseConfigSucceeded",chosen);unsupported.put("matchingConfigs",count[0]);
                unsupported.put("EGLerror",chooseError);unsupported.put("reason","No ES3-capable RGBA8 pbuffer configuration on this existing emulator; ES3 is not qualified");
                return unsupported;
            }
            check(chosen && count[0] >= 1, "RGBA8 pbuffer config");
            surface = EGL14.eglCreatePbufferSurface(display, configs[0],
                new int[]{EGL14.EGL_WIDTH,32,EGL14.EGL_HEIGHT,32,EGL14.EGL_NONE}, 0);
            context = EGL14.eglCreateContext(display, configs[0], EGL14.EGL_NO_CONTEXT,
                new int[]{EGL14.EGL_CONTEXT_CLIENT_VERSION,major,EGL14.EGL_NONE}, 0);
            check(!surface.equals(EGL14.EGL_NO_SURFACE) && !context.equals(EGL14.EGL_NO_CONTEXT), "create offscreen context");
            check(EGL14.eglMakeCurrent(display, surface, surface, context), "own context current");
            String glVersion = GLES20.glGetString(GLES20.GL_VERSION);
            String renderer = GLES20.glGetString(GLES20.GL_RENDERER);
            check(glVersion != null && renderer != null, "actual GLES identity");
            JSONObject limits = new JSONObject(); int[] value = new int[1];
            String[] names = {"maxTextureSize","maxVaryingVectors","maxVertexUniformVectors","maxFragmentUniformVectors","maxTextureUnits"};
            int[] tokens = {GLES20.GL_MAX_TEXTURE_SIZE,GLES20.GL_MAX_VARYING_VECTORS,
                GLES20.GL_MAX_VERTEX_UNIFORM_VECTORS,GLES20.GL_MAX_FRAGMENT_UNIFORM_VECTORS,GLES20.GL_MAX_TEXTURE_IMAGE_UNITS};
            for (int i=0; i<tokens.length; i++) {
                GLES20.glGetIntegerv(tokens[i], value, 0); check(value[0]>0,"actual positive limit " + names[i]); limits.put(names[i],value[0]);
            }
            check(GLES20.glGetError() == GLES20.GL_NO_ERROR, "diagnostic GL queries clean");
            JSONObject r = smoke("egl-request-" + major, cycle);
            check(EGL14.eglGetCurrentContext().equals(context), "JNI keeps current context");
            check(GLES20.glGetError() == GLES20.GL_NO_ERROR, "disabled native path keeps GL errors clean");
            r.put("requestedGLES", major); r.put("actualGLVersion", glVersion);
            r.put("supported", true);
            r.put("renderer", renderer); r.put("vendor", GLES20.glGetString(GLES20.GL_VENDOR));
            r.put("limits", limits); r.put("pbuffer", new JSONArray(new int[]{32,32}));
            return r;
        } finally {
            ShadowBridge.disable();
            if (!display.equals(EGL14.EGL_NO_DISPLAY)) {
                EGL14.eglMakeCurrent(display,EGL14.EGL_NO_SURFACE,EGL14.EGL_NO_SURFACE,EGL14.EGL_NO_CONTEXT);
                if (!context.equals(EGL14.EGL_NO_CONTEXT)) EGL14.eglDestroyContext(display,context);
                if (!surface.equals(EGL14.EGL_NO_SURFACE)) EGL14.eglDestroySurface(display,surface);
                EGL14.eglTerminate(display);
            }
        }
    }
    @Override public void onStart() {
        JSONObject report = new JSONObject();
        try {
            check(getTargetContext().getPackageName().matches("com\\.russiarp\\.graphics245qa\\.q01a2324a\\.(arm32|arm64|x64)"), "owned LAB package");
            for (int i=0; i<cycles; i++) {
                check(EGL14.eglGetCurrentContext().equals(EGL14.EGL_NO_CONTEXT),"no context before cold stage");
                results.put(smoke("no-context",i));
                if (allowEgl) {results.put(contextStage(2,i));}
            }
            check(EGL14.eglGetCurrentContext().equals(EGL14.EGL_NO_CONTEXT),"final EGL context released");
        } catch (Throwable t) {
            failures.put(t.getClass().getName() + ": " + String.valueOf(t.getMessage()));
        } finally {
            try {
                try {ShadowBridge.disable();} catch (Throwable ignored) {}
                report.put("schema","rrp-headless-android-scene-smoke-v1");
                report.put("run",run); report.put("package",getTargetContext().getPackageName());
                report.put("process64Bit",Process.is64Bit());report.put("checks",checks);
                report.put("cycles",cycles);report.put("EGLRequested",allowEgl);
                report.put("allRequestedGLESAvailable",allRequestedGLESAvailable);
                report.put("requestedGLES",new JSONArray(allowEgl ? new int[]{2} : new int[]{}));
                report.put("results",results);report.put("failures",failures);
                report.put("passed",failures.length()==0);report.put("installedHooks",0);
                report.put("GameStarted",false);report.put("physicalGameFrameVerified",false);
                report.put("mainClientDataAccessed",false);report.put("ActivityStarted",false);
                File f = new File(getTargetContext().getFilesDir(),"report-"+run+".json");
                try(FileOutputStream stream = new FileOutputStream(f)) {stream.write(report.toString().getBytes("UTF-8"));}
                Bundle bundle = new Bundle();bundle.putString("report","files/"+f.getName());bundle.putBoolean("passed",failures.length()==0);
                finish(failures.length()==0 ? -1 : 0,bundle);
            } catch(Throwable t) {Bundle b=new Bundle();b.putString("error",t.toString());finish(0,b);}
        }
    }
}

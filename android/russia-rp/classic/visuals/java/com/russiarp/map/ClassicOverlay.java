package com.russiarp.map;

import android.app.Activity;
import android.content.pm.PackageManager;
import android.os.Build;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.Toast;
import java.util.Collections;
import java.util.HashSet;
import java.util.Set;

public final class ClassicOverlay implements Runnable, View.OnAttachStateChangeListener {
    private static native long visibleSprites();
    private final Activity game;
    private final FrameLayout parent;
    private final MapLegend legend;
    private final ImageView badge;
    private boolean entered;
    private long previous = -1;
    private static final String TAG = "rrp.classic.overlay";

    public static void worldReady(Activity activity) {
        activity.runOnUiThread(() -> {
            View owner = activity.getWindow().getDecorView().findViewWithTag(TAG);
            if (owner != null && owner.getTag(0x7f09012e) instanceof ClassicOverlay) {
                ((ClassicOverlay)owner.getTag(0x7f09012e)).entered = true;
            }
        });
    }

    public static void attach(Activity activity) {
        try {
            String version = activity.getPackageManager().getPackageInfo(activity.getPackageName(), 0).versionName;
            Toast.makeText(activity, "Клиент RUSSIA RP · " + version, Toast.LENGTH_LONG).show();
        } catch (PackageManager.NameNotFoundException error) {
            Log.w("Classic", "Версия приложения недоступна", error);
        }
        try {
            System.loadLibrary("rrpclassicmap");
            new ClassicOverlay(activity);
        } catch (Exception | UnsatisfiedLinkError error) {
            Log.w("Classic", "Легенда карты недоступна", error);
        }
    }

    private ClassicOverlay(Activity activity) throws Exception {
        game = activity;
        parent = activity.findViewById(android.R.id.content);
        legend = new MapLegend(activity, null);
        legend.setVisibility(View.GONE);
        FrameLayout.LayoutParams layout = new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.WRAP_CONTENT, FrameLayout.LayoutParams.MATCH_PARENT,
                Gravity.TOP | Gravity.START);
        layout.leftMargin = dp(12);
        layout.topMargin = dp(10);
        layout.bottomMargin = dp(12);
        parent.addView(legend, layout);
        legend.setTag(TAG);
        legend.setTag(0x7f09012e, this);
        badge = new ImageView(activity);
        badge.setImageResource(0x7f0701a7);
        badge.setContentDescription("Сервер МОСКВА ×4");
        badge.setVisibility(View.GONE);
        FrameLayout.LayoutParams corner = new FrameLayout.LayoutParams(dp(116),dp(29),
                Gravity.BOTTOM | Gravity.START);
        corner.leftMargin = dp(8);
        corner.bottomMargin = dp(12);
        parent.addView(badge,corner);
        legend.addOnAttachStateChangeListener(this);
        parent.post(this);
    }

    private int dp(int n) {
        return Math.round(n * game.getResources().getDisplayMetrics().density);
    }

    @Override public void run() {
        if (game.isFinishing() || game.isDestroyed() || !parent.isAttachedToWindow()) return;
        long mask = parent.hasWindowFocus() ? visibleSprites() : -1L;
        View hudLogo = parent.findViewById(0x7f09012e);
        boolean showBadge = entered && mask == -1L && parent.hasWindowFocus()
                && (hudLogo == null || !hudLogo.isShown());
        badge.setVisibility(showBadge ? View.VISIBLE : View.GONE);
        if (mask != previous) {
            previous = mask;
            if (mask == -1L) {
                legend.setVisibility(View.GONE);
                legend.setExpanded(false);
            } else {
                Set<String> active = new HashSet<>();
                for (int i = 0; i < 64; ++i) {
                    if ((mask & (1L << i)) != 0) {
                        String group = category(i);
                        if (group != null) active.add(group);
                    }
                }
                legend.bind(active, Collections.emptySet());
                if (Build.VERSION.SDK_INT >= 28) {
                    WindowInsets insets = parent.getRootWindowInsets();
                    int safe = insets != null && insets.getDisplayCutout() != null
                            ? insets.getDisplayCutout().getSafeInsetLeft() : 0;
                    legend.setTranslationX(safe);
                }
                legend.setVisibility(View.VISIBLE);
                legend.bringToFront();
            }
        }
        parent.postDelayed(this,mask == -1L ? 300 : 180);
    }

    // Classic's actual RadarBlipSpriteFilenames IDs, shared by both game maps.
    private static String category(int id) {
        switch (id) {
            case 9: return "piers";
            case 7: case 39: case 45: return "shops";
            case 10: case 14: case 17: case 29: case 49: case 50: return "food";
            case 20: case 22: case 30: return "government";
            case 25: case 44: return "casino";
            case 27: case 63: return "service";
            case 31: return "property_sale";
            case 32: return "property_owned";
            case 33: case 53: return "event";
            case 36: return "driving_school";
            case 37: return "quests";
            case 48: return "nightclub";
            case 51: case 11: return "jobs";
            case 52: return "banks";
            case 55: return "vehicle_control";
            case 58: case 59: case 60: case 61: case 62: return "gangs";
            default: return null;
        }
    }
    @Override public void onViewDetachedFromWindow(View view) { parent.removeCallbacks(this); }
    @Override public void onViewAttachedToWindow(View view) { parent.removeCallbacks(this); parent.post(this); }
}

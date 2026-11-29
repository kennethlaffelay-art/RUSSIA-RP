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
    private final PlacesView places;
    private static native void installShopLabels();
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
            installShopLabels();
            if(activity.getWindow().getDecorView().findViewWithTag(TAG)==null)new ClassicOverlay(activity);
        } catch (Exception | UnsatisfiedLinkError error) {
            Log.w("Classic", "Легенда карты недоступна", error);
        }
    }

    private ClassicOverlay(Activity activity) throws Exception {
        game = activity;
        parent = activity.findViewById(android.R.id.content);
        legend = new MapLegend(activity, null);
        places = new PlacesView(activity,legend);
        parent.addView(places,new FrameLayout.LayoutParams(-1,-1));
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

    private boolean shown(int resourceId) {
        View view = parent.findViewById(resourceId);
        return view != null && view.isShown();
    }

    @Override public void run() {
        if (game.isFinishing() || game.isDestroyed() || !parent.isAttachedToWindow()) return;
        long mask = parent.hasWindowFocus() ? visibleSprites() : -1L;
        // Classic hides brHudMoney when it switches from gameplay to the pause map preview.
        boolean inWorld = entered && mask == -1L && parent.hasWindowFocus()
                && shown(0x7f090130);
        boolean showBadge = inWorld && !shown(0x7f09012e);
        badge.setVisibility(showBadge ? View.VISIBLE : View.GONE);
        // The underlying HUD can already be live behind server, loading and spawn screens.
        places.display(inWorld && !shown(0x7f0901a3) && !shown(0x7f0901a4) && !shown(0x7f0903bc));
        if (mask != previous) {
            previous = mask;
            if (mask == -1L) {
                legend.setVisibility(View.GONE);
                legend.setExpanded(false);
            } else {
                Set<String> active = new HashSet<>();
                for (int i = 0; i < 64; ++i) {
                    if ((mask & (1L << i)) != 0) {
                        String group = legend.categoryFor(i);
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

    @Override public void onViewDetachedFromWindow(View view) { parent.removeCallbacks(this); }
    @Override public void onViewAttachedToWindow(View view) { parent.removeCallbacks(this); parent.post(this); }
}

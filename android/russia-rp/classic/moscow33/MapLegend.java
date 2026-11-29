package com.russiarp.map;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;

/** Navigation overlay. The host supplies availability and owns the map and mini-map filters. */
public final class MapLegend extends LinearLayout {
    public interface OnVisibilityChanged {
        void setCategoryVisible(String category, boolean visible);
    }

    private final String[] categoriesBySprite = new String[64];
    String categoryFor(int sprite) { return categoriesBySprite[sprite]; }
    private final boolean interactive;
    private final TextView header;
    private final ScrollView scroll;
    private final Map<String,TextView> buttons = new LinkedHashMap<>();
    private final Map<String,Bitmap> icons = new LinkedHashMap<>();

    public MapLegend(Context context, OnVisibilityChanged listener) throws IOException, JSONException {
        super(context);
        interactive = listener != null;
        setOrientation(VERTICAL);
        header = button("Легенда");
        header.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        header.setTextSize(17);
        header.setOnClickListener(view -> setExpanded(!isExpanded()));
        addView(header, new LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT));
        scroll = new ScrollView(context);
        LinearLayout list = new LinearLayout(context);
        list.setOrientation(VERTICAL);
        scroll.addView(list);
        addView(scroll, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));

        StringBuilder json = new StringBuilder();
        Bitmap sheet;
        try (BufferedReader input = new BufferedReader(new InputStreamReader(
                context.getAssets().open("classic9/categories.json"), StandardCharsets.UTF_8));
             InputStream image = context.getAssets().open("classic9/legend.png")) {
            for (String line; (line = input.readLine()) != null;) json.append(line);
            sheet = BitmapFactory.decodeStream(image);
        }
        JSONArray entries = new JSONArray(json.toString());
        if (sheet == null || sheet.getWidth() != 512 || sheet.getHeight()*8/64 < entries.length())
            throw new IOException("Invalid map legend atlas");
        for (int i=0; i<entries.length(); i++) {
            JSONObject entry = entries.getJSONObject(i);
            String key = entry.getString("key");
            JSONArray sprites = entry.optJSONArray("sprites");
            if (sprites != null) for (int j=0;j<sprites.length();j++) categoriesBySprite[sprites.getInt(j)] = key;
            TextView row = button(entry.getString("label"));
            Bitmap icon = Bitmap.createBitmap(sheet, (i%8)*64, (i/8)*64, 64, 64);
            icons.put(key, icon);
            BitmapDrawable drawable = new BitmapDrawable(getResources(), icon);
            drawable.setBounds(0,0,dp(22),dp(22));
            row.setCompoundDrawables(drawable,null,null,null);
            row.setCompoundDrawablePadding(dp(6));
            if (interactive) row.setOnClickListener(view -> {
                boolean visible = !row.isSelected();
                listener.setCategoryVisible(key, visible);
                select(row,visible);
            });
            buttons.put(key,row);
            LayoutParams params = new LayoutParams(LayoutParams.WRAP_CONTENT,LayoutParams.WRAP_CONTENT);
            params.bottomMargin = dp(3);
            list.addView(row,params);
            row.setVisibility(View.GONE);
        }
        setExpanded(false);
    }

    /** Call after receiving locations or a filter change from the game. */
    public void bind(Set<String> available, Set<String> hidden) {
        for (Map.Entry<String,TextView> entry : buttons.entrySet()) {
            TextView row = entry.getValue();
            boolean present = available.contains(entry.getKey());
            if (interactive) {
                row.setVisibility(present ? View.VISIBLE : View.GONE);
                select(row, !hidden.contains(entry.getKey()));
            } else {
                row.setVisibility(View.VISIBLE);
                row.setAlpha(present ? 1f : .5f);
                row.setContentDescription(row.getText() + (present ? ", есть на карте" : ""));
            }
        }
    }

    /** Return the same symbol used in the menu for this map or mini-map location. */
    public Bitmap iconFor(String category) {
        return icons.get(category);
    }

    public boolean isExpanded() { return scroll.getVisibility() == View.VISIBLE; }

    public void setExpanded(boolean expanded) {
        header.setText(expanded ? "⌃   Легенда" : "⌄   Легенда");
        header.setContentDescription(expanded ? "Свернуть легенду" : "Раскрыть легенду");
        scroll.setVisibility(expanded ? View.VISIBLE : View.GONE);
    }

    private void select(TextView row, boolean visible) {
        row.setSelected(visible);
        row.setAlpha(visible ? 1f : .48f);
        row.setContentDescription(row.getText() + (visible ? ", показано" : ", скрыто"));
    }

    private TextView button(String label) {
        TextView view = new TextView(getContext());
        view.setText(label);
        view.setTextColor(Color.WHITE);
        view.setTextSize(14);
        view.setGravity(Gravity.CENTER_VERTICAL);
        view.setPadding(dp(8),dp(3),dp(10),dp(3));
        view.setMinHeight(dp(36));
        view.setFocusable(true);
        GradientDrawable background = new GradientDrawable();
        background.setColor(0xb3000000);
        background.setCornerRadius(dp(5));
        view.setBackground(background);
        return view;
    }

    private int dp(int value) {
        return Math.round(value*getResources().getDisplayMetrics().density);
    }
}

package com.example.yowebsite;

import android.app.Activity;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.BatteryManager;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

public class MainActivity extends Activity {
    private static final String MANAGER_URL = "http://127.0.0.1:8090";
    private WebView webView;
    private LinearLayout errorBox;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.parseColor("#0F172A"));
        root.setFitsSystemWindows(true);

        // Top native action bar
        LinearLayout topBar = new LinearLayout(this);
        topBar.setOrientation(LinearLayout.HORIZONTAL);
        topBar.setBackgroundColor(Color.parseColor("#1E293B"));
        topBar.setGravity(Gravity.CENTER_VERTICAL);
        int padH = dp(14);
        int padV = dp(10);
        topBar.setPadding(padH, padV, padH, padV);

        TextView title = new TextView(this);
        title.setText("yo-website");
        title.setTextColor(Color.parseColor("#F8FAFC"));
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        LinearLayout.LayoutParams titleLp = new LinearLayout.LayoutParams(
                0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        topBar.addView(title, titleLp);

        root.addView(topBar, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT));

        // Offline / server-not-running fallback
        errorBox = new LinearLayout(this);
        errorBox.setOrientation(LinearLayout.VERTICAL);
        errorBox.setGravity(Gravity.CENTER);
        errorBox.setPadding(dp(24), dp(24), dp(24), dp(24));
        errorBox.setVisibility(View.GONE);

        TextView errTitle = new TextView(this);
        errTitle.setText("Pocket Server Offline");
        errTitle.setTextColor(Color.parseColor("#F8FAFC"));
        errTitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
        errTitle.setTypeface(Typeface.DEFAULT_BOLD);
        errTitle.setGravity(Gravity.CENTER);
        errorBox.addView(errTitle);

        TextView errMsg = new TextView(this);
        errMsg.setText("Could not reach http://127.0.0.1:8090.\nOpen Termux once if the phone just rebooted, then tap Retry.");
        errMsg.setTextColor(Color.parseColor("#94A3B8"));
        errMsg.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        errMsg.setGravity(Gravity.CENTER);
        errMsg.setPadding(0, dp(10), 0, dp(20));
        errorBox.addView(errMsg);

        LinearLayout errBtns = new LinearLayout(this);
        errBtns.setOrientation(LinearLayout.HORIZONTAL);
        errBtns.setGravity(Gravity.CENTER);

        Button retryBtn = makePillButton("Retry", "#38BDF8", "#0F172A");
        retryBtn.setOnClickListener(v -> loadCurrent());
        errBtns.addView(retryBtn, makeBtnParams());

        Button termuxBtn = makePillButton("Open Termux", "#334155", "#E2E8F0");
        termuxBtn.setOnClickListener(v -> {
            Intent i = getPackageManager().getLaunchIntentForPackage("com.termux");
            if (i != null) startActivity(i);
        });
        errBtns.addView(termuxBtn, makeBtnParams());

        errorBox.addView(errBtns);
        root.addView(errorBox, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        // WebView
        webView = new WebView(this);
        webView.setBackgroundColor(Color.parseColor("#0F172A"));
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setCacheMode(WebSettings.LOAD_NO_CACHE);
        webView.addJavascriptInterface(new Object() {
            @JavascriptInterface
            public String getBatteryJson() {
                Intent bi = registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
                if (bi == null) return "{}";
                int level = bi.getIntExtra(BatteryManager.EXTRA_LEVEL, -1);
                int scale = bi.getIntExtra(BatteryManager.EXTRA_SCALE, 100);
                int pct = (scale > 0 && level >= 0) ? (level * 100 / scale) : -1;
                int status = bi.getIntExtra(BatteryManager.EXTRA_STATUS, -1);
                boolean charging = status == BatteryManager.BATTERY_STATUS_CHARGING
                        || status == BatteryManager.BATTERY_STATUS_FULL;
                int tempTenths = bi.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0);
                double tempC = tempTenths / 10.0;
                double tempF = tempC * 9.0 / 5.0 + 32.0;
                return String.format(java.util.Locale.US,
                        "{\"pct\":%d,\"charging\":%s,\"temp_c\":%.1f,\"temp_f\":%.1f}",
                        pct, charging ? "true" : "false", tempC, tempF);
            }
        }, "AndroidHealth");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String host = uri.getHost() == null ? "" : uri.getHost();
                if (host.equals("127.0.0.1") || host.equals("localhost")) {
                    return false;
                }
                startActivity(new Intent(Intent.ACTION_VIEW, uri));
                return true;
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    webView.setVisibility(View.GONE);
                    errorBox.setVisibility(View.VISIBLE);
                }
            }
        });

        root.addView(webView, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        setContentView(root);
        loadCurrent();
    }

    private void loadCurrent() {
        errorBox.setVisibility(View.GONE);
        webView.setVisibility(View.VISIBLE);
        webView.loadUrl(MANAGER_URL);
    }

    @Override
    public void onBackPressed() {
        if (webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    private Button makePillButton(String label, String bgHex, String fgHex) {
        Button b = new Button(this);
        b.setText(label);
        b.setAllCaps(false);
        b.setTextColor(Color.parseColor(fgHex));
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setMinHeight(0);
        b.setMinimumHeight(0);
        b.setMinWidth(0);
        b.setMinimumWidth(0);
        b.setPadding(dp(12), dp(7), dp(12), dp(7));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Color.parseColor(bgHex));
        bg.setCornerRadius(dp(10));
        b.setBackground(bg);
        return b;
    }

    private LinearLayout.LayoutParams makeBtnParams() {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.setMarginStart(dp(8));
        return lp;
    }

    private int dp(int v) {
        return (int) TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics());
    }
}

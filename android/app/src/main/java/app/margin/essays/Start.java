package app.margin.essays;

import android.os.Bundle;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import com.google.androidbrowserhelper.trusted.LauncherActivity;

import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.URL;

/**
 * Opens MARGIN's website as an app. A free host puts the server to sleep when nobody is there, and a sleeping server can't prove that the
 * app and the site belong together: the browser would then show its address bar. So the app wakes it first, and says so.
 */
public class Start extends LauncherActivity {
    private static final int TRIES = 45; // two seconds apart; it usually needs about half a minute

    @Override
    protected boolean shouldLaunchImmediately() {
        return false;
    }

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        if (isFinishing()) return; // it is open already
        ImageView logo = new ImageView(this); // the same picture in the same place as the one the browser goes on with
        logo.setImageResource(R.drawable.splash);
        logo.setScaleType(ImageView.ScaleType.CENTER);
        setContentView(logo);
        new Thread(() -> {
            for (int i = 0; i < TRIES && !isDestroyed() && asleep(); i++) {
                if (i == 0) runOnUiThread(this::say);
                SystemClock.sleep(2000);
            }
            runOnUiThread(() -> { if (!isDestroyed()) launchTwa(); });
        }).start();
    }

    /** Asked for a page, the host says at once whether MARGIN is still starting. Without a connection there is nothing to wait for: the site has its own page for that. */
    private boolean asleep() {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(getString(R.string.site) + "/api/live").openConnection();
            c.setConnectTimeout(10_000);
            c.setReadTimeout(10_000);
            c.setUseCaches(false);
            c.setRequestProperty("Accept", "text/html");
            try {
                return c.getResponseCode() >= 500;
            } finally {
                c.disconnect();
            }
        } catch (IOException e) {
            return false;
        }
    }

    private void say() {
        if (isDestroyed()) return;
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        int side = dp(32);
        box.setPadding(side, 0, side, dp(72));
        box.addView(line(R.string.waking, 22, 0xFFF4F0E6, 8));
        box.addView(line(R.string.waking_why, 15, 0xFFC2C7E4, 0));
        box.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        addContentView(box, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.WRAP_CONTENT, Gravity.BOTTOM));
        box.setAlpha(0);
        box.animate().alpha(1).setDuration(500);
    }

    private TextView line(int text, int size, int color, int below) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(size);
        t.setTextColor(color);
        t.setGravity(Gravity.CENTER);
        t.setPadding(0, 0, 0, dp(below));
        return t;
    }

    private int dp(int n) {
        return Math.round(n * getResources().getDisplayMetrics().density);
    }
}

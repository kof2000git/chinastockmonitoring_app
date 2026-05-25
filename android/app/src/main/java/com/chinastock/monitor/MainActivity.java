package com.chinastock.monitor;

import android.os.Bundle;

import androidx.activity.OnBackPressedCallback;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    private float touchStartX = 0f;
    private float touchStartY = 0f;
    private long touchStartTime = 0L;

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                if (bridge != null && bridge.getWebView() != null && bridge.getWebView().canGoBack()) {
                    bridge.getWebView().goBack();
                } else {
                    setEnabled(false);
                    MainActivity.this.getOnBackPressedDispatcher().onBackPressed();
                }
            }
        });
    }

    @Override
    public boolean dispatchTouchEvent(android.view.MotionEvent event) {
        switch (event.getActionMasked()) {
            case android.view.MotionEvent.ACTION_DOWN:
                touchStartX = event.getX();
                touchStartY = event.getY();
                touchStartTime = event.getEventTime();
                break;
            case android.view.MotionEvent.ACTION_UP:
                float dx = event.getX() - touchStartX;
                float dy = event.getY() - touchStartY;
                long dt = event.getEventTime() - touchStartTime;
                if (Math.abs(dx) > 110f && Math.abs(dx) > Math.abs(dy) * 1.8f && Math.abs(dy) < 90f && dt < 700L) {
                    if (bridge != null && bridge.getWebView() != null && bridge.getWebView().canGoBack()) {
                        bridge.getWebView().goBack();
                        return true;
                    }
                }
                break;
            default:
                break;
        }
        return super.dispatchTouchEvent(event);
    }
}

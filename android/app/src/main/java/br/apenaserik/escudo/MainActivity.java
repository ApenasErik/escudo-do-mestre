package br.apenaserik.escudo;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/** Escudo do Mestre Android: casca WebView sobre o app em assets/www. */
public class MainActivity extends Activity {
    private WebView web;
    private ValueCallback<Uri[]> arquivoCallback;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        web.setWebViewClient(new WebViewClient());
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback,
                                             FileChooserParams params) {
                if (arquivoCallback != null) arquivoCallback.onReceiveValue(null);
                arquivoCallback = callback;
                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("*/*");
                intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                try {
                    startActivityForResult(intent, 42);
                } catch (Exception e) {
                    arquivoCallback = null;
                    return false;
                }
                return true;
            }
        });
        setContentView(web);
        if (savedInstanceState != null) {
            web.restoreState(savedInstanceState);
        } else {
            web.loadUrl("file:///android_asset/www/index.html");
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != 42 || arquivoCallback == null) return;
        Uri[] resultado = null;
        if (resultCode == RESULT_OK && data != null) {
            if (data.getClipData() != null) {
                int n = data.getClipData().getItemCount();
                resultado = new Uri[n];
                for (int i = 0; i < n; i++) resultado[i] = data.getClipData().getItemAt(i).getUri();
            } else if (data.getData() != null) {
                resultado = new Uri[]{data.getData()};
            }
        }
        arquivoCallback.onReceiveValue(resultado);
        arquivoCallback = null;
    }

    @Override
    public void onBackPressed() {
        // O app web trata a navegação interna; sem histórico, fecha.
        web.evaluateJavascript("window.voltar && window.voltar()",
            new ValueCallback<String>() {
                @Override public void onReceiveValue(String valor) {
                    if (valor == null || "false".equals(valor) || "null".equals(valor)) finish();
                }
            });
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        web.saveState(outState);
    }
}

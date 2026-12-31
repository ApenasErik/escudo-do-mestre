package br.apenaserik.escudo.jogador;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/**
 * Escudo do Mestre — Jogador (Android): casca WebView sobre a edição do
 * jogador em assets/www (fichas próprias, bibliotecas, testes — tudo
 * offline, dados no aparelho). A ponte EscudoAndroid só serve para exportar
 * arquivos JSON pelo seletor do Android (SAF); importar usa o seletor
 * de arquivos padrão do WebView.
 */
public class MainActivity extends Activity {
    private static final int PEDIDO_IMPORTAR = 42;
    private static final int PEDIDO_EXPORTAR = 43;

    private WebView web;
    private ValueCallback<Uri[]> arquivoCallback;
    private String exportacaoPendente;

    /** Ponte mínima para o app web guardar um JSON onde o usuário escolher. */
    public class PonteAndroid {
        @JavascriptInterface
        public void salvarArquivo(String nome, String conteudo) {
            exportacaoPendente = conteudo;
            Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            intent.setType("application/json");
            intent.putExtra(Intent.EXTRA_TITLE, nome);
            try {
                startActivityForResult(intent, PEDIDO_EXPORTAR);
            } catch (Exception e) {
                exportacaoPendente = null;
                Toast.makeText(MainActivity.this,
                        "Não consegui abrir o seletor de arquivos.",
                        Toast.LENGTH_LONG).show();
            }
        }
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        web.addJavascriptInterface(new PonteAndroid(), "EscudoAndroid");
        web.setWebViewClient(new WebViewClient());
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback,
                                             FileChooserParams params) {
                if (arquivoCallback != null) arquivoCallback.onReceiveValue(null);
                arquivoCallback = callback;
                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                // Respeita o accept do input: retrato abre a galeria de
                // imagens (seleção única); JSON aceita vários arquivos.
                String[] aceitos = params.getAcceptTypes();
                boolean imagem = aceitos != null && aceitos.length > 0
                        && aceitos[0] != null && aceitos[0].startsWith("image");
                intent.setType(imagem ? "image/*" : "*/*");
                if (!imagem) intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                try {
                    startActivityForResult(intent, PEDIDO_IMPORTAR);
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
        if (requestCode == PEDIDO_EXPORTAR) {
            if (resultCode == RESULT_OK && data != null && data.getData() != null
                    && exportacaoPendente != null) {
                try (OutputStream saida =
                             getContentResolver().openOutputStream(data.getData())) {
                    saida.write(exportacaoPendente.getBytes(StandardCharsets.UTF_8));
                    Toast.makeText(this, "Arquivo exportado.", Toast.LENGTH_SHORT).show();
                } catch (Exception e) {
                    Toast.makeText(this, "Não consegui gravar o arquivo.",
                            Toast.LENGTH_LONG).show();
                }
            }
            exportacaoPendente = null;
            return;
        }
        if (requestCode != PEDIDO_IMPORTAR || arquivoCallback == null) return;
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

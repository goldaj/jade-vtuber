package fr.goldaj.jade;

import android.Manifest;
import android.content.Context;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.*;
import android.webkit.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.ArrayDeque;
import org.json.*;

import static fr.goldaj.jade.Ui.*;

/** A single renderer owns Cubism/WebGL and WebRTC, including across tab changes.
 * Its only native transport is a scoped, replaceable message port. */
final class JadeSession {
    private final JadeActivity a;
    final WebView view;
    private final String origin;
    private final Handler main=new Handler(Looper.getMainLooper());
    private WebMessagePort port;
    private boolean ended;
    private final String script;
    private final Runnable timeout=()->failure("Le PC ne répond pas. Vérifie Tailscale et Jade.");
    private final ArrayDeque<Runnable> waiting=new ArrayDeque<>();
    private Runnable answer;
    private PermissionRequest media;
    private int page;
    private boolean permissionBusy;

    JadeSession(JadeActivity activity,String base) throws IOException {
        a=activity;
        origin=base;
        try (InputStream stream=a.getAssets().open("session.js");
             ByteArrayOutputStream bytes=new ByteArrayOutputStream()) {
            byte[] buf=new byte[4096]; int n;
            while((n=stream.read(buf))!=-1) bytes.write(buf,0,n);
            script=new String(bytes.toByteArray(),StandardCharsets.UTF_8);
        }
        view=new WebView(a);
        WebSettings settings=view.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setGeolocationEnabled(true);
        settings.setSupportMultipleWindows(false);
        settings.setUserAgentString(settings.getUserAgentString()+" JadeAndroid/"+Installation.VERSION);
        CookieManager.getInstance().setAcceptThirdPartyCookies(view,false);
        view.setBackgroundColor(PAPER);
        view.setVerticalScrollBarEnabled(false);
        view.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest req) {
                if (!req.isForMainFrame()) return true;
                String url=req.getUrl().toString();
                if (Destination.home(origin,url)) return false;
                if (req.hasGesture() && "https".equals(req.getUrl().getScheme())) a.external(url);
                return true;
            }
            @Override public void onPageStarted(WebView w,String url,Bitmap favicon) {
                disconnect();
                if(!Destination.home(origin,url)){ w.stopLoading(); failure("Adresse du salon incorrecte."); return; }
                a.loading(); main.postDelayed(timeout,25000);
            }
            @Override public void onPageFinished(WebView w,String url) {
                if(!trusted() || port!=null || !Destination.home(origin,url)) return;
                int generation=page;
                view.evaluateJavascript(script,ignored->{
                    if(!trusted() || generation!=page || port!=null)return;
                    WebMessagePort[] pair=view.createWebMessageChannel();
                    port=pair[0];
                    port.setWebMessageCallback(new WebMessagePort.WebMessageCallback(){
                        @Override public void onMessage(WebMessagePort source,WebMessage msg){
                            if(source!=port || !trusted())return;
                            String value=msg.getData();
                            if(value==null || value.length()>4000000)return;
                            main.removeCallbacks(timeout);
                            try { a.event(new JSONObject(value)); }
                            catch(JSONException e){a.notice("Jade a envoyé un état incomplet.");}
                        }
                    });
                    view.postWebMessage(new WebMessage("jade-android/1",
                            new WebMessagePort[]{pair[1]}),Uri.parse(origin));
                });
            }
            @Override public void onReceivedError(WebView w,WebResourceRequest req,WebResourceError error) {
                if(req.isForMainFrame()) failure("Serveur de Jade inaccessible. Vérifie Tailscale et le PC.");
            }
            @Override public void onReceivedHttpError(WebView w,WebResourceRequest req,WebResourceResponse r){
                if(req.isForMainFrame())failure("Le salon est indisponible (HTTP "+r.getStatusCode()+").");
            }
            @Override public boolean onRenderProcessGone(WebView w,RenderProcessGoneDetail detail){
                ended=true; disconnect(); a.failed("Le moteur graphique s’est arrêté. Relance le salon.");
                return true;
            }
        });
        view.setWebChromeClient(new WebChromeClient(){
            @Override public void onPermissionRequest(PermissionRequest request) {
                String[] types=request.getResources();
                if(!trusted() || !Destination.trusted(origin,request.getOrigin().toString())
                        || media!=null || types.length!=1){request.deny();return;}
                String required;
                if(PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(types[0])) required=Manifest.permission.RECORD_AUDIO;
                else if(PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(types[0])) required=Manifest.permission.CAMERA;
                else { request.deny(); return; }
                int version=page;
                media=request;
                request(new String[]{required},()->{
                    if(media!=request) return;
                    media=null;
                    if(trusted() && version==page && a.has(required)) request.grant(types);
                    else request.deny();
                });
            }
            @Override public void onPermissionRequestCanceled(PermissionRequest request){
                if(media==request)media=null;
            }
            @Override public void onGeolocationPermissionsShowPrompt(String where,GeolocationPermissions.Callback result) {
                if(!trusted() || !Destination.trusted(origin,where)){
                    result.invoke(where,false,false);return;
                }
                int version=page;
                String coarse=Manifest.permission.ACCESS_COARSE_LOCATION;
                String precise=Manifest.permission.ACCESS_FINE_LOCATION;
                Runnable deliver=()->result.invoke(where,trusted() && version==page && (a.has(coarse)||a.has(precise)),false);
                if(a.has(coarse) || a.has(precise))deliver.run();
                else request(new String[]{coarse,precise},deliver);
            }
            @Override public boolean onConsoleMessage(ConsoleMessage m){ return true; }
        });
    }

    void request(String[] permissions,Runnable after) {
        if(ended) return;
        if(permissionBusy){waiting.add(()->request(permissions,after));return;}
        for(String item:permissions) if(!a.has(item)){
            permissionBusy=true;
            answer=after;
            a.requestPermissions(permissions,51);
            return;
        }
        after.run();
    }
    void permissionResult(){
        permissionBusy=false;
        Runnable call=answer;answer=null;
        if(call!=null&&!ended)call.run();
        while(!permissionBusy && !waiting.isEmpty() && !ended) waiting.remove().run();
    }
    private void failure(String message){
        if(!ended){ended=true;disconnect();a.failed(message);}
    }
    private boolean trusted(){return !ended && Destination.home(origin,view.getUrl());}
    void open(){view.loadUrl(origin+"/");}
    boolean send(String type, Object... fields) {
        if(port==null || !trusted())return false;
        JSONObject obj=data(fields);
        try {
            obj.put("type",type);
            port.postMessage(new WebMessage(obj.toString()));
            return true;
        }catch(JSONException|IllegalStateException unavailable){return false;}
    }
    private void disconnect() {
        page++;
        main.removeCallbacks(timeout);
        if(port!=null){port.close();port=null;}
        media=null;
        waiting.clear();
    }
    void close() {
        ended=true;disconnect();
        view.setWebChromeClient(null);
        view.destroy();
    }
}

package fr.goldaj.jade;

import android.app.Activity;
import android.content.*;
import android.net.Uri;
import android.util.Base64;
import org.json.JSONObject;
import java.io.*;

/** System document chooser only. No local paths, storage permission or automatic upload. */
final class Documents {
    static final int PICK=91, SAVE=92;
    private final JadeActivity a;
    private ByteArrayOutputStream incoming;
    private int size;
    private String name, mime;
    private byte[] ready;
    Documents(JadeActivity app){a=app;}
    void choose(){
        Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
            .setType("image/*").putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"image/png","image/jpeg","image/webp"});
        try{a.startActivityForResult(pick,PICK);}
        catch(ActivityNotFoundException ex){a.notice("Sélecteur de photos indisponible.");}
    }
    void save(JSONObject data){
        switch(data.optString("type")) {
            case "saveStart":
                if(ready!=null){a.notice("Termine l’enregistrement du document ouvert.");return;}
                size=data.optInt("size");
                name=new File(data.optString("name","document")).getName().replaceAll("[^\\p{L}\\p{N} ()_.-]","_");
                mime=data.optString("mime","");
                if(!mime.matches("[a-zA-Z0-9._+-]+/[a-zA-Z0-9._+-]+"))mime="application/octet-stream";
                if(size>0 && size<=16000000)incoming=new ByteArrayOutputStream(size);
                break;
            case "savePart":
                if(incoming==null) return;
                try {
                    byte[] chunk=Base64.decode(data.optString("part"),Base64.NO_WRAP);
                    if(chunk.length+incoming.size()>size){incoming=null;return;}
                    incoming.write(chunk,0,chunk.length);
                }catch(IllegalArgumentException ex){incoming=null;}
                break;
            case "saveEnd":
                if(incoming==null || incoming.size()!=size){incoming=null;return;}
                ready=incoming.toByteArray();incoming=null;
                Intent save=new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType(mime).putExtra(Intent.EXTRA_TITLE,name);
                try{a.startActivityForResult(save,SAVE);}
                catch(ActivityNotFoundException ex){ready=null;a.notice("Enregistrement indisponible.");}
        }
    }
    void result(int request,int result,Intent intent) {
        Uri uri=result==Activity.RESULT_OK && intent!=null ? intent.getData() : null;
        if(request==SAVE) {
            byte[] data=ready; ready=null;
            if(data==null || uri==null || !"content".equals(uri.getScheme()))return;
            new Thread(()->{
                try(OutputStream stream=a.getContentResolver().openOutputStream(uri,"wt")) {
                    if(stream==null)throw new IOException();
                    stream.write(data);
                    a.runOnUiThread(()->a.notice("Fichier enregistré."));
                }catch(Exception ex){a.runOnUiThread(()->a.notice("Enregistrement impossible."));}
            },"jade-document").start();
        } else if(request==PICK && uri!=null && "content".equals(uri.getScheme())) {
            JadeSession owner=a.session;
            new Thread(()->{
                try(InputStream input=a.getContentResolver().openInputStream(uri)){
                    String format=a.getContentResolver().getType(uri);
                    if(input==null || format==null || !format.matches("image/(png|jpeg|webp)"))throw new IOException();
                    int total=0,n;
                    byte[] block=new byte[32768];
                    a.runOnUiThread(()->owner.send("imageStart"));
                    while((n=input.read(block))!=-1) {
                        total+=n;
                        if(total>12000000)throw new IOException();
                        String chunk=Base64.encodeToString(block,0,n,Base64.NO_WRAP);
                        a.runOnUiThread(()->owner.send("imagePart","part",chunk));
                    }
                    if(total==0)throw new IOException();
                    a.runOnUiThread(()->owner.send("imageEnd","mime",format));
                }catch(Exception ex){a.runOnUiThread(()->{
                    owner.send("imageStart");a.notice("Choisis un PNG, JPEG ou WebP de moins de 12 Mo.");
                });}
            },"jade-image").start();
        }
    }
}

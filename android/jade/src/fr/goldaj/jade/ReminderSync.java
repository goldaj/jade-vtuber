package fr.goldaj.jade;

import android.app.job.*;
import android.content.Context;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import org.json.*;
import static fr.goldaj.jade.Ui.data;

/** Periodic refresh for reminders set on the PC or other channels. No open
 * connection and no network job without a saved sign-in and notifications. */
public final class ReminderSync extends JobService {
    private volatile Thread current;
    private static JSONObject request(Context c,JSONObject body) throws IOException,JSONException {
        String origin=DeviceAccess.base(c), credential=DeviceAccess.load(c);
        if(!Alerts.enabled(c) || credential.isEmpty() || origin.isEmpty())return null;
        HttpURLConnection conn=(HttpURLConnection)new URL(origin+"/api/reminders").openConnection();
        try {
            conn.setInstanceFollowRedirects(false);conn.setUseCaches(false);
            conn.setConnectTimeout(2800);conn.setReadTimeout(3300);
            conn.setRequestMethod("POST");conn.setDoOutput(true);
            conn.setRequestProperty("Content-Type","application/json");
            conn.setRequestProperty("Origin",origin);
            conn.setRequestProperty("Authorization","Bearer "+credential);
            byte[] message=body.toString().getBytes(StandardCharsets.UTF_8);
            conn.setFixedLengthStreamingMode(message.length);
            try(OutputStream out=conn.getOutputStream()){out.write(message);}
            if(conn.getResponseCode()!=200)return null;
            try(InputStream in=conn.getInputStream();ByteArrayOutputStream bytes=new ByteArrayOutputStream()){
                byte[] buf=new byte[4096];int n;
                while((n=in.read(buf))!=-1) {
                    if(bytes.size()+n>400000)return null;
                    bytes.write(buf,0,n);
                }
                return new JSONObject(bytes.toString("UTF-8"));
            }
        }finally{conn.disconnect();}
    }
    static void report(Context c,int limit){
        try {
            for(Map.Entry<String,Long> e:Alerts.outstanding(c).entrySet()) {
                if(limit--<=0 || Thread.currentThread().isInterrupted())return;
                JSONObject result=request(c,data("action","android_posted","id",e.getKey(),"due_at",e.getValue()));
                if(result!=null && result.optBoolean("posted")) Alerts.confirm(c,e.getKey(),e.getValue());
            }
        }catch(IOException|JSONException ignored){} // the next online sync retries the same pair
    }
    @Override public boolean onStartJob(JobParameters args) {
        if(!Alerts.enabled(this))return false;
        current=new Thread(()->{
            try {
                JSONObject result=request(this,data("action","android_schedule"));
                if(current==Thread.currentThread() && result!=null){
                    Alerts.accept(this,result.optJSONArray("items"));
                    report(this,16);
                }
            }catch(IOException|JSONException ignored) {
                // Preserve local alarms offline.
            }finally{
                if(current==Thread.currentThread())jobFinished(args,false);
            }
        },"jade-reminders");
        current.start();
        return true;
    }
    @Override public boolean onStopJob(JobParameters args) {
        Thread t=current;current=null;
        if(t!=null)t.interrupt();
        return false;
    }
}

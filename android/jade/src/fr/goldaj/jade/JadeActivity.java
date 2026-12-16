package fr.goldaj.jade;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.*;
import android.media.AudioManager;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.view.inputmethod.InputMethodManager;
import android.webkit.CookieManager;
import android.widget.*;
import java.util.*;
import org.json.*;
import fr.goldaj.jade.recette.R;
import static fr.goldaj.jade.Ui.*;

/** Installed Android home. One native view hierarchy and a single long-lived scene. */
public final class JadeActivity extends Activity {
    static final String WIDGET="fr.goldaj.jade.recette.OPEN";
    private static final String[] TABS={"home","reminders","chat","profile"};
    private static final String[] NAMES={"Accueil","Rappels","Chat","Config"};
    private static final int[] ICONS={R.drawable.i_home,R.drawable.i_reminders,R.drawable.i_chat,R.drawable.i_profile};
    private final Handler main=new Handler(Looper.getMainLooper());
    final Ui ui=new Ui(this);
    JadeSession session;
    private JSONObject state=new JSONObject();
    private final TextView[] tabs=new TextView[4];
    private FrameLayout stage, base;
    private LinearLayout content, toolbar, navbar, offer;
    private TextView room,ar,heading,offerLabel;
    private ImageButton center,full,back,mic,exit;
    private AccessPage access;
    private ChatPage chat;
    private SettingsPage settings;
    private ReminderPage reminders;
    private Documents files;
    private String screen="home", destination, detail, shared, reminder="";
    private boolean connected, foreground, fullscreen, notes, askingMic;
    private long nextSync;
    private boolean keyboard;
    private final Runnable tick=new Runnable(){
        public void run(){
            if(!connected || !foreground)return;
            if(screen.equals("reminders")) reminders.load();
            sync(false);
            main.postDelayed(this,30000);
        }
    };
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        base=new FrameLayout(this);
        base.setBackgroundColor(PAPER);
        if(Build.VERSION.SDK_INT>=30) {
            getWindow().setDecorFitsSystemWindows(false);
            base.setOnApplyWindowInsetsListener((v,insets)->{
                Insets edges=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
                v.setPadding(edges.left,edges.top,edges.right,edges.bottom);
                boolean ime=insets.isVisible(WindowInsets.Type.ime());
                if(ime!=keyboard){
                    keyboard=ime;
                    if(chat!=null && screen.equals("chat"))layout();
                }
                return insets;
            });
        }
        setContentView(base);
        receive(getIntent());
        launch();
        if(Build.VERSION.SDK_INT>=33)getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT,this::back);
    }
    void launch() {
        dispose();
        state=new JSONObject();connected=false;detail=null;notes=false;
        screen="home";fullMode(false);
        content=ui.col();base.addView(content,MATCH,MATCH);
        toolbar=ui.row();ui.pad(toolbar,10,5);content.addView(toolbar,MATCH,ui.dp(58));
        back=ui.icon(R.drawable.i_back,"Retour",v->back());
        toolbar.addView(back,ui.dp(46),ui.dp(46));
        heading=ui.title("Jade",26);heading.setMaxLines(1);
        heading.setEllipsize(android.text.TextUtils.TruncateAt.END);
        ui.pad(heading,5,0);ui.weighted(toolbar,heading);
        room=ui.action("Chambre ▾",false,v->chooser("room-selector","Décor"));
        room.setMaxLines(1);room.setTextSize(14);room.setMaxWidth(ui.dp(107));
        toolbar.addView(room,WRAP,ui.dp(43));
        center=ui.icon(R.drawable.i_center,"Recentrer Jade",v->click("avatar-recenter"));
        toolbar.addView(center,ui.dp(43),ui.dp(44));
        ar=ui.action("AR",false,v->camera());
        ar.setContentDescription("Réalité augmentée");
        toolbar.addView(ar,ui.dp(45),ui.dp(43));
        full=ui.icon(R.drawable.i_fullscreen,"Plein écran",v->send("fullscreen","on",true));
        toolbar.addView(full,ui.dp(46),ui.dp(46));
        offer=ui.row();ui.pad(offer,10,3);ui.add(content,offer,0);
        offerLabel=ui.action("",false,v->click("device-link"));
        offerLabel.setMaxLines(2);ui.weighted(offer,offerLabel);
        offer.addView(ui.icon(R.drawable.i_close,"Fermer la proposition",v->click("device-dismiss")),ui.dp(45),ui.dp(45));
        visible(offer,false);
        stage=new FrameLayout(this);content.addView(stage,new LinearLayout.LayoutParams(MATCH,0,1));
        mic=microphone(true);
        FrameLayout.LayoutParams mp=new FrameLayout.LayoutParams(ui.dp(66),ui.dp(66),Gravity.BOTTOM|Gravity.CENTER_HORIZONTAL);
        mp.bottomMargin=ui.dp(18);stage.addView(mic,mp);
        exit=ui.icon(R.drawable.i_normal,"Quitter le plein écran",v->send("fullscreen","on",false));
        FrameLayout.LayoutParams ep=new FrameLayout.LayoutParams(ui.dp(46),ui.dp(46),Gravity.TOP|Gravity.END);
        ep.topMargin=ep.rightMargin=ui.dp(12);stage.addView(exit,ep);
        chat=new ChatPage(this);settings=new SettingsPage(this);reminders=new ReminderPage(this);
        ui.weighted(content,chat.root);ui.weighted(content,reminders.root);ui.weighted(content,settings.view());
        navbar=ui.row();ui.pad(navbar,8,4);
        for(int i=0;i<tabs.length;i++){
            int index=i;
            TextView t=ui.action(NAMES[i],false,v->navigate(TABS[index]));
            t.setTextSize(12);t.setSingleLine(true);ui.pad(t,0,4);t.setCompoundDrawablePadding(ui.dp(2));
            t.setCompoundDrawablesRelativeWithIntrinsicBounds(0,ICONS[i],0,0);
            t.setContentDescription(NAMES[i]);tabs[i]=t;
            navbar.addView(t,new LinearLayout.LayoutParams(0,MATCH,1));
        }
        content.addView(navbar,MATCH,ui.dp(66));
        files=new Documents(this);
        access=new AccessPage(this);base.addView(access.root,MATCH,MATCH);
        connected=false;layout();
        String origin=DeviceAccess.base(this);
        if(origin.isEmpty()){failed("Indique l’adresse HTTPS du PC pour commencer.");address();return;}
        try {
            session=new JadeSession(this,origin);
            stage.addView(session.view,0,new FrameLayout.LayoutParams(MATCH,MATCH));
            session.open();
        }catch(Exception e){failed("Moteur Android indisponible. Vérifie Android System WebView.");}
    }
    private void dispose(){
        main.removeCallbacksAndMessages(null);askingMic=false;
        if(session!=null) {
            stage.removeView(session.view);
            session.close();session=null;
        }
        base.removeAllViews();
    }
    void address(){
        EditText url=ui.field("https://… .ts.net",270);url.setText(DeviceAccess.base(this));
        url.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_VARIATION_URI);
        LinearLayout form=ui.col();ui.pad(form,20,10);ui.add(form,url,3);
        AlertDialog d=new AlertDialog.Builder(this).setTitle("Adresse du salon").setView(form)
                .setPositiveButton("Enregistrer",null).setNegativeButton("Annuler",null).create();
        d.show();d.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            String next=Destination.origin(url.getText().toString());
            if(next.isEmpty()){url.setError("Adresse privée HTTPS de Jade attendue.");return;}
            d.dismiss();
            if(!next.equals(DeviceAccess.base(this))) {
                Alerts.opt(this,false);DeviceAccess.clear(this);
                DeviceAccess.prefs(this).edit().putString("origin",next).apply();
            }
            launch();
        });
    }
    void loading(){connected=false;access.waiting("Connexion à Jade…",false);}
    void failed(String reason){connected=false;access.waiting(reason,true);}
    boolean send(String kind,Object... args){return session!=null && session.send(kind,args);}
    void click(String id){send("click","id",id);}
    void notice(String text) {
        if(!isFinishing() && !isDestroyed() && !text.isEmpty())Toast.makeText(this,text,Toast.LENGTH_LONG).show();
    }
    boolean has(String name){return checkSelfPermission(name)==PackageManager.PERMISSION_GRANTED;}
    void keyboardOff(){getSystemService(InputMethodManager.class).hideSoftInputFromWindow(base.getWindowToken(),0);}
    void external(String value) {
        Uri uri=Uri.parse(value);
        if(!"https".equals(uri.getScheme()) || uri.getUserInfo()!=null)return;
        try{startActivity(new Intent(Intent.ACTION_VIEW,uri));}
        catch(ActivityNotFoundException e){notice("Aucune application pour ce lien.");}
    }
    void chooser(String key,String title){
        JSONObject fields=state.optJSONObject("controls");
        JSONObject cfg=fields==null?null:fields.optJSONObject(key);
        JSONArray options=cfg==null?null:cfg.optJSONArray("options");
        if(options==null || options.length()==0)return;
        String[] names=new String[options.length()];int selected=-1;
        for(int i=0;i<options.length();i++){
            JSONArray row=options.optJSONArray(i);
            names[i]=row.optString(1);
            if(cfg.optString("value").equals(row.optString(0)))selected=i;
        }
        new AlertDialog.Builder(this).setTitle(title).setSingleChoiceItems(names,selected,(d,i)->{
            d.dismiss();send("choice","id",key,"value",options.optJSONArray(i).optString(0));
        }).setNegativeButton("Annuler",null).show();
    }
    private void navigate(String name){
        if(!connected)return;
        keyboardOff();
        if(screen.equals("chat"))send("draft","text",chat.message.getText().toString());
        if(fullscreen)send("fullscreen","on",false);
        if(detail!=null)send("detail","name","");
        detail=null;
        send("view","name",name);
        screen=name;layout();
        if(name.equals("reminders")) {
            reminders.open(reminder);reminder="";
        }
    }
    void detail(String name,String title) {
        detail=title;send("detail","name",name);
        layout();
    }
    private void fullMode(boolean value) {
        fullscreen=value;
        if(Build.VERSION.SDK_INT>=30) {
            WindowInsetsController c=getWindow().getInsetsController();
            if(c!=null){
                c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                if(value)c.hide(WindowInsets.Type.systemBars());
                else c.show(WindowInsets.Type.systemBars());
            }
        } else {
            if(value)getWindow().addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
            else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
        }
    }
    private void layout(){
        boolean home="home".equals(screen), large=home||fullscreen||detail!=null||notes;
        boolean top=home&&!fullscreen&&detail==null&&!notes;
        boolean composing=!large && screen.equals("chat") && keyboard;
        visible(toolbar,!fullscreen&&!notes);visible(navbar,!fullscreen&&!notes&&!composing);
        visible(chat.tools,!composing);
        visible(room,top);visible(ar,top);visible(center,top&&state.optBoolean("recenter"));
        visible(full,!fullscreen&&detail==null&&!notes);visible(exit,fullscreen&&!notes);
        visible(back,detail!=null);visible(mic,(home||fullscreen)&&detail==null&&!notes);
        visible(chat.root,!large && screen.equals("chat"));
        visible(settings.view(),!large && screen.equals("profile"));
        visible(reminders.root,!large && screen.equals("reminders"));
        boolean landscape=getResources().getConfiguration().orientation==Configuration.ORIENTATION_LANDSCAPE;
        boolean hidePreview=!large&&landscape;
        visible(stage,!hidePreview);
        if(hidePreview)visible(toolbar,!composing);
        LinearLayout.LayoutParams lp=(LinearLayout.LayoutParams)stage.getLayoutParams();
        lp.weight=large?1:0;lp.height=large?0:ui.dp(composing?94:155);
        lp.leftMargin=lp.rightMargin=(fullscreen||detail!=null||notes)?0:ui.dp(12);
        stage.setLayoutParams(lp);
        visible(offer,!state.optString("offer").isEmpty()&&!fullscreen&&detail==null&&!notes);
        text(heading,detail==null?"Jade":detail);
        heading.setTextSize(detail==null?26:19);
        for(int i=0;i<tabs.length;i++) {
            boolean active=TABS[i].equals(screen);
            tabs[i].setSelected(active);tabs[i].setBackground(ui.ink(active?PALE:PAPER,18));
            tabs[i].setTypeface(active?Typeface.DEFAULT_BOLD:Typeface.DEFAULT);
            if(active && !home && detail==null)text(heading,NAMES[i]);
        }
    }
    @Override public void onConfigurationChanged(Configuration config){super.onConfigurationChanged(config);layout();}
    private void back(){
        if(fullscreen){send("fullscreen","on",false);return;}
        if(detail!=null){navigate("profile");return;}
        if(connected && !screen.equals("home")){navigate("home");return;}
        moveTaskToBack(true);
    }
    @Override public void onBackPressed(){back();}

    ImageButton microphone(boolean big) {
        ImageButton button=ui.icon(R.drawable.i_mic,"Micro",v->{
            if(!permissionToSpeak())return;
            if(state.optBoolean("live"))send("speak","action","tap");
            else send("speak","action",state.optBoolean("pressed")?"release":"press");
        });
        ui.pad(button,big?15:9,big?15:9);
        if(big)button.setElevation(ui.dp(5));
        button.setOnTouchListener(new View.OnTouchListener(){
            private boolean held;
            public boolean onTouch(View v,MotionEvent e){
                if(!held && state.optBoolean("live"))return false;
                switch(e.getActionMasked()){
                    case MotionEvent.ACTION_DOWN:
                        if(!v.isEnabled() || !permissionToSpeak())return true;
                        held=send("speak","action","press");
                        v.setPressed(held);
                        return true;
                    case MotionEvent.ACTION_CANCEL:
                    case MotionEvent.ACTION_UP:
                        if(held)send("speak","action",e.getActionMasked()==MotionEvent.ACTION_UP?"release":"cancel");
                        held=false;v.setPressed(false);return true;
                    default:return true;
                }
            }
        });
        return button;
    }
    private boolean permissionToSpeak(){
        if(has(Manifest.permission.RECORD_AUDIO))return true;
        if(!askingMic && session!=null) {
            askingMic=true;
            boolean live=state.optBoolean("live");
            session.request(new String[]{Manifest.permission.RECORD_AUDIO},()->{
                askingMic=false;
                if(!has(Manifest.permission.RECORD_AUDIO))notice("Autorise le microphone dans les réglages Android.");
                else if(live && state.optBoolean("live") && !state.optBoolean("pressed"))
                    send("speak","action","tap");
                else if(!live)notice("Maintiens le micro pour parler.");
            });
        }
        return false;
    }
    void micState(ImageButton button, JSONObject s){
        String color=s.optString("color");
        boolean active=s.optBoolean("pressed");
        int bg=color.equals("standby")?0xff165a98:color.equals("idle")?0xffb7e3ff:
            (active || color.equals("red"))?RED:WHITE;
        button.setColorFilter(bg==WHITE || bg==0xffb7e3ff?FG:WHITE);
        button.setBackground(ui.ink(bg,45));
        button.setContentDescription(s.optBoolean("live")?(active?"Couper le micro":"Activer le micro"):"Maintenir pour parler");
        enable(button,!s.optBoolean("disabled") || (active && !s.optBoolean("live")));
    }
    private void camera() {
        if(state.optBoolean("ar")){click("ar-lite-toggle");return;}
        session.request(new String[]{Manifest.permission.CAMERA},()->{
            if(has(Manifest.permission.CAMERA))click("ar-lite-toggle");
            else notice("Autorise la caméra pour la réalité augmentée.");
        });
    }
    @Override public void onRequestPermissionsResult(int code,String[] permissions,int[] results){
        super.onRequestPermissionsResult(code,permissions,results);
        if(code==51 && session!=null)session.permissionResult();
    }
    void notifications(boolean on){
        if(!on){Alerts.opt(this,false);settings.notificationStatus();return;}
        Runnable activate=()->{
            if(!Alerts.allowed(this))notice("Autorise les notifications de Jade dans Android.");
            Alerts.opt(this,Alerts.allowed(this));
            settings.notificationStatus();sync(true);
        };
        if(Build.VERSION.SDK_INT>=33)session.request(new String[]{Manifest.permission.POST_NOTIFICATIONS},activate);
        else activate.run();
    }
    private void sync(boolean force){
        if(!connected || !foreground || !Alerts.enabled(this))return;
        long now=SystemClock.elapsedRealtime();
        if(!force && now<nextSync)return;
        if(send("sync"))nextSync=now+60000;
    }
    void forget(){
        Alerts.opt(this,false);DeviceAccess.clear(this);
        dispose();
        CookieManager.getInstance().removeAllCookies(done->{if(!isDestroyed())launch();});
    }
    void pickImage(){files.choose();}
    @Override protected void onActivityResult(int request,int result,Intent intent) {
        super.onActivityResult(request,result,intent);
        if(files!=null)files.result(request,result,intent);
    }
    @Override protected void onNewIntent(Intent intent){
        super.onNewIntent(intent);setIntent(intent);receive(intent);
    }
    private void receive(Intent intent){
        String action=intent.getAction();
        if(WIDGET.equals(action)) {
            String name=intent.getStringExtra("screen");
            if(Arrays.asList(TABS).contains(name))destination=name;
        }else if(Alerts.OPEN.equals(action)){
            String id=intent.getStringExtra("reminder");
            if(Alerts.id(id)){reminder=id;destination="reminders";}
        }else if(Intent.ACTION_SEND.equals(action) && "text/plain".equals(intent.getType())) {
            CharSequence value=intent.getCharSequenceExtra(Intent.EXTRA_TEXT);
            if(value!=null){shared=value.toString();destination="chat";}
        }
        if(connected)deliver();
    }
    private void deliver(){
        if(destination==null)return;
        String next=destination;destination=null;navigate(next);
        if(shared!=null){chat.draft(shared);shared=null;}
        setIntent(new Intent(this,JadeActivity.class));
    }
    private void render(JSONObject s){
        boolean first=!connected;
        boolean redraw=first || !s.optString("offer").equals(state.optString("offer")) ||
            s.optBoolean("recenter")!=state.optBoolean("recenter");
        state=s;connected=true;notes=false;
        if(first){
            access.connected();
            main.removeCallbacks(tick);if(foreground)main.postDelayed(tick,30000);
            sync(true);
        }
        String name=s.optString("view","home");
        if(!name.equals(screen) && Arrays.asList(TABS).contains(name)){
            screen=name;detail=null;redraw=true;
            if(screen.equals("reminders"))reminders.load();
        }
        if(fullscreen!=s.optBoolean("fullscreen")){fullMode(!fullscreen);redraw=true;}
        JSONObject controls=s.optJSONObject("controls");
        if(controls!=null){
            JSONObject selection=controls.optJSONObject("room-selector");
            String label=SettingsPage.selected(selection);
            text(room,(label.isEmpty()?"Décor":label)+" ▾");
            enable(room,selection!=null&&!selection.optBoolean("disabled"));
        }
        enable(ar,s.optBoolean("arReady"));
        ar.setSelected(s.optBoolean("ar"));
        ar.setTextColor(ar.isSelected()?WHITE:GREEN);
        ar.setBackground(ui.ink(ar.isSelected()?GREEN:PALE,16));
        text(offerLabel,s.optString("offer"));
        micState(mic,s);chat.render(s);settings.render(s);
        if(redraw)layout();
        deliver();
    }
    void event(JSONObject data) {
        String message=data.optString("message");
        switch(data.optString("type")){
            case "failure":failed(message);break;
            case "login":
                connected=false;
                access.login(data.optBoolean("device"),data.optBoolean("busy"),data.optString("notice"));
                break;
            case "notebook":notes=true;visible(access.root,false);layout();break;
            case "state":render(data);break;
            case "chat":chat.renderMessages(data.optJSONArray("lines"));break;
            case "sent":chat.sent(data.optString("text"));break;
            case "draft":chat.draft(data.optString("text"));break;
            case "reminderDraft":reminders.add(data.optString("title"),data.optString("due"));break;
            case "reminderSaved":sync(true);break;
            case "reminders":reminders.show(data.optJSONArray("items"));break;
            case "reminderError":reminders.failed(message);break;
            case "schedule":
                Alerts.accept(this,data.optJSONArray("items"));
                for(Map.Entry<String,Long> row:Alerts.outstanding(this).entrySet())
                    send("posted","id",row.getKey(),"due",row.getValue());
                break;
            case "posted":
                if(data.optBoolean("posted")){
                    Alerts.confirm(this,data.optString("id"),data.optLong("due"));
                    if(screen.equals("reminders"))reminders.load();
                }
                break;
            case "saveStart":case "savePart":case "saveEnd":files.save(data);break;
            case "notice":notice(message);break;
            case "external":external(data.optString("url"));break;
        }
    }
    @Override protected void onResume(){
        super.onResume();foreground=true;
        if(session!=null)session.view.onResume();
        if(connected){
            settings.notificationStatus();sync(true);
            main.removeCallbacks(tick);main.postDelayed(tick,30000);
            if(screen.equals("reminders"))reminders.load();
        }
    }
    @Override protected void onStop(){
        foreground=false;main.removeCallbacks(tick);
        if(session!=null){send("pause");session.view.onPause();}
        super.onStop();
    }
    @Override protected void onDestroy(){dispose();super.onDestroy();}
}

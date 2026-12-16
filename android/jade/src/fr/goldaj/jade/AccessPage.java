package fr.goldaj.jade;

import android.graphics.Typeface;
import android.text.InputType;
import android.view.*;
import android.view.inputmethod.EditorInfo;
import android.widget.*;
import fr.goldaj.jade.recette.R;
import static fr.goldaj.jade.Ui.*;

final class AccessPage {
    final JadeActivity a;
    final Ui ui;
    final ScrollView root;
    final LinearLayout methods;
    final TextView label, notice, submit, reconnect, address, description;
    final EditText entry;
    final CheckBox keep;
    private String mode="token", pending="";
    private boolean tried, device;
    AccessPage(JadeActivity context) {
        a=context; ui=a.ui;
        LinearLayout page=ui.col();
        root=ui.scroll(page);
        root.setBackgroundColor(PAPER);
        page.setGravity(Gravity.CENTER);
        ui.pad(page,26,28);
        ImageView icon=new ImageView(a);
        icon.setImageResource(R.drawable.jade);
        page.addView(icon,ui.dp(76),ui.dp(76));
        TextView title=ui.title("Jade",38);title.setGravity(Gravity.CENTER);ui.add(page,title,0);
        description=ui.label("Ton espace privé",16,MUTED);description.setGravity(Gravity.CENTER);
        ui.add(page,description,4);
        label=ui.label("Jeton d’accès",15,FG);label.setTypeface(Typeface.DEFAULT_BOLD);
        ui.add(page,label,28);
        entry=ui.field("Jeton privé de Jade",256);
        entry.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        entry.setSingleLine(true);entry.setImeOptions(EditorInfo.IME_ACTION_DONE);
        entry.setOnEditorActionListener((v,action,key)->{if(action==EditorInfo.IME_ACTION_DONE){submit();return true;}return false;});
        ui.add(page,entry,7);
        keep=new CheckBox(a);
        keep.setText("Rester connecté sur ce téléphone");
        keep.setTextColor(GREEN);keep.setChecked(true);
        ui.add(page,keep,8);
        submit=ui.action("Entrer dans le salon",true,v->submit());
        ui.add(page,submit,10);
        methods=ui.col();
        for(String kind:new String[]{"otp","token","recovery"}) {
            TextView method=ui.action(kind.equals("token")?"Jeton du PC":kind.equals("otp")?"Authenticator":"Code de secours",false,v->select(kind));
            method.setTag(kind);ui.add(methods,method,6);
        }
        ui.add(page,methods,4);
        notice=ui.label("",14,MUTED);notice.setGravity(Gravity.CENTER);
        notice.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        ui.add(page,notice,12);
        reconnect=ui.action("Réessayer",true,v->a.launch());
        ui.add(page,reconnect,10);
        address=ui.action("Adresse du salon",false,v->a.address());
        ui.add(page,address,8);
        waiting("Connexion à Jade…",false);
    }
    private void select(String kind) {
        mode=kind;
        boolean otp="otp".equals(kind), recovery="recovery".equals(kind);
        label.setText(otp?"Code Authenticator":recovery?"Code de secours à usage unique":"Jeton d’accès");
        entry.setHint(otp?"6 chiffres":recovery?"Code de secours":"Jeton privé de Jade");
        entry.setInputType(otp?InputType.TYPE_CLASS_NUMBER:
                InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        entry.setText("");
        entry.setTypeface(Typeface.DEFAULT);
        visible(keep,!recovery);
        for(int i=0;i<methods.getChildCount();i++){
            View button=methods.getChildAt(i);
            visible(button,!kind.equals(button.getTag()));
        }
        notice.setText(recovery?"Ce code révoque les anciens accès. Connexion de secours pendant 30 minutes.":"");
    }
    void waiting(String message,boolean error) {
        visible(root,true); visible(label,false);visible(entry,false);visible(keep,false);
        visible(methods,false);visible(submit,false);visible(reconnect,error);visible(address,error);
        notice.setText(message);
    }
    void login(boolean otp,boolean busy,String message) {
        visible(root,true);visible(reconnect,false);visible(address,!busy);
        visible(label,true);visible(entry,true);visible(submit,true);
        visible(methods,otp&&!busy);
        if(!tried || device!=otp){device=otp;select(otp?"otp":"token");}
        visible(keep,!"recovery".equals(mode));
        enable(entry,!busy);enable(submit,!busy);enable(keep,!busy);
        notice.setText(message);
        if(!busy && !tried) {
            tried=true;
            if(message.isEmpty() && DeviceAccess.prefs(a).contains("ciphertext")){
                DeviceAccess.restore(a,saved->a.runOnUiThread(()->{
                    if(!saved.isEmpty() && root.isShown() && !entry.hasFocus() && entry.length()==0
                            && submit.isEnabled() && notice.length()==0){
                        select("token");entry.setText(saved);submit();
                    }
                }));
            }
        }
        if(!busy&&!message.isEmpty())pending="";
    }
    private void submit() {
        if(!submit.isEnabled())return;
        String s=entry.getText().toString().trim();
        boolean token=mode.equals("token");
        if((token && s.length()<32) || (mode.equals("otp") && !s.matches("[0-9]{6}"))
            || (mode.equals("recovery")&&!s.replaceAll("[- ]","").matches("[A-Fa-f0-9]{32}"))){
            notice.setText("Vérifie le format de ton code ou du jeton.");return;
        }
        pending=token && keep.isChecked()?s:"";
        if (!keep.isChecked() || !token) DeviceAccess.clear(a);
        a.keyboardOff();
        a.send("login","kind",mode,"value",s,"keep",keep.isChecked());
        entry.setText("");enable(submit,false);
    }
    void connected() {
        if(!pending.isEmpty()) {
            DeviceAccess.remember(a,pending,ok->a.runOnUiThread(()->{
                if(!root.isAttachedToWindow())return;
                if(!ok)a.notice("Connexion temporaire. Enregistrement impossible.");
                else if(Alerts.enabled(a))Alerts.opt(a,true);
            }));
        }
        pending="";entry.setText("");visible(root,false);
    }
}

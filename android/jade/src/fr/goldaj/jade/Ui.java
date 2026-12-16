package fr.goldaj.jade;

import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.text.InputFilter;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import org.json.*;

final class Ui {
    static final int PAPER=0xfffafaf5, WHITE=Color.WHITE, FG=0xff183c2b, GREEN=0xff295b43,
        PALE=0xffe6f0e2, MUTED=0xff536c5f, LINE=0xffdae5d9, RED=0xffb03247;
    static final int MATCH=-1, WRAP=-2;
    final JadeActivity a;
    Ui(JadeActivity a){ this.a=a; }
    int dp(int size){return Math.round(size*a.getResources().getDisplayMetrics().density);}
    void pad(View view,int x,int y){view.setPadding(dp(x),dp(y),dp(x),dp(y));}
    static JSONObject data(Object... pairs) {
        JSONObject out=new JSONObject();
        try { for(int i=0;i<pairs.length;i+=2) out.put((String)pairs[i],pairs[i+1]); }
        catch(JSONException e){throw new IllegalArgumentException(e);}
        return out;
    }
    static void visible(View v,boolean yes){
        int next=yes?View.VISIBLE:View.GONE;
        if(v.getVisibility()!=next)v.setVisibility(next);
    }
    static void text(TextView view,String s){ if(!s.contentEquals(view.getText()))view.setText(s); }
    static void hint(TextView v,String s){text(v,s);visible(v,!s.isEmpty());}
    static void enable(View v,boolean enabled){v.setEnabled(enabled);v.setAlpha(enabled?1f:.46f);}
    LinearLayout col(){ LinearLayout l=new LinearLayout(a); l.setOrientation(LinearLayout.VERTICAL);return l; }
    LinearLayout row(){LinearLayout l=new LinearLayout(a);l.setGravity(Gravity.CENTER_VERTICAL);return l;}
    LinearLayout.LayoutParams lp(int w,int h){return new LinearLayout.LayoutParams(w,h);}
    void add(LinearLayout col,View view,int top){
        LinearLayout.LayoutParams params=lp(MATCH,WRAP);
        params.topMargin=dp(top);
        col.addView(view,params);
    }
    void weighted(LinearLayout row, View v){
        boolean vertical=row.getOrientation()==LinearLayout.VERTICAL;
        row.addView(v,new LinearLayout.LayoutParams(vertical?MATCH:0,vertical?0:WRAP,1));
    }
    ScrollView scroll(LinearLayout inner) {
        ScrollView s=new ScrollView(a);s.setVerticalScrollBarEnabled(false);
        s.setFillViewport(true);s.addView(inner,MATCH,WRAP);return s;
    }
    GradientDrawable shape(int color,int r){
        GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(dp(r));return g;
    }
    GradientDrawable edge(int color,int r) {
        GradientDrawable g=shape(color,r);g.setStroke(dp(1),LINE);return g;
    }
    RippleDrawable ink(int bg,int r){
        return new RippleDrawable(ColorStateList.valueOf(0x30245741),shape(bg,r),shape(WHITE,r));
    }
    TextView label(String name,int size,int color){
        TextView t=new TextView(a);t.setText(name);t.setTextColor(color);t.setTextSize(size);
        t.setLineSpacing(0,1.08f);return t;
    }
    TextView title(String name,int size){
        TextView t=label(name,size,FG);t.setTypeface(Typeface.SERIF,Typeface.BOLD);return t;
    }
    TextView action(String label, boolean primary,View.OnClickListener click){
        TextView t=label(label,15,primary?WHITE:GREEN);t.setGravity(Gravity.CENTER);
        t.setTypeface(Typeface.DEFAULT_BOLD);t.setMinHeight(dp(46));pad(t,10,8);
        t.setBackground(ink(primary?GREEN:PALE,16));t.setOnClickListener(click);t.setFocusable(true);
        return t;
    }
    ImageButton icon(int id,String name,View.OnClickListener click) {
        ImageButton b=new ImageButton(a);b.setImageResource(id);b.setContentDescription(name);
        b.setMinimumWidth(dp(46));b.setMinimumHeight(dp(46));pad(b,10,10);
        b.setScaleType(ImageView.ScaleType.FIT_CENTER);b.setBackground(ink(PAPER,16));b.setOnClickListener(click);
        return b;
    }
    EditText field(String hint,int max) {
        EditText e=new EditText(a);e.setHint(hint);e.setTextColor(FG);e.setHintTextColor(MUTED);
        e.setTextSize(16);e.setBackground(edge(WHITE,16));e.setMinHeight(dp(48));pad(e,14,10);
        e.setFilters(new InputFilter[]{new InputFilter.LengthFilter(max)});
        e.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        e.setSaveEnabled(false); return e;
    }
    void gap(LinearLayout l,int value){l.addView(new Space(a),dp(value),dp(value));}
    LinearLayout card(LinearLayout parent){
        LinearLayout c=col();c.setBackground(edge(WHITE,19));pad(c,6,6);add(parent,c,10);return c;
    }
    void line(LinearLayout l){
        View v=new View(a);v.setBackgroundColor(LINE);l.addView(v,MATCH,dp(1));
    }
    void section(LinearLayout l,String text) {
        TextView heading=label(text,14,GREEN);heading.setTypeface(Typeface.DEFAULT_BOLD);
        pad(heading,4,0); add(l,heading,18);
    }
}

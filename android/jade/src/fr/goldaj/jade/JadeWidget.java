package fr.goldaj.jade;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.content.Intent;
import android.widget.RemoteViews;

import fr.goldaj.jade.recette.R;

public final class JadeWidget extends AppWidgetProvider {
    @Override public void onUpdate(Context context, AppWidgetManager manager, int[] ids) {
        RemoteViews views = new RemoteViews(context.getPackageName(), R.layout.shortcuts);
        attach(context, views, R.id.icon, "home");
        attach(context, views, R.id.home, "home");
        attach(context, views, R.id.chat, "chat");
        attach(context, views, R.id.reminders, "reminders");
        manager.updateAppWidget(ids, views);
    }

    private static void attach(Context context, RemoteViews views, int id, String target) {
        Intent intent = new Intent(context, JadeActivity.class);
        intent.setAction(JadeActivity.WIDGET).putExtra("screen", target);
        views.setOnClickPendingIntent(id, PendingIntent.getActivity(context, id, intent,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));
    }
}

package nl.dijkman.plafondled;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** 29.67: the phone has started (and was unlocked once): the house server starts by itself, when the user ticked that box. */
public class BootReceiver extends BroadcastReceiver {
    @Override public void onReceive(Context c, Intent i) {
        String a = i == null ? null : i.getAction();
        if (!Intent.ACTION_BOOT_COMPLETED.equals(a) && !"android.intent.action.QUICKBOOT_POWERON".equals(a)) return;
        if (HouseServer.auto(c)) HouseService.again(c);
    }
}

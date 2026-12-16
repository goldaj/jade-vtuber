package fr.goldaj.jade;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;

/** Optional sign-in on this device. The APK never contains an access credential. */
final class DeviceAccess {
    // Android Keystore can cross processes. Keep unlock, save and logout ordered off the UI thread.
    private static final java.util.concurrent.Executor WORKER=java.util.concurrent.Executors.newSingleThreadExecutor(
        r->new Thread(r,"jade-device-access"));
    static void restore(Context c,java.util.function.Consumer<String> reply) {
        Context app=c.getApplicationContext();
        WORKER.execute(()->reply.accept(load(app)));
    }
    static void remember(Context c,String value,java.util.function.Consumer<Boolean> reply) {
        Context app=c.getApplicationContext();
        String address=base(c);
        WORKER.execute(()->reply.accept(address.equals(base(app)) && save(app,value,address)));
    }
    private static final String ALIAS="jade.salon.v1";
    static SharedPreferences prefs(Context c){return c.getSharedPreferences("salon",Context.MODE_PRIVATE);}
    static String base(Context c){
        return Destination.origin(prefs(c).getString("origin",Installation.SALON));
    }
    static void clear(Context c) {
        Context app=c.getApplicationContext();
        WORKER.execute(()->erase(app));
    }
    private static void erase(Context c) {
        prefs(c).edit().remove("ciphertext").apply();
        try {
            KeyStore keys=KeyStore.getInstance("AndroidKeyStore");
            keys.load(null); keys.deleteEntry(ALIAS);
        } catch(Exception ignored) {}
    }
    private static boolean save(Context c, String value, String address) {
        try {
            KeyGenerator generator=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");
            generator.init(new KeyGenParameterSpec.Builder(ALIAS,
                    KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
            Cipher aes=Cipher.getInstance("AES/GCM/NoPadding");
            aes.init(Cipher.ENCRYPT_MODE,generator.generateKey());
            aes.updateAAD(address.getBytes(StandardCharsets.UTF_8));
            byte[] result=aes.doFinal(value.getBytes(StandardCharsets.UTF_8));
            prefs(c).edit().putString("ciphertext",Base64.encodeToString(aes.getIV(),Base64.NO_WRAP)
                    +"."+Base64.encodeToString(result,Base64.NO_WRAP)).apply();
            return true;
        }catch(Exception e){erase(c);return false;}
    }
    static String load(Context c) {
        String stored=prefs(c).getString("ciphertext","");
        if(stored.isEmpty())return "";
        try {
            String[] parts=stored.split("\\.");
            KeyStore keys=KeyStore.getInstance("AndroidKeyStore");
            keys.load(null);
            Cipher aes=Cipher.getInstance("AES/GCM/NoPadding");
            aes.init(Cipher.DECRYPT_MODE,keys.getKey(ALIAS,null),
                    new GCMParameterSpec(128,Base64.decode(parts[0],Base64.NO_WRAP)));
            aes.updateAAD(base(c).getBytes(StandardCharsets.UTF_8));
            return new String(aes.doFinal(Base64.decode(parts[1],Base64.NO_WRAP)),StandardCharsets.UTF_8);
        }catch(Exception e){return "";}
    }
}

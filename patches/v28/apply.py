from pathlib import Path
p=Path('app/src/main/java/com/sunny/car/MainActivity.java')
s=p.read_text(encoding='utf-8')
start=s.index('            public void onSurfaceCreated(GL10 g, EGLConfig c) {')
end=s.index('            public void onSurfaceChanged',start)
new='''            public void onSurfaceCreated(GL10 g, EGLConfig c) {
                // Rebuild GPU resources on the GL thread if Android discarded EGL while backgrounded.
                boolean rebuildWorld = glBuilt && gameStarted;
                glBuilt = true; loadSky(); nCarModel(sp.getInt("car_model", 0)); nInitLobby(getAssets());
                if (rebuildWorld) {
                    nRally(sp.getBoolean("road_rally", false)); nDense(sp.getBoolean("road_dense", false));
                    nShore(sp.getBoolean("nat_shore", false)); nSnowIsle(sp.getBoolean("isle_snow", true));
                    nSkip(skipMask); nPreMap(sp.getInt("map_idx", 0)); nInit(getAssets());
                    nCarModel(sp.getInt("car_model", 0)); nCarColor(sp.getInt("car_color", 0xE8E9EC)); nMap(sp.getInt("map_idx", 0));
                    if (lan != null && lan.inRoom()) nNetSpawn(lan.mySlot + 1);
                    nPause(settingsLayer != null ? 1 : 0);
                }
            }
'''
s=s[:start]+new+s[end:]
old='        gameStarted = true; engine.am = getAssets(); engine.start();'
assert s.count(old)==1
s=s.replace(old,old+'\n        try { android.content.Intent keep = new android.content.Intent(this, GameKeepAliveService.class); if (android.os.Build.VERSION.SDK_INT >= 26) startForegroundService(keep); else startService(keep); } catch (Throwable ignored) { }',1)
old='''    @Override protected void onDestroy() { goOffline(); engine.stop(); loadH.removeCallbacksAndMessages(null); super.onDestroy(); if (isFinishing()) android.os.Process.killProcess(android.os.Process.myPid()); }
    @Override protected void onResume() { super.onResume(); if (gl != null) gl.onResume(); if (gameStarted) { engine.am = getAssets(); engine.start(); } }'''
new='''    @Override protected void onDestroy() {
        if (isFinishing()) { try { stopService(new android.content.Intent(this, GameKeepAliveService.class)); } catch (Throwable ignored) { } goOffline(); }
        engine.stop(); loadH.removeCallbacksAndMessages(null); super.onDestroy();
    }
    @Override protected void onResume() { super.onResume(); if (gl != null) gl.onResume(); if (gameStarted) { engine.am = getAssets(); engine.start(); } }'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s,encoding='utf-8')
m=Path('app/src/main/AndroidManifest.xml'); ms=m.read_text(encoding='utf-8')
ms=ms.replace('<uses-permission android:name="android.permission.WAKE_LOCK"/>','<uses-permission android:name="android.permission.WAKE_LOCK"/>\n    <uses-permission android:name="android.permission.FOREGROUND_SERVICE"/>\n    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_DATA_SYNC"/>')
needle='        <activity android:name=".MainActivity"'; assert ms.count(needle)==1
ms=ms.replace(needle,'        <service android:name=".GameKeepAliveService" android:exported="false" android:stopWithTask="false" android:foregroundServiceType="dataSync" />\n'+needle,1); m.write_text(ms,encoding='utf-8')
Path('app/src/main/java/com/sunny/car/GameKeepAliveService.java').write_text('''package com.sunny.car;
import android.app.*; import android.content.*; import android.os.*;
public final class GameKeepAliveService extends Service {
 private static final String CHANNEL="game_session"; private PowerManager.WakeLock wakeLock;
 @Override public void onCreate(){ super.onCreate();
  if(Build.VERSION.SDK_INT>=26){ NotificationChannel c=new NotificationChannel(CHANNEL,"Game session",NotificationManager.IMPORTANCE_LOW); NotificationManager nm=getSystemService(NotificationManager.class); if(nm!=null)nm.createNotificationChannel(c); }
  Intent open=getPackageManager().getLaunchIntentForPackage(getPackageName()); PendingIntent pi=open==null?null:PendingIntent.getActivity(this,0,open,PendingIntent.FLAG_UPDATE_CURRENT|(Build.VERSION.SDK_INT>=23?PendingIntent.FLAG_IMMUTABLE:0));
  Notification.Builder b=Build.VERSION.SDK_INT>=26?new Notification.Builder(this,CHANNEL):new Notification.Builder(this); b.setSmallIcon(android.R.drawable.ic_media_play).setContentTitle("Horizon Drift is active").setContentText("Game session stays connected in the background").setOngoing(true); if(pi!=null)b.setContentIntent(pi); startForeground(2801,b.build());
  try{PowerManager pm=(PowerManager)getSystemService(POWER_SERVICE);if(pm!=null){wakeLock=pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK,"HorizonDrift:GameSession");wakeLock.setReferenceCounted(false);wakeLock.acquire();}}catch(Throwable ignored){}
 }
 @Override public int onStartCommand(Intent i,int f,int id){return START_STICKY;}
 @Override public void onDestroy(){if(wakeLock!=null&&wakeLock.isHeld())try{wakeLock.release();}catch(Throwable ignored){}super.onDestroy();}
 @Override public IBinder onBind(Intent i){return null;}
}
''',encoding='utf-8')
g=Path('app/build.gradle'); gs=g.read_text(encoding='utf-8').replace('versionCode 133 + runNo','versionCode 10000 + runNo').replace('versionCode 142 + runNo','versionCode 10000 + runNo').replace('versionName "1.36.${runNo}"','versionName "1.37.${runNo}"'); g.write_text(gs,encoding='utf-8')
# Match the Android application ID registered in Firebase.
build_file = Path('app/build.gradle')
build_text = build_file.read_text(encoding='utf-8')
lines = build_text.splitlines()
found = False
for index, line in enumerate(lines):
    if line.lstrip().startswith('applicationId '):
        indent = line[:len(line) - len(line.lstrip())]
        lines[index] = indent + 'applicationId "com.horizon.drift"'
        found = True
if not found:
    raise SystemExit('Could not set Firebase applicationId: applicationId declaration not found')
build_file.write_text('\n'.join(lines) + '\n', encoding='utf-8')

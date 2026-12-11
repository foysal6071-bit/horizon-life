from pathlib import Path
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/sunny/car/MainActivity.java"
cpp = root / "app/src/main/cpp/native-lib.cpp"

s = java.read_text(encoding="utf-8")
decl = "    static native void nPause(int on);                                     // settings open = game paused\n"
if decl not in s:
    raise SystemExit("Missing nPause declaration")
if "static native void nResumeClock();" not in s:
    s = s.replace(decl, decl + "    static native void nResumeClock();                                     // reset native frame clock after Android background pause\n", 1)

old = """    @Override protected void onPause() { engine.stop(); super.onPause(); if (gl != null) gl.onPause(); }
    @Override protected void onStop() { engine.stop(); super.onStop(); }
    @Override protected void onDestroy() { goOffline(); engine.stop(); loadH.removeCallbacksAndMessages(null); super.onDestroy(); if (isFinishing()) android.os.Process.killProcess(android.os.Process.myPid()); }
    @Override protected void onResume() { super.onResume(); if (gl != null) gl.onResume(); if (gameStarted) { engine.am = getAssets(); engine.start(); } }"""
new = """    @Override protected void onPause() {
        // Clear stale controls and pause native simulation before Android suspends the GL thread.
        mask = 0; kmask = 0; pedT = pedB = -1;
        try { nInput(0); nPause(1); nWheelUp(); nCamRelease(); } catch (Throwable ignored) { }
        engine.stop();
        super.onPause();
        if (gl != null) gl.onPause();
    }
    @Override protected void onStop() { engine.stop(); super.onStop(); }
    @Override protected void onDestroy() { try { nInput(0); nPause(1); } catch (Throwable ignored) { } goOffline(); engine.stop(); loadH.removeCallbacksAndMessages(null); super.onDestroy(); if (isFinishing()) android.os.Process.killProcess(android.os.Process.myPid()); }
    @Override protected void onResume() {
        super.onResume();
        if (gl != null) {
            gl.onResume();
            // Reset the native clock on the GL thread before rendering resumes.
            gl.queueEvent(new Runnable() { public void run() { nResumeClock(); nPause(settingsLayer != null ? 1 : 0); } });
        }
        if (gameStarted) { engine.am = getAssets(); engine.start(); }
    }"""
if old not in s:
    raise SystemExit("Missing MainActivity lifecycle block")
s = s.replace(old, new, 1)
java.write_text(s, encoding="utf-8")

c = cpp.read_text(encoding="utf-8")
pause = "JNIEXPORT void JNICALL Java_com_sunny_car_MainActivity_nPause(JNIEnv*, jclass, jint on){ gPaused = on != 0; }"
if pause not in c:
    raise SystemExit("Missing native nPause JNI")
if "Java_com_sunny_car_MainActivity_nResumeClock" not in c:
    c = c.replace(pause, pause + "\nJNIEXPORT void JNICALL Java_com_sunny_car_MainActivity_nResumeClock(JNIEnv*, jclass){ gLast = chrono::steady_clock::now(); }", 1)

dt_old = "const double dtReal = min(max(chrono::duration<double>(now - gLast).count(), 0.0), 1.0); gLast = now;"
dt_new = "const double dtReal = min(max(chrono::duration<double>(now - gLast).count(), 0.0), 0.1); gLast = now;"
if dt_old not in c:
    raise SystemExit("Missing native dt clamp")
c = c.replace(dt_old, dt_new, 1)

sub_old = "const int nSubWant = (int)ceil(dtReal / (1.0 / 60.0) - 1e-9), nSub = gPaused ? 0 : min(60, max(1, nSubWant));"
sub_new = "const int nSubWant = (int)ceil(dtReal / (1.0 / 60.0) - 1e-9), nSub = gPaused ? 0 : min(6, max(1, nSubWant));"
if sub_old not in c:
    raise SystemExit("Missing native substep clamp")
c = c.replace(sub_old, sub_new, 1)
cpp.write_text(c, encoding="utf-8")
print("Android lifecycle and native resume patch applied")

# Trigger rebuild with the lifecycle fix enabled.

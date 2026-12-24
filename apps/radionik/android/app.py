"""RadioNik native code: Activity + WebView bridge + foreground media Service."""
import os
from dexasm import Cls, Method, build
VERSION = os.environ.get("RN_VERSION", "1.0"); _M, _m = map(int, VERSION.split(".")); VCODE = 100 + _M * 100 + _m

PK = "Lhr/radionik/app/"
MAIN, SVC, CB, BRG, NZ = PK + "Main;", PK + "Svc;", PK + "Cb;", PK + "Bridge;", PK + "Noisy;"
STR, OBJ, CS = "Ljava/lang/String;", "Ljava/lang/Object;", "Ljava/lang/CharSequence;"
CTX, INT, ACT, SERV = "Landroid/content/Context;", "Landroid/content/Intent;", "Landroid/app/Activity;", "Landroid/app/Service;"
WV, WS = "Landroid/webkit/WebView;", "Landroid/webkit/WebSettings;"
MP, AM = "Landroid/media/MediaPlayer;", "Landroid/media/AudioManager;"
MS, MSCB, TOK = "Landroid/media/session/MediaSession;", "Landroid/media/session/MediaSession$Callback;", "Landroid/media/session/MediaSession$Token;"
PS, PSB = "Landroid/media/session/PlaybackState;", "Landroid/media/session/PlaybackState$Builder;"
MM, MMB = "Landroid/media/MediaMetadata;", "Landroid/media/MediaMetadata$Builder;"
N, NB, NMS, NST = "Landroid/app/Notification;", "Landroid/app/Notification$Builder;", "Landroid/app/Notification$MediaStyle;", "Landroid/app/Notification$Style;"
NM, NC, PI = "Landroid/app/NotificationManager;", "Landroid/app/NotificationChannel;", "Landroid/app/PendingIntent;"
WM, WL = "Landroid/net/wifi/WifiManager;", "Landroid/net/wifi/WifiManager$WifiLock;"
BR, IF, SB = "Landroid/content/BroadcastReceiver;", "Landroid/content/IntentFilter;", "Ljava/lang/StringBuilder;"
JSI = "Landroid/webkit/JavascriptInterface;"
OPL, OEL, AFL = "Landroid/media/MediaPlayer$OnPreparedListener;", "Landroid/media/MediaPlayer$OnErrorListener;", "Landroid/media/AudioManager$OnAudioFocusChangeListener;"
PUB, CTOR = 0x1, 0x10001
R_ICON, R_NOTE, R_PREV, R_PLAY, R_PAUSE, R_NEXT, R_CLOSE = (0x7f010000 + i for i in range(7))
IMM_UPD = 0x0C000000  # FLAG_IMMUTABLE | FLAG_UPDATE_CURRENT

def iv(c, n, d, regs, op="invoke-virtual"): return (op, regs, (c, n, d))
def F(c, n, t): return (c, n, t)
def ctor_super(sup, extra=()):
    return [iv(sup, "<init>", "()V", [0], "invoke-direct")] + list(extra) + [("return-void",)]

# Svc fields
f_inst = F(SVC, "inst", SVC); f_mp = F(SVC, "mp", MP); f_names = F(SVC, "names", "[" + STR); f_urls = F(SVC, "urls", "[" + STR)
f_idx = F(SVC, "idx", "I"); f_code = F(SVC, "code", "I"); f_fg = F(SVC, "fg", "Z"); f_res = F(SVC, "resume", "Z")
f_ses = F(SVC, "session", MS); f_nm = F(SVC, "nm", NM); f_am = F(SVC, "am", AM); f_nz = F(SVC, "noisy", NZ); f_wl = F(SVC, "wl", WL)
f_quiet = F(SVC, "quiet", "Z"); f_bt = F(SVC, "bt", "Z"); f_rng = F(SVC, "rng", "Z"); f_prr = F(SVC, "prevRinger", "I");
TICK, HND, PWL = PK + "Tick;", "Landroid/os/Handler;", "Landroid/os/PowerManager$WakeLock;"
OCL = "Landroid/media/MediaPlayer$OnCompletionListener;"
f_want = F(SVC, "want", "Z"); f_stuck = F(SVC, "stuck", "I"); f_fails = F(SVC, "fails", "I")
f_hnd = F(SVC, "hnd", HND); f_tk = F(SVC, "tk", TICK); f_pwl = F(SVC, "pwl", PWL); f_ts = F(TICK, "s", SVC); f_vol = F(SVC, "vol", "F"); f_dnd = F(SVC, "dnd", "Z"); f_prev = F(SVC, "prevFilter", "I")
NPOL = "Landroid/app/NotificationManager$Policy;"; f_stream = F(SVC, "stream", "I");
DEV, ADC, ADI = PK + "Dev;", "Landroid/media/AudioDeviceCallback;", "Landroid/media/AudioDeviceInfo;"; f_dev = F(SVC, "dev", DEV); f_ds = F(DEV, "s", SVC); f_ppol = F(SVC, "prevPolicy", NPOL)
f_web = F(MAIN, "web", WV)
def call(n, d="()V", regs=None): return iv(SVC, n, d, regs)

# ------------------------------------------------------------------ Main
main = Cls(MAIN, ACT); main.sfields = [("web", WV)]
L = 4; p0, p1 = L, L + 1
main.methods = [
    Method(MAIN, "<init>", "()V", CTOR, 1, ctor_super(ACT)),
    Method(MAIN, "onCreate", "(Landroid/os/Bundle;)V", PUB, L + 2, [
        iv(ACT, "onCreate", "(Landroid/os/Bundle;)V", [p0, p1], "invoke-super"),
        ("const/4", 2, 1), iv(ACT, "requestWindowFeature", "(I)Z", [p0, 2]),
        iv(ACT, "getWindow", "()Landroid/view/Window;", [p0]), ("move-result-object", 1),
        ("const", 3, 0xff16120f - (1 << 32)),
        iv("Landroid/view/Window;", "setStatusBarColor", "(I)V", [1, 3]),
        iv("Landroid/view/Window;", "setNavigationBarColor", "(I)V", [1, 3]),
        ("new-instance", 0, WV), iv(WV, "<init>", "(" + CTX + ")V", [0, p0], "invoke-direct"),
        iv(WV, "getSettings", "()" + WS, [0]), ("move-result-object", 1),
        iv(WS, "setJavaScriptEnabled", "(Z)V", [1, 2]), iv(WS, "setDomStorageEnabled", "(Z)V", [1, 2]),
        ("const/4", 2, 0), iv(WS, "setMediaPlaybackRequiresUserGesture", "(Z)V", [1, 2]),
        ("new-instance", 1, BRG), iv(BRG, "<init>", "(" + MAIN + ")V", [1, p0], "invoke-direct"),
        ("const-string", 2, "RN"), iv(WV, "addJavascriptInterface", "(" + OBJ + STR + ")V", [0, 1, 2]),
        ("sput-object", 0, f_web),
        ("const-string", 1, "file:///android_asset/index.html"), iv(WV, "loadUrl", "(" + STR + ")V", [0, 1]),
        iv(ACT, "setContentView", "(Landroid/view/View;)V", [p0, 0]),
        ("const/4", 2, 3), iv(ACT, "setVolumeControlStream", "(I)V", [p0, 2]),
        ("return-void",)]),
    Method(MAIN, "onNewIntent", "(" + INT + ")V", PUB, 3 + 2, [
        iv(ACT, "onNewIntent", "(" + INT + ")V", [3, 4], "invoke-super"),
        ("const-string", 0, "android.content.pm.extra.STATUS"), ("const/16", 1, -999),
        iv(INT, "getIntExtra", "(" + STR + "I)I", [4, 0, 1]), ("move-result", 0),
        ("const/4", 1, -1), ("if-ne", 0, 1, "np"),
        ("const-string", 1, "android.intent.extra.INTENT"),
        iv(INT, "getParcelableExtra", "(" + STR + ")Landroid/os/Parcelable;", [4, 1]), ("move-result-object", 1),
        ("check-cast", 1, INT), ("if-eqz", 1, "r"),
        (":", "ts"), iv(ACT, "startActivity", "(" + INT + ")V", [3, 1]), (":", "te"),
        (":", "r"), ("return-void",),
        (":", "np"), ("const/16", 1, -999), ("if-eq", 0, 1, "r"), ("if-eqz", 0, "r"),
        ("sget-object", 1, f_web), ("if-eqz", 1, "r"),
        ("new-instance", 2, SB), iv(SB, "<init>", "()V", [2], "invoke-direct"),
        ("const-string", 3, "window.rnUpd&&rnUpd("), iv(SB, "append", "(" + STR + ")" + SB, [2, 3]),
        iv(SB, "append", "(I)" + SB, [2, 0]),
        ("const-string", 3, ")"), iv(SB, "append", "(" + STR + ")" + SB, [2, 3]),
        iv(SB, "toString", "()" + STR, [2]), ("move-result-object", 2),
        ("const/4", 3, 0), iv(WV, "evaluateJavascript", "(" + STR + "Landroid/webkit/ValueCallback;)V", [1, 2, 3]),
        ("return-void",),
        (":", "h"), ("return-void",)], tries=[("ts", "te", "h")]),
    Method(MAIN, "onDestroy", "()V", PUB, 2, [
        ("const/4", 0, 0), ("sput-object", 0, f_web),
        iv(ACT, "onDestroy", "()V", [1], "invoke-super"), ("return-void",)]),
    Method(MAIN, "onBackPressed", "()V", PUB, 2, [
        ("const/4", 0, 1), iv(ACT, "moveTaskToBack", "(Z)Z", [1, 0]), ("return-void",)]),
]

# ------------------------------------------------------------------ self-update via PackageInstaller
PKI, PKS, PKP = "Landroid/content/pm/PackageInstaller;", "Landroid/content/pm/PackageInstaller$Session;", "Landroid/content/pm/PackageInstaller$SessionParams;"
OS_, IS_, URL_ = "Ljava/io/OutputStream;", "Ljava/io/InputStream;", "Ljava/net/URL;"
p0, p1 = 7, 8
update_code = [
    ("iget-object", 0, p0, F(PK + "Bridge;", "a", PK + "Main;")),
    (":", "ts"),
    iv(CTX, "getPackageManager", "()Landroid/content/pm/PackageManager;", [0]), ("move-result-object", 1),
    iv("Landroid/content/pm/PackageManager;", "getPackageInstaller", "()" + PKI, [1]), ("move-result-object", 1),
    ("new-instance", 2, PKP), ("const/4", 3, 1), iv(PKP, "<init>", "(I)V", [2, 3], "invoke-direct"),
    iv(PKI, "createSession", "(" + PKP + ")I", [1, 2]), ("move-result", 2),
    iv(PKI, "openSession", "(I)" + PKS, [1, 2]), ("move-result-object", 1),
    ("const-string", 2, "apk"), ("const-wide/16", 3, 0), ("const-wide/16", 5, -1),
    ("invoke-virtual/range", 1, 6, (PKS, "openWrite", "(" + STR + "JJ)" + OS_)), ("move-result-object", 2),
    ("new-instance", 3, URL_), iv(URL_, "<init>", "(" + STR + ")V", [3, p1], "invoke-direct"),
    iv(URL_, "openConnection", "()Ljava/net/URLConnection;", [3]), ("move-result-object", 3),
    iv("Ljava/net/URLConnection;", "getInputStream", "()" + IS_, [3]), ("move-result-object", 3),
    ("const/high16", 4, 0x10000), ("new-array", 4, 4, "[B"),
    (":", "loop"),
    iv(IS_, "read", "([B)I", [3, 4]), ("move-result", 5), ("if-ltz", 5, "eof"),
    ("const/4", 6, 0), iv(OS_, "write", "([BII)V", [2, 4, 6, 5]), ("goto", "loop"),
    (":", "eof"),
    iv(PKS, "fsync", "(" + OS_ + ")V", [1, 2]), iv(OS_, "close", "()V", [2]), iv(IS_, "close", "()V", [3]),
    ("new-instance", 2, INT), ("const-class", 3, MAIN),
    iv(INT, "<init>", "(" + CTX + "Ljava/lang/Class;)V", [2, 0, 3], "invoke-direct"),
    ("const-string", 3, "hr.radionik.INSTALL"), iv(INT, "setAction", "(" + STR + ")" + INT, [2, 3]),
    ("const/4", 3, 0), ("const/high16", 4, 0x0A000000),
    iv(PI, "getActivity", "(" + CTX + "I" + INT + "I)" + PI, [0, 3, 2, 4], "invoke-static"), ("move-result-object", 2),
    iv(PI, "getIntentSender", "()Landroid/content/IntentSender;", [2]), ("move-result-object", 2),
    iv(PKS, "commit", "(Landroid/content/IntentSender;)V", [1, 2]),
    (":", "te"),
    ("const/4", 0, 1), ("return", 0),
    (":", "h"), ("const/4", 0, 0), ("return", 0)]


SPF, SPE = "Landroid/content/SharedPreferences;", "Landroid/content/SharedPreferences$Editor;"
def prefs(dst, ctx_reg, tmp, tmp2):
    return [("const-string", tmp, "radionik"), ("const/4", tmp2, 0),
            iv(CTX, "getSharedPreferences", "(" + STR + "I)" + SPF, [ctx_reg, tmp, tmp2]), ("move-result-object", dst)]

# ------------------------------------------------------------------ Bridge (called from JS)
f_a = F(BRG, "a", MAIN)
brg = Cls(BRG, OBJ); brg.ifields = [("a", MAIN)]
SEND = "(" + STR + STR + STR + "I)V"
L = 3; p0 = L
brg.methods = [
    Method(BRG, "<init>", "(" + MAIN + ")V", CTOR, 2, ctor_super(OBJ, [("iput-object", 1, 0, f_a)])),
    # send(action, names, urls, idx)
    Method(BRG, "send", SEND, PUB, L + 5, [
        ("new-instance", 0, INT), ("iget-object", 1, p0, f_a), ("const-class", 2, SVC),
        iv(INT, "<init>", "(" + CTX + "Ljava/lang/Class;)V", [0, 1, 2], "invoke-direct"),
        iv(INT, "setAction", "(" + STR + ")" + INT, [0, p0 + 1]),
        ("const-string", 2, "n"), iv(INT, "putExtra", "(" + STR + STR + ")" + INT, [0, 2, p0 + 2]),
        ("const-string", 2, "u"), iv(INT, "putExtra", "(" + STR + STR + ")" + INT, [0, 2, p0 + 3]),
        ("const-string", 2, "i"), iv(INT, "putExtra", "(" + STR + "I)" + INT, [0, 2, p0 + 4]),
        (":", "ts"), iv(CTX, "startService", "(" + INT + ")Landroid/content/ComponentName;", [1, 0]), (":", "te"),
        ("return-void",), (":", "h"), ("return-void",)], tries=[("ts", "te", "h")]),
    Method(BRG, "play", "(" + STR + STR + "I)V", PUB, 2 + 4, [
        ("const-string", 0, "play"), iv(BRG, "send", SEND, [2, 0, 3, 4, 5]), ("return-void",)], annotations=[JSI]),
    Method(BRG, "setList", "(" + STR + STR + "I)V", PUB, 2 + 4, [
        ("sget-object", 0, f_inst), ("if-eqz", 0, "r"),
        ("const-string", 0, "list"), iv(BRG, "send", SEND, [2, 0, 3, 4, 5]), (":", "r"), ("return-void",)], annotations=[JSI]),
    Method(BRG, "cmd", "(" + STR + ")V", PUB, 2 + 2, [
        ("sget-object", 0, f_inst), ("if-eqz", 0, "r"),
        ("const/4", 0, 0), ("const/4", 1, 0), iv(BRG, "send", SEND, [2, 3, 0, 0, 1]), (":", "r"), ("return-void",)], annotations=[JSI]),
    Method(BRG, "setQuiet", "(Z)V", PUB, 4 + 2, [
        ("sput-boolean", 5, f_quiet), ("const/4", 0, 0), ("sput-boolean", 0, f_bt),
        ("iget-object", 0, 4, f_a), ("const/4", 1, 3), ("if-eqz", 5, "vs"), ("const/4", 1, 4), (":", "vs"),
        iv(ACT, "setVolumeControlStream", "(I)V", [0, 1]),
        ("sget-object", 0, f_inst), ("if-eqz", 0, "r"),
        ("const-string", 0, "quiet"), ("const/4", 1, 0), ("const/4", 2, 0),
        iv(BRG, "send", SEND, [4, 0, 1, 1, 2]), (":", "r"), ("return-void",)], annotations=[JSI]),
    Method(BRG, "setMode", "(I)V", PUB, 4 + 2, [
        ("const/4", 0, 0), ("const/4", 1, 0), ("if-eqz", 5, "q0"), ("const/4", 0, 1), (":", "q0"),
        ("sput-boolean", 0, f_quiet),
        ("const/4", 2, 2), ("if-ne", 5, 2, "b0"), ("const/4", 1, 1), (":", "b0"),
        ("sput-boolean", 1, f_bt),
        ("iget-object", 0, 4, f_a), ("const/4", 1, 3), ("const/4", 2, 1), ("if-ne", 5, 2, "vs"), ("const/4", 1, 4), (":", "vs"),
        iv(ACT, "setVolumeControlStream", "(I)V", [0, 1]),
        ("sget-object", 0, f_inst), ("if-eqz", 0, "r"),
        ("const-string", 0, "quiet"), ("const/4", 1, 0), ("const/4", 2, 0),
        iv(BRG, "send", SEND, [4, 0, 1, 1, 2]), (":", "r"), ("return-void",)], annotations=[JSI]),
    Method(BRG, "exit", "()V", PUB, 3 + 1, [  # stop radio + close the app
        ("sget-object", 0, f_inst), ("if-eqz", 0, "f"),
        ("const-string", 0, "stop"), ("const/4", 1, 0), ("const/4", 2, 0), iv(BRG, "send", SEND, [3, 0, 1, 1, 2]),
        (":", "f"), ("iget-object", 0, 3, f_a),
        (":", "ts"), iv(ACT, "finishAndRemoveTask", "()V", [0]), (":", "te"),
        ("return-void",), (":", "h"), ("return-void",)], tries=[("ts", "te", "h")], annotations=[JSI]),
    # station list etc. kept in SharedPreferences: written immediately, survives closing, updates, kills
    Method(BRG, "save", "(" + STR + ")V", PUB, 3 + 2, [
        ("iget-object", 0, 3, f_a), *prefs(0, 0, 1, 2),
        ("invoke-interface", [0], (SPF, "edit", "()" + SPE)), ("move-result-object", 0),
        ("const-string", 1, "state"), ("invoke-interface", [0, 1, 4], (SPE, "putString", "(" + STR + STR + ")" + SPE)),
        ("invoke-interface", [0], (SPE, "commit", "()Z")), ("return-void",)], annotations=[JSI]),
    Method(BRG, "load", "()" + STR, PUB, 3 + 1, [
        ("iget-object", 0, 3, f_a), *prefs(0, 0, 1, 2),
        ("const-string", 1, "state"), ("const-string", 2, ""),
        ("invoke-interface", [0, 1, 2], (SPF, "getString", "(" + STR + STR + ")" + STR)), ("move-result-object", 0),
        ("return-object", 0)], annotations=[JSI]),
    Method(BRG, "setVol", "(F)V", PUB, 2 + 2, [  # volume slider -> radio player
        ("sput", 3, f_vol), ("sget-object", 0, f_inst), ("if-eqz", 0, "r"),
        ("iget-object", 0, 0, f_mp), ("if-eqz", 0, "r"),
        (":", "ts"), iv(MP, "setVolume", "(FF)V", [0, 3, 3]), (":", "te"),
        (":", "r"), ("return-void",), (":", "h"), ("return-void",)], tries=[("ts", "te", "h")], annotations=[JSI]),
    Method(BRG, "dndAccess", "()Z", PUB, 2 + 1, [
        ("iget-object", 0, 2, f_a), ("const-string", 1, "notification"), ("invoke-virtual", [0, 1], (CTX, "getSystemService", "(" + STR + ")" + OBJ)),
        ("move-result-object", 0), ("check-cast", 0, NM),
        iv(NM, "isNotificationPolicyAccessGranted", "()Z", [0]), ("move-result", 0), ("return", 0)], annotations=[JSI]),
    Method(BRG, "openDnd", "()V", PUB, 2 + 1, [
        ("new-instance", 0, INT), ("const-string", 1, "android.settings.NOTIFICATION_POLICY_ACCESS_SETTINGS"),
        iv(INT, "<init>", "(" + STR + ")V", [0, 1], "invoke-direct"),
        ("const/high16", 1, 0x10000000), iv(INT, "addFlags", "(I)" + INT, [0, 1]),
        ("iget-object", 1, 2, f_a),
        (":", "ts"), iv(CTX, "startActivity", "(" + INT + ")V", [1, 0]), (":", "te"),
        ("return-void",), (":", "h"), ("return-void",)], tries=[("ts", "te", "h")], annotations=[JSI]),
    Method(BRG, "ver", "()I", PUB, 2, [("const/16", 0, VCODE), ("return", 0)], annotations=[JSI]),
    Method(BRG, "update", "(" + STR + ")Z", PUB, 7 + 2, update_code, tries=[("ts", "te", "h")], annotations=[JSI]),
    Method(BRG, "state", "()" + STR, PUB, 3 + 1, [
        ("sget-object", 0, f_inst), ("if-eqz", 0, "e"),
        ("new-instance", 1, SB), iv(SB, "<init>", "()V", [1], "invoke-direct"),
        ("iget", 2, 0, f_code), iv(SB, "append", "(I)" + SB, [1, 2]),
        ("const-string", 2, ","), iv(SB, "append", "(" + STR + ")" + SB, [1, 2]),
        ("iget", 2, 0, f_idx), iv(SB, "append", "(I)" + SB, [1, 2]),
        iv(SB, "toString", "()" + STR, [1]), ("move-result-object", 1), ("return-object", 1),
        (":", "e"), ("const-string", 0, ""), ("return-object", 0)], annotations=[JSI]),
]

# ------------------------------------------------------------------ MediaSession callback + noisy receiver
f_cs = F(CB, "s", SVC); f_ns = F(NZ, "s", SVC)
cb = Cls(CB, MSCB); cb.ifields = [("s", SVC)]
def cbm(name, body): return Method(CB, name, "()V", PUB, 3, [("iget-object", 0, 2, f_cs)] + body + [("return-void",)])
cb.methods = [
    Method(CB, "<init>", "(" + SVC + ")V", CTOR, 2, ctor_super(MSCB, [("iput-object", 1, 0, f_cs)])),
    cbm("onPlay", [call("start", regs=[0])]),
    cbm("onPause", [call("pause", regs=[0])]),
    cbm("onStop", [call("pause", regs=[0])]),
    cbm("onSkipToNext", [("const/4", 1, 1), call("step", "(I)V", [0, 1])]),
    cbm("onSkipToPrevious", [("const/4", 1, -1), call("step", "(I)V", [0, 1])]),
]
nz = Cls(NZ, BR); nz.ifields = [("s", SVC)]
nz.methods = [
    Method(NZ, "<init>", "(" + SVC + ")V", CTOR, 2, ctor_super(BR, [("iput-object", 1, 0, f_ns)])),
    Method(NZ, "onReceive", "(" + CTX + INT + ")V", PUB, 4, [
        ("iget-object", 0, 1, f_ns), call("pause", regs=[0]), ("return-void",)]),
]

dev = Cls(DEV, ADC); dev.ifields = [("s", SVC)]
dev.methods = [
    Method(DEV, "<init>", "(" + SVC + ")V", CTOR, 2, ctor_super(ADC, [("iput-object", 1, 0, f_ds)])),
    Method(DEV, "onAudioDevicesAdded", "([" + ADI + ")V", PUB, 3, [("iget-object", 0, 1, f_ds), call("route", regs=[0]), ("return-void",)]),
    Method(DEV, "onAudioDevicesRemoved", "([" + ADI + ")V", PUB, 3, [("iget-object", 0, 1, f_ds), call("route", regs=[0]), ("return-void",)]),
]

tick_cls = Cls(TICK, OBJ, ["Ljava/lang/Runnable;"]); tick_cls.ifields = [("s", SVC)]
tick_cls.methods = [
    Method(TICK, "<init>", "(" + SVC + ")V", CTOR, 2, ctor_super(OBJ, [("iput-object", 1, 0, f_ts)])),
    Method(TICK, "run", "()V", PUB, 2, [("iget-object", 0, 1, f_ts), call("tick", regs=[0]), ("return-void",)]),
]

# ------------------------------------------------------------------ Service
svc = Cls(SVC, SERV, [OPL, OEL, AFL, "Landroid/media/MediaPlayer$OnCompletionListener;"])
svc.sfields = [("inst", SVC), ("quiet", "Z"), ("vol", "F"), ("bt", "Z")]
svc.ifields = [("mp", MP), ("names", "[" + STR), ("urls", "[" + STR), ("idx", "I"), ("code", "I"), ("fg", "Z"),
               ("resume", "Z"), ("session", MS), ("nm", NM), ("am", AM), ("noisy", NZ), ("wl", WL), ("dnd", "Z"), ("prevFilter", "I"), ("prevPolicy", NPOL), ("stream", "I"), ("dev", DEV), ("rng", "Z"), ("prevRinger", "I"), ("want", "Z"), ("stuck", "I"), ("fails", "I"), ("hnd", HND), ("tk", TICK), ("pwl", PWL)]
GSS = (CTX, "getSystemService", "(" + STR + ")" + OBJ)
def eq_branch(action, target_label, reg_str=0, tmp=1, tmp2=2):
    return [("const-string", tmp, action), iv("Ljava/lang/String;", "equals", "(" + OBJ + ")Z", [tmp, reg_str]),
            ("move-result", tmp2), ("if-nez", tmp2, target_label)]

L = 5; p0 = L
on_create = [
    iv(SERV, "onCreate", "()V", [p0], "invoke-super"),
    ("sput-object", p0, f_inst),
    ("const-string", 0, "notification"), ("invoke-virtual", [p0, 0], GSS), ("move-result-object", 0),
    ("check-cast", 0, NM), ("iput-object", 0, p0, f_nm),
    ("new-instance", 1, NC), ("const-string", 2, "radio"), ("const-string", 3, "RadioNik"), ("const/4", 4, 2),
    iv(NC, "<init>", "(" + STR + CS + "I)V", [1, 2, 3, 4], "invoke-direct"),
    iv(NM, "createNotificationChannel", "(" + NC + ")V", [0, 1]),
    ("const-string", 0, "audio"), ("invoke-virtual", [p0, 0], GSS), ("move-result-object", 0),
    ("check-cast", 0, AM), ("iput-object", 0, p0, f_am),
    iv(CTX, "getApplicationContext", "()" + CTX, [p0]), ("move-result-object", 1),
    ("const-string", 0, "wifi"), ("invoke-virtual", [1, 0], GSS), ("move-result-object", 0), ("check-cast", 0, WM),
    ("const/4", 1, 3), ("const-string", 2, "RadioNik"),
    iv(WM, "createWifiLock", "(I" + STR + ")" + WL, [0, 1, 2]), ("move-result-object", 0),
    ("const/4", 1, 0), iv(WL, "setReferenceCounted", "(Z)V", [0, 1]), ("iput-object", 0, p0, f_wl),
    ("new-instance", 0, MS), ("const-string", 1, "RadioNik"),
    iv(MS, "<init>", "(" + CTX + STR + ")V", [0, p0, 1], "invoke-direct"), ("iput-object", 0, p0, f_ses),
    ("new-instance", 1, CB), iv(CB, "<init>", "(" + SVC + ")V", [1, p0], "invoke-direct"),
    iv(MS, "setCallback", "(" + MSCB + ")V", [0, 1]),
    ("const/4", 1, 1), iv(MS, "setActive", "(Z)V", [0, 1]),
    ("new-instance", 0, NZ), iv(NZ, "<init>", "(" + SVC + ")V", [0, p0], "invoke-direct"), ("iput-object", 0, p0, f_nz),
    ("new-instance", 1, IF), ("const-string", 2, "android.media.AUDIO_BECOMING_NOISY"),
    iv(IF, "<init>", "(" + STR + ")V", [1, 2], "invoke-direct"),
    iv(CTX, "registerReceiver", "(" + BR + IF + ")" + INT, [p0, 0, 1]),
    ("new-instance", 0, DEV), iv(DEV, "<init>", "(" + SVC + ")V", [0, p0], "invoke-direct"), ("iput-object", 0, p0, f_dev),
    iv("Landroid/os/Looper;", "getMainLooper", "()Landroid/os/Looper;", [], "invoke-static"), ("move-result-object", 3),
    ("new-instance", 4, HND), iv(HND, "<init>", "(Landroid/os/Looper;)V", [4, 3], "invoke-direct"), ("iput-object", 4, p0, f_hnd),
    ("new-instance", 4, TICK), iv(TICK, "<init>", "(" + SVC + ")V", [4, p0], "invoke-direct"), ("iput-object", 4, p0, f_tk),
    ("const-string", 3, "power"), ("invoke-virtual", [p0, 3], GSS), ("move-result-object", 3), ("check-cast", 3, "Landroid/os/PowerManager;"),
    ("const/4", 4, 1), ("const-string", 2, "RadioNik:radio"),
    iv("Landroid/os/PowerManager;", "newWakeLock", "(I" + STR + ")" + PWL, [3, 4, 2]), ("move-result-object", 3),
    ("const/4", 4, 0), iv(PWL, "setReferenceCounted", "(Z)V", [3, 4]), ("iput-object", 3, p0, f_pwl),
    ("iget-object", 1, p0, f_am), ("const/4", 2, 0),
    iv(AM, "registerAudioDeviceCallback", "(" + ADC + "Landroid/os/Handler;)V", [1, 0, 2]),
    ("return-void",)]

L = 4; p0, p1 = L, L + 1
on_start = [
    ("if-eqz", p1, "done"),
    iv(INT, "getAction", "()" + STR, [p1]), ("move-result-object", 0), ("if-eqz", 0, "done"),
    ("const-string", 1, "n"), iv(INT, "getStringExtra", "(" + STR + ")" + STR, [p1, 1]), ("move-result-object", 1),
    ("if-eqz", 1, "nolist"),
    ("const-string", 2, "\n"), iv(STR, "split", "(" + STR + ")[" + STR, [1, 2]), ("move-result-object", 1),
    ("iput-object", 1, p0, f_names),
    ("const-string", 1, "u"), iv(INT, "getStringExtra", "(" + STR + ")" + STR, [p1, 1]), ("move-result-object", 1),
    ("if-eqz", 1, "nolist"),
    ("const-string", 2, "\n"), iv(STR, "split", "(" + STR + ")[" + STR, [1, 2]), ("move-result-object", 1),
    ("iput-object", 1, p0, f_urls),
    ("const-string", 1, "i"), ("const/4", 2, 0), iv(INT, "getIntExtra", "(" + STR + "I)I", [p1, 1, 2]),
    ("move-result", 1), ("iput", 1, p0, f_idx),
    (":", "nolist"),
    *eq_branch("play", "a_play"), *eq_branch("toggle", "a_toggle"), *eq_branch("pause", "a_pause"),
    *eq_branch("next", "a_next"), *eq_branch("prev", "a_prev"), *eq_branch("stop", "a_stop"),
    *eq_branch("quiet", "a_quiet"),
    ("goto", "done"),
    (":", "a_play"), call("start", regs=[p0]), ("goto", "done"),
    (":", "a_toggle"), call("toggle", regs=[p0]), ("goto", "done"),
    (":", "a_pause"), call("pause", regs=[p0]), ("goto", "done"),
    (":", "a_next"), ("const/4", 1, 1), call("step", "(I)V", [p0, 1]), ("goto", "done"),
    (":", "a_prev"), ("const/4", 1, -1), call("step", "(I)V", [p0, 1]), ("goto", "done"),
    (":", "a_quiet"), call("applyMode", regs=[p0]), call("route", regs=[p0]),
    ("iget", 1, p0, f_code), ("const/4", 2, 1), ("if-eq", 1, 2, "rs"), ("const/4", 2, 2), ("if-ne", 1, 2, "done"),
    (":", "rs"),
    ("const/4", 1, 3), ("sget-boolean", 2, f_quiet), ("if-eqz", 2, "cmp"), ("sget-boolean", 2, f_bt), ("if-nez", 2, "cmp"),
    ("const/4", 1, 4), (":", "cmp"),
    ("iget", 2, p0, f_stream), ("if-eq", 1, 2, "done"),
    call("start", regs=[p0]), ("goto", "done"),
    (":", "a_stop"), call("quit", regs=[p0]),
    (":", "done"), ("const/4", 0, 2), ("return", 0)]

L = 5; p0 = L
start = [
    ("iget-object", 0, p0, f_urls), ("if-eqz", 0, "ret"),
    ("iget", 1, p0, f_idx), ("array-length", 2, 0),
    ("if-ltz", 1, "fix"), ("if-lt", 1, 2, "ok"),
    (":", "fix"), ("const/4", 1, 0), ("iput", 1, p0, f_idx),
    (":", "ok"),
    call("release", regs=[p0]),
    ("iget-object", 2, p0, f_wl), iv(WL, "acquire", "()V", [2]),
    ("const/4", 3, 1), ("iput-boolean", 3, p0, f_want), ("const/4", 3, 0), ("iput", 3, p0, f_stuck),
    ("iget-object", 2, p0, f_pwl), iv(PWL, "acquire", "()V", [2]),
    ("new-instance", 2, MP), iv(MP, "<init>", "()V", [2], "invoke-direct"), ("iput-object", 2, p0, f_mp),
    ("sget-boolean", 3, f_quiet), ("if-eqz", 3, "media"), ("sget-boolean", 3, f_bt), ("if-nez", 3, "media"),
    ("const/4", 3, 4), ("goto", "stype"),
    (":", "media"), ("const/4", 3, 3), (":", "stype"),
    ("iput", 3, p0, f_stream), iv(MP, "setAudioStreamType", "(I)V", [2, 3]),
    call("route", regs=[p0]),
    ("const/4", 3, 1), iv(MP, "setWakeMode", "(" + CTX + "I)V", [2, p0, 3]),
    iv(MP, "setOnPreparedListener", "(" + OPL + ")V", [2, p0]),
    iv(MP, "setOnErrorListener", "(" + OEL + ")V", [2, p0]),
    iv(MP, "setOnCompletionListener", "(" + OCL + ")V", [2, p0]),
    (":", "ts"),
    ("aget-object", 3, 0, 1), iv(MP, "setDataSource", "(" + STR + ")V", [2, 3]),
    iv(MP, "prepareAsync", "()V", [2]),
    (":", "te"),
    ("const/4", 3, 1), call("setCode", "(I)V", [p0, 3]),
    ("const-wide/16", 3, 10000), call("sched", "(J)V", [p0, 3, 4]),
    (":", "ret"), ("return-void",),
    (":", "h"), call("release", regs=[p0]), ("const/4", 3, 4), call("setCode", "(I)V", [p0, 3]),
    ("const-wide/16", 3, 10000), call("sched", "(J)V", [p0, 3, 4]), ("return-void",)]

L = 1; p0 = L
release = [
    ("iget-object", 0, p0, f_mp), ("if-eqz", 0, "r"),
    iv(MP, "release", "()V", [0]), ("const/4", 0, 0), ("iput-object", 0, p0, f_mp),
    (":", "r"), ("iget-object", 0, p0, f_wl), iv(WL, "release", "()V", [0]), ("return-void",)]

toggle = [  # L=2
    ("iget", 0, 2, f_code), ("const/4", 1, 1), ("if-eq", 0, 1, "p"), ("const/4", 1, 2), ("if-eq", 0, 1, "p"),
    call("start", regs=[2]), ("return-void",), (":", "p"), call("pause", regs=[2]), ("return-void",)]
pause = [  # L=1
    call("wantOff", regs=[1]),
    ("iget", 0, 1, f_code), ("if-eqz", 0, "r"), call("release", regs=[1]),
    ("const/4", 0, 3), call("setCode", "(I)V", [1, 0]), (":", "r"), ("return-void",)]
L = 3; p0, p1 = L, L + 1
step = [
    ("iget-object", 0, p0, f_urls), ("if-eqz", 0, "r"), ("array-length", 1, 0),
    ("iget", 2, p0, f_idx), ("add-int", 2, 2, p1), ("add-int", 2, 2, 1), ("rem-int", 2, 2, 1),
    ("iput", 2, p0, f_idx), call("start", regs=[p0]), (":", "r"), ("return-void",)]
quit_ = [  # L=1
    call("wantOff", regs=[1]), call("release", regs=[1]), ("const/4", 0, 0), ("iput", 0, 1, f_code), call("applyMode", regs=[1]), call("push", regs=[1]),
    ("const/4", 0, 1), iv(SERV, "stopForeground", "(Z)V", [1, 0]),
    ("const/4", 0, 0), ("iput-boolean", 0, 1, f_fg),
    iv(SERV, "stopSelf", "()V", [1]), ("return-void",)]
on_prepared = [("const/4", 0, 0), ("iput", 0, 1, f_fails), ("sget", 0, f_vol), iv(MP, "setVolume", "(FF)V", [2, 0, 0]), iv(MP, "start", "()V", [2]), ("const/4", 0, 2), call("setCode", "(I)V", [1, 0]), ("return-void",)]
L = 3; p0 = L
on_error = [  # veza pukla ili stanica prekinula prijenos -> ponovno spajanje (ako korisnik nije sam zaustavio)
    call("release", regs=[p0]),
    ("iget-boolean", 0, p0, f_want), ("if-nez", 0, "w"),
    ("const/4", 0, 4), call("setCode", "(I)V", [p0, 0]), ("const/4", 0, 1), ("return", 0),
    (":", "w"),
    ("iget", 0, p0, f_fails), ("const/4", 1, 1), ("add-int", 0, 0, 1), ("iput", 0, p0, f_fails),
    ("const/4", 1, 2), ("if-ne", 0, 1, "c1"), ("const/4", 0, 4), call("setCode", "(I)V", [p0, 0]), ("goto", "s"),
    (":", "c1"), ("const/4", 0, 1), call("setCode", "(I)V", [p0, 0]),
    (":", "s"), ("const-wide/16", 0, 3000), call("sched", "(J)V", [p0, 0, 1]),
    ("const/4", 0, 1), ("return", 0)]
on_completion = [("const/4", 0, 0), call("onError", "(" + MP + "II)Z", [p0, p0 + 1, 0, 0]), ("return-void",)]
L = 2; p0 = L
sched = [  # (J) ms
    ("iget-object", 0, p0, f_hnd), ("iget-object", 1, p0, f_tk),
    iv(HND, "removeCallbacks", "(Ljava/lang/Runnable;)V", [0, 1]),
    iv(HND, "postDelayed", "(Ljava/lang/Runnable;J)Z", [0, 1, p0 + 1, p0 + 2]), ("return-void",)]
want_off = [
    ("const/4", 0, 0), ("iput-boolean", 0, p0, f_want),
    ("iget-object", 0, p0, f_hnd), ("iget-object", 1, p0, f_tk), iv(HND, "removeCallbacks", "(Ljava/lang/Runnable;)V", [0, 1]),
    ("iget-object", 0, p0, f_pwl), iv(PWL, "release", "()V", [0]), ("return-void",)]
L = 3; p0 = L
tick = [  # svakih 10 s dok radio treba svirati: ako je stao ili zapeo, spoji ponovno
    ("iget-boolean", 0, p0, f_want), ("if-eqz", 0, "r"),
    ("iget-object", 0, p0, f_mp), ("if-eqz", 0, "restart"),
    ("iget", 1, p0, f_code), ("const/4", 2, 2), ("if-ne", 1, 2, "c1"),
    (":", "ts"), iv(MP, "isPlaying", "()Z", [0]), ("move-result", 1), (":", "te"),
    ("if-eqz", 1, "count"), ("const/4", 1, 0), ("iput", 1, p0, f_stuck), ("goto", "again"),
    (":", "c1"), ("const/4", 2, 1), ("if-ne", 1, 2, "again"),
    (":", "count"),
    ("iget", 1, p0, f_stuck), ("const/4", 2, 1), ("add-int", 1, 1, 2), ("iput", 1, p0, f_stuck),
    ("const/4", 2, 3), ("if-lt", 1, 2, "again"),
    (":", "restart"), call("start", regs=[p0]), ("return-void",),
    (":", "again"), ("const-wide/16", 0, 10000), call("sched", "(J)V", [p0, 0, 1]),
    (":", "r"), ("return-void",),
    (":", "h"), ("goto", "restart")]
L = 2; p0, p1 = L, L + 1
focus = [
    ("sget-boolean", 0, f_quiet), ("if-nez", 0, "r"),
    ("if-lez", p1, "loss"),
    ("iget-boolean", 0, p0, f_res), ("if-eqz", 0, "r"),
    ("const/4", 0, 0), ("iput-boolean", 0, p0, f_res), call("start", regs=[p0]),
    (":", "r"), ("return-void",),
    (":", "loss"), ("const/4", 0, -3), ("if-eq", p1, 0, "r"),
    ("iget", 0, p0, f_code), ("const/4", 1, 2), ("if-eq", 0, 1, "was"), ("const/4", 1, 1), ("if-eq", 0, 1, "was"),
    ("return-void",),
    (":", "was"), call("pause", regs=[p0]),
    ("const/4", 0, -2), ("if-ne", p1, 0, "r"), ("const/4", 0, 1), ("iput-boolean", 0, p0, f_res), ("return-void",)]

L = 8; p0, p1 = L, L + 1
set_code = [
    ("iput", p1, p0, f_code),
    ("new-instance", 0, PSB), iv(PSB, "<init>", "()V", [0], "invoke-direct"),
    ("const-wide/16", 1, 0x237), iv(PSB, "setActions", "(J)" + PSB, [0, 1, 2]),
    ("const/4", 3, 2),
    ("const/4", 4, 1), ("if-ne", p1, 4, "c2"), ("const/4", 3, 6), ("goto", "cs"),
    (":", "c2"), ("const/4", 4, 2), ("if-ne", p1, 4, "cs"), ("const/4", 3, 3),
    (":", "cs"),
    ("const-wide/16", 4, -1), ("const/high16", 6, 0x3f800000),
    iv(PSB, "setState", "(IJF)" + PSB, [0, 3, 4, 5, 6]),
    iv(PSB, "build", "()" + PS, [0]), ("move-result-object", 0),
    ("iget-object", 1, p0, f_ses), iv(MS, "setPlaybackState", "(" + PS + ")V", [1, 0]),
    ("new-instance", 0, MMB), iv(MMB, "<init>", "()V", [0], "invoke-direct"),
    ("const-string", 2, "android.media.metadata.TITLE"), call("name", "()" + STR, [p0]), ("move-result-object", 3),
    iv(MMB, "putString", "(" + STR + STR + ")" + MMB, [0, 2, 3]),
    ("const-string", 2, "android.media.metadata.ARTIST"), call("status", "()" + STR, [p0]), ("move-result-object", 3),
    iv(MMB, "putString", "(" + STR + STR + ")" + MMB, [0, 2, 3]),
    iv(MMB, "build", "()" + MM, [0]), ("move-result-object", 0),
    iv(MS, "setMetadata", "(" + MM + ")V", [1, 0]),
    call("notif", "()" + N, [p0]), ("move-result-object", 0),
    ("iget-boolean", 2, p0, f_fg), ("if-nez", 2, "upd"),
    (":", "ts"), ("const/4", 2, 1), iv(SERV, "startForeground", "(I" + N + ")V", [p0, 2, 0]), (":", "te"),
    ("const/4", 2, 1), ("iput-boolean", 2, p0, f_fg), ("goto", "pj"),
    (":", "upd"), ("iget-object", 2, p0, f_nm), ("const/4", 3, 1), iv(NM, "notify", "(I" + N + ")V", [2, 3, 0]),
    (":", "pj"), call("applyMode", regs=[p0]), call("push", regs=[p0]), ("return-void",),
    (":", "h"), ("goto", "pj")]

L = 3; p0 = L
name = [
    ("iget-object", 0, p0, f_names), ("if-eqz", 0, "d"), ("iget", 1, p0, f_idx), ("array-length", 2, 0),
    ("if-ltz", 1, "d"), ("if-ge", 1, 2, "d"), ("aget-object", 0, 0, 1), ("return-object", 0),
    (":", "d"), ("const-string", 0, "RadioNik"), ("return-object", 0)]
status = [("iget", 0, 2, f_code)]
for i, (c, txt) in enumerate([(1, "Spajam se…"), (2, "Uživo"), (3, "Pauzirano"), (4, "Stanica trenutno nije dostupna")]):
    status += [("const/4", 1, c), ("if-ne", 0, 1, f"s{i}"), ("const-string", 1, txt), ("return-object", 1), (":", f"s{i}")]
status += [("const-string", 1, "RadioNik"), ("return-object", 1)]

L = 7; p0 = L
def action(icon, label, act):
    return [("const", 4, icon), ("const-string", 5, label), ("const-string", 6, act),
            call("pi", "(" + STR + ")" + PI, [p0, 6]), ("move-result-object", 6),
            iv(NB, "addAction", "(I" + CS + PI + ")" + NB, [0, 4, 5, 6])]
notif = [
    ("new-instance", 0, NB), ("const-string", 1, "radio"),
    iv(NB, "<init>", "(" + CTX + STR + ")V", [0, p0, 1], "invoke-direct"),
    ("const", 1, R_NOTE), iv(NB, "setSmallIcon", "(I)" + NB, [0, 1]),
    call("name", "()" + STR, [p0]), ("move-result-object", 1), iv(NB, "setContentTitle", "(" + CS + ")" + NB, [0, 1]),
    call("status", "()" + STR, [p0]), ("move-result-object", 1), iv(NB, "setContentText", "(" + CS + ")" + NB, [0, 1]),
    ("const/4", 1, 1), iv(NB, "setVisibility", "(I)" + NB, [0, 1]), iv(NB, "setOngoing", "(Z)" + NB, [0, 1]),
    ("const/4", 1, 0), iv(NB, "setShowWhen", "(Z)" + NB, [0, 1]),
    ("new-instance", 1, INT), ("const-class", 2, MAIN),
    iv(INT, "<init>", "(" + CTX + "Ljava/lang/Class;)V", [1, p0, 2], "invoke-direct"),
    ("const/4", 2, 0), ("const/high16", 3, IMM_UPD),
    iv(PI, "getActivity", "(" + CTX + "I" + INT + "I)" + PI, [p0, 2, 1, 3], "invoke-static"), ("move-result-object", 1),
    iv(NB, "setContentIntent", "(" + PI + ")" + NB, [0, 1]),
    *action(R_PREV, "Prethodna", "prev"),
    ("const", 4, R_PLAY), ("const-string", 5, "Pokreni"),
    ("iget", 1, p0, f_code), ("const/4", 2, 1), ("if-lt", 1, 2, "pp"), ("const/4", 2, 3), ("if-ge", 1, 2, "pp"),
    ("const", 4, R_PAUSE), ("const-string", 5, "Pauza"),
    (":", "pp"), ("const-string", 6, "toggle"), call("pi", "(" + STR + ")" + PI, [p0, 6]), ("move-result-object", 6),
    iv(NB, "addAction", "(I" + CS + PI + ")" + NB, [0, 4, 5, 6]),
    *action(R_NEXT, "Sljedeća", "next"),
    *action(R_CLOSE, "Zatvori", "stop"),
    ("new-instance", 1, NMS), iv(NMS, "<init>", "()V", [1], "invoke-direct"),
    ("iget-object", 2, p0, f_ses), iv(MS, "getSessionToken", "()" + TOK, [2]), ("move-result-object", 2),
    iv(NMS, "setMediaSession", "(" + TOK + ")" + NMS, [1, 2]),
    ("const/4", 2, 3), ("new-array", 2, 2, "[I"),
    ("const/4", 3, 0), ("aput", 3, 2, 3), ("const/4", 3, 1), ("aput", 3, 2, 3), ("const/4", 3, 2), ("aput", 3, 2, 3),
    iv(NMS, "setShowActionsInCompactView", "([I)" + NMS, [1, 2]),
    iv(NB, "setStyle", "(" + NST + ")" + NB, [0, 1]),
    iv(NB, "build", "()" + N, [0]), ("move-result-object", 0), ("return-object", 0)]

L = 3; p0, p1 = L, L + 1
pi_m = [
    ("new-instance", 0, INT), ("const-class", 1, SVC),
    iv(INT, "<init>", "(" + CTX + "Ljava/lang/Class;)V", [0, p0, 1], "invoke-direct"),
    iv(INT, "setAction", "(" + STR + ")" + INT, [0, p1]),
    iv(STR, "hashCode", "()I", [p1]), ("move-result", 1), ("const/high16", 2, IMM_UPD),
    iv(PI, "getService", "(" + CTX + "I" + INT + "I)" + PI, [p0, 1, 0, 2], "invoke-static"),
    ("move-result-object", 0), ("return-object", 0)]

L = 3; p0 = L
push = [
    ("sget-object", 0, f_web), ("if-eqz", 0, "r"),
    ("new-instance", 1, SB), iv(SB, "<init>", "()V", [1], "invoke-direct"),
    ("const-string", 2, "window.rnState&&rnState("), iv(SB, "append", "(" + STR + ")" + SB, [1, 2]),
    ("iget", 2, p0, f_code), iv(SB, "append", "(I)" + SB, [1, 2]),
    ("const-string", 2, ","), iv(SB, "append", "(" + STR + ")" + SB, [1, 2]),
    ("iget", 2, p0, f_idx), iv(SB, "append", "(I)" + SB, [1, 2]),
    ("const-string", 2, ")"), iv(SB, "append", "(" + STR + ")" + SB, [1, 2]),
    iv(SB, "toString", "()" + STR, [1]), ("move-result-object", 1),
    ("const/4", 2, 0), iv(WV, "evaluateJavascript", "(" + STR + "Landroid/webkit/ValueCallback;)V", [0, 1, 2]),
    (":", "r"), ("return-void",)]

on_destroy = [  # L=1
    call("wantOff", regs=[1]), call("unreg", regs=[1]), call("release", regs=[1]),
    ("iget-object", 0, 1, f_ses), iv(MS, "release", "()V", [0]),
    ("iget-object", 0, 1, f_nz), iv(CTX, "unregisterReceiver", "(" + BR + ")V", [1, 0]),
    ("const/4", 0, 0), ("iput", 0, 1, f_code), call("applyMode", regs=[1]), call("push", regs=[1]),
    ("const/4", 0, 0), ("sput-object", 0, f_inst),
    iv(SERV, "onDestroy", "()V", [1], "invoke-super"), ("return-void",)]

L = 4; p0 = L
# "Bez prekida": radio holds no audio focus (nothing can duck or pause it) and, if allowed, Android goes into
# Do Not Disturb that lets only alarms + media make sound, but still SHOWS calls and messages on screen (silently).
apply_mode = [
    ("sget-boolean", 0, f_quiet), ("iget", 1, p0, f_code),
    ("if-eqz", 0, "off"),
    ("const/4", 2, 1), ("if-eq", 1, 2, "on"), ("const/4", 2, 2), ("if-eq", 1, 2, "on"), ("goto", "off"),
    (":", "on"),
    ("iget-object", 1, p0, f_am), iv(AM, "abandonAudioFocus", "(" + AFL + ")I", [1, p0]),
    ("sget-boolean", 1, f_bt), ("if-eqz", 1, "mob"),
    # Bluetooth: bez „Ne ometaj”, samo zvono na „Bez zvuka” dok radio svira
    call("unDnd", regs=[p0]), call("ring", regs=[p0]), ("return-void",),
    (":", "mob"),
    call("unRing", regs=[p0]),
    ("iget-boolean", 1, p0, f_dnd), ("if-nez", 1, "r"),
    ("iget-object", 1, p0, f_nm),
    (":", "t1s"),
    iv(NM, "isNotificationPolicyAccessGranted", "()Z", [1]), ("move-result", 2), ("if-eqz", 2, "r"),
    iv(NM, "getCurrentInterruptionFilter", "()I", [1]), ("move-result", 2), ("iput", 2, p0, f_prev),
    iv(NM, "getNotificationPolicy", "()" + NPOL, [1]), ("move-result-object", 2), ("iput-object", 2, p0, f_ppol),
    ("new-instance", 2, NPOL), ("const/16", 3, 96), ("const/4", 0, 0),
    iv(NPOL, "<init>", "(IIII)V", [2, 3, 0, 0, 0], "invoke-direct"),
    iv(NM, "setNotificationPolicy", "(" + NPOL + ")V", [1, 2]),
    ("const/4", 2, 2), iv(NM, "setInterruptionFilter", "(I)V", [1, 2]),
    ("const/4", 2, 1), ("iput-boolean", 2, p0, f_dnd),
    (":", "t1e"),
    (":", "r"), ("return-void",),
    (":", "off"),
    call("unDnd", regs=[p0]), call("unRing", regs=[p0]),
    ("sget-boolean", 0, f_quiet), ("if-nez", 0, "r2"),
    ("iget", 1, p0, f_code), ("const/4", 2, 1), ("if-eq", 1, 2, "req"), ("const/4", 2, 2), ("if-eq", 1, 2, "req"),
    (":", "r2"), ("return-void",),
    (":", "req"), ("iget-object", 1, p0, f_am), ("const/4", 2, 3), ("const/4", 3, 1),
    iv(AM, "requestAudioFocus", "(" + AFL + "II)I", [1, p0, 2, 3]), ("return-void",),
    (":", "h"), ("return-void",)]
L = 3; p0 = L
un_dnd = [
    ("iget-boolean", 0, p0, f_dnd), ("if-eqz", 0, "r"), ("const/4", 0, 0), ("iput-boolean", 0, p0, f_dnd),
    ("iget-object", 1, p0, f_nm),
    (":", "ts"),
    ("iget-object", 2, p0, f_ppol), ("if-eqz", 2, "np"), iv(NM, "setNotificationPolicy", "(" + NPOL + ")V", [1, 2]),
    (":", "np"), ("iget", 2, p0, f_prev), ("if-nez", 2, "ok"), ("const/4", 2, 1), (":", "ok"),
    iv(NM, "setInterruptionFilter", "(I)V", [1, 2]),
    (":", "te"),
    (":", "r"), ("return-void",), (":", "h"), ("return-void",)]
ring = [  # zvono na „Bez zvuka” (RINGER_MODE_SILENT), staro se pamti
    ("iget-boolean", 0, p0, f_rng), ("if-nez", 0, "r"),
    ("iget-object", 1, p0, f_nm),
    (":", "ts"),
    iv(NM, "isNotificationPolicyAccessGranted", "()Z", [1]), ("move-result", 0), ("if-eqz", 0, "r"),
    ("iget-object", 1, p0, f_am), iv(AM, "getRingerMode", "()I", [1]), ("move-result", 0), ("iput", 0, p0, f_prr),
    ("const/4", 0, 0), iv(AM, "setRingerMode", "(I)V", [1, 0]),
    ("const/4", 0, 1), ("iput-boolean", 0, p0, f_rng),
    (":", "te"),
    (":", "r"), ("return-void",), (":", "h"), ("return-void",)]
un_ring = [
    ("iget-boolean", 0, p0, f_rng), ("if-eqz", 0, "r"), ("const/4", 0, 0), ("iput-boolean", 0, p0, f_rng),
    ("iget-object", 1, p0, f_am), ("iget", 2, p0, f_prr),
    (":", "ts"), iv(AM, "setRingerMode", "(I)V", [1, 2]), (":", "te"),
    (":", "r"), ("return-void",), (":", "h"), ("return-void",)]
L = 4; p0 = L


# Bez prekida + Bluetooth/kabel: radio (kanal alarma) se šalje na spojeni vanjski uređaj, ne na zvučnik mobitela
L = 6; p0 = L
ext_dev = [
    ("iget-object", 0, p0, f_am), ("const/4", 1, 2), iv(AM, "getDevices", "(I)[" + ADI, [0, 1]), ("move-result-object", 0),
    ("array-length", 1, 0), ("const/4", 2, 0),
    (":", "loop"), ("if-ge", 2, 1, "none"),
    ("aget-object", 3, 0, 2), iv(ADI, "getType", "()I", [3]), ("move-result", 4)]
for t in (8, 3, 4, 22, 26, 27, 9):  # A2DP, žičane slušalice, USB, BLE slušalice/zvučnik, HDMI
    ext_dev += [("const/16", 5, t), ("if-eq", 4, 5, "found")]
ext_dev += [("const/4", 5, 1), ("add-int", 2, 2, 5), ("goto", "loop"),
    (":", "found"), ("return-object", 3),
    (":", "none"), ("const/4", 3, 0), ("return-object", 3)]
L = 2; p0 = L
route = [
    ("iget-object", 0, p0, f_mp), ("if-eqz", 0, "r"),
    (":", "ts"),
    ("sget-boolean", 1, f_quiet), ("if-eqz", 1, "z"),
    ("sget-boolean", 1, f_bt), ("if-nez", 1, "z"),  # Bluetooth način = kao 1.7: Android sam bira izlaz
    call("extDev", "()" + ADI, [p0]), ("move-result-object", 1), ("goto", "set"),
    (":", "z"), ("const/4", 1, 0),
    (":", "set"), iv(MP, "setPreferredDevice", "(" + ADI + ")Z", [0, 1]),
    (":", "te"),
    (":", "r"), ("return-void",), (":", "h"), ("return-void",)]
unreg = [
    ("iget-object", 0, p0, f_am), ("iget-object", 1, p0, f_dev), ("if-eqz", 1, "r"),
    iv(AM, "unregisterAudioDeviceCallback", "(" + ADC + ")V", [0, 1]), (":", "r"), ("return-void",)]

svc.methods = [
    Method(SVC, "<init>", "()V", CTOR, 1, ctor_super(SERV)),
    Method(SVC, "<clinit>", "()V", 0x10008, 1, [("const/high16", 0, 0x3f800000), ("sput", 0, f_vol), ("return-void",)]),
    Method(SVC, "onCreate", "()V", PUB, 6, on_create),
    Method(SVC, "onBind", "(" + INT + ")Landroid/os/IBinder;", PUB, 3, [("const/4", 0, 0), ("return-object", 0)]),
    Method(SVC, "onStartCommand", "(" + INT + "II)I", PUB, 4 + 4, on_start),
    Method(SVC, "start", "()V", PUB, 6, start),
    Method(SVC, "release", "()V", PUB, 2, release),
    Method(SVC, "toggle", "()V", PUB, 3, toggle),
    Method(SVC, "pause", "()V", PUB, 2, pause),
    Method(SVC, "step", "(I)V", PUB, 5, step),
    Method(SVC, "quit", "()V", PUB, 2, quit_),
    Method(SVC, "onPrepared", "(" + MP + ")V", PUB, 3, on_prepared),
    Method(SVC, "onError", "(" + MP + "II)Z", PUB, 3 + 4, on_error),
    Method(SVC, "onCompletion", "(" + MP + ")V", PUB, 3 + 2, on_completion),
    Method(SVC, "sched", "(J)V", PUB, 2 + 3, sched),
    Method(SVC, "wantOff", "()V", PUB, 2 + 1, want_off),
    Method(SVC, "tick", "()V", PUB, 3 + 1, tick, tries=[("ts", "te", "h")]),
    Method(SVC, "onAudioFocusChange", "(I)V", PUB, 4, focus),
    Method(SVC, "setCode", "(I)V", PUB, 10, set_code, tries=[("ts", "te", "h")]),
    Method(SVC, "name", "()" + STR, PUB, 4, name),
    Method(SVC, "status", "()" + STR, PUB, 3, status),
    Method(SVC, "notif", "()" + N, PUB, 8, notif),
    Method(SVC, "pi", "(" + STR + ")" + PI, PUB, 5, pi_m),
    Method(SVC, "push", "()V", PUB, 4, push),
    Method(SVC, "onDestroy", "()V", PUB, 2, on_destroy),
    Method(SVC, "extDev", "()" + ADI, PUB, 7, ext_dev),
    Method(SVC, "route", "()V", PUB, 3, route, tries=[("ts", "te", "h")]),
    Method(SVC, "unreg", "()V", PUB, 3, unreg),
    Method(SVC, "applyMode", "()V", PUB, 5, apply_mode, tries=[("t1s", "t1e", "h")]),
    Method(SVC, "unDnd", "()V", PUB, 4, un_dnd, tries=[("ts", "te", "h")]),
    Method(SVC, "ring", "()V", PUB, 4, ring, tries=[("ts", "te", "h")]),
    Method(SVC, "unRing", "()V", PUB, 4, un_ring, tries=[("ts", "te", "h")]),
]
next(m for m in svc.methods if m.name == "start").tries = [("ts", "te", "h")]

def dex():
    return build([main, brg, cb, nz, dev, tick_cls, svc])

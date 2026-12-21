#!/usr/bin/env python3
import struct, zipfile, sys, os, io, re
VERSION = os.environ.get("RN_VERSION", "1.0")
MAJ, MIN = map(int, VERSION.split("."))
VCODE = 100 + MAJ * 100 + MIN  # 1.0 -> 200, 1.1 -> 201 ... (always above the earlier test builds)
from app import dex

PKG = "hr.radionik.app"
DRAWABLES = ["icon", "ic_note", "ic_prev", "ic_play", "ic_pause", "ic_next", "ic_close"]  # ids 0x7f010000+i

def align4(b):
    while len(b) % 4: b += b"\0"
    return b

def chunk(typ, hsize, hdr_rest, body):
    return struct.pack("<HHI", typ, hsize, 8 + len(hdr_rest) + len(body)) + hdr_rest + body

def strpool(strings):
    data = bytearray(); offs = []
    for s in strings:
        offs.append(len(data)); data += struct.pack("<H", len(s)) + s.encode("utf-16-le") + b"\0\0"
    data = align4(bytes(data))
    hdr = struct.pack("<IIIII", len(strings), 0, 0, 0x1C + 4 * len(strings), 0)
    return chunk(0x0001, 0x1C, hdr, b"".join(struct.pack("<I", o) for o in offs) + data)

# ------------------------------------------------------------------ resources.arsc
def arsc():
    paths = [f"res/drawable/{n}.png" for n in DRAWABLES]
    gpool = strpool(paths)
    tpool = strpool(["drawable"]); kpool = strpool(DRAWABLES)
    n = len(DRAWABLES)
    spec = chunk(0x0202, 16, struct.pack("<BBHI", 1, 0, 0, n), b"\0" * (4 * n))
    config = struct.pack("<I", 64) + b"\0" * 60
    entries = b"".join(struct.pack("<HHI", 8, 0, i) + struct.pack("<HBBI", 8, 0, 0x03, i) for i in range(n))
    offsets = b"".join(struct.pack("<I", 16 * i) for i in range(n))
    hsize = 8 + 12 + len(config)
    typ = chunk(0x0201, hsize, struct.pack("<BBHII", 1, 0, 0, n, hsize + 4 * n) + config, offsets + entries)
    name = "hr.radionik.app".encode("utf-16-le").ljust(256, b"\0")
    pk_hsize = 288
    type_off = pk_hsize; key_off = pk_hsize + len(tpool)
    pk_hdr = struct.pack("<I", 0x7f) + name + struct.pack("<IIIII", type_off, 1, key_off, n, 0)
    pkg = chunk(0x0200, pk_hsize, pk_hdr, tpool + kpool + spec + typ)
    return chunk(0x0002, 12, struct.pack("<I", 1), gpool + pkg)

# ------------------------------------------------------------------ AndroidManifest.xml (binary)
ANDROID_NS = "http://schemas.android.com/apk/res/android"
ATTR_IDS = {"label": 0x01010001, "icon": 0x01010002, "name": 0x01010003, "exported": 0x01010010,
            "launchMode": 0x0101001d, "configChanges": 0x0101001f, "minSdkVersion": 0x0101020c,
            "versionCode": 0x0101021b, "versionName": 0x0101021c, "targetSdkVersion": 0x01010270,
            "hardwareAccelerated": 0x010102d3, "usesCleartextTraffic": 0x010104ec}
S, INT, BOOL, HEX, REF = 0x03, 0x10, 0x12, 0x11, 0x01
def perm(p): return ("uses-permission", [("a", "name", S, "android.permission." + p)], [])
tree = ("manifest", [(None, "package", S, PKG), ("a", "versionCode", INT, VCODE), ("a", "versionName", S, VERSION)], [
    ("uses-sdk", [("a", "minSdkVersion", INT, 26), ("a", "targetSdkVersion", INT, 33)], []),
    perm("INTERNET"), perm("WAKE_LOCK"), perm("FOREGROUND_SERVICE"), perm("POST_NOTIFICATIONS"), perm("ACCESS_NOTIFICATION_POLICY"), perm("REQUEST_INSTALL_PACKAGES"),
    ("application", [("a", "label", S, "RadioNik"), ("a", "icon", REF, 0x7f010000),
                     ("a", "hardwareAccelerated", BOOL, True), ("a", "usesCleartextTraffic", BOOL, True)], [
        ("activity", [("a", "name", S, PKG + ".Main"), ("a", "label", S, "RadioNik"), ("a", "exported", BOOL, True),
                      ("a", "launchMode", INT, 2), ("a", "configChanges", HEX, 0x0FB0)], [
            ("intent-filter", [], [
                ("action", [("a", "name", S, "android.intent.action.MAIN")], []),
                ("category", [("a", "name", S, "android.intent.category.LAUNCHER")], [])])]),
        ("service", [("a", "name", S, PKG + ".Svc"), ("a", "exported", BOOL, False)], [])])])

def axml():
    attr_names, other = [], []
    def collect(node):
        tag, attrs, kids = node; other.append(tag)
        for ns, n, t, v in attrs:
            if ns:
                if n not in attr_names: attr_names.append(n)
            else: other.append(n)
            if t == S: other.append(v)
        for k in kids: collect(k)
    collect(tree)
    attr_names.sort(key=lambda n: ATTR_IDS[n])
    pool = list(attr_names)
    for s in ["android", ANDROID_NS] + other:
        if s not in pool: pool.append(s)
    pi = {s: i for i, s in enumerate(pool)}
    resmap = chunk(0x0180, 8, b"", b"".join(struct.pack("<I", ATTR_IDS[n]) for n in attr_names))
    NONE = 0xFFFFFFFF; out = bytearray(); line = [1]
    def nh(): line[0] += 1; return struct.pack("<II", line[0], NONE)
    def emit(node):
        tag, attrs, kids = node
        attrs = sorted(attrs, key=lambda a: ATTR_IDS[a[1]] if a[0] else 0)
        ab = bytearray()
        for ns, n, t, v in attrs:
            if t == S: raw, d = pi[v], pi[v]
            elif t == BOOL: raw, d = NONE, (0xFFFFFFFF if v else 0)
            else: raw, d = NONE, v
            ab += struct.pack("<IIIHBBI", pi[ANDROID_NS] if ns else NONE, pi[n], raw, 8, 0, t, d)
        out.extend(chunk(0x0102, 0x10, nh(), struct.pack("<IIHHHHHH", NONE, pi[tag], 0x14, 0x14, len(attrs), 0, 0, 0) + ab))
        for k in kids: emit(k)
        out.extend(chunk(0x0103, 0x10, nh(), struct.pack("<II", NONE, pi[tag])))
    nsb = struct.pack("<II", pi["android"], pi[ANDROID_NS])
    out.extend(chunk(0x0100, 0x10, struct.pack("<II", 1, NONE), nsb)); emit(tree)
    out.extend(chunk(0x0101, 0x10, nh(), nsb))
    return chunk(0x0003, 8, b"", strpool(pool) + resmap + bytes(out))

# ------------------------------------------------------------------ zip with 4-byte aligned stored entries
def write_zip(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, data, stored in files:
            zi = zipfile.ZipInfo(name, date_time=(2026, 12, 5, 12, 0, 0))
            zi.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
            if stored:
                off = z.fp.tell() + 30 + len(name.encode())
                pad = (-off) % 4
                if pad:  # extra field = 4-byte header + filler, so data lands on a 4-byte boundary
                    zi.extra = struct.pack("<HH", 0xD935, pad) + b"\0" * pad
            z.writestr(zi, data)

if __name__ == "__main__":
    out = sys.argv[1]
    d, m, r = dex(), axml(), arsc()
    open("classes.dex", "wb").write(d); open("AndroidManifest.bin", "wb").write(m); open("resources.arsc", "wb").write(r)
    files = [("AndroidManifest.xml", m, False), ("classes.dex", d, False), ("resources.arsc", r, True),
             ("assets/index.html", re.sub(rb'id="ver">v[0-9.]+', b'id="ver">v' + VERSION.encode(), open("../public/index.html", "rb").read()), False)]
    files += [(f"res/drawable/{n}.png", open(f"res/{n}.png", "rb").read(), True) for n in DRAWABLES]
    write_zip(out, files)
    print("dex", len(d), "manifest", len(m), "arsc", len(r))

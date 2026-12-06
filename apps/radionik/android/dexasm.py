"""Tiny DEX assembler: enough of the Dalvik format for a few small classes."""
import struct, hashlib, zlib, re

def uleb(n):
    out = bytearray()
    while True:
        b = n & 0x7f; n >>= 7
        if n: out.append(b | 0x80)
        else: out.append(b); return bytes(out)

def mutf8(s):
    units = len(s.encode("utf-16-le")) // 2
    return uleb(units) + s.encode("utf-8") + b"\0"

def parse_desc(d):
    m = re.fullmatch(r"\((.*)\)(.+)", d)
    ps, ret = m.group(1), m.group(2)
    out, i = [], 0
    while i < len(ps):
        j = i
        while ps[j] == "[": j += 1
        if ps[j] == "L": j = ps.index(";", j)
        out.append(ps[i:j + 1]); i = j + 1
    return ret, out

def shorty(t): return "L" if t[0] in "L[" else t

# op: (opcode, format, kind)  kind in {None,'string','type','field','method'}
OPS = {
    "return-void": (0x0e, "10x", None), "return": (0x0f, "11x", None), "return-object": (0x11, "11x", None),
    "move-result": (0x0a, "11x", None), "move-result-object": (0x0c, "11x", None),
    "array-length": (0x21, "12x", None),
    "const/4": (0x12, "11n", None), "const/16": (0x13, "21s", None), "const": (0x14, "31i", None),
    "const/high16": (0x15, "21h", None), "const-wide/16": (0x16, "21s", None),
    "const-string": (0x1a, "21c", "string"), "const-class": (0x1c, "21c", "type"),
    "check-cast": (0x1f, "21c", "type"), "new-instance": (0x22, "21c", "type"),
    "new-array": (0x23, "22c", "type"), "goto": (0x29, "20t", None),
    "aget-object": (0x46, "23x", None), "aput": (0x4b, "23x", None),
    "iget": (0x52, "22c", "field"), "iget-object": (0x54, "22c", "field"), "iget-boolean": (0x55, "22c", "field"),
    "iput": (0x59, "22c", "field"), "iput-object": (0x5b, "22c", "field"), "iput-boolean": (0x5c, "22c", "field"),
    "sget-object": (0x62, "21c", "field"), "sput-object": (0x69, "21c", "field"),
    "sget-boolean": (0x63, "21c", "field"), "sput-boolean": (0x6a, "21c", "field"),
    "sget": (0x60, "21c", "field"), "sput": (0x67, "21c", "field"),
    "invoke-virtual": (0x6e, "35c", "method"), "invoke-super": (0x6f, "35c", "method"),
    "invoke-direct": (0x70, "35c", "method"), "invoke-static": (0x71, "35c", "method"),
    "invoke-virtual/range": (0x74, "3rc", "method"), "invoke-interface": (0x72, "35c", "method"),
    "add-int": (0x90, "23x", None), "rem-int": (0x94, "23x", None),
}
for i, n in enumerate(["eq", "ne", "lt", "ge", "gt", "le"]):
    OPS["if-" + n] = (0x32 + i, "22t", None)
    OPS["if-" + n + "z"] = (0x38 + i, "21t", None)
SIZE = {"10x": 1, "11x": 1, "12x": 1, "11n": 1, "21s": 2, "21h": 2, "31i": 3, "21c": 2, "22c": 2,
        "23x": 2, "22t": 2, "21t": 2, "20t": 2, "35c": 3, "3rc": 3}

class Method:
    def __init__(self, cls, name, desc, access, regs=1, code=None, tries=(), annotations=()):
        self.cls, self.name, self.desc, self.access = cls, name, desc, access
        self.regs, self.code, self.tries, self.annotations = regs, code, list(tries), list(annotations)
        ret, ps = parse_desc(desc)
        self.ins = sum(2 if p in "JD" else 1 for p in ps) + (0 if access & 0x8 else 1)

class Cls:
    def __init__(self, name, sup, interfaces=(), access=0x1):
        self.name, self.sup, self.interfaces, self.access = name, sup, list(interfaces), access
        self.sfields, self.ifields, self.methods = [], [], []

def build(classes):
    S, T, P, F, M = set(), set(), set(), set(), set()
    def addtype(t): T.add(t); S.add(t)
    def addproto(desc):
        ret, ps = parse_desc(desc); addtype(ret); [addtype(p) for p in ps]
        S.add(shorty(ret) + "".join(shorty(p) for p in ps)); P.add((ret, tuple(ps)))
    def addmethod(c, n, d): addtype(c); S.add(n); addproto(d); M.add((c, n, d))
    def addfield(c, n, t): addtype(c); S.add(n); addtype(t); F.add((c, n, t))
    for c in classes:
        addtype(c.name); addtype(c.sup); [addtype(i) for i in c.interfaces]
        for f in c.sfields + c.ifields: addfield(c.name, f[0], f[1])
        for m in c.methods:
            addmethod(c.name, m.name, m.desc); [addtype(a) for a in m.annotations]
            for ins in m.code or []:
                if ins[0] not in OPS: continue
                kind = OPS[ins[0]][2]
                if kind == "string": S.add(ins[2])
                elif kind == "type": addtype(ins[-1])
                elif kind == "field": addfield(*ins[-1])
                elif kind == "method": addmethod(*ins[-1])
    strings = sorted(S, key=lambda s: [ord(ch) for ch in s])
    si = {s: i for i, s in enumerate(strings)}
    types = sorted(T, key=lambda t: si[t]); ti = {t: i for i, t in enumerate(types)}
    protos = sorted(P, key=lambda p: (ti[p[0]], [ti[x] for x in p[1]])); pi = {p: i for i, p in enumerate(protos)}
    def pidx(desc): r, ps = parse_desc(desc); return pi[(r, tuple(ps))]
    fields = sorted(F, key=lambda f: (ti[f[0]], si[f[1]], ti[f[2]])); fi = {f: i for i, f in enumerate(fields)}
    meths = sorted(M, key=lambda m: (ti[m[0]], si[m[1]], pidx(m[2]))); mi = {m: i for i, m in enumerate(meths)}

    def assemble(m):
        addr, labels, pc = [], {}, 0
        for ins in m.code:
            if ins[0] == ":": labels[ins[1]] = pc; continue
            pc += SIZE[OPS[ins[0]][1]]
        out, pc = [], 0
        for ins in m.code:
            if ins[0] == ":": continue
            op, fmt, kind = OPS[ins[0]]; a = ins[1:]
            ref = lambda x: {"string": lambda: si[x], "type": lambda: ti[x], "field": lambda: fi[x], "method": lambda: mi[x]}[kind]()
            rel = lambda l: (labels[l] - pc) & 0xffff
            for r in [x for x in a if isinstance(x, int)][: (0 if fmt in ("11n", "21s", "21h", "31i") else 9)]:
                pass
            if fmt == "10x": w = [op]
            elif fmt == "11x": w = [(a[0] << 8) | op]
            elif fmt == "12x": assert a[0] < 16 and a[1] < 16; w = [(a[1] << 12) | (a[0] << 8) | op]
            elif fmt == "11n": assert a[0] < 16 and -8 <= a[1] < 8; w = [((a[1] & 0xf) << 12) | (a[0] << 8) | op]
            elif fmt == "21s": assert -32768 <= a[1] < 32768; w = [(a[0] << 8) | op, a[1] & 0xffff]
            elif fmt == "21h": assert a[1] & 0xffff == 0; w = [(a[0] << 8) | op, (a[1] >> 16) & 0xffff]
            elif fmt == "31i": w = [(a[0] << 8) | op, a[1] & 0xffff, (a[1] >> 16) & 0xffff]
            elif fmt == "21c": w = [(a[0] << 8) | op, ref(a[1])]
            elif fmt == "22c": assert a[0] < 16 and a[1] < 16; w = [(a[1] << 12) | (a[0] << 8) | op, ref(a[2])]
            elif fmt == "23x": w = [(a[0] << 8) | op, (a[2] << 8) | a[1]]
            elif fmt == "22t": assert a[0] < 16 and a[1] < 16; w = [(a[1] << 12) | (a[0] << 8) | op, rel(a[2])]
            elif fmt == "21t": w = [(a[0] << 8) | op, rel(a[1])]
            elif fmt == "20t": w = [op, rel(a[0])]
            elif fmt == "3rc": w = [(a[1] << 8) | op, ref(a[2]), a[0]]
            elif fmt == "35c":
                regs = a[0]; assert len(regs) <= 4 or len(regs) == 5 and regs[4] < 16
                assert all(r < 16 for r in regs)
                r = list(regs) + [0] * (5 - len(regs))
                w = [(len(regs) << 12) | (r[4] << 8) | op, ref(a[1]), (r[3] << 12) | (r[2] << 8) | (r[1] << 4) | r[0]]
            for r in a:
                if fmt in ("11x", "21c", "21t", "21s", "21h", "31i", "23x") and isinstance(r, int): pass
            out += w; pc += len(w)
        # max regs check
        tries = [(labels[s], labels[e] - labels[s], labels[h]) for s, e, h in m.tries]
        return out, tries

    HDR = 0x70; off = HDR
    sid_off = off; off += 4 * len(strings)
    tid_off = off; off += 4 * len(types)
    pid_off = off; off += 12 * len(protos)
    fid_off = off; off += 8 * len(fields)
    mid_off = off; off += 8 * len(meths)
    cd_off = off; off += 32 * len(classes)
    data_off = off
    data = bytearray()
    pos = lambda: data_off + len(data)
    def align(n):
        while len(data) % n: data.append(0)
    mapent = {}
    def mark(t, o):
        if t in mapent: mapent[t][0] += 1
        else: mapent[t] = [1, o]

    code_off = {}
    for c in classes:
        for m in c.methods:
            if m.code is None: continue
            insns, tries = assemble(m)
            align(4); o = pos(); mark(0x2001, o); code_off[(c.name, m.name, m.desc)] = o
            outs = 0
            for ins in m.code:
                if ins[0].startswith("invoke"):
                    outs = max(outs, ins[2] if ins[0].endswith("/range") else len(ins[1]))
            data += struct.pack("<HHHHII", m.regs, m.ins, outs, len(tries), 0, len(insns))
            data += b"".join(struct.pack("<H", x) for x in insns)
            if tries:
                if len(insns) % 2: data += b"\0\0"
                handlers = bytearray(uleb(len(tries))); hoffs = []
                for _, _, h in tries:
                    hoffs.append(len(handlers)); handlers += uleb(0)[:0] + b"\x00" + uleb(h)
                for (s, n, _), ho in zip(tries, hoffs):
                    data += struct.pack("<IHH", s, n, ho)
                data += handlers

    tl_off = {}
    def typelist(ts):
        ts = tuple(ts)
        if not ts: return 0
        if ts not in tl_off:
            align(4); o = pos(); mark(0x1001, o); tl_off[ts] = o
            data.extend(struct.pack("<I", len(ts)) + b"".join(struct.pack("<H", ti[t]) for t in ts))
        return tl_off[ts]
    for p in protos: typelist(p[1])
    for c in classes: typelist(c.interfaces)

    # annotations (method annotations only)
    ann_dir = {}
    item_off = {}
    for c in classes:
        for m in c.methods:
            for a in m.annotations:
                if a not in item_off:
                    o = pos(); mark(0x2004, o); item_off[a] = o
                    data.extend(b"\x01" + uleb(ti[a]) + uleb(0))
    set_off = {}
    for c in classes:
        for m in c.methods:
            if m.annotations:
                align(4); o = pos(); mark(0x1003, o); set_off[(c.name, m.name, m.desc)] = o
                data.extend(struct.pack("<I", len(m.annotations)) + b"".join(struct.pack("<I", item_off[a]) for a in m.annotations))
    for c in classes:
        am = sorted([(mi[(c.name, m.name, m.desc)], set_off[(c.name, m.name, m.desc)]) for m in c.methods if m.annotations])
        if am:
            align(4); o = pos(); mark(0x2006, o); ann_dir[c.name] = o
            data.extend(struct.pack("<IIII", 0, 0, len(am), 0) + b"".join(struct.pack("<II", x, y) for x, y in am))

    sd = []
    for s in strings:
        o = pos(); mark(0x2002, o); sd.append(o); data.extend(mutf8(s))

    cdata_off = {}
    for c in classes:
        o = pos(); mark(0x2000, o); cdata_off[c.name] = o
        sf = sorted(fi[(c.name, n, t)] for n, t in c.sfields)
        inf = sorted(fi[(c.name, n, t)] for n, t in c.ifields)
        dm = sorted((mi[(c.name, m.name, m.desc)], m) for m in c.methods if m.access & 0x1000a or m.name == "<init>")
        vm = sorted((mi[(c.name, m.name, m.desc)], m) for m in c.methods if not (m.access & 0x1000a or m.name == "<init>"))
        b = uleb(len(sf)) + uleb(len(inf)) + uleb(len(dm)) + uleb(len(vm))
        for group in (sf, inf):
            prev = 0
            for f in group: b += uleb(f - prev) + uleb(0x1 | (0x8 if group is sf else 0)); prev = f
        for group in (dm, vm):
            prev = 0
            for idx, m in group:
                b += uleb(idx - prev) + uleb(m.access) + uleb(code_off.get((c.name, m.name, m.desc), 0)); prev = idx
        data.extend(b)

    align(4); map_off = pos()
    entries = [(0x0000, 1, 0), (0x0001, len(strings), sid_off), (0x0002, len(types), tid_off),
               (0x0003, len(protos), pid_off)]
    if fields: entries.append((0x0004, len(fields), fid_off))
    entries += [(0x0005, len(meths), mid_off), (0x0006, len(classes), cd_off)]
    entries += [(t, n, o) for t, (n, o) in mapent.items()] + [(0x1000, 1, map_off)]
    entries.sort(key=lambda e: e[2])
    data.extend(struct.pack("<I", len(entries)) + b"".join(struct.pack("<HHII", t, 0, n, o) for t, n, o in entries))

    ids = bytearray()
    for o in sd: ids += struct.pack("<I", o)
    for t in types: ids += struct.pack("<I", si[t])
    for r, ps in protos:
        ids += struct.pack("<III", si[shorty(r) + "".join(shorty(p) for p in ps)], ti[r], tl_off[ps] if ps else 0)
    for c, n, t in fields: ids += struct.pack("<HHI", ti[c], ti[t], si[n])
    for c, n, d in meths: ids += struct.pack("<HHI", ti[c], pidx(d), si[n])
    for c in classes:
        ids += struct.pack("<8I", ti[c.name], c.access, ti[c.sup], typelist(c.interfaces) if c.interfaces else 0,
                           0xFFFFFFFF, ann_dir.get(c.name, 0), cdata_off[c.name], 0)
    assert HDR + len(ids) == data_off
    fsize = data_off + len(data)
    hdr = bytearray(b"dex\n035\0" + b"\0" * 24)
    hdr += struct.pack("<IIIIII", fsize, HDR, 0x12345678, 0, 0, map_off)
    for n, o in [(len(strings), sid_off), (len(types), tid_off), (len(protos), pid_off),
                 (len(fields), fid_off if fields else 0), (len(meths), mid_off), (len(classes), cd_off),
                 (len(data), data_off)]:
        hdr += struct.pack("<II", n, o)
    dex = hdr + ids + data
    dex[12:32] = hashlib.sha1(dex[32:]).digest()
    dex[8:12] = struct.pack("<I", zlib.adler32(bytes(dex[12:])) & 0xffffffff)
    return bytes(dex)

"""Independent DEX parser + simplified Dalvik type-flow verifier."""
import struct, zlib, hashlib, sys
d = open(sys.argv[1] if len(sys.argv) > 1 else "classes.dex", "rb").read()
u4 = lambda o: struct.unpack_from("<I", d, o)[0]
u2 = lambda o: struct.unpack_from("<H", d, o)[0]
assert d[:8] == b"dex\n035\0" and u4(32) == len(d)
assert u4(8) == zlib.adler32(d[12:]) & 0xffffffff and d[12:32] == hashlib.sha1(d[32:]).digest()
def uleb(o):
    r = s = 0
    while True:
        b = d[o]; o += 1; r |= (b & 0x7f) << s; s += 7
        if b < 0x80: return r, o
def sec(i): return u4(56 + 8 * i), u4(60 + 8 * i)
(ns, so), (nt, to), (np_, po), (nf, fo), (nm, mo), (nc, co) = [sec(i) for i in range(6)]
S = []
for i in range(ns):
    l, o = uleb(u4(so + 4 * i)); e = d.index(b"\0", o); S.append(d[o:e].decode())
assert S == sorted(S, key=lambda s: [ord(c) for c in s]), "strings unsorted"
T = [S[u4(to + 4 * i)] for i in range(nt)]
assert [u4(to + 4 * i) for i in range(nt)] == sorted(u4(to + 4 * i) for i in range(nt))
def tlist(off): return [] if not off else [T[u2(off + 4 + 2 * j)] for j in range(u4(off))]
P = [(T[u4(po + 12 * i + 4)], tlist(u4(po + 12 * i + 8)), S[u4(po + 12 * i)]) for i in range(np_)]
for r, ps, sh in P:
    exp = "".join("L" if t[0] in "L[" else t for t in [r] + ps); assert sh == exp, (sh, exp)
Fd = [(T[u2(fo + 8 * i)], S[u4(fo + 8 * i + 4)], T[u2(fo + 8 * i + 2)]) for i in range(nf)]
Md = [(T[u2(mo + 8 * i)], S[u4(mo + 8 * i + 4)], P[u2(mo + 8 * i + 2)]) for i in range(nm)]
keys = [(u2(mo + 8 * i), u4(mo + 8 * i + 4), u2(mo + 8 * i + 2)) for i in range(nm)]
assert keys == sorted(keys), "methods unsorted"
fkeys = [(u2(fo + 8 * i), u4(fo + 8 * i + 4), u2(fo + 8 * i + 2)) for i in range(nf)]
assert fkeys == sorted(fkeys), "fields unsorted"

FMT = {0x0e: "10x", 0x0f: "11x", 0x11: "11x", 0x0a: "11x", 0x0c: "11x", 0x21: "12x", 0x12: "11n", 0x13: "21s",
       0x14: "31i", 0x15: "21h", 0x16: "21s", 0x1a: "21c", 0x1c: "21c", 0x1f: "21c", 0x22: "21c", 0x23: "22c",
       0x29: "20t", 0x46: "23x", 0x4b: "23x", 0x52: "22c", 0x54: "22c", 0x55: "22c", 0x59: "22c", 0x5b: "22c",
       0x5c: "22c", 0x62: "21c", 0x69: "21c", 0x63: "21c", 0x6a: "21c", 0x60: "21c", 0x67: "21c", 0x6e: "35c", 0x6f: "35c", 0x70: "35c", 0x71: "35c", 0x72: "35c", 0x74: "3rc", 0x90: "23x", 0x94: "23x"}
for x in range(0x32, 0x38): FMT[x] = "22t"
for x in range(0x38, 0x3e): FMT[x] = "21t"
SZ = {"10x": 1, "11x": 1, "12x": 1, "11n": 1, "21s": 2, "21h": 2, "31i": 3, "21c": 2, "22c": 2, "23x": 2,
      "22t": 2, "21t": 2, "20t": 2, "35c": 3, "3rc": 3}
def cat(t):
    if t in ("J", "D"): return "W"
    if t[0] in "L[": return "O"
    if t == "V": return "V"
    return "I"
def s16(x): return x - 0x10000 if x & 0x8000 else x

errors = []
def verify(cls, mname, proto, access, cof):
    regs, ins, outs, ntries, _, n = struct.unpack_from("<HHHHII", d, cof)
    w = struct.unpack_from("<%dH" % n, d, cof + 16)
    ret, params, _ = proto
    tries = []
    if ntries:
        to_ = cof + 16 + 2 * n + (2 if n % 2 else 0); hl = to_ + 8 * ntries
        for i in range(ntries):
            sa, cnt, ho = struct.unpack_from("<IHH", d, to_ + 8 * i)
            o = hl + ho; size = d[o]; assert size == 0; ca, _ = uleb(o + 1); tries.append((sa, sa + cnt, ca))
    # decode
    insns, pc = {}, 0
    while pc < n:
        op = w[pc] & 0xff; f = FMT.get(op)
        if f is None: errors.append(f"{cls}.{mname}: unknown op {op:#x} @{pc}"); return
        insns[pc] = (op, f); pc += SZ[f]
    assert pc == n
    st0 = ["?"] * regs; p = regs - ins; isinit = mname == "<init>"
    if not access & 0x8: st0[p] = "U" if isinit else "O:" + cls; p += 1
    for t in params:
        c = cat(t)
        if c == "W": st0[p] = "J"; st0[p + 1] = "J2"; p += 2
        else: st0[p] = "O:" + t if c == "O" else "I"; p += 1
    states = {0: st0}; work = [0]; seen_ret = set()
    def err(pc, m): errors.append(f"{cls}.{mname} @{pc}: {m}")
    def isobj(x): return x.startswith("O") or x in ("N", "U")
    def isint(x): return x in ("I", "N", "K")
    def merge(a, b): return [x if x == y else ("O" if x.startswith("O") and y.startswith("O") else
                             "O" if {x[:1], y[:1]} <= {"O", "N"} and "N" in (x, y) else
                             "I" if isint(x) and isint(y) else "?") for x, y in zip(a, b)]
    def flow(to, st):
        if to not in insns: err(to, "branch to non-instruction"); return
        if to in states:
            m = merge(states[to], st)
            if m == states[to]: return
            states[to] = m
        else: states[to] = list(st)
        work.append(to)
    last_ret = {}
    while work:
        pc = work.pop(); st = list(states[pc]); op, f = insns[pc]; x = w[pc]
        A8, A4, B4 = x >> 8, (x >> 8) & 0xf, x >> 12
        nxt = pc + SZ[f]; res = None; term = False; throws = False
        def need(r, kind):
            if r >= regs: err(pc, f"reg v{r} >= {regs}"); return
            v = st[r]
            ok = isobj(v) if kind == "O" else isint(v) if kind == "I" else (v == "J" and st[r + 1] == "J2")
            if not ok: err(pc, f"v{r} is {v}, need {kind}")
        def put(r, v):
            if r >= regs: err(pc, f"reg v{r} >= {regs}"); return
            st[r] = v
        if op == 0x0e:
            term = True
            if ret != "V": err(pc, "return-void in non-void")
        elif op in (0x0f, 0x11):
            term = True; need(A8, "O" if op == 0x11 else "I")
        elif op in (0x0a, 0x0c):
            pr = st.pop() if False else last.get(pc)
            if pr is None: err(pc, "move-result without invoke")
            elif pr != ("O" if op == 0x0c else "I"): err(pc, f"move-result kind {pr}")
            put(A8, "O" if op == 0x0c else "I")
        elif op == 0x21: need(B4, "O"); put(A4, "I"); throws = True
        elif op == 0x12: put(A4, "N" if B4 == 0 else "K")
        elif op in (0x13, 0x14): put(A8, "N" if (w[pc + 1] == 0 and (op == 0x13 or w[pc + 2] == 0)) else "K")
        elif op == 0x15: put(A8, "K")
        elif op == 0x16: put(A8, "J"); put(A8 + 1, "J2")
        elif op == 0x1a: put(A8, "O:Ljava/lang/String;")
        elif op == 0x1c: put(A8, "O:Ljava/lang/Class;")
        elif op == 0x1f: need(A8, "O"); put(A8, "O:" + T[w[pc + 1]]); throws = True
        elif op == 0x22: put(A8, "U:" + T[w[pc + 1]]); throws = True
        elif op == 0x23: need(B4, "I"); put(A4, "O:" + T[w[pc + 1]]); throws = True
        elif op == 0x29: term = True; flow(pc + s16(w[pc + 1]), st)
        elif op == 0x46: need(w[pc + 1] & 0xff, "O"); need(w[pc + 1] >> 8, "I"); put(A8, "O"); throws = True
        elif op == 0x4b: need(A8, "I"); need(w[pc + 1] & 0xff, "O"); need(w[pc + 1] >> 8, "I"); throws = True
        elif op in (0x90, 0x94): need(w[pc + 1] & 0xff, "I"); need(w[pc + 1] >> 8, "I"); put(A8, "I"); throws = op == 0x94
        elif op in (0x52, 0x54, 0x55, 0x59, 0x5b, 0x5c):
            fc, fn, ft = Fd[w[pc + 1]]; need(B4, "O"); throws = True
            if op <= 0x55:
                put(A4, "O:" + ft if cat(ft) == "O" else "I")
                if cat(ft) != ("O" if op == 0x54 else "I"): err(pc, f"iget kind mismatch {fn}")
            else:
                need(A4, "O" if op == 0x5b else "I")
                if cat(ft) != ("O" if op == 0x5b else "I"): err(pc, f"iput kind mismatch {fn}")
        elif op == 0x62: fc, fn, ft = Fd[w[pc + 1]]; put(A8, "O:" + ft)
        elif op == 0x69: need(A8, "O")
        elif op == 0x63: put(A8, "I")
        elif op == 0x6a: need(A8, "I")
        elif op == 0x60:
            fc, fn, ft = Fd[w[pc + 1]]; put(A8, "I")
            if cat(ft) != "I": err(pc, f"sget kind mismatch {fn}")
        elif op == 0x67:
            fc, fn, ft = Fd[w[pc + 1]]; need(A8, "I")
            if cat(ft) != "I": err(pc, f"sput kind mismatch {fn}")
        elif 0x32 <= op <= 0x37:
            need(A4, "I") if not (isobj(st[A4]) and op in (0x32, 0x33)) else None; need(B4, "I") if not (isobj(st[B4]) and op in (0x32, 0x33)) else None
            flow(pc + s16(w[pc + 1]), st)
        elif 0x38 <= op <= 0x3d:
            if not (isobj(st[A8]) or isint(st[A8])): err(pc, f"if-z on {st[A8]}")
            flow(pc + s16(w[pc + 1]), st)
        elif op in (0x6e, 0x6f, 0x70, 0x71, 0x72, 0x74):
            if op == 0x74: cnt = A8; r = list(range(w[pc + 2], w[pc + 2] + cnt)); op = 0x6e
            else: cnt = B4; r = [w[pc + 2] & 0xf, (w[pc + 2] >> 4) & 0xf, (w[pc + 2] >> 8) & 0xf, w[pc + 2] >> 12, A4][:cnt]
            mc, mn, (mr, mps, _) = Md[w[pc + 1]]
            exp = ([] if op == 0x71 else ["THIS"]) + mps
            regs_needed = sum(2 if cat(t) == "W" else 1 for t in exp)
            if regs_needed != cnt: err(pc, f"arg count {cnt} != {regs_needed} for {mc}->{mn}")
            k = 0
            for t in exp:
                if t == "THIS":
                    v = st[r[k]]
                    if mn == "<init>":
                        if not v.startswith("U"): err(pc, f"<init> on {v}")
                        else:
                            for j in range(regs):
                                if st[j] == v: st[j] = "O:" + v[2:]
                    elif not v.startswith("O"): err(pc, f"this v{r[k]} is {v} for {mn}")
                    k += 1
                elif cat(t) == "W":
                    if not (st[r[k]] == "J" and st[r[k + 1]] == "J2" and r[k + 1] == r[k] + 1): err(pc, f"wide arg bad for {mn}")
                    k += 2
                else:
                    need(r[k], cat(t)); k += 1
            if outs < cnt: err(pc, "outs too small")
            res = None if mr == "V" else cat(mr)
            throws = True
        else:
            err(pc, f"unhandled {op:#x}")
        if throws:
            for s_, e_, h in tries:
                if s_ <= pc < e_: flow(h, [v if not v.startswith("U") else "?" for v in st])
        if not term and nxt < n:
            last[nxt] = res
            flow(nxt, st)
        elif not term and nxt >= n:
            err(pc, "falls off end")
last = {}
for i in range(nc):
    base = co + 32 * i; cname = T[u4(base)]; cd = u4(base + 24)
    o = cd; sf, o = uleb(o); inf, o = uleb(o); dm, o = uleb(o); vm, o = uleb(o)
    for _ in range(sf + inf): _, o = uleb(o); _, o = uleb(o)
    for grp in (dm, vm):
        idx = 0
        for _ in range(grp):
            di, o = uleb(o); acc, o = uleb(o); cof, o = uleb(o); idx += di
            mc, mn, proto = Md[idx]; assert mc == cname
            last = {}
            if cof: verify(cname, mn, proto, acc, cof)
    print("class", cname, "super", T[u4(base + 8)], "ifaces", tlist(u4(base + 12)), "ann", u4(base + 20) != 0)
print("ERRORS:" if errors else "no errors", *errors, sep="\n")

"""Print REF=x,y,rot moves for OpenSwitch 8:2 (feed to the layout-placement skill's move.py).
Positions are worked out from the netlist (expect_all.net), so refs follow the schematic."""
import collections, sys
X0, Y0 = 50, 40
nets = {}; anon = 0
for line in open("expect_all.net"):
    if ":" not in line: continue
    n, pins = line.rsplit(":", 1); n = n.strip()
    if n == "-": anon += 1; n = f"~{anon}"
    nets[n] = pins.split()
net_of = {p: n for n, ps in nets.items() for p in ps}
on = lambda net, pre: [p.split(".")[0] for p in nets[net] if p.startswith(pre)]
out = {}
def raw(ref, x, y, rot=0):
    assert ref not in out, ref
    out[ref] = (round(X0 + x, 3), round(Y0 + y, 3), rot % 360)
def two(ref, x, y, pad, side):
    """2-pin part whose `pad` faces side: l r u d."""
    rot = {"l": 0, "d": 90, "r": 180, "u": 270}[side]
    raw(ref, x, y, rot + (0 if pad == 1 else 180))
def facing(ref, x, y, net, side):
    two(ref, x, y, 1 if net_of[ref + ".1"] == net else 2, side)

SIG = ["Y", "PB", "PR", "CV", "L", "R"]
def jacks(c, y0, prefix, refs):
    for k, s in enumerate(SIG):
        left = k < 3; y = y0 + 14 * (k % 3); net = f"{prefix}_{s}"
        raw(refs[k], c + (-7 if left else 7), y, 270 if left else 90)
        facing(on(net, "D")[0], c, y + (-2 if left else 2), net, "d" if left else "u")
CX = [26, 60, 94, 128]
for n in range(1, 9):
    c = CX[(n - 1) % 4]; top = n <= 4; y0 = 13 if top else 84
    jacks(c, y0, f"IN{n}", [f"J{n}{k}" for k in range(1, 7)])
    r = on(f"LED{n}", "R")[0]; led = nets[net_of[r + ".2"]]; led = [p for p in led if p.startswith("LD")][0].split(".")[0]
    two(led, c - 17, y0 + 11, 2, "d"); two(r, c - 17, y0 + 14.6, 2, "u")
jacks(172, 13, "OUTA", [f"J9{k}" for k in range(1, 7)])
jacks(172, 84, "OUTB", [f"J10{k}" for k in range(1, 7)])

YC = 62.5
PINS_TOP = [(-5, 3), (-3, 2), (-1, 1), (1, 4)]
PINS_BOT = [(-5, 5), (-3, 7), (-1, 8), (1, 6)]
def mux(u, x, sig, sense=False):
    raw(u, x, YC, 90)
    if not sig: return
    for row, dy, side in ((PINS_TOP, -8.9, "u"), (PINS_BOT, 8.9, "d")):
        for dx, n in row:
            net = f"IN{n}_{sig}"
            rs = on(net, "R")
            term = [r for r in rs if "GND" in (net_of[r + ".1"], net_of[r + ".2"])][0]
            facing(term, x + dx, YC + dy, net, side)
            if sense:
                tap = [r for r in rs if r != term][0]
                facing(tap, x + dx, YC + dy * 11.9 / 8.9, net, "d" if side == "u" else "u")
def video(u, amp, x, sig, res, caps, sense=False):
    """res: in-pulldown, RF, RG, Cpk, RoutA, RoutB; caps: 3 on +5VA then 3 on -4VA."""
    mux(u, x, sig, sense)
    raw(amp, x + 13, YC, 0)
    two(res[0], x + 7.2, YC + 1.3, 1, "u"); two(res[1], x + 13.2, YC + 4.2, 1, "l")
    two(res[2], x + 7.7, YC - 2.2, 1, "r"); two(res[3], x + 7.7, YC - 3.9, 1, "r")
    two(res[4], x + 18.5, YC + 0.4, 1, "l"); two(res[5], x + 18.5, YC + 2.2, 1, "l")
    two(caps[0], x - 4.6, YC - 3.6, 1, "r"); two(caps[1], x + 14.7, YC - 3.6, 1, "r"); two(caps[2], x + 11.4, YC - 3.6, 1, "r")
    two(caps[3], x + 4.6, YC + 3.6, 2, "l"); two(caps[4], x + 9.7, YC + 4.2, 2, "r"); two(caps[5], x + 10.6, YC + 5.9, 2, "r")
R = lambda a: [f"R{a}", f"R{a+1}", f"R{a+2}", None, f"R{a+3}", f"R{a+4}"]
def rr(a, c): v = R(a); v[3] = c; return v
C = lambda a: [f"C{k}" for k in range(a, a + 6)]
video("U3", "U13", 9, "PR", rr(75, "C15"), C(16))
video("U2", "U12", 34.5, "PB", rr(70, "C8"), C(9))
video("U1", "U11", 60, "Y", rr(65, "C1"), C(2), True)
video("U4", "U14", 99.5, "CV", rr(80, "C22"), C(23), True)
for u, x, cp, cn in (("U7", 87, "C39", "C40"), ("U8", 126, "C44", "C45")):
    mux(u, x, None); two(cp, x - 4.6, YC - 3.6, 1, "r"); two(cn, x + 4.6, YC + 3.6, 2, "l")
def audio(u, amp, x, sig, r, c):
    mux(u, x, sig); raw(amp, x + 13, YC, 0)
    two(f"R{r}", x + 7.2, YC + 1.3, 1, "u")
    two(f"R{r+1}", x + 9.0, YC - 3.8, 1, "r"); two(f"R{r+2}", x + 18.5, YC - 0.6, 1, "l")
    two(f"C{c}", x - 4.6, YC - 3.6, 1, "r"); two(f"C{c+1}", x + 14.7, YC - 3.8, 1, "r")
    two(f"C{c+2}", x + 4.6, YC + 3.6, 2, "l"); two(f"C{c+3}", x + 9.7, YC + 4.2, 2, "r")
audio("U5", "U15", 138.5, "L", 85, 29); audio("U6", "U16", 166, "R", 88, 33)

mx, my = 150, 27
raw("U10", mx, my)
m = lambda ref, dx, dy, pad, side: two(ref, mx + dx, my + dy, pad, side)
m("C56", -6.9, -3, 1, "r"); m("C57", -3, -6.9, 1, "d"); m("C58", 3, 6.9, 1, "u"); m("C59", 6.9, -3, 1, "l")
m("C60", -6.9, 1.2, 1, "r"); m("C61", -6.9, -4.7, 1, "r"); m("C62", -6.9, -0.5, 1, "r")
m("R91", -6.9, 2.9, 2, "r"); m("C38", -8, 6.1, 2, "u"); m("R92", -6.2, 6.1, 1, "u"); m("C37", -8, 9.4, 1, "u")
m("R95", -2.9, 6.9, 2, "u"); m("C43", -2.9, 10.2, 2, "u"); m("R96", -4.6, 9.4, 1, "u"); m("C42", -2.9, 13.5, 1, "u")
m("R93", -8, 13, 2, "d"); m("R94", -6.3, 13, 1, "d"); m("C41", -4.6, 13, 1, "d")
raw("U22", mx + 6.3, my + 8.3); m("C54", 6.3, 11.2, 1, "l"); m("C55", 6.3, 12.9, 1, "r")
m("R101", 1.0, 10.6, 2, "u"); m("R102", 2.7, 10.6, 2, "u")
raw("J3", 147.3, 44.6, 90); raw("TP3", 142.4, 20)
raw("J2", 150, 6.5, 90); raw("SW1", 144.6, 14)
for k, r in enumerate(("R117", "R114", "R118", "R115", "R116", "R119")): two(r, 149.3 + 1.8 * k, 11.2, 2, "u")
two("R103", 150.4, 17, 1, "l")
for k, (x, y) in enumerate(((5, 5), (77, 5), (144.5, 5), (189, 5), (5, 120), (77, 120), (144.5, 120), (189, 120))): raw(f"H{k+1}", x, y)

Y0 += 3   # everything below the mux strip
raw("J1", 153.5, 118.4); raw("U20", 153.5, 109.4)
two("R97", 149.6, 111.9, 1, "r"); two("R98", 157.4, 111.9, 1, "l")
two("F1", 147, 108.6, 1, "d"); two("D100", 144.2, 108.6, 1, "u"); two("FB1", 147, 104.2, 1, "d")
two("C46", 144.6, 104.2, 1, "u"); two("C47", 149, 104.2, 1, "u"); two("FB2", 147, 100.8, 1, "d")
two("C48", 144.6, 100.8, 1, "u"); two("C49", 149, 100.8, 1, "u")
raw("U21", 151, 94)
two("C50", 148, 93.2, 1, "r"); two("C52", 148, 94.9, 1, "r"); two("C53", 148, 96.6, 2 if net_of["C53.2"] == "-4VA" else 1, "r")
two("C51", 153.8, 93.4, 1, "u"); two("R99", 151.2, 96.6, 2, "r"); two("R100", 153.8, 96.8, 1, "u")
raw("SW2", 147.5, 80); two("LD9", 157, 80, 2, "d"); two("R112", 157, 83.6, 2, "u")
two("LD10", 157, 103, 2, "d"); two("R113", 157, 106.4, 2, "u")
raw("TP1", 155.6, 89); raw("TP2", 143, 92); raw("TP4", 143, 95)
parts = {p.split(".")[0] for ps in nets.values() for p in ps}
print("unplaced:", sorted(parts - set(out)), file=sys.stderr)
print(" ".join(f"{r}={x},{y},{a}" for r, (x, y, a) in out.items()))

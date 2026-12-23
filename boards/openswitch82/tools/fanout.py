"""Drop scripted power/ground fan-out (short tracks + plane vias) on the open board over KiCad IPC.
Usage: run.sh-env python fanout.py <layout-placement/scripts> <board> ; removes old tracks/vias first."""
import sys
sys.path.insert(0, sys.argv[1])
import ipc_board
from kipy.board_types import Track, Via, BoardLayer
from kipy.geometry import Vector2
b = ipc_board.load(sys.argv[2])["board"]
nets = {n.name: n for n in b.get_nets()}
X0, Y0, YC = 50, 40, 62.5
items = []
v2 = lambda x, y: Vector2.from_xy(round((X0 + x) * 1e6), round((Y0 + y) * 1e6))
def trk(net, *pts, w=0.25):
    for p, q in zip(pts, pts[1:]):
        t = Track(); t.start = v2(*p); t.end = v2(*q); t.width = round(w * 1e6); t.layer = BoardLayer.BL_F_Cu; t.net = nets[net]; items.append(t)
def via(net, x, y):
    v = Via(); v.position = v2(x, y); v.diameter = 600000; v.drill_diameter = 300000; v.net = nets[net]; items.append(v)
def mux(x, terms, sense=False, e_gnd=False):
    P = lambda dx, dy: (x + dx, YC + dy)
    trk("+5VA", P(-3.825, -3.6), P(-3.2, -3.2), P(-2.275, -3.2)); trk("+5VA", P(-3.825, -3.6), P(-3.825, -2.2)); via("+5VA", *P(-3.825, -2.2))
    trk("GND", P(-5.375, -3.6), P(-5.375, -2.2)); via("GND", *P(-5.375, -2.2))
    trk("-4VA", P(1.625, 3), P(1.625, 4.35), P(3.0, 4.35), P(3.825, 3.6)); trk("-4VA", P(3.825, 3.6), P(3.825, 5.0)); via("-4VA", *P(3.825, 5.0))
    trk("GND", P(5.375, 3.6), P(5.375, 5.0)); via("GND", *P(5.375, 5.0))
    trk("GND", P(2.275, 2.9), P(2.275, 1.45)); via("GND", *P(2.275, 1.45))
    if e_gnd: trk("GND", P(0.975, 2.9), P(0.975, 1.45), P(2.275, 1.45))
    if terms:
        for dx in (-5, -3, -1, 1):
            for s in (-1, 1): trk("GND", P(dx, s * 8.075), P(dx, s * 6.95)); via("GND", *P(dx, s * 6.95))
def video(x):
    mux(x, True); P = lambda dx, dy: (x + dx, YC + dy)
    trk("+5VA", P(15.475, -0.635), P(15.475, -3.6), P(16.8, -3.6)); via("+5VA", *P(16.8, -3.6))
    trk("+5VA", P(12.175, -3.6), P(12.175, -5.0)); via("+5VA", *P(12.175, -5.0))
    trk("GND", P(13.925, -3.6), P(13.925, -5.0)); via("GND", *P(13.925, -5.0))
    trk("GND", P(10.625, -3.6), P(10.625, -5.0)); via("GND", *P(10.625, -5.0))
    trk("GND", P(6.925, -3.9), P(5.7, -3.05)); trk("GND", P(6.925, -2.2), P(5.7, -3.05)); via("GND", *P(5.7, -3.05))
    trk("-4VA", P(10.525, 1.905), P(10.475, 4.2), P(11.375, 5.9), P(12.7, 5.9)); via("-4VA", *P(12.7, 5.9))
    trk("GND", P(8.925, 4.2), P(8.5, 5.6)); trk("GND", P(9.825, 5.9), P(8.5, 5.6)); via("GND", *P(8.5, 5.6))
    trk("GND", P(7.2, 2.125), P(7.2, 3.3)); via("GND", *P(7.2, 3.3))
def audio(x):
    mux(x, True); P = lambda dx, dy: (x + dx, YC + dy)
    trk("+5VA", P(15.475, -1.905), P(15.475, -3.8), P(16.8, -3.8)); via("+5VA", *P(16.8, -3.8))
    trk("GND", P(13.925, -3.8), P(13.925, -5.1)); via("GND", *P(13.925, -5.1))
    trk("-4VA", P(10.525, 1.905), P(10.475, 4.2), P(10.475, 5.5)); via("-4VA", *P(10.475, 5.5))
    trk("GND", P(8.925, 4.2), P(8.925, 5.5)); via("GND", *P(8.925, 5.5))
    trk("GND", P(7.2, 2.125), P(7.2, 3.3)); via("GND", *P(7.2, 3.3))
for x in (9, 34.5, 60, 99.5): video(x)
for x in (87, 126): mux(x, False, e_gnd=True)
for x in (138.5, 166): audio(x)
for c in (26, 60, 94, 128, 172):          # ESD diode grounds
    for y0 in (13, 84):
        for k in range(3):
            for s in (-1, 1):
                y = y0 + 14 * k; trk("GND", (c, y + s * 3.05), (c, y + s * 4.1), w=0.3); via("GND", c, y + s * 4.1)
pos = {}
for f in b.get_footprints():
    r = f.reference_field.text.value
    for p in f.definition.pads: pos.setdefault((r, p.number), (p.position.x / 1e6 - X0, p.position.y / 1e6 - Y0, p.net.name))
def tap(ref, pad, dx, dy, w=0.25):
    x, y, net = pos[ref, str(pad)]
    trk(net, (x, y), (x + dx, y + dy), w=w); via(net, x + dx, y + dy)
def gnd(ref, dx, dy, w=0.25):
    pad = next(p for p in ("1", "2") if pos[ref, p][2] == "GND"); tap(ref, pad, dx, dy, w)
for pin, dx, dy in ((8, 1.4, 0), (23, 0, -1.4), (35, -1.4, 0), (47, 0, 1.4)): tap("U10", pin, dx, dy, 0.2)
gnd("C56", -1.0, -0.85); gnd("C61", -1.0, 0); gnd("C60", -1.0, 0); gnd("C62", -1.0, 0)
gnd("C57", 0, -1.05); gnd("C59", 0, -1.1); gnd("C58", 0, 1.0); gnd("C37", 0, 1.0); gnd("C42", 1.1, 0); gnd("C41", 0, -0.95); gnd("R94", 0, -1.0)
tap("U22", 2, 1.14, 0); gnd("C54", 0.95, 0); gnd("C55", -1.0, 0); gnd("R103", 1.0, 0)
for k in range(1, 11): gnd(f"LD{k}", 0, -1.1)
tap("J1", "A1", 0, -1.2, 0.3); tap("J1", "A12", 0, -1.2, 0.3)
gnd("D100", 0, 1.4, 0.4); gnd("C46", -1.35, 0); gnd("C48", -1.35, 0); gnd("C47", 1.35, 0); gnd("C49", 1.35, 0)
tap("U20", 2, 1.14, 0)
trk("GND", pos["U21", "2"][:2], (151, 96.6 + 0), (151, 97.4), w=0.25); via("GND", 151, 96.6); via("GND", 151, 97.4)
gnd("C50", -1.1, 0); gnd("C52", -1.1, 0); gnd("C53", -1.1, 0); gnd("R100", 0, 1.0); gnd("R97", -1.05, 0); gnd("R98", 1.05, 0)
tap("C49", 1, 0, -1.2, 0.35); tap("C53", 2 if pos["C53", "2"][2] == "-4VA" else 1, 0, 1.0, 0.35)   # rails into their planes
tap("TP1", 1, 0, -1.3, 0.35); tap("TP2", 1, 0, 1.3, 0.35)
trk("USB_D-", (158.9, 41), (158.9, 78), w=0.2); trk("USB_D+", (159.35, 41), (159.35, 78), w=0.2)
old = list(b.get_tracks()) + list(b.get_vias())
if old: b.remove_items(old)
made = b.create_items(items)
print("removed", len(old), "made", len(made), "of", len(items)); b.save()

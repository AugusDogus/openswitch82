"""Mux address/enable bus: straight B.Cu lines under the mux bodies, one via per pin. Rips what it displaces."""
import sys
sys.path.insert(0, sys.argv[1])
import ipc_board
from shapely.geometry import LineString, Point
from kipy.board_types import Track, Via, BoardLayer
from kipy.geometry import Vector2
b = ipc_board.load(sys.argv[2])["board"]
nets = {n.name: n for n in b.get_nets()}
X0, Y0, YC = 50, 40, 62.5
F, B = BoardLayer.BL_F_Cu, BoardLayer.BL_B_Cu
new = []; geo = []
v2 = lambda x, y: Vector2.from_xy(round((X0 + x) * 1e6), round((Y0 + y) * 1e6))
def trk(net, layer, *pts, w=0.2):
    for p, q in zip(pts, pts[1:]):
        t = Track(); t.start = v2(*p); t.end = v2(*q); t.width = round(w * 1e6); t.layer = layer; t.net = nets[net]; new.append(t)
        geo.append((net, layer, LineString([(X0 + p[0], Y0 + p[1]), (X0 + q[0], Y0 + q[1])]).buffer(w / 2)))
def via(net, x, y):
    v = Via(); v.position = v2(x, y); v.diameter = 600000; v.drill_diameter = 300000; v.net = nets[net]; new.append(v)
    for l in (F, B): geo.append((net, l, Point(X0 + x, Y0 + y).buffer(0.3)))
VID = [9, 34.5, 60, 99.5]; AUD = [138.5, 166]
for net, dx, dy in (("MUX_A0", 0.975, -1.6), ("MUX_A1", 1.625, -0.95), ("MUX_A2", 2.275, -0.3)):
    for x in VID + AUD: trk(net, F, (x + dx, YC - 2.7), (x + dx, YC + dy)); via(net, x + dx, YC + dy)
    trk(net, B, (VID[0] + dx, YC + dy), (AUD[-1] + dx, YC + dy))
for net, xs in (("VID_EN_N", VID), ("AUD_EN_N", AUD)):
    for x in xs: trk(net, F, (x + 0.975, YC + 2.7), (x + 0.975, YC + 1.25)); via(net, x + 0.975, YC + 1.25); trk(net, B, (x + 0.975, YC + 1.25), (x + 0.975, YC + 0.45))
    trk(net, B, (xs[0] + 0.975, YC + 0.45), (xs[-1] + 0.975, YC + 0.45))
bus = {n for n, _, _ in geo}
rip = set()
tr, vi = list(b.get_tracks()), list(b.get_vias())
for t in tr:
    if t.net.name in bus: continue
    g = LineString([(t.start.x / 1e6, t.start.y / 1e6), (t.end.x / 1e6, t.end.y / 1e6)]).buffer(t.width / 2e6)
    if any(l == t.layer and g.distance(q) < 0.2 for _, l, q in geo): rip.add(t.net.name)
for v in vi:
    if v.net.name in bus: continue
    g = Point(v.position.x / 1e6, v.position.y / 1e6).buffer(0.3)
    if any(g.distance(q) < 0.2 for _, l, q in geo): rip.add(v.net.name)
print("displaced:", " ".join(sorted(rip)))
if "--apply" in sys.argv:
    assert not rip & {"GND", "+5VA", "-4VA"}, rip
    b.remove_items([i for i in tr + vi if i.net.name in rip | bus]); made = b.create_items(new); print("made", len(made), "of", len(new)); b.save()

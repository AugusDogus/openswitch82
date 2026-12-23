"""LED lines round the board edge: LED1-4 on F.Cu (top), LED5-8 on B.Cu (top, left, bottom). Static signals, kept out of the video strip."""
import sys
sys.path.insert(0, sys.argv[1])
import ipc_board
from shapely.geometry import LineString, Point
from kipy.board_types import Track, Via, BoardLayer
from kipy.geometry import Vector2
b = ipc_board.load(sys.argv[2])["board"]
nets = {n.name: n for n in b.get_nets()}
X0, Y0, H = 50, 40, 125
F, B = BoardLayer.BL_F_Cu, BoardLayer.BL_B_Cu
new, geo = [], []
v2 = lambda x, y: Vector2.from_xy(round((X0 + x) * 1e6), round((Y0 + y) * 1e6))
def trk(net, layer, *pts, w=0.15):
    for p, q in zip(pts, pts[1:]):
        t = Track(); t.start = v2(*p); t.end = v2(*q); t.width = round(w * 1e6); t.layer = layer; t.net = nets[net]; new.append(t)
        geo.append((net, layer, LineString([p, q]).buffer(w / 2)))
def via(net, x, y):
    v = Via(); v.position = v2(x, y); v.diameter = 600000; v.drill_diameter = 300000; v.net = nets[net]; new.append(v)
    for l in (F, B): geo.append((net, l, Point(x, y).buffer(0.3)))
YS = float(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3][0].isdigit() else 17.0
D = [0.6, 0.9, 1.2, 1.5]
# LED1 outermost .. LED4 innermost, as LED4 leaves the ring first
for k, (net, xe) in enumerate((("LED1", 9), ("LED2", 43), ("LED3", 81.5), ("LED4", 111))):
    d = D[k]; x = 161.05 - 0.55 * k; yv = 6.4 - 0.8 * k
    trk(net, B, (x, YS), (x, yv)); via(net, x, yv)
    trk(net, F, (x, yv), (x, d + 0.5), (x - 0.5, d), (xe, d))
for k, (net, xe) in enumerate((("LED8", 111), ("LED7", 81.5), ("LED6", 43), ("LED5", None))):
    d = D[k]; x = 162.65 - 0.35 * k; c = 3.6 + 0.4243 * k - d
    pts = [(x, YS), (x, d + 0.5), (x - 0.5, d), (c, d), (d, c)]
    trk(net, B, *(pts + ([(d, 97)] if xe is None else [(d, H - c), (c, H - d), (xe, H - d)])))
hit = set()
for t in b.get_tracks():
    if t.net.name.startswith("LED") and t.net.name != "LED_MAN": continue
    g = LineString([(t.start.x / 1e6 - X0, t.start.y / 1e6 - Y0), (t.end.x / 1e6 - X0, t.end.y / 1e6 - Y0)]).buffer(t.width / 2e6)
    hit |= {(t.net.name, n) for n, l, q in geo if l == t.layer and g.distance(q) < 0.15}
for v in b.get_vias():
    g = Point(v.position.x / 1e6 - X0, v.position.y / 1e6 - Y0).buffer(0.3)
    hit |= {(v.net.name, n) for n, l, q in geo if v.net.name != n and g.distance(q) < 0.15}
for p in b.get_pads():
    g = Point(p.position.x / 1e6 - X0, p.position.y / 1e6 - Y0).buffer(0.9)
    hit |= {(p.net.name, "pad", n) for n, l, q in geo if p.net.name != n and g.distance(q) < 0.15}
print("hits:", sorted(hit))
if "--apply" in sys.argv:
    assert not [h for h in hit if h[1] != "pad"]  # pads are checked by DRC
    old = [t for t in list(b.get_tracks()) + list(b.get_vias()) if t.net.name in {n for n, _, _ in geo}]
    if old: b.remove_items(old)
    print("made", len(b.create_items(new)), "of", len(new)); b.save()

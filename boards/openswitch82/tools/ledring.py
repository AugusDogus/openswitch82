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
        if p == q: continue
        t = Track(); t.start = v2(*p); t.end = v2(*q); t.width = round(w * 1e6); t.layer = layer; t.net = nets[net]; new.append(t)
        geo.append((net, layer, LineString([p, q]).buffer(w / 2)))
def via(net, x, y):
    v = Via(); v.position = v2(x, y); v.diameter = 600000; v.drill_diameter = 300000; v.net = nets[net]; new.append(v)
    for l in (F, B): geo.append((net, l, Point(x, y).buffer(0.3)))
D = [0.6, 0.9, 1.2, 1.5]
# LED1-4: MCU left side, west and north on B.Cu, then the ring on F.Cu. LED1 outermost: LED4 leaves first
for k, (net, pin, vy, by, xe) in enumerate((("LED1", 26.25, 25.95, 25.95, 9), ("LED2", 26.75, 26.95, 27.1, 43),
                                            ("LED3", 28.75, 28.6, 28.75, 81.5), ("LED4", 29.75, 29.4, 29.4, 111))):
    d = D[k]; x = 140.6 - 0.55 * k; yv = 10 + 0.8 * k; vx = 147.24
    trk(net, F, (145.84, pin), (vx - abs(pin - vy), pin), (vx, vy)); via(net, vx, vy)
    trk(net, B, (vx, vy), (vx - 0.3, by), (x + 0.5, by), (x, by - 0.5), (x, yv)); via(net, x, yv)
    trk(net, F, (x, yv), (x, d + 0.5), (x - 0.5, d), (xe, d))
# LED5-8: MCU top side on F.Cu, then the ring on B.Cu, down the left edge and along the bottom. LED5 innermost
for k, (net, px, xe) in enumerate((("LED5", 150.75, None), ("LED6", 151.25, 43), ("LED7", 151.75, 81.5), ("LED8", 152.25, 111))):
    d = D[3 - k]; x = 160.4 + 0.55 * k; yh = 19.6 + 0.35 * k; yv = 17.5 - 0.8 * k; c = 3.6 + 0.4243 * (3 - k) - d
    trk(net, F, (px, 22.84), (px, yh + 0.4), (px + 0.4, yh), (x - 0.4, yh), (x, yh - 0.4), (x, yv)); via(net, x, yv)
    pts = [(x, yv), (x, d + 0.5), (x - 0.5, d), (c, d), (d, c)]
    if xe is None: trk(net, B, *pts, (d, 97), (3.93, 99.43), (7.3, 99.43)); via(net, 7.3, 99.43); trk(net, F, (7.3, 99.43), (9, 99.43))
    else:
        rx = {"LED6": 43, "LED7": 77, "LED8": 111}[net]
        trk(net, B, *pts, (d, H - c), (c, H - d), (xe - 0.5, H - d), (xe, H - d - 0.5), (xe, 122.3)); via(net, xe, 122.3)
        trk(net, F, (xe, 122.3), (xe, 99.43 + xe - rx), (rx, 99.43))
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
    only = [a[7:].split(",") for a in sys.argv if a.startswith("--only=")]
    if only: new[:] = [i for i in new if i.net.name in only[0]]; geo[:] = [g for g in geo if g[0] in only[0]]
    old = [t for t in list(b.get_tracks()) + list(b.get_vias()) if t.net.name in {n for n, _, _ in geo}]
    if old: b.remove_items(old)
    print("made", len(b.create_items(new)), "of", len(new)); b.save()

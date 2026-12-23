"""Add short 45-degree GND spokes to through-hole pads named REF.PAD@x,y (board-local mm), on each outer layer where clear."""
import sys, math
sys.path.insert(0, sys.argv[1])
import ipc_board
from shapely.geometry import LineString, Point, Polygon
from kipy.board_types import Track, BoardLayer
from kipy.geometry import Vector2
b = ipc_board.load(sys.argv[2])["board"]
F, B = BoardLayer.BL_F_Cu, BoardLayer.BL_B_Cu
obs = []; gnd = None
for p in b.get_pads():
    if p.net.name == "GND": gnd = p.net; continue
    for l in (F, B):
        s = b.get_pad_shapes_as_polygons(p, l)
        if s: obs.append((l, Polygon([(n.point.x / 1e6, n.point.y / 1e6) for n in s.outline.nodes])))
for t in b.get_tracks():
    if t.net.name != "GND": obs.append((t.layer, LineString([(t.start.x / 1e6, t.start.y / 1e6), (t.end.x / 1e6, t.end.y / 1e6)]).buffer(t.width / 2e6)))
for v in b.get_vias():
    if v.net.name != "GND": obs += [(l, Point(v.position.x / 1e6, v.position.y / 1e6).buffer(0.3)) for l in (F, B)]
new = []; L = float(sys.argv[3])
for a in sys.argv[4:]:
    x, y = map(float, a.split(",")); x += 50; y += 40
    for l in (F, B):
        n = 0
        for deg in range(0, 360, 15):
            q = (x + L * math.cos(math.radians(deg)), y + L * math.sin(math.radians(deg)))
            g = LineString([(x, y), q]).buffer(0.125)
            if q[1] > 164.3 or any(k == l and o.distance(g) < 0.45 for k, o in obs): continue
            if any(abs(deg - d) < 60 for d in ([] if n == 0 else [last])): continue
            t = Track(); t.start = Vector2.from_xy(round(x * 1e6), round(y * 1e6)); t.end = Vector2.from_xy(round(q[0] * 1e6), round(q[1] * 1e6)); t.width = 250000; t.layer = l; t.net = gnd
            new.append(t); last = deg; n += 1
            if n == 3: break
        print(a, "F" if l == F else "B", n)
b.create_items(new); b.save()

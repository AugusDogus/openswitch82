"""Give each listed pad (REF.PAD) of a plane net a short F.Cu stub and a via, at the nearest spot clear of all copper."""
import sys, math
sys.path.insert(0, sys.argv[1])
import ipc_board
from shapely.geometry import LineString, Point, Polygon
from kipy.board_types import Track, Via, BoardLayer
from kipy.geometry import Vector2
b = ipc_board.load(sys.argv[2])["board"]
net, want, R = sys.argv[3], sys.argv[4].split(","), 0.3
F = BoardLayer.BL_F_Cu
obs = []  # (net, on_F, through, shape)
pads = {}
for f in b.get_footprints():
    for p in f.definition.pads:
        s = None
        for l in (F, BoardLayer.BL_B_Cu):
            poly = b.get_pad_shapes_as_polygons(p, l)
            if poly:
                s = Polygon([(n.point.x / 1e6, n.point.y / 1e6) for n in poly.outline.nodes])
                obs.append((p.net.name, l, s))
        pads[f"{f.reference_field.text.value}.{p.number}"] = (p.net, p.position.x / 1e6, p.position.y / 1e6)
for t in b.get_tracks(): obs.append((t.net.name, t.layer, LineString([(t.start.x / 1e6, t.start.y / 1e6), (t.end.x / 1e6, t.end.y / 1e6)]).buffer(t.width / 2e6)))
for v in b.get_vias():
    for l in (F, BoardLayer.BL_B_Cu): obs.append((v.net.name, l, Point(v.position.x / 1e6, v.position.y / 1e6).buffer(R)))
vias = [Point(v.position.x / 1e6, v.position.y / 1e6) for v in b.get_vias()]
new = []
for w in want:
    n, x, y = pads[w]; assert n.name == net, (w, n.name)
    near = [o for o in obs if o[2].distance(Point(x, y)) < 5]
    best = None
    for i in range(6, 40):
        r = i * 0.1
        for a in range(0, 360, 15):
            q = (x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))); g = Point(q).buffer(R); s = LineString([(x, y), q]).buffer(0.15)
            if any(o[2].distance(g) < (0.2 if o[0] != net else 0) for o in near): continue
            if any(o[0] == net and o[2].intersects(g) for o in near): continue
            if any(o[0] != net and o[1] == F and o[2].distance(s) < 0.16 for o in near): continue
            best = q; break
        if best: break
    print(w, best and (round(best[0] - 50, 2), round(best[1] - 40, 2)))
    if not best: continue
    v = Via(); v.position = Vector2.from_xy(round(best[0] * 1e6), round(best[1] * 1e6)); v.diameter = 600000; v.drill_diameter = 300000; v.net = n
    t = Track(); t.start = Vector2.from_xy(round(x * 1e6), round(y * 1e6)); t.end = v.position; t.width = 300000; t.layer = F; t.net = n
    new += [v, t]; g = Point(best).buffer(R)
    obs += [(net, F, g), (net, BoardLayer.BL_B_Cu, g), (net, F, LineString([(x, y), best]).buffer(0.15))]
print("made", len(b.create_items(new))); b.save()

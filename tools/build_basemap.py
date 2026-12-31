"""US outline (contiguous states) in plain lon/lat, cropped exactly to the scatter axes. Source: Power BI's own usa.states.topo.json."""
import json, sys, os
from PIL import Image, ImageDraw
LON, LAT = (-126.0, -66.0), (24.0, 50.0)
SRC = r"C:\Program Files\Microsoft Power BI Desktop\bin\WebView2Resources\minerva\sharedresources\Shapemaps\usa.states.topo.json"
def load():
    t = json.load(open(SRC, encoding="utf-8-sig")); tr = t.get("transform"); arcs = []
    for a in t["arcs"]:
        x = y = 0; o = []
        for p in a:
            if tr: x += p[0]; y += p[1]; o.append((x * tr["scale"][0] + tr["translate"][0], y * tr["scale"][1] + tr["translate"][1]))
            else: o.append(tuple(p[:2]))
        arcs.append(o)
    return t, arcs
def ring(arcs, ids):
    r = []
    for i in ids:
        a = arcs[i] if i >= 0 else arcs[~i][::-1]
        r += a if not r else a[1:]
    return r
if __name__ == "__main__":
    t, arcs = load(); xs = [p[0] for a in arcs for p in a]; ys = [p[1] for a in arcs for p in a]
    print("bounds", min(xs), max(xs), min(ys), max(ys), list(t["objects"]))
    g = next(iter(t["objects"].values()))["geometries"]; print(len(g), g[0].get("properties"), g[0].get("id"))
    if max(xs) > 200: sys.exit("projected coordinates, not lon/lat")
    W, H, S = 1800, 975, 2; im = Image.new("RGB", (W * S, H * S), "#FFFFFF"); d = ImageDraw.Draw(im)
    pt = lambda p: ((p[0] - LON[0]) / (LON[1] - LON[0]) * W * S, (LAT[1] - p[1]) / (LAT[1] - LAT[0]) * H * S)
    for x in g:
        polys = [x["arcs"]] if x["type"] == "Polygon" else x.get("arcs", [])
        for pl in polys:
            q = [pt(p) for p in ring(arcs, pl[0])]
            if len(q) > 2: d.polygon(q, fill="#EDF1F5"); d.line(q + [q[0]], fill="#C5D0DB", width=4)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Flights_Performance.Report", "StaticResources", "RegisteredResources", "us_basemap.png")
    im.resize((W, H), Image.LANCZOS).quantize(32).save(out, optimize=True); print("written", os.path.getsize(out))

"""spec.json -> DXF"""
import sys, json, math
import ezdxf
from ezdxf import units, bbox
from ezdxf.math import Vec2, Matrix44

LAYERS = {"OUTLINE": (7, "CONTINUOUS", 50), "HIDDEN": (2, "DASHED", 25), "CENTER": (1, "CENTER", 18),
          "DIM": (3, "CONTINUOUS", 18), "TEXT": (4, "CONTINUOUS", 25), "HATCH": (8, "CONTINUOUS", 13)}

def calib(spec):
    c = spec.get("calib", {})
    s = c.get("px_per_mm")
    if not s and "p1" in c: s = math.dist(c["p1"], c["p2"]) / c["mm"]
    return (s or 1.0), c.get("origin_px", [0, 0])

class Ctx:
    def __init__(self, spec):
        self.s, self.o = calib(spec); self.default = spec.get("units", "px")
    def pt(self, p, u):
        if (u or self.default) == "mm": return Vec2(p)
        return Vec2((p[0]-self.o[0])/self.s, (self.o[1]-p[1])/self.s)
    def ln(self, v, u): return v if (u or self.default) == "mm" else v/self.s

def circle3(a, b, c):
    d = 2*(a.x*(b.y-c.y) + b.x*(c.y-a.y) + c.x*(a.y-b.y))
    if abs(d) < 1e-9: raise ValueError("arc3 points are collinear")
    q = lambda v: v.x*v.x + v.y*v.y
    return Vec2((q(a)*(b.y-c.y)+q(b)*(c.y-a.y)+q(c)*(a.y-b.y))/d,
                (q(a)*(c.x-b.x)+q(b)*(a.x-c.x)+q(c)*(b.x-a.x))/d)

def ang(c, p): return math.degrees(math.atan2(p.y-c.y, p.x-c.x)) % 360

def arc_between(msp, c, r, p, q, attr):
    """minor arc from p to q"""
    a, b = ang(c, p), ang(c, q)
    if (b-a) % 360 > 180: a, b = b, a
    return msp.add_arc(c, r, a, b, dxfattribs=attr)

def fillet(msp, l1, l2, r, attr):
    P1, D1 = Vec2(l1.dxf.start), Vec2(l1.dxf.end)-Vec2(l1.dxf.start)
    P2, D2 = Vec2(l2.dxf.start), Vec2(l2.dxf.end)-Vec2(l2.dxf.start)
    cr = lambda a, b: a.x*b.y - a.y*b.x
    X = P1 + D1*(cr(P2-P1, D2)/cr(D1, D2))
    ends, dirs = [], []
    for l in (l1, l2):
        a, b = Vec2(l.dxf.start), Vec2(l.dxf.end)
        near, far = ("start", "end") if (a-X).magnitude < (b-X).magnitude else ("end", "start")
        ends.append(near); dirs.append((Vec2(l.dxf.get(far))-X).normalize())
    half = math.acos(max(-1, min(1, dirs[0].dot(dirs[1])))) / 2
    t = r/math.tan(half); c = X + (dirs[0]+dirs[1]).normalize()*(r/math.sin(half))
    T = [X + d*t for d in dirs]
    for l, n, p in zip((l1, l2), ends, T): l.dxf.set(n, (p.x, p.y, 0))
    return arc_between(msp, c, r, T[0], T[1], attr)

def build(spec, out):
    base = spec.get("base")
    if base:
        doc = ezdxf.readfile(base)
    else:
        doc = ezdxf.new("R2018", setup=True); doc.units = units.MM
    for n, (col, lt, lw) in LAYERS.items():
        if n not in doc.layers:
            doc.layers.add(n, color=col, linetype=lt if lt in doc.linetypes else "CONTINUOUS", lineweight=lw)
    for n, v in spec.get("layers", {}).items():     # name: [color, linetype, lineweight]
        if n not in doc.layers:
            doc.layers.add(n, color=v[0], linetype=v[1] if v[1] in doc.linetypes else "CONTINUOUS", lineweight=v[2])
    if "CADWF" not in doc.appids: doc.appids.add("CADWF")
    msp = doc.modelspace(); k = Ctx(spec); ids = {}
    for h in spec.get("delete", []):
        e = doc.entitydb.get(h)
        if e is None: sys.exit(f"delete: handle {h} not found")
        msp.delete_entity(e)
    size = spec.get("text_height", 3.5)
    for i, e in enumerate(spec.get("entities", [])):
        t, u = e["t"], e.get("u")
        P = lambda p: k.pt(p, u)
        layer = e.get("layer", {"dim": "DIM", "text": "TEXT", "hatch": "HATCH"}.get(t, "OUTLINE"))
        a = {"layer": layer}
        try:
            made = []
            if t == "line": made = [msp.add_line(P(e["p"][0]), P(e["p"][1]), dxfattribs=a)]
            elif t == "poly":
                made = [msp.add_lwpolyline([P(p) for p in e["p"]], close=e.get("closed", False), dxfattribs=a)]
                if "width" in e: made[0].dxf.const_width = k.ln(e["width"], u)     # thick strokes (rebar)
            elif t == "circle":
                r = e["d"]/2 if "d" in e else e["r"]
                made = [msp.add_circle(P(e["c"]), k.ln(r, u), dxfattribs=a)]
            elif t == "arc":
                made = [msp.add_arc(P(e["c"]), k.ln(e["r"], u), e["a0"], e["a1"], dxfattribs=a)]
            elif t == "arc3":
                s, m, f = map(P, e["p"]); c = circle3(s, m, f)
                a0, am, a1 = ang(c, s), ang(c, m), ang(c, f)
                if (am-a0) % 360 > (a1-a0) % 360: a0, a1 = a1, a0
                made = [msp.add_arc(c, (s-c).magnitude, a0, a1, dxfattribs=a)]
            elif t == "bezier":
                made = [msp.add_open_spline([P(p) for p in e["p"]], degree=3, dxfattribs=a)]
            elif t == "slot":
                p, q = map(P, e["p"]); r = k.ln(e["w"], u)/2; n = (q-p).normalize().orthogonal()*r
                base_a = ang(Vec2(0, 0), n)
                made = [msp.add_line(p+n, q+n, dxfattribs=a), msp.add_line(p-n, q-n, dxfattribs=a),
                        msp.add_arc(p, r, base_a, base_a+180, dxfattribs=a), msp.add_arc(q, r, base_a+180, base_a, dxfattribs=a)]
            elif t == "cross":      # center lines of a circle
                c = ids[e["of"]][0]; o = Vec2(c.dxf.center); L = c.dxf.radius + e.get("ext", 3)
                made = [msp.add_line(o-(L, 0), o+(L, 0), dxfattribs={"layer": "CENTER"}),
                        msp.add_line(o-(0, L), o+(0, L), dxfattribs={"layer": "CENTER"})]
            elif t == "tangent":    # outer tangent of two circles; side 1 or -1
                c1, c2 = ids[e["c1"]][0], ids[e["c2"]][0]
                A, B = Vec2(c1.dxf.center), Vec2(c2.dxf.center); r1, r2 = c1.dxf.radius, c2.dxf.radius
                d = B-A; beta = math.acos((r1-r2)/d.magnitude)
                th = math.atan2(d.y, d.x) + e.get("side", 1)*beta; n = Vec2(math.cos(th), math.sin(th))
                made = [msp.add_line(A+n*r1, B+n*r2, dxfattribs=a)]
            elif t == "fillet":
                made = [fillet(msp, ids[e["a"]][0], ids[e["b"]][0], k.ln(e["r"], u), a)]
            elif t in ("mirror", "polar", "linear"):
                src = [x for n in e["of"] for x in ids[n]]
                if t == "mirror":
                    p, q = map(P, e["axis"]); th = math.atan2(q.y-p.y, q.x-p.x)
                    ms = [Matrix44.chain(Matrix44.translate(-p.x, -p.y, 0), Matrix44.z_rotate(-th),
                          Matrix44.scale(1, -1, 1), Matrix44.z_rotate(th), Matrix44.translate(p.x, p.y, 0))]
                elif t == "polar":
                    c = P(e["center"])
                    ms = [Matrix44.chain(Matrix44.translate(-c.x, -c.y, 0), Matrix44.z_rotate(math.tau*j/e["n"]),
                          Matrix44.translate(c.x, c.y, 0)) for j in range(1, e["n"])]
                else:
                    dx, dy = k.ln(e["step"][0], u), k.ln(e["step"][1], u) * (1 if (u or k.default) == "mm" else -1)
                    ms = [Matrix44.translate(dx*j, dy*j, 0) for j in range(1, e["n"])]
                for m in ms:
                    for s in src:
                        c = s.copy(); c.transform(m); msp.add_entity(c); made.append(c)
            elif t == "text":
                h = e["hpx"]/k.s if "hpx" in e else e.get("h", size)
                txt = msp.add_text(e["s"], height=h, rotation=e.get("rot", 0), dxfattribs=a)
                txt.set_placement(P(e["at"]))
                if "w" in e:            # stretch to the width seen in the reference
                    from ezdxf.fonts import fonts
                    natural = fonts.make_font("txt.shx", h).text_width(e["s"])
                    if natural: txt.dxf.width = round(k.ln(e["w"], u)/natural, 3)
                made = [txt]
            elif t == "dim":
                q = size/3.5            # arrows and extension lines follow the text height
                ov = {"dimtxt": size, "dimasz": size*0.8, "dimexe": 1.5*q, "dimexo": q, "dimgap": 0.6*q,
                      "dimdec": 2, "dimzin": 8, "dimlfac": spec.get("dim_factor", 1)}   # 0.1 = show cm
                if spec.get("dim_ticks"): ov.update(dimtsz=size*0.4, dimtad=1)   # drafting style: text above line
                kind = e.get("kind", "linear"); extra = {"text": e["text"]} if "text" in e else {}
                if kind == "linear":
                    d = msp.add_linear_dim(base=P(e["at"]), p1=P(e["p"][0]), p2=P(e["p"][1]), angle=e.get("angle", 0),
                                           dimstyle="Standard", override=ov, dxfattribs=a, **extra)
                elif kind == "aligned":
                    d = msp.add_aligned_dim(P(e["p"][0]), P(e["p"][1]), distance=k.ln(e["offset"], u),
                                            dimstyle="Standard", override=ov, dxfattribs=a, **extra)
                elif kind == "angular":
                    d = msp.add_angular_dim_3p(base=P(e["at"]), center=P(e["center"]), p1=P(e["p"][0]), p2=P(e["p"][1]),
                                               override=ov, dxfattribs=a, **extra)
                else:
                    c = ids[e["of"]][0]
                    fn = msp.add_diameter_dim if kind == "diameter" else msp.add_radius_dim
                    d = fn(center=c.dxf.center, radius=c.dxf.radius, angle=e.get("angle", 45),
                           dimstyle="EZ_RADIUS", override=ov, dxfattribs=a, **extra)
                d.render(); made = [d.dimension]
                if "text" not in e and kind != "angular":   # written values are round; a ragged one means pixel error
                    shown = d.dimension.get_measurement() * ov["dimlfac"]
                    if abs(shown - round(shown, 1)) > 0.01:
                        print(f"warn: entity #{i} dimension shows {shown:.2f}; if the drawing says otherwise, give its points in mm")
            elif t == "hatch":
                h = msp.add_hatch(dxfattribs=a)
                solid = e.get("pattern") == "SOLID"
                if solid: h.set_solid_fill(color=256)
                else: h.set_pattern_fill(e.get("pattern", "ANSI31"), scale=e.get("scale", 1))
                for j, loop in enumerate(e["loops"]):
                    h.paths.add_polyline_path([P(p) for p in loop], is_closed=True, flags=1 if j == 0 or solid else 0)
                if e.get("texture"):    # dense hatch: verify.py skips its interior
                    h.set_xdata("CADWF", [(1000, "texture")])
                made = [h]
            else:
                raise ValueError("unknown type " + t)
        except KeyError as x:
            sys.exit(f"entity #{i} ({t}): missing key or unknown id {x}")
        ids[e.get("id", f"#{i}")] = made

    fails = 0
    for c in spec.get("checks", []):
        o = ids[c["of"]][0]; p = c["prop"]
        if p in ("diameter", "radius"): v = o.dxf.radius * (2 if p == "diameter" else 1)
        elif p == "length": v = (o.dxf.end-o.dxf.start).magnitude
        else:
            o2 = ids[c["to"]][0]; d = Vec2(o2.dxf.center)-Vec2(o.dxf.center)
            v = abs(d.x) if p == "dx" else abs(d.y) if p == "dy" else d.magnitude
        ok = abs(v-c["mm"]) <= c.get("tol", 0.05); fails += not ok
        print(("PASS" if ok else "FAIL"), c["of"], p, f"expected {c['mm']} got {v:.3f}")
    aud = doc.audit()
    doc.saveas(out)
    ezdxf.readfile(out)
    print(f"saved {out}: {len(msp)} entities, audit errors {len(aud.errors)}, failed checks {fails}")

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    if spec.get("base") == sys.argv[2]: sys.exit("refusing to overwrite source")
    build(spec, sys.argv[2])

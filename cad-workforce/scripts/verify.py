"""fit spec ref.png | check spec out.dxf ref.png"""
import sys, json, math
import numpy as np, cv2, ezdxf
from ezdxf.path import make_path
from cad import calib, circle3
from ezdxf.math import Vec2

def ink(path, ignore):
    g = cv2.imread(path, 0)
    _, b = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    b = cv2.bitwise_or(b, ((g < 215)*255).astype(np.uint8))   # keep faint thin lines
    for x0, y0, x1, y1 in ignore: b[y0:y1, x0:x1] = 0
    return b

def dist_to(mask): return cv2.distanceTransform(255-mask, cv2.DIST_L2, 5)

def sample(a, b):
    n = max(8, int(math.dist(a, b)))
    return np.linspace(a, b, n)

def cost(D, pts, cap=6):
    x = np.clip(pts[:, 0], 0, D.shape[1]-1.001).astype(np.float32)
    y = np.clip(pts[:, 1], 0, D.shape[0]-1.001).astype(np.float32)
    v = cv2.remap(D, x[None], y[None], cv2.INTER_LINEAR)[0]
    return float(np.minimum(v, cap).mean())

def descend(D, make, x, limit):
    x0 = list(x); x = list(x); best = cost(D, make(x))
    for step in (4, 2, 1, .5, .25):
        moved = True
        while moved:
            moved = False
            for i in range(len(x)):
                for s in (step, -step):
                    y = list(x); y[i] += s
                    if abs(y[i]-x0[i]) > limit: continue
                    c = cost(D, make(y))
                    if c < best-1e-4: x, best, moved = y, c, True
    return x, best

def fit(spec_path, ref):
    spec = json.load(open(spec_path))
    b = ink(ref, spec.get("ignore", []))
    D = dist_to(cv2.ximgproc.thinning(b) if hasattr(cv2, "ximgproc") else b)
    lim = spec.get("fit_limit_px", 8); lines = []; poor = []
    for i, e in enumerate(spec["entities"]):
        if e.get("lock") or e.get("u", spec.get("units", "px")) != "px": continue
        c = None
        if e["t"] == "circle":
            key = "d" if "d" in e else "r"; r = e[key]/(2 if key == "d" else 1)
            th = np.linspace(0, math.tau, max(60, int(6*r)))
            x, c = descend(D, lambda v: np.c_[v[0]+v[2]*np.cos(th), v[1]+v[2]*np.sin(th)], [*e["c"], r], lim)
            e["c"] = [round(x[0], 2), round(x[1], 2)]; e[key] = round(x[2]*(2 if key == "d" else 1), 2)
        elif e["t"] == "line":
            (ax, ay), (bx, by) = e["p"]
            dx, dy = bx-ax, by-ay; L = math.hypot(dx, dy); n = np.array([-dy/L, dx/L])
            a0 = math.degrees(math.atan2(dy, dx)) % 90
            ortho = min(a0, 90-a0) < 1.0
            if ortho:
                if abs(dy) < abs(dx): ay = by = (ay+by)/2
                else: ax = bx = (ax+bx)/2
                n = np.array([0, 1]) if abs(dy) < abs(dx) else np.array([1, 0])
            A, B = np.array([ax, ay]), np.array([bx, by])
            def make(v, A=A, B=B, n=n, ortho=ortho):
                return sample(A+n*v[0], B+n*(v[0] if ortho else v[1]))
            x, c = descend(D, make, [0, 0], lim)
            P = make(x); e["p"] = [[round(float(q), 2) for q in P[0]], [round(float(q), 2) for q in P[-1]]]
            lines.append(e)
        if c is not None and c > 1.5: poor.append(f"#{i} {e.get('id','')} {e['t']} mean offset {c:.1f}px")
    # weld corners: endpoints that were meant to meet
    tol = spec.get("weld_px", 7); ends = [(e, j) for e in lines for j in (0, 1)]
    for m, (e1, j1) in enumerate(ends):
        for e2, j2 in ends[m+1:]:
            if e1 is e2 or math.dist(e1["p"][j1], e2["p"][j2]) > tol: continue
            p, r = np.array(e1["p"][0]), np.subtract(e1["p"][1], e1["p"][0])
            q, s = np.array(e2["p"][0]), np.subtract(e2["p"][1], e2["p"][0])
            den = r[0]*s[1]-r[1]*s[0]
            if abs(den) > 1e-6*np.linalg.norm(r)*np.linalg.norm(s)+0.05*np.linalg.norm(r)*np.linalg.norm(s):
                X = p + r*(((q-p)[0]*s[1]-(q-p)[1]*s[0])/den)
                if math.dist(X, e1["p"][j1]) <= tol*1.5:
                    e1["p"][j1] = e2["p"][j2] = [round(float(X[0]), 2), round(float(X[1]), 2)]
    json.dump(spec, open(spec_path, "w"), separators=(",", ":"))
    print("fitted." + (" Re-check these (probably misread):\n " + "\n ".join(poor[:12]) if poor else " all entities sit on strokes"))

def flat(e):
    if e.dxftype() in ("DIMENSION",):
        for v in e.virtual_entities(): yield from flat(v)
        return
    if e.dxftype() in ("TEXT", "MTEXT", "POINT", "HATCH", "INSERT", "SOLID"):
        if e.dxftype() == "INSERT":
            for v in e.virtual_entities(): yield from flat(v)
        return
    try: yield [(p.x, p.y) for p in make_path(e).flattening(0.02)]
    except Exception: print("warn: not rendered", e.dxftype())

def check(spec_path, dxf, ref):
    spec = json.load(open(spec_path)); s, o = calib(spec)
    b = ink(ref, spec.get("ignore", [])); doc = ezdxf.readfile(dxf)
    drawn = np.zeros_like(b); solid = np.zeros_like(b); ends = []; seen = {}; dup = 0
    for e in doc.modelspace():
        for pts in flat(e):
            q = np.array([[x*s+o[0], o[1]-y*s] for x, y in pts])
            poly = [(q*16).astype(np.int32)]
            cv2.polylines(drawn, poly, False, 255, 1, cv2.LINE_8, 4)
            if e.dxf.layer not in ("HIDDEN", "CENTER", "DIM"):
                cv2.polylines(solid, poly, False, 255, 1, cv2.LINE_8, 4)
        t = e.dxftype()
        if t in ("LINE", "ARC", "CIRCLE"):
            key = (t,) + tuple(round(float(v), 2) for n in ("start", "end", "center") if e.dxf.hasattr(n) for v in e.dxf.get(n)) \
                  + tuple(round(e.dxf.get(n), 2) for n in ("radius", "start_angle", "end_angle") if e.dxf.hasattr(n))
            dup += key in seen; seen[key] = 1
        if t in ("LINE", "ARC") and e.dxf.layer == "OUTLINE":
            p = make_path(e); ends += [Vec2(p.start), Vec2(p.end)]
    for h in doc.modelspace().query("HATCH"):       # solid fills are real ink: score them
        if not h.dxf.solid_fill: continue
        fill = np.zeros_like(b)
        for path in h.paths:
            one = np.zeros_like(b)
            cv2.fillPoly(one, [np.array([[(v[0]*s+o[0])*16, (o[1]-v[1]*s)*16] for v in path.vertices], np.int32)], 255, cv2.LINE_8, 4)
            fill ^= one
        drawn |= fill; solid |= fill
    stroke = dist_to(b); near = dist_to(drawn)
    tol = spec.get("tol_px", max(2.5, max(b.shape)/700))
    widest = float(np.percentile(cv2.distanceTransform(b, cv2.DIST_L2, 3)[b > 0], 98)) if b.any() else 0
    # hatch fill cannot match pixel for pixel: forgive small specks inside any hatch,
    # and skip the interior of hatches marked "texture" (reported, never silent)
    inside = np.zeros_like(b); texture = np.zeros_like(b)
    for h in doc.modelspace().query("HATCH"):
        m = np.zeros_like(b)
        for path in h.paths:
            q = np.array([[v[0]*s+o[0], o[1]-v[1]*s] for v in path.vertices], np.int32)
            one = np.zeros_like(b); cv2.fillPoly(one, [q], 255); m ^= one
        inside |= m
        if h.has_xdata("CADWF"): texture |= m
    texture = cv2.erode(texture, np.ones((5, 5), np.uint8))
    nc, lab, st, _ = cv2.connectedComponentsWithStats(b)
    small = np.isin(lab, [i for i in range(1, nc) if max(st[i, 2], st[i, 3]) <= spec.get("speck_px", 9)])
    skip = (texture > 0) | (small & (inside > 0))
    b = b.copy(); b[skip & (near > tol + widest)] = 0
    for x0, y0, x1, y1 in spec.get("ignore", []): solid[y0:y1, x0:x1] = 0   # ignore applies to both sides
    miss = (b > 0) & (near > tol + widest); extra = (solid > 0) & (stroke > tol) & (texture == 0)
    cov = 100*(1-miss.sum()/max(1, (b > 0).sum())); prec = 100*(1-extra.sum()/max(1, (solid > 0).sum()))
    img = np.full((*b.shape, 3), 255, np.uint8)
    img[b > 0] = (170, 170, 170); img[(drawn > 0) & (stroke <= tol)] = (0, 150, 0)
    k = np.ones((3, 3), np.uint8)
    img[cv2.dilate(miss.astype(np.uint8), k) > 0] = (0, 0, 255)
    img[cv2.dilate(extra.astype(np.uint8), k) > 0] = (255, 0, 0)
    img[(texture > 0) & (drawn == 0)] = (215, 235, 245)
    cv2.imwrite("work/overlay.png", img)
    if texture.any(): print(f"note: texture hatch interior not scored: {100*(texture > 0).mean():.1f}% of image (tinted in overlay)")
    print(f"coverage {cov:.1f}%  precision {prec:.1f}%  (tol {tol:.1f}px)")
    bad = cv2.dilate(((miss | extra)*255).astype(np.uint8), np.ones((15, 15), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(bad)
    for x, y, w, h, area in sorted(st[1:], key=lambda r: -r[4])[:6]:
        if max(w, h) > 25: print(f" mismatch region: crop {x} {y} {x+w} {y+h}")
    gaps = [p for i, p in enumerate(ends) for q in ends[i+1:] if 1e-4 < (p-q).magnitude < 1.0]
    if gaps: print(f"warn: {len(gaps)} small gaps at", [(round(p.x, 2), round(p.y, 2)) for p in gaps[:5]])
    if dup: print(f"warn: {dup} duplicate entities")

if __name__ == "__main__":
    if sys.argv[1] == "fit": fit(*sys.argv[2:4])
    else: check(*sys.argv[2:5])

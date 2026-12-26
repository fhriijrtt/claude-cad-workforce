"""prep | crop | trace | dots | inspect"""
import sys, json, os, argparse
import numpy as np, cv2

def grid(img):
    g = img.copy(); h, w = g.shape[:2]
    step = max(50, int(round(max(h, w) / 20 / 50)) * 50)
    for x in range(0, w, step):
        cv2.line(g, (x, 0), (x, h), (255, 190, 120), 1); cv2.putText(g, str(x), (x+2, 14), 0, .45, (200, 80, 0), 1)
    for y in range(step, h, step):
        cv2.line(g, (0, y), (w, y), (255, 190, 120), 1); cv2.putText(g, str(y), (2, y-3), 0, .45, (200, 80, 0), 1)
    return g

def prep(path, page):
    os.makedirs("work", exist_ok=True)
    if path.lower().endswith(".pdf"):
        import pymupdf
        p = pymupdf.open(path)[page-1]
        z = 2400 / max(p.rect.width, p.rect.height)
        p.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False).save("work/ref.png")
        ents = []
        pt = lambda q: (lambda r: [round(r.x*z, 2), round(r.y*z, 2)])(q * p.rotation_matrix)
        for d in p.get_drawings():
            if d["type"] == "f": continue          # filled glyphs / arrowheads
            layer = "HIDDEN" if d.get("dashes") not in (None, "", "[] 0") else "OUTLINE"
            for it in d["items"]:
                if it[0] == "l": e = {"t": "line", "p": [pt(it[1]), pt(it[2])]}
                elif it[0] == "c": e = {"t": "bezier", "p": [pt(q) for q in it[1:]]}
                elif it[0] in ("re", "qu"):
                    q = it[1].quad if it[0] == "re" else it[1]
                    e = {"t": "poly", "p": [pt(q.ul), pt(q.ur), pt(q.lr), pt(q.ll)], "closed": True}
                else: continue
                e["layer"] = layer; e["lock"] = True; ents.append(e)
        if ents:
            json.dump({"calib": {"px_per_mm": round(z*72/25.4, 5), "origin_px": [0, p.rect.height*z]},
                       "entities": ents}, open("work/vector.json", "w"))
        print(f"vector entities: {len(ents)} (calib assumes paper scale 1:1; replace with a known dimension)")
        print("text:", " | ".join(p.get_text().split())[:1500])
        img = cv2.imread("work/ref.png")
    else:
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if img is None: sys.exit("cannot read image")
        if img.ndim == 2: img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        if img.shape[2] == 4:
            a = img[:, :, 3:] / 255.0; img = (img[:, :, :3]*a + 255*(1-a)).astype(np.uint8)
        if np.median(img) < 100: img = 255 - img   # dark background screenshot
        k = max(1.0, 1600 / max(img.shape[:2]))
        img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        cv2.imwrite("work/ref.png", img)
    cv2.imwrite("work/grid.png", grid(img))
    print("work/ref.png", img.shape[1], "x", img.shape[0], "(all px coordinates refer to this image)")

def crop(path, x0, y0, x1, y1):
    img = cv2.imread(path)[y0:y1, x0:x1]
    k = 1200 / max(img.shape[:2])
    img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    for i in range(11):   # labelled ticks in ORIGINAL pixel coordinates
        X, Y = int(i*(img.shape[1]-1)/10), int(i*(img.shape[0]-1)/10)
        cv2.putText(img, str(int(x0+X/k)), (X, 12), 0, .4, (200, 0, 0), 1); cv2.line(img, (X, 14), (X, 22), (200, 0, 0), 1)
        if i: cv2.putText(img, str(int(y0+Y/k)), (1, Y), 0, .4, (200, 0, 0), 1)
    cv2.imwrite("work/crop.png", img); print("work/crop.png")

def trace(path, x0, y0, x1, y1, lo=60, hi=20000):
    """Irregular closed shapes (stones, rubble, blobs) -> closed polylines in px.
    Each white region enclosed by ink becomes one outline, pushed to the stroke centre."""
    g = cv2.imread(path, 0)
    if g is None: sys.exit("cannot read image")
    white = (g[y0:y1, x0:x1] >= 170).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(white, connectivity=4)
    out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if not lo <= area <= hi: continue
        m = np.pad((lab[y:y+h, x:x+w] == i).astype(np.uint8), 3)
        m = cv2.dilate(m, np.ones((3, 3), np.uint8))
        c = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
        p = cv2.approxPolyDP(c, 1.2, True)[:, 0]
        if len(p) >= 3:
            out.append({"t": "poly", "closed": True, "lock": True,
                        "p": [[int(a)+int(x)+x0-3, int(b)+int(y)+y0-3] for a, b in p]})
    os.makedirs("work", exist_ok=True)
    json.dump(out, open("work/trace.json", "w"), separators=(",", ":"))
    print(f"work/trace.json: {len(out)} closed outlines (append to spec entities)")

def dots(path, x0, y0, x1, y1, thr=140):
    """Sand / gravel stipple -> one SOLID hatch following the real specks (px)."""
    g = cv2.imread(path, 0)
    if g is None: sys.exit("cannot read image")
    big = cv2.resize(g[y0:y1, x0:x1], None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    cs = cv2.findContours((big < thr).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)[0]
    loops = []
    for c in cs:
        p = cv2.approxPolyDP(c, 1.5, True)[:, 0]
        if len(p) >= 3 and cv2.contourArea(c) >= 8:
            loops.append([[round(x0+float(a)/4, 2), round(y0+float(b)/4, 2)] for a, b in p])
    os.makedirs("work", exist_ok=True)
    json.dump([{"t": "hatch", "pattern": "SOLID", "loops": loops}], open("work/dots.json", "w"), separators=(",", ":"))
    print(f"work/dots.json: {len(loops)} specks in one SOLID hatch (append to spec entities)")

def inspect(path):
    import ezdxf
    from ezdxf import bbox
    doc = ezdxf.readfile(path); msp = doc.modelspace()
    ext = bbox.extents(msp)
    print("version", doc.dxfversion, "units", doc.units, "extents", ext.extmin, ext.extmax)
    print("layers", [l.dxf.name for l in doc.layers])
    r = lambda v: tuple(round(c, 3) for c in v)[:2]
    for i, e in enumerate(msp):
        if i >= 300: print("... truncated,", len(msp), "total"); break
        t, d = e.dxftype(), e.dxf
        g = (f"{r(d.start)}->{r(d.end)}" if t == "LINE" else
             f"c{r(d.center)} r{d.radius:.3f}" if t == "CIRCLE" else
             f"c{r(d.center)} r{d.radius:.3f} {d.start_angle:.1f}..{d.end_angle:.1f}" if t == "ARC" else
             str([r(p) for p in e.get_points()])[:200] if t == "LWPOLYLINE" else
             repr(e.plain_text()) if t in ("TEXT", "MTEXT") else "")
        print(d.handle, t, d.layer, g)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "prep": prep(a[1], int(a[a.index("--page")+1]) if "--page" in a else 1)
    elif a[0] == "crop": crop(a[1], *map(int, a[2:6]))
    elif a[0] == "trace":
        opt = lambda k, d: int(a[a.index(k)+1]) if k in a else d
        trace(a[1], *map(int, a[2:6]), opt("--min", 60), opt("--max", 20000))
    elif a[0] == "dots": dots(a[1], *map(int, a[2:6]))
    else: inspect(a[1])

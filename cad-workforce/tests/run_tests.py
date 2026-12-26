"""Synthetic end-to-end test. Run from an empty folder."""
import json, subprocess, sys, shutil
from pathlib import Path
import numpy as np, cv2, ezdxf, pymupdf
S = Path(__file__).resolve().parent.parent/"scripts"
def run(*a):
    r = subprocess.run([sys.executable, str(S/a[0]), *a[1:]], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr); assert r.returncode == 0, r.stderr
    return r.stdout
# reference drawn independently with OpenCV: plate 160x100 mm, 5 px/mm
img = np.full((700, 1000), 255, np.uint8)
cv2.rectangle(img, (100, 100), (900, 600), 0, 3)
for x in (250, 750): cv2.circle(img, (x, 350), 60, 0, 3, cv2.LINE_AA)
cv2.circle(img, (500, 350), 125, 0, 3, cv2.LINE_AA)
cv2.imwrite("t.png", img)
run("ref.py", "prep", "t.png")
k = 1.6   # prep upscales to 1600 px
j = lambda x, y: [x*k+4, y*k-3]   # deliberately sloppy readings
spec = {"calib": {"px_per_mm": 8, "origin_px": [160, 960]}, "entities": [
  {"t": "line", "p": [j(100,100), j(900,100)]}, {"t": "line", "p": [j(900,100), j(900,600)]},
  {"t": "line", "p": [j(900,600), j(100,600)]}, {"t": "line", "p": [j(100,600), j(100,100)]},
  {"t": "circle", "id": "a", "c": j(250,350), "r": 60*k+4}, {"t": "circle", "id": "b", "c": j(750,350), "r": 60*k-4},
  {"t": "circle", "id": "m", "c": j(500,350), "r": 125*k+3}],
  "checks": [{"of": "a", "prop": "diameter", "mm": 24, "tol": .2}, {"of": "a", "to": "b", "prop": "dist", "mm": 100, "tol": .2}]}
json.dump(spec, open("work/spec.json", "w"))
def verify():
    out = run("cad.py", "work/spec.json", "work/out.dxf")
    return out, run("verify.py", "check", "work/spec.json", "work/out.dxf", "work/ref.png")
print("-- before fit"); verify()
print("-- after fit"); run("verify.py", "fit", "work/spec.json", "work/ref.png")
out, chk = verify()
assert "FAIL" not in out and "coverage 9" in chk or "coverage 100" in chk
# edit existing: add a hole, source stays untouched
before = Path("work/out.dxf").read_bytes()
json.dump({"base": "work/out.dxf", "units": "mm", "entities": [{"t": "circle", "c": [80, 80], "d": 10}]}, open("e.json", "w"))
run("cad.py", "e.json", "work/edit.dxf")
assert Path("work/out.dxf").read_bytes() == before
assert len(ezdxf.readfile("work/edit.dxf").modelspace()) == len(ezdxf.readfile("work/out.dxf").modelspace())+1
# vector PDF
d = pymupdf.open(); p = d.new_page(width=400, height=300); s = p.new_shape()
s.draw_rect(pymupdf.Rect(50, 50, 350, 250)); s.draw_circle((200, 150), 60); s.finish(color=(0,0,0), width=1); s.commit(); d.save("t.pdf")
run("ref.py", "prep", "t.pdf"); shutil.copy("work/vector.json", "work/spec.json"); verify()
# feature ops
json.dump({"units": "mm", "entities": [
 {"t":"line","id":"l1","p":[[0,0],[50,0]]},{"t":"line","id":"l2","p":[[0,0],[0,40]]},{"t":"fillet","a":"l1","b":"l2","r":8},
 {"t":"circle","id":"c1","c":[15,15],"d":10},{"t":"circle","id":"c2","c":[45,20],"r":8},{"t":"tangent","c1":"c1","c2":"c2"},
 {"t":"cross","of":"c1"},{"t":"slot","id":"s","p":[[10,30],[30,30]],"w":6},{"t":"mirror","of":["s"],"axis":[[60,0],[60,1]]},
 {"t":"polar","of":["c2"],"center":[30,30],"n":3},{"t":"arc3","p":[[0,50],[10,60],[20,50]]},
 {"t":"dim","p":[[0,0],[50,0]],"at":[0,-10]},{"t":"dim","kind":"diameter","of":"c1"},
 {"t":"hatch","loops":[[[70,0],[90,0],[90,20],[70,20]]]},{"t":"text","s":"TEST","at":[0,70]}]}, open("f.json","w"))
run("cad.py", "f.json", "f.dxf")
# traced outlines, custom layers, fitted text, cm labels, texture hatch
img = np.full((200, 300), 255, np.uint8)
cv2.ellipse(img, (80, 100), (40, 30), 0, 0, 360, 0, 2); cv2.circle(img, (200, 100), 35, 0, 2)
cv2.imwrite("s.png", img)
run("ref.py", "trace", "s.png", "0", "0", "300", "200")
assert len(json.load(open("work/trace.json"))) == 2
json.dump({"units": "mm", "text_height": 40, "dim_factor": 0.1, "dim_ticks": True, "layers": {"REBAR": [1, "CONTINUOUS", 50]},
 "entities": [{"t":"line","layer":"REBAR","p":[[0,0],[250,0]]}, {"t":"dim","p":[[0,0],[250,0]],"at":[0,-80]},
 {"t":"dim","p":[[0,0],[245.3,0]],"at":[0,-160]}, {"t":"text","s":"SLOOF","at":[0,50],"hpx":40,"w":300},
 {"t":"hatch","pattern":"ANSI37","scale":5,"texture":True,"loops":[[[0,100],[90,100],[90,190],[0,190]]]}]}, open("g.json","w"))
out = run("cad.py", "g.json", "g.dxf")
assert out.count("dimension shows") == 1
doc = ezdxf.readfile("g.dxf"); msp = doc.modelspace()
assert "REBAR" in doc.layers and msp.query("HATCH")[0].has_xdata("CADWF") and msp.query("TEXT")[0].dxf.width > 0
# stipple -> solid hatch, thick polyline
img = np.full((100, 200), 255, np.uint8)
for x in range(20, 190, 20): cv2.circle(img, (x, 50), 3, 0, -1)
cv2.imwrite("d.png", img)
run("ref.py", "dots", "d.png", "0", "0", "200", "100")
d = json.load(open("work/dots.json")); assert len(d[0]["loops"]) == 9
json.dump({"calib": {"px_per_mm": 1, "origin_px": [0, 100]}, "entities": d + [{"t": "poly", "u": "mm", "width": 4, "p": [[0, 90], [50, 90]]}]}, open("h.json", "w"))
run("cad.py", "h.json", "h.dxf")
m = ezdxf.readfile("h.dxf").modelspace()
assert m.query("HATCH")[0].dxf.solid_fill and m.query("LWPOLYLINE")[0].dxf.const_width == 4
# comparison picture and lesson packaging
run("compare.py", "h.json", "h.dxf", "d.png", "cmp.png")
assert cv2.imread("cmp.png").shape[1] > 400
run("learn.py", "sk", "keep double lines"); run("learn.py", "sk", "keep double lines"); run("learn.py", "sk", "second lesson")
text = Path("sk/cadworkforce/references/lessons.md".replace("cadworkforce", "cad-workforce")).read_text()
assert text.count("keep double lines") == 1 and "second lesson" in text and Path("sk/cad-workforce.skill").exists()
print("ALL TESTS PASSED")

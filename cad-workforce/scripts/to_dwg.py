"""DXF -> DWG (R2000) with LibreDWG, then read back and compare. No AutoCAD needed.
  python to_dwg.py gambar.dxf [folder_with_dxf2dwg_and_dwg2dxf]
"""
import sys, json, math, shutil, subprocess, tempfile, collections
from pathlib import Path
import ezdxf
from ezdxf import recover
from ezdxf.enums import TextEntityAlignment
from ezdxf.fonts import fonts

def tool(name, folder):
    p = shutil.which(name, path=folder) if folder else shutil.which(name)
    if not p: sys.exit(name + " not found (build LibreDWG, see references/windows.md)")
    return p

def count(doc): return collections.Counter(e.dxftype() for e in doc.modelspace())

def flat(entity):
    """dimensions and block inserts -> plain entities (LibreDWG mangles them)"""
    if entity.dxftype() in ("DIMENSION", "INSERT"):
        for v in entity.virtual_entities(): yield from flat(v)
    elif entity.dxftype() != "POINT":
        yield entity

def clean_copy(src):
    """fresh R2000 document holding only layers and plain geometry"""
    out = ezdxf.new("R2000", setup=True); out.units = src.units
    for layer in src.layers:
        if layer.dxf.name not in out.layers:
            lt = layer.dxf.linetype
            out.layers.add(layer.dxf.name, color=layer.dxf.color, linetype=lt if lt in out.linetypes else "CONTINUOUS",
                           lineweight=layer.dxf.lineweight)
    msp = out.modelspace(); dims = 0
    for top in src.modelspace():
        dims += top.dxftype() == "DIMENSION"
        for e in flat(top):
            if e.dxftype() == "MTEXT":
                t = msp.add_text(e.plain_text(), height=e.dxf.char_height, rotation=e.get_rotation(),
                                 dxfattribs={"layer": e.dxf.layer})
                t.set_placement(e.dxf.insert, align=TextEntityAlignment.MIDDLE_CENTER)
            else:
                c = e.copy(); c.dxf.discard("handle"); c.dxf.discard("owner"); msp.add_entity(c)
    for t in msp.query("TEXT"): left_align(t)
    return out, dims

def left_align(t):
    """LibreDWG drops text alignment: move the insert point ourselves"""
    align, p1, _ = t.get_placement()
    if align == TextEntityAlignment.LEFT: return
    if align != TextEntityAlignment.MIDDLE_CENTER: return
    w = fonts.make_font("txt.shx", t.dxf.height, t.dxf.width).text_width(t.plain_text())
    a = math.radians(t.dxf.rotation); dx, dy = -w/2, -t.dxf.height/2
    t.set_placement((p1.x + dx*math.cos(a) - dy*math.sin(a), p1.y + dx*math.sin(a) + dy*math.cos(a)),
                    align=TextEntityAlignment.LEFT)

def restore_text(dwg, texts, folder, work):
    """LibreDWG's DXF import loses TEXT rotation and width: put them back through its JSON form"""
    js = work/"d.json"
    subprocess.run([tool("dwgread", folder), "-O", "JSON", "-o", str(js), str(dwg)], capture_output=True)
    data = json.loads(js.read_text(errors="replace"))
    found = [o for o in data["OBJECTS"] if o.get("entity") == "TEXT"]
    if [o["text_value"] for o in found] != [t.dxf.text for t in texts]:
        print("warn: text order differs; rotation/width not restored"); return
    for o, t in zip(found, texts):
        o["rotation"] = math.radians(t.dxf.rotation); o["width_factor"] = t.dxf.width
        o["dataflags"] &= ~(0x08 | 0x10)
    js.write_text(json.dumps(data))
    fixed = work/"fixed.dwg"
    subprocess.run([tool("dwgwrite", folder), "--as", "r2000", "-I", "JSON", "-o", str(fixed), str(js)], capture_output=True)
    if fixed.exists(): shutil.copyfile(fixed, dwg)
    else: print("warn: could not restore text rotation/width")

def main(src, folder=None):
    src = Path(src).resolve(); dst = src.with_suffix(".dwg")
    if dst.exists(): sys.exit(f"{dst} already exists; not overwriting")
    doc = ezdxf.readfile(src)
    doc, dims = clean_copy(doc)
    if dims: print(f"note: {dims} dimensions exploded in the DWG (the DXF keeps real dimensions)")
    with tempfile.TemporaryDirectory() as t:
        tmp, back = Path(t)/"in.dxf", Path(t)/"back.dxf"
        doc.saveas(tmp)
        r = subprocess.run([tool("dxf2dwg", folder), "--as", "r2000", "-y", "-o", str(dst), str(tmp)], capture_output=True, text=True, errors="replace")
        if not dst.exists() or dst.read_bytes()[:6] != b"AC1015":
            sys.exit("Conversion FAILED:\n" + r.stderr[-1500:])
        texts = list(doc.modelspace().query("TEXT"))
        restore_text(dst, texts, folder, Path(t))
        subprocess.run([tool("dwg2dxf", folder), "-y", "-o", str(back), str(dst)], capture_output=True)
        a, saved = count(doc), recover.readfile(back)[0] if back.exists() else None
        b = count(saved) if saved else {}
        if saved:
            bad = sum(abs(x.dxf.rotation-y.dxf.rotation) > .1 or abs(x.dxf.width-y.dxf.width) > .01
                      for x, y in zip(texts, saved.modelspace().query("TEXT")))
            if bad: print(f"warn: {bad} texts differ in rotation/width after reopen")
    print("reopen check (LibreDWG):", "OK" if a == b else f"DIFFERENT source={dict(a)} dwg={dict(b)}")
    print("done:", dst, "- not tested in AutoCAD")

if __name__ == "__main__":
    main(*sys.argv[1:3])

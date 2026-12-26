"""Windows + full AutoCAD: DXF<->DWG with reopen verification.
  python win_convert.py gambar.dxf        -> gambar.dwg
  python win_convert.py tugas.dwg         -> tugas.dxf (for upload to Claude)
"""
import sys, glob, subprocess, tempfile
from pathlib import Path

def core():
    hits = sorted(glob.glob(r"C:\Program Files\Autodesk\AutoCAD *\accoreconsole.exe"))
    if not hits: sys.exit("accoreconsole.exe not found. Open the file in AutoCAD and use SAVEAS instead.")
    return hits[-1]

def run(lines):
    with tempfile.TemporaryDirectory() as t:
        scr = Path(t)/"run.scr"; scr.write_text("\n".join(lines)+"\n", encoding="mbcs")
        r = subprocess.run([core(), "/s", str(scr)], capture_output=True, timeout=180)
        return r.stdout.decode("utf-16-le", "ignore")

def lisp(p): return str(p).replace("\\", "/")

def convert(src, dst):
    if dst.exists(): sys.exit(f"{dst} already exists; not overwriting")
    if src.suffix.lower() == ".dxf":
        log = run(['(setvar "FILEDIA" 0)', f'(command "_.DXFIN" "{lisp(src)}")', '(command "_.ZOOM" "_E")',
                   '(command "_.AUDIT" "_Y")', f'(command "_.SAVEAS" "2018" "{lisp(dst)}")', "_.QUIT _Y"])
    else:
        log = run(['(setvar "FILEDIA" 0)', f'(command "_.OPEN" "{lisp(src)}")',
                   f'(command "_.SAVEAS" "_DXF" "_V" "2018" "16" "{lisp(dst)}")', "_.QUIT _Y"])
    if not dst.exists():
        sys.exit("Conversion FAILED. Console tail:\n" + log[-1500:])

def count(path):
    import ezdxf
    from collections import Counter
    return Counter(e.dxftype() for e in ezdxf.readfile(path).modelspace())

if __name__ == "__main__":
    src = Path(sys.argv[1]).resolve()
    dst = src.with_suffix(".dwg" if src.suffix.lower() == ".dxf" else ".dxf")
    convert(src, dst)
    if dst.suffix == ".dwg":
        if dst.read_bytes()[:4] != b"AC10": sys.exit("Not a valid DWG header")
        with tempfile.TemporaryDirectory() as t:
            back = Path(t)/"back.dxf"; convert(dst, back)
            a, b = count(src), count(back)
        print("reopen check:", "OK" if a == b else f"DIFFERENT source={dict(a)} dwg={dict(b)}")
    print("done:", dst)

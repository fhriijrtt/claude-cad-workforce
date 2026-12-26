"""Record a lesson from a user revision and repackage the skill.
  python learn.py OUTDIR "lesson"   add a lesson, rebuild OUTDIR/cad-workforce.skill
  python learn.py OUTDIR            only rebuild (after editing files in OUTDIR/cad-workforce)
The installed skill is read-only: work happens on a copy, which later revisions reuse.
"""
import sys, shutil, zipfile, datetime
from pathlib import Path

def main(outdir, lesson=None):
    src = Path(__file__).resolve().parent.parent
    copy = Path(outdir).resolve()/"cad-workforce"
    if not copy.exists():
        shutil.copytree(src, copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if lesson:
        f = copy/"references"/"lessons.md"
        text = f.read_text() if f.exists() else "# Lessons from user revisions\n"
        line = " ".join(lesson.split())
        if line in text: print("lesson already recorded")
        else: f.write_text(f"{text.rstrip()}\n- {datetime.date.today()}: {line}\n")
    pkg = copy.parent/"cad-workforce.skill"
    with zipfile.ZipFile(pkg, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(copy.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts: z.write(p, p.relative_to(copy.parent))
    print("packaged", pkg)

if __name__ == "__main__":
    main(*sys.argv[1:3])

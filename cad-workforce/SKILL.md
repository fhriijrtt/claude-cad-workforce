---
name: cad-workforce
description: Redraw technical drawings from PNG/JPG/PDF references into editable AutoCAD files with verified visual and dimensional accuracy, and complete or edit existing drawings. Use whenever the user sends a drawing image/PDF, a DWG/DXF, or says redraw, gambar ulang, AutoCAD, CAD, gambar teknik, lengkapi/perbaiki gambar, even with a very short prompt.
---
# CAD Workforce

Reply in the user's language (usually Indonesian), briefly. A short prompt like "redraw" means: run the whole workflow. Quality comes from the loop and its numbers, not from long reasoning. Never deliver without viewing an overlay.

Setup once: `pip install ezdxf pymupdf --break-system-packages` (also needs opencv, numpy). `S=<this skill>/scripts`.

## Redraw workflow (follow in order)
1. **Prepare**: `python $S/ref.py prep REF [--page N]` -> `work/ref.png` (+ `work/grid.png`). PDF with vector content also gives `work/vector.json`: **use it as the starting spec** (exact geometry), skip hand-measuring.
2. **Look**: view grid.png. Zoom every dense area or unreadable number: `ref.py crop work/ref.png x0 y0 x1 y1`. Never guess a digit.
3. **Inventory** (a few lines): views, outlines, holes, arcs, hidden/center lines, hatches, every dimension value. This list prevents forgotten parts.
4. **Spec**: read `references/spec.md`, write `work/spec.json`. Dimensioned features in mm; the rest in pixels. Put dimension values in `checks`.
5. **Fit**: `python $S/verify.py fit work/spec.json work/ref.png` (snaps pixel entities onto the strokes).
6. **Build + verify**: `python $S/cad.py work/spec.json work/out.dxf && python $S/verify.py check work/spec.json work/out.dxf work/ref.png`
7. **View `work/overlay.png`**: green = match, red = in reference but not drawn, blue = drawn but not in reference. Fix, rebuild. Crop the listed worst regions.
8. **Done** only when: all checks PASS, coverage >= 95% and precision >= 95% (with text boxes in `ignore`), no unexplained red/blue, warnings reviewed. Max 4 rounds; then deliver and state what still differs.

Scores are evidence, not proof: a short missing detail barely moves them, so compare the inventory against the overlay.

## Rules
- Written dimensions beat pixels. If they conflict (not to scale), follow dimensions and say so.
- No invented dimensions. Without any dimension, ask for one real size; if unavailable, set 1 px = 1 mm and label it unscaled.
- Never ignore a region containing geometry just to raise the score.
- Never overwrite source files.

## Editing an existing drawing
Read `references/edit.md`.

## Delivery
This sandbox has no AutoCAD: it produces DXF, **not DWG**. Never rename DXF to .dwg. Present `out.dxf`, `overlay.png` and `$S/win_convert.py`, and give the one command from `references/windows.md` (or: open DXF in AutoCAD, SAVEAS DWG). Report: scores, checks, assumptions, unverified parts.

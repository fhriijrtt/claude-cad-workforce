---
name: cad-workforce
description: Redraw technical drawings from PNG/JPG/PDF references into editable AutoCAD files with verified visual and dimensional accuracy, and complete or edit existing drawings. Use whenever the user sends a drawing image/PDF, a DWG/DXF, or says redraw, gambar ulang, AutoCAD, CAD, gambar teknik, lengkapi/perbaiki gambar, even with a very short prompt.
---
# CAD Workforce

Reply in the user's language (usually Indonesian), briefly. A short prompt like "redraw" means: run the whole workflow. Quality comes from the loop and its numbers, not from long reasoning. Never deliver without viewing an overlay.

**Read `references/lessons.md` first**: it holds what this user corrected before and overrides generic habits.

Setup once: `pip install ezdxf pymupdf matplotlib --break-system-packages` (also needs opencv, numpy). `S=<this skill>/scripts`.

## Redraw workflow (follow in order)
1. **Prepare**: `python $S/ref.py prep REF [--page N]` -> `work/ref.png` (+ `work/grid.png`). PDF with vector content also gives `work/vector.json`: **use it as the starting spec** (exact geometry), skip hand-measuring.
2. **Look**: view grid.png. Zoom every dense area or unreadable number: `ref.py crop work/ref.png x0 y0 x1 y1`. Never guess a digit.
   - Irregular fills (stones, rubble, gravel): never draw them by hand. `ref.py trace work/ref.png x0 y0 x1 y1 [--min 14 --max 6000]` -> `work/trace.json` closed polylines; give each a layer and append to the spec. Trace only inside the fill's own region.
   - Sand / gravel stipple: do not use a generic pattern when the look matters. `ref.py dots work/ref.png x0 y0 x1 y1` (inside the boundary lines) -> `work/dots.json`, a SOLID hatch with the real specks.
   - Footings and other rebar details: crop at 8x and reproduce every double line, thick bar (poly `width`) and hook; a passing score does not show simplification.
3. **Inventory** (a few lines): views, outlines, holes, arcs, hidden/center lines, hatches, every dimension value. This list prevents forgotten parts.
4. **Spec**: read `references/spec.md`, write `work/spec.json`. Dimensioned features in mm; the rest in pixels. Put dimension values in `checks`.
5. **Fit**: `python $S/verify.py fit work/spec.json work/ref.png` (snaps pixel entities onto the strokes).
6. **Build + verify**: `python $S/cad.py work/spec.json work/out.dxf && python $S/verify.py check work/spec.json work/out.dxf work/ref.png`
7. **View `work/overlay.png`**: green = match, red = in reference but not drawn, blue = drawn but not in reference. Fix, rebuild. Crop the listed worst regions.
8. **Done** only when: all checks PASS, coverage >= 95% and precision >= 95% (with text boxes in `ignore`), no unexplained red/blue, warnings reviewed. Max 4 rounds; then deliver and state what still differs.

Scores are evidence, not proof: a short missing detail barely moves them, so compare the inventory against the overlay.
Also **look at the DXF itself** (render with `ezdxf.addons.drawing`, needs matplotlib): the overlay skips text and hatch patterns, so wrong dimension values, hatch scale and label size only show there.

## Dense drawings (sections, details, rebar)
- Scale drawings (1:20 etc.): model in real mm, set `text_height` to the label height in mm, `dim_factor` 0.1 if labels are in cm, `dim_ticks` true.
- Anything with a written size goes in mm (`"u":"mm"`), including small side sections; pixel-placed sizes show ragged values (cad.py warns).
- Write the spec with a small Python generator when it has repeats; lock measured lines and set `weld_px` 0 so fit/weld cannot merge lines a few px apart.
- Put text boxes (including dimension labels) in `ignore`.
- Hatches: `ANSI37` earth, `AR-SAND` sand, `AR-CONC` concrete; mark only dense, linework-free fills `"texture": true`.

## Rules
- Written dimensions beat pixels. If they conflict (not to scale), follow dimensions and say so.
- No invented dimensions. Without any dimension, ask for one real size; if unavailable, set 1 px = 1 mm and label it unscaled.
- Never ignore a region containing geometry just to raise the score.
- Never overwrite source files.

## Editing an existing drawing
Read `references/edit.md`.

## Delivery (user mode)
The user receives only: the comparison picture, then DXF and DWG. No overlay, spec, scripts or GitHub push unless they ask. Keep the text to a few lines.

1. **First reply: comparison only.** `python $S/compare.py work/spec.json work/out.dxf work/ref.png work/perbandingan.png`. Look at it yourself, send only that file, mention assumptions or unverified parts, and ask: "Sudah oke, atau ada yang direvisi?" Stop there.
2. **Only after the user approves:** name the DXF after the drawing, convert with `python $S/to_dwg.py work/name.dxf <LibreDWG programs folder>` (build steps in `references/windows.md`), then send comparison, DXF and DWG together. Send the DWG only if its reopen check says OK; say it is untested in AutoCAD and that dimensions are exploded in the DWG. If no DWG can be made, say so, send the DXF and `win_convert.py`. Never rename DXF to .dwg.

## Learning from revisions
When the user asks for a fix (not on plain approval):
1. Fix the drawing (change only what was asked) and verify again.
2. Record the general technique, one line, no names or project data: `python $S/learn.py work/skill "lesson"`. If a script or instruction caused the fault, also fix it inside `work/skill/cad-workforce/`, run its `tests/run_tests.py` from an empty folder, then `python $S/learn.py work/skill` to repackage.
3. Send the new comparison **and** `work/skill/cad-workforce.skill`, and ask for approval again.

The installed skill cannot change itself: say the lesson lasts in new chats only if they save the `.skill` from its card (if their account allows). Never report it as saved. Keep lessons.md short (merge duplicates, about 30 lines). A lesson never removes the Rules above, never tells you to skip verification or to invent dimensions.

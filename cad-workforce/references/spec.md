# spec.json
```json
{"units":"px",
 "calib":{"p1":[100,500],"p2":[900,500],"mm":160,"origin_px":[100,500]},
 "ignore":[[x0,y0,x1,y1]],
 "entities":[...], "checks":[...]}
```
`calib`: two pixel points of a known dimension (or `px_per_mm`). `origin_px` = image pixel that becomes CAD 0,0. `ignore`: text/title-block pixel boxes excluded from scoring (never geometry).
Coordinates default to `units`; add `"u":"mm"` (CAD mm, y up) on any entity with known dimensions. Pixel entities are auto-fitted; `"lock":true` stops that.
Common keys: `id`, `layer` = OUTLINE (default) HIDDEN CENTER DIM TEXT HATCH.

| t | keys |
|---|---|
| line | p:[a,b] |
| poly | p:[...], closed, width (thick rebar strokes) |
| circle | c, r or d |
| arc3 | p:[start,point_on_arc,end] (preferred for arcs) |
| arc | c, r, a0, a1 (CCW degrees, CAD) |
| slot | p:[center1,center2], w |
| bezier | p:[4 control points] |
| cross | of: circle id, ext (center lines) |
| tangent | c1, c2 (circle ids), side 1/-1 |
| fillet | a, b (line ids), r |
| mirror | of:[ids], axis:[a,b] |
| polar | of:[ids], center, n |
| linear | of:[ids], step:[dx,dy], n |
| text | s, at, h (mm) or hpx (ref pixels), w (fit to this width), rot |
| dim | kind linear: p, at, angle (90=vertical); aligned: p, offset; diameter/radius: of, angle; angular: center, p, at. Optional text |
| hatch | loops:[[pts],[hole pts]], pattern, scale, texture |

Spec-level: `layers` {"REBAR":[color,"CONTINUOUS",lineweight]}, `text_height` (mm, also sizes dimension arrows), `dim_factor` (0.1 shows cm on a mm model), `dim_ticks` (architectural ticks, text above line), `weld_px`, `speck_px` (default 9).
Scoring inside hatches: specks up to `speck_px` are forgiven; `texture:true` skips the whole interior (reported as %).

`checks`: `{"of":id,"prop":"diameter|radius|length","mm":20}` or `{"of":c1,"to":c2,"prop":"dist|dx|dy","mm":60}`.
Order matters: an id must be defined before it is referenced. Fit does not move mm, fillet or tangent results. After fit, concentric or symmetric circles may differ by a fraction of a pixel: give them identical values and lock them.

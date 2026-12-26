# Completing / editing an existing drawing
1. DWG cannot be read here. Ask for DXF: `python win_convert.py tugas.dwg` on their PC, or SAVEAS > DXF 2018.
2. `python $S/ref.py inspect tugas.dxf` lists handle, type, layer, geometry.
3. State what is wrong or missing and what stays. Change only what the task asks.
4. Spec: `{"base":"tugas.dxf","units":"mm","delete":["2F"],"entities":[...]}`. Reuse the existing layer names. To modify: delete the handle and re-add.
5. `python $S/cad.py work/spec.json work/tugas_edit.dxf`, then inspect again and confirm untouched handles are unchanged.
6. With a target image, calibrate `calib` to it and run `verify.py check`.
Limits: xrefs, 3D solids, proxy/vertical-product objects may not survive the DXF round trip; warn and ask the user to apply edits to a copy.

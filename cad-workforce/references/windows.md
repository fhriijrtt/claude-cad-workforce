# Windows
Needs: full AutoCAD (includes accoreconsole.exe), Python 3, `pip install ezdxf`.
Put both files in one folder, open Command Prompt there:
`python win_convert.py out.dxf`  ->  out.dwg (+ reopen check)
AutoCAD LT or script failure: open out.dxf in AutoCAD > ZOOM E > AUDIT > SAVEAS > "AutoCAD 2018 Drawing (*.dwg)" > close and reopen.

# DWG without AutoCAD (Linux sandbox): LibreDWG
```
curl -sSL -O https://github.com/LibreDWG/libredwg/releases/download/0.13.3/libredwg-0.13.3.tar.xz
tar xf libredwg-0.13.3.tar.xz && cd libredwg-0.13.3
./configure --disable-bindings --disable-shared --disable-docs && make -j$(nproc)
python to_dwg.py gambar.dxf libredwg-0.13.3/programs
```
Writes R2000 DWG. Dimensions become lines + text. The script compares entity counts and text rotation/width after reopening.

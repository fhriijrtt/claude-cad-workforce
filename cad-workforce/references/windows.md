# Windows
Needs: full AutoCAD (includes accoreconsole.exe), Python 3, `pip install ezdxf`.
Put both files in one folder, open Command Prompt there:
`python win_convert.py out.dxf`  ->  out.dwg (+ reopen check)
AutoCAD LT or script failure: open out.dxf in AutoCAD > ZOOM E > AUDIT > SAVEAS > "AutoCAD 2018 Drawing (*.dwg)" > close and reopen.

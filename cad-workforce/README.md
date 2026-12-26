# CAD Workforce - Panduan
## Pasang
1. Claude > Settings > Capabilities: aktifkan Code execution and file creation.
2. Customize > Skills (atau halaman Plugins) > + > Upload a skill > pilih cad-workforce.zip.
## Pakai
Kirim PNG/PDF lalu tulis: `redraw` (lebih bagus: `redraw, skala dari ukuran 120`).
Hasil: DXF + overlay (hijau cocok, merah kurang, biru lebih).
## Jadi DWG (di laptop Windows)
`pip install ezdxf`, lalu `python win_convert.py out.dxf`. Atau buka DXF di AutoCAD > SAVEAS > DWG.
## Tips hemat token
Satu gambar per chat, kirim resolusi asli (jangan foto miring), sebutkan ukuran yang tidak terbaca.
## Status
Teruji di sandbox: PNG, PDF vektor, pembuatan/penyimpanan DXF, edit DXF, overlay.
BELUM teruji: win_convert.py (DWG), AutoCAD asli, gambar tugas asli, foto/scan miring.

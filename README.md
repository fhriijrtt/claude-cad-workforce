<div align="center">

# 📐 CAD Workforce

**Skill Claude untuk menggambar ulang gambar teknik menjadi file CAD yang bisa diedit, lalu memeriksa hasilnya dengan angka.**

PNG / JPG / PDF ➜ DXF ➜ overlay verifikasi ➜ DWG (lewat AutoCAD di Windows)

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Output](https://img.shields.io/badge/Output-DXF%20R2018-success)
![Claude Skill](https://img.shields.io/badge/Claude-Skill-D97757)
![Bahasa](https://img.shields.io/badge/Panduan-Bahasa%20Indonesia-red)

[⬇️ Unduh skill (.zip)](cad-workforce.zip) · [Pasang](#-pasang) · [Pakai](#-cara-pakai) · [Cara kerja](#-cara-kerja) · [Status](#-status-pengujian)

</div>

![Contoh: gambar referensi dan overlay verifikasi](docs/contoh.png)

<sub>Contoh sintetis: pelat 200 × 120 mm, bore, dan 4 lubang. Koordinat awal sengaja dibuat meleset beberapa piksel, lalu dirapikan otomatis. Hasil: coverage 100%, precision 100%, 4/4 cek dimensi PASS (toleransi 0,2 mm).</sub>

## ✨ Fitur

| | |
|---|---|
| 🖼️ **Redraw dari gambar** | PNG, JPG, dan PDF menjadi entitas CAD asli (garis, lingkaran, busur, hatch, dimensi, teks). |
| 📄 **PDF vektor** | Geometri diambil langsung dari PDF, tanpa mengukur manual. |
| 🎯 **Auto-fit** | Garis dan lingkaran ditempelkan ke goresan referensi, sudut yang hampir bertemu disambung. |
| ✅ **Verifikasi terukur** | Skor *coverage* dan *precision*, cek dimensi PASS/FAIL, peringatan celah dan entitas ganda. |
| 🔍 **Overlay visual** | 🟢 cocok · 🔴 ada di referensi tapi belum digambar · 🔵 digambar tapi tidak ada di referensi. |
| ✏️ **Edit DXF** | Lengkapi atau perbaiki gambar yang sudah ada, file sumber tidak ditimpa. |

## 📦 Pasang

1. Unduh **[`cad-workforce.zip`](cad-workforce.zip)**.
2. Di Claude, buka **Settings → Capabilities**, aktifkan **Code execution and file creation**.
3. Buka **Customize → Skills** (atau halaman **Plugins**) → **+** → **Upload a skill** → pilih zip tadi.

<details>
<summary><b>Memakai di Claude Code</b></summary>

```bash
git clone https://github.com/fhriijrtt/claude-cad-workforce.git
mkdir -p ~/.claude/skills
cp -r claude-cad-workforce/cad-workforce ~/.claude/skills/
pip install ezdxf pymupdf opencv-python-headless numpy
```

</details>

## 🚀 Cara pakai

Kirim gambar, lalu tulis:

```text
redraw
```

Lebih akurat kalau menyebutkan ukuran acuan:

```text
redraw, skala dari ukuran 120
```

Untuk gambar yang sudah ada (kirim dalam bentuk DXF):

```text
lengkapi gambar ini, tambahkan 4 lubang baut M8
```

**Yang kamu terima:** file `out.dxf`, `overlay.png`, `win_convert.py`, serta laporan skor, cek dimensi, asumsi, dan bagian yang belum terverifikasi.

### 💡 Tips hasil bagus dan hemat token

- Satu gambar per chat.
- Kirim resolusi asli, hindari foto miring.
- Sebutkan angka ukuran yang buram atau tidak terbaca.
- Sertakan minimal satu ukuran nyata agar skalanya benar.

## 🔄 Cara kerja

```mermaid
flowchart LR
    A[Referensi<br/>PNG / JPG / PDF] --> B[Siapkan<br/>ref.py prep]
    B --> C[Inventaris<br/>view, lubang, dimensi]
    C --> D[spec.json]
    D --> E[Fit<br/>verify.py fit]
    E --> F[Bangun DXF<br/>cad.py]
    F --> G[Cek<br/>verify.py check]
    G -->|belum lolos, maks. 4 putaran| D
    G -->|lolos| H[DXF + overlay]
```

**Syarat dianggap selesai:** semua cek dimensi PASS, coverage ≥ 95%, precision ≥ 95%, tidak ada area merah/biru tanpa penjelasan, dan semua peringatan sudah ditinjau. Kalau setelah 4 putaran masih ada selisih, hasil tetap dikirim beserta daftar perbedaannya.

Prinsip yang dipegang skill ini:

- **Angka tertulis mengalahkan piksel.** Kalau gambar tidak berskala, dimensi yang diikuti dan hal itu dilaporkan.
- **Tidak mengarang ukuran.** Tanpa ukuran sama sekali, gambar diberi label *unscaled*.
- **Skor bukan bukti mutlak.** Detail kecil yang hilang hampir tidak menggeser skor, jadi inventaris tetap dicocokkan dengan overlay.

## 🪟 Menjadi DWG

Skill menghasilkan **DXF, bukan DWG**. Di laptop Windows dengan **AutoCAD penuh**:

```bash
pip install ezdxf
python win_convert.py out.dxf     # menghasilkan out.dwg
python win_convert.py tugas.dwg   # kebalikannya, untuk diunggah ke Claude
```

AutoCAD LT, atau skrip gagal? Buka `out.dxf` → `ZOOM E` → `AUDIT` → `SAVEAS` → *AutoCAD 2018 Drawing (\*.dwg)*.

## 🛠️ Menjalankan skrip manual

Jalankan dari folder kerja kosong (ganti `S` sesuai lokasi skill):

```bash
S=/path/ke/cad-workforce/scripts
python $S/ref.py prep referensi.png          # work/ref.png, work/grid.png
# tulis work/spec.json (lihat references/spec.md)
python $S/verify.py fit work/spec.json work/ref.png
python $S/cad.py work/spec.json work/out.dxf
python $S/verify.py check work/spec.json work/out.dxf work/ref.png
```

<details>
<summary><b>Contoh spec.json minimal</b></summary>

```json
{
  "units": "mm",
  "entities": [
    {"t": "poly", "p": [[0,0],[100,0],[100,60],[0,60]], "closed": true},
    {"t": "circle", "id": "h1", "c": [20,30], "d": 12},
    {"t": "cross", "of": "h1"},
    {"t": "dim", "p": [[0,0],[100,0]], "at": [0,-12]}
  ],
  "checks": [{"of": "h1", "prop": "diameter", "mm": 12}]
}
```

Tipe entitas lain (`arc3`, `slot`, `tangent`, `fillet`, `mirror`, `polar`, `hatch`, dll.) ada di [`references/spec.md`](cad-workforce/references/spec.md).

</details>

## 🗂️ Struktur

```text
.
├── cad-workforce/
│   ├── SKILL.md            # instruksi utama untuk Claude
│   ├── references/         # format spec, alur edit, panduan Windows
│   ├── scripts/
│   │   ├── ref.py          # prep, crop, inspect
│   │   ├── cad.py          # spec.json → DXF
│   │   ├── verify.py       # fit dan check + overlay
│   │   └── win_convert.py  # DXF ↔ DWG (Windows + AutoCAD)
│   ├── assets/             # template spec
│   └── tests/run_tests.py  # tes end-to-end sintetis
├── cad-workforce.zip       # paket siap unggah
└── docs/                   # gambar untuk README
```

## 🧪 Status pengujian

| Bagian | Status |
|---|---|
| Input PNG dan PDF vektor | ✅ Lulus tes sintetis |
| Pembuatan, penyimpanan, dan edit DXF | ✅ Lulus tes sintetis |
| Overlay dan cek dimensi | ✅ Lulus tes sintetis |
| `win_convert.py` (DWG) | ⚠️ Belum diuji |
| Dibuka di AutoCAD asli | ⚠️ Belum diuji |
| Gambar tugas asli, foto atau scan miring | ⚠️ Belum diuji |

Jalankan tes dari folder kosong:

```bash
python /path/ke/cad-workforce/tests/run_tests.py
```

## ⚠️ Keterbatasan

- Xref, 3D solid, dan objek proxy/vertical product mungkin hilang saat bolak-balik DXF. Edit salinan, bukan file asli.
- Pengukuran dari piksel bisa meleset sedikit (pada contoh di atas, Ø70 terbaca 69,917). Untuk ukuran yang diketahui, tulis nilainya dalam mm di spec.
- Selalu periksa hasil sebelum dipakai untuk produksi.

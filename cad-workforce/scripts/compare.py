"""Side-by-side "reference vs drawing" picture for the user.
  python compare.py spec.json out.dxf ref.png perbandingan.png
"""
import sys, json
import numpy as np, cv2, ezdxf, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy, ColorPolicy
from cad import calib

def render(spec, dxf, w, h):
    s, (ox, oy) = calib(spec)
    fig = plt.figure(figsize=(w/200, h/200), dpi=200); ax = fig.add_axes([0, 0, 1, 1])
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.BLACK, min_lineweight=.3)
    Frontend(RenderContext(ezdxf.readfile(dxf)), MatplotlibBackend(ax), config=cfg).draw_layout(
        ezdxf.readfile(dxf).modelspace(), finalize=True)
    ax.set_aspect("auto"); ax.set_xlim(-ox/s, (w-ox)/s); ax.set_ylim((oy-h)/s, oy/s)
    fig.canvas.draw()
    img = cv2.cvtColor(np.asarray(fig.canvas.buffer_rgba()), cv2.COLOR_RGBA2BGR); plt.close(fig)
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)

def panel(img, title):
    top = np.full((80, img.shape[1], 3), 255, np.uint8)
    cv2.putText(top, title, (30, 55), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (40, 40, 40), 3, cv2.LINE_AA)
    return cv2.copyMakeBorder(np.vstack([top, img]), 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(200, 200, 200))

if __name__ == "__main__":
    spec_path, dxf, ref, out = sys.argv[1:5]
    a = cv2.imread(ref); h, w = a.shape[:2]
    b = render(json.load(open(spec_path)), dxf, w, h)
    gap = np.full((h+84, 30, 3), 255, np.uint8)
    cv2.imwrite(out, np.hstack([panel(a, "Referensi"), gap, panel(b, "Hasil gambar ulang")]))
    print("saved", out)

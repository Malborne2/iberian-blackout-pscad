r"""Open a case in PSCAD on the desktop and save screenshots of its Main page (readable-SLD tool, S35 sec 22, claude-mac).

usage (desk runner, session 1): python -u iberia_eq/pscad/sld/sld_shot.py <work folder with v2.pscx> <out folder> [zoom steps]
Maximises the PSCAD window, shows Main, then zooms out one ctrl+wheel notch at a time and saves shot_<k>.png. Quits PSCAD."""
import sys, os, time, ctypes, subprocess
import mhi.pscad
from PIL import ImageGrab
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
WORK, OUT = sys.argv[1], sys.argv[2]; STEPS = int(sys.argv[3]) if len(sys.argv) > 3 else 8
os.makedirs(OUT, exist_ok=True); U = ctypes.windll.user32
def L(*m): print(time.strftime("%H:%M:%S"), *m, flush=True)
pscad = mhi.pscad.launch(minimize=False, splash=False, timeout=90)
import atexit
def _bye():
    try: pscad.quit()
    except Exception: pass
atexit.register(_bye)                                                  # never leave a PSCAD window behind on an error
from pscad_licence import ensure_licence
ensure_licence(pscad, L)
pscad.load(os.path.join(WORK, "v2.pscx")); prj = pscad.project("v2"); L("loaded")
prj.focus(); prj.definition("Main").navigate_to(); time.sleep(5)
hwnd = U.GetForegroundWindow(); U.ShowWindow(hwnd, 3); time.sleep(3)          # SW_MAXIMIZE
r = ctypes.wintypes.RECT() if hasattr(ctypes, "wintypes") else None
import ctypes.wintypes as W; r = W.RECT(); U.GetWindowRect(hwnd, ctypes.byref(r)); cx, cy = (r.left + r.right) // 2, (r.top + r.bottom) // 2 + 60
L("window", r.left, r.top, r.right, r.bottom)
def shot(k): ImageGrab.grab(all_screens=True).save(os.path.join(OUT, f"shot_{k}.png")); L("shot", k)
U.SetCursorPos(cx, cy); U.mouse_event(0x0002, 0, 0, 0, 0); U.mouse_event(0x0004, 0, 0, 0, 0); time.sleep(1)   # click the canvas
def wheel(n, x, y, ctrl=True):
    U.SetCursorPos(x, y); time.sleep(.2)
    for _ in range(abs(n)):
        if ctrl: U.keybd_event(0x11, 0, 0, 0)
        U.mouse_event(0x0800, 0, 0, ctypes.c_uint32((120 if n > 0 else -120) & 0xFFFFFFFF).value, 0)
        if ctrl: U.keybd_event(0x11, 0, 2, 0)
        time.sleep(.6)
def extent():                                                          # Home tab: Zoom Extent button
    for _ in range(25): wheel(-1, cx, cy)
    time.sleep(1.5)
extent(); shot("extent")
# canvas window of the extent view: read targets (fractions of the drawing) from argv[4] as "fx,fy,zoom;..."
img = ImageGrab.grab(all_screens=True).convert("L"); W_, H_ = img.size
box = None
xs = [x for x in range(r.left + 220, min(W_, r.right) - 300, 4) for y in range(cy - 200, cy + 200, 40) if img.getpixel((x, y)) < 200]
ys = [y for y in range(r.top + 260, min(H_, r.bottom) - 420, 4) for x in range(cx - 300, cx + 300, 40) if img.getpixel((x, y)) < 200]
if xs and ys: box = (min(xs), min(ys), max(xs), max(ys)); L("drawing box", box)
T = [t.split(",") for t in (sys.argv[4] if len(sys.argv) > 4 else "0.5,0.1,6;0.25,0.35,6;0.75,0.35,6;0.4,0.6,6;0.3,0.9,7;0.8,0.9,7").split(";")]
for k, (fx, fy, z) in enumerate(T):
    if not box: break
    px_ = int(box[0] + float(fx) * (box[2] - box[0])); py_ = int(box[1] + float(fy) * (box[3] - box[1]))
    wheel(int(z), px_, py_); time.sleep(2); shot(f"z{k}"); extent()
for pg in [p_ for p_ in os.environ.get("SLD_PAGES", "").split(",") if p_]:     # subsystem pages: extent + one close-up of the top-left
    try:
        prj.definition(pg).navigate_to(); time.sleep(4)
        U.SetCursorPos(cx, cy); U.mouse_event(0x0002, 0, 0, 0, 0); U.mouse_event(0x0004, 0, 0, 0, 0); time.sleep(1)
        extent(); shot(f"page_{pg}")
        wheel(4, cx - (r.right - r.left) // 4, cy - (r.bottom - r.top) // 5); time.sleep(2); shot(f"page_{pg}_zoom")
    except Exception as e: L("page", pg, "failed:", e)
try: pscad.quit()
except Exception as e: L("quit:", repr(e))
L("done")

r"""Screenshots of the pages of a case as PSCAD draws them (claude-sld, S36): launches its own PSCAD, opens each page, presses Zoom Extent
(and Zoom In for page:N detail views) through UI Automation on that PSCAD's own window (no real mouse / keyboard use, other
PSCAD windows untouched) and captures the window with PrintWindow, cropped to the schematic view.
usage: python shot.py <work folder with v2.pscx> <out folder> [page[:wheel_steps] ...]"""
import sys, os, time, ctypes, ctypes.wintypes as W, atexit
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import mhi.pscad
from PIL import Image
from pscad_licence import ensure_licence
WORK, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
PAGES = [(p.split(":")[0], int(p.split(":")[1]) if ":" in p else 0) for p in (sys.argv[3:] or ["Main:8"])]
U = ctypes.windll.user32; G = ctypes.windll.gdi32
VP = ctypes.c_void_p                                                   # 64-bit handles (default int conversion overflows)
U.GetWindowDC.restype = VP; U.GetWindowDC.argtypes = [W.HWND]; U.ReleaseDC.argtypes = [W.HWND, VP]; U.PrintWindow.argtypes = [W.HWND, VP, W.UINT]
G.CreateCompatibleDC.restype = VP; G.CreateCompatibleDC.argtypes = [VP]; G.CreateCompatibleBitmap.restype = VP; G.CreateCompatibleBitmap.argtypes = [VP, ctypes.c_int, ctypes.c_int]
G.SelectObject.restype = VP; G.SelectObject.argtypes = [VP, VP]; G.DeleteObject.argtypes = [VP]; G.DeleteDC.argtypes = [VP]
G.GetDIBits.argtypes = [VP, VP, W.UINT, W.UINT, ctypes.c_void_p, ctypes.c_void_p, W.UINT]
pscad = mhi.pscad.launch(minimize=False, splash=False, timeout=120); atexit.register(lambda: pscad.quit())
ensure_licence(pscad, lambda *m: None)
pscad.load(os.path.join(WORK, "v2.pscx")); prj = pscad.project("v2")
import subprocess
pid = int(subprocess.run(["powershell", "-NoProfile", "-c", f"(Get-CimInstance Win32_Process -Filter \"Name='PSCAD.exe' and ParentProcessId={os.getpid()}\").ProcessId"], capture_output=True, text=True).stdout.split()[0])
wins = []
@ctypes.WINFUNCTYPE(ctypes.c_bool, W.HWND, W.LPARAM)
def enum(h, l):
    p = W.DWORD(); U.GetWindowThreadProcessId(h, ctypes.byref(p))
    if p.value == pid and U.IsWindowVisible(h): wins.append(h)
    return True
U.EnumWindows(enum, 0); top = max(wins, key=lambda h: (lambda r: (U.GetWindowRect(h, ctypes.byref(r)), (r.right - r.left) * (r.bottom - r.top))[1])(W.RECT()))
U.ShowWindow(top, 3); time.sleep(3)                                  # maximise (this PSCAD only)
def capture(path):
    r = W.RECT(); U.GetWindowRect(top, ctypes.byref(r)); w, h = r.right - r.left, r.bottom - r.top
    hdc = U.GetWindowDC(top); mdc = G.CreateCompatibleDC(hdc); bmp = G.CreateCompatibleBitmap(hdc, w, h); G.SelectObject(mdc, bmp)
    U.PrintWindow(top, mdc, 2)
    class BIH(ctypes.Structure): _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD), ("biBitCount", W.WORD), ("biCompression", W.DWORD), ("biSizeImage", W.DWORD), ("biXPelsPerMeter", W.LONG), ("biYPelsPerMeter", W.LONG), ("biClrUsed", W.DWORD), ("biClrImportant", W.DWORD)]
    bi = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0); buf = ctypes.create_string_buffer(w * h * 4)
    G.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0); im = Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB")
    im.crop((int(w * 0.157), int(h * 0.169), int(w * 0.856), int(h * 0.635))).save(path)   # the schematic view of the default layout
    G.DeleteObject(bmp); G.DeleteDC(mdc); U.ReleaseDC(top, hdc); print("saved", path, w, h, flush=True)
def canvas_hwnd():
    """the largest visible child window of the PSCAD frame (the schematic view)"""
    kids = []
    @ctypes.WINFUNCTYPE(ctypes.c_bool, W.HWND, W.LPARAM)
    def ek(h, l):
        r = W.RECT(); U.GetWindowRect(h, ctypes.byref(r))
        if U.IsWindowVisible(h): kids.append(((r.right - r.left) * (r.bottom - r.top), h, (r.left, r.top, r.right, r.bottom)))
        return True
    U.EnumChildWindows(top, ek, 0); kids.sort(reverse=True)
    return kids[1] if len(kids) > 1 else kids[0]
for pg, steps in PAGES:
    prj.definition(pg).navigate_to(); time.sleep(4)
    import uiautomation as ua
    win = ua.ControlFromHandle(top)
    names = []
    def walk(c, d=0):
        if d > 12: return
        for ch in c.GetChildren():
            if ch.Name and ("Zoom" in ch.Name or "%" in ch.Name): names.append((ch.ControlTypeName, ch.Name, ch))
            walk(ch, d + 1)
    walk(win); print("zoom controls:", [(a, b) for a, b, c in names], flush=True)
    btn = {b.strip(): c for a, b, c in names if a == "ButtonControl"}
    if pg == "Main": btn["Zoom Extent"].GetInvokePattern().Invoke(); time.sleep(3); capture(os.path.join(OUT, f"pscad_{pg}.png"))
    zc = []
    def walk2(c, d=0):
        if d > 14: return
        for ch in c.GetChildren():
            try:
                if ch.ControlTypeName in ("EditControl", "ComboBoxControl") and ch.GetValuePattern().Value.strip().endswith("%"): zc.append(ch)
            except Exception: pass
            walk2(ch, d + 1)
    walk2(win)
    if pg != "Main" and steps:                                  # modules: zoom out from the opening view (anchored at the top left)
        for _ in range(steps): btn["Zoom Out"].GetInvokePattern().Invoke(); time.sleep(1.2)
        time.sleep(2); capture(os.path.join(OUT, f"pscad_{pg}_out{steps}.png")); continue
    if pg == "Main" and steps:                                 # Main tiles: Zoom In, then step the view over the page (scroll pattern)
        for _ in range(steps): btn["Zoom In"].GetInvokePattern().Invoke(); time.sleep(1.5)
        sc = []
        def walk3(c, d=0):                                   # every scrollable control; the schematic is the largest
            if d > 14: return
            for ch in c.GetChildren():
                try:
                    p_ = ch.GetScrollPattern()
                    if p_ and (p_.HorizontallyScrollable or p_.VerticallyScrollable):
                        r_ = ch.BoundingRectangle; sc.append(((r_.right - r_.left) * (r_.bottom - r_.top), ch))
                except Exception: pass
                walk3(ch, d + 1)
        walk3(win); sc = [c for a_, c in sorted(sc, key=lambda t: -t[0])]
        if not sc: time.sleep(2); capture(os.path.join(OUT, f"pscad_Main_in{steps}.png")); continue
        sp_ = sc[0].GetScrollPattern(); nt = int(os.environ.get("SHOT_TILES", 3))
        for iy in range(nt):
            for ix in range(nt):
                sp_.SetScrollPercent(100.0 * ix / (nt - 1), 100.0 * iy / (nt - 1)); time.sleep(2.5)
                capture(os.path.join(OUT, f"pscad_Main_tile_r{iy + 1}c{ix + 1}.png"))
        continue
    for pct in ([steps] if steps else []):     # zoom level set in the ribbon's zoom box, view at the top left
        try: zc[0].GetValuePattern().SetValue(f"{pct}%"); time.sleep(3); print("zoom", zc[0].GetValuePattern().Value, flush=True)
        except Exception as x: print("zoom box failed", x, flush=True)
        capture(os.path.join(OUT, f"pscad_{pg}_{pct}pct.png"))

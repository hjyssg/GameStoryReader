import paddle_rec, subtitle
import settings, preferences
import json, subprocess
from tkinter import messagebox
import os, time, ctypes as c, tkinter as tk
from ctypes import wintypes as wt
from pathlib import Path
import sys, msvcrt
os.chdir(settings.BASE)
u = c.windll.user32
try:
    u.SetThreadDpiAwarenessContext(-4)
except AttributeError:
    u.SetProcessDPIAware()
cfg = json.loads(Path('games.json').read_text(encoding='utf-8-sig'))
game = cfg['active']
def recording():
    try:
        with open("v2.lock", "r+b") as lock:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            return False
    except FileNotFoundError:
        return False
    except OSError:
        return True

def start_recording():
    if recording():
        return
    if not any(u.FindWindowW(None, title) for title in cfg["games"][game]["titles"]):
        messagebox.showinfo(settings.APP, f"请先打开《{game}》，再点击「开始记录」。")
        return
    try:
        flags = ["-E", "-s"] if sys.flags.no_user_site else []
        subprocess.Popen([sys.executable, *flags, "app/notes.py"],
                         cwd=settings.BASE, creationflags=subprocess.CREATE_NO_WINDOW)
    except OSError as error:
        messagebox.showerror("启动失败", str(error))

existing = u.FindWindowW(None, settings.APP + ' · ' + game)
if existing:
    if u.IsIconic(existing):
        u.ShowWindow(existing, 9)
    u.SetForegroundWindow(existing)
    if "--start" in sys.argv:
        start_recording()
    raise SystemExit
root = tk.Tk()
root.withdraw()
root.iconbitmap(default=str(settings.BASE / 'app/reader.ico'))
root.title(settings.APP + ' · ' + game)
bg = '#101925'
muted = '#a2b5c8'
white = '#f3f6fb'
green = '#65e3b9'
root.configure(bg=bg)
r = wt.RECT()
u.GetWindowRect(next((u.FindWindowW(None, t) for t in cfg['games'][game]['titles'] if u.FindWindowW(None, t)), 0), c.byref(r))
sw = root.winfo_screenwidth()
w = min(420, max(350, sw - r.right - 26))
root.geometry(f'{w}x560+{max(0, min(sw - w - 10, r.right + 8))}+{max(36, min(r.top + 32, root.winfo_screenheight() - 620))}')
root.minsize(320, 380)

def label(s, size=10, color=white, bold=False):
    a = tk.Label(root, text=s, bg=bg, fg=color, font=('Microsoft YaHei UI', size, 'bold' if bold else 'normal'), anchor='w')
    return a
ocr_status = tk.StringVar(value=game + "  /  等待识别引擎")
runtime = tk.StringVar(value='等待记录进程')
head = tk.Frame(root, bg=bg)
head.pack(fill='x', padx=16, pady=(14, 3))
tk.Label(head, text=settings.APP, bg=bg, fg=white, font=('Microsoft YaHei UI', 14, 'bold')).pack(side='left')

def show_settings():
    preferences.show(root, game, cfg['games'][game], runtime, ocr_status)
tk.Button(head, text='设置', bg='#24374b', fg=white, relief='flat', cursor='hand2', padx=12, command=show_settings).pack(side='right')
def toggle_recording():
    if recording():
        try:
            Path("stop.flag").touch()
        except OSError as error:
            messagebox.showerror("停止失败", str(error), parent=root)
    else:
        start_recording()

control = tk.Button(head, command=toggle_recording, relief="flat", cursor="hand2",
                    font=("Microsoft YaHei UI", 9), padx=8)
control.pack(side="right", padx=6)
engine_line = label('', 9, muted)
engine_line.config(textvariable=ocr_status)
engine_line.pack(fill='x', padx=16, pady=(0, 6))
state = label('', 11, green, True)
state.pack(fill='x', padx=16)
info = label('', 9, muted)
info.pack(fill='x', padx=16, pady=(4, 12))
bar = tk.Frame(root, bg=bg)
bar.pack(side='bottom', fill='x', padx=14, pady=(10, 14))

def button(s, f):
    tk.Button(bar, text=s, command=f, bg='#24374b', fg=white, activebackground='#38526e', activeforeground=white, relief='flat', font=('Microsoft YaHei UI', 9), cursor='hand2', pady=5).pack(side='left', expand=True, fill='x', padx=2)
off = Path('plain.off')
enabled = tk.BooleanVar(value=not off.exists() and bool(settings.read()['model']))

def toggle():
    try:
        if enabled.get():
            if not settings.read()['model']:
                enabled.set(False)
                show_settings()
                return
            off.unlink(missing_ok=True)
        else:
            off.touch()
    except OSError as e:
        enabled.set(not off.exists() and bool(settings.read()['model']))
        messagebox.showerror('无法切换大白话', str(e), parent=root)
check = tk.Checkbutton(root, text='翻译成大白话', variable=enabled, command=toggle, bg=bg, fg=white, selectcolor='#245948', activeforeground=green, activebackground=bg, font=('Microsoft YaHei UI', 10), anchor='w', cursor='hand2', highlightthickness=0)
check.pack(side='bottom', fill='x', padx=14, pady=(4, 0))

def history():
    folder = (Path('logs') / game).resolve()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        subprocess.Popen([str(Path(os.environ['WINDIR']) / 'explorer.exe'), str(folder)])
    except OSError:
        try:
            os.startfile(str(folder), 'explore')
        except OSError as e:
            messagebox.showerror('无法打开记录目录', str(folder) + '\n' + str(e), parent=root)
button('记录目录', history)

def pin():
    v = not root.attributes('-topmost')
    root.attributes('-topmost', v)
    bar.winfo_children()[-1].configure(text='取消置顶' if v else '窗口置顶')
button('窗口置顶', pin)
foot = label('', 9, muted)
foot.pack(side='bottom', fill='x', padx=16, pady=(9, 0))
box = tk.Text(root, bg='#192636', fg=white, relief='flat', wrap='char', font=('Microsoft YaHei UI', 11), padx=12, pady=10, spacing2=3, spacing3=7, selectbackground='#345478', state='disabled')
box.pack(fill='both', expand=True, padx=14)
box.tag_configure('stamp', foreground='#93b9df', font=('Consolas', 10), spacing3=2)
box.tag_configure('new', foreground='#ffe2a3')
box.tag_configure('simple', foreground='#83e3c2', spacing3=10)
status = Path('state.json')
prev = None
rows = []
simple = {}
overlay = subtitle.Subtitle(root, cfg["games"][game])

def tail(p):
    if not p.exists():
        return []
    with p.open('rb') as f:
        if p.stat().st_size > 48000:
            f.seek(-48000, 2)
            f.readline()
        return f.read().decode('utf-8-sig', errors='replace').splitlines()[-90:]

def game_size():
    # Use physical client pixels, the same coordinate space as capture.ps1.
    rect = wt.RECT()
    for title in cfg['games'][game]['titles']:
        handle = u.FindWindowW(None, title)
        if handle and not u.IsIconic(handle) and u.GetClientRect(handle, c.byref(rect)):
            return f"{rect.right}×{rect.bottom}   "
    return ""


def refresh():
    global prev, rows, simple
    caption = ""
    running = recording()
    stopping = running and Path("stop.flag").exists()
    control.configure(text="停止中…" if stopping else "停止记录" if running else "开始记录",
                      state="disabled" if stopping else "normal",
                      bg="#53343b" if running else green, fg=white if running else bg)
    try:
        d = json.loads(status.read_text(encoding='utf8'))
        now = status.stat().st_mtime
        if time.time() - now > 5 or Path('stop.flag').exists():
            msg, col = ('记录已停止或无响应', '#fc9f98')
        elif d['mask'] < 0:
            msg, col = ('已暂停，等待切回游戏', '#ffce81')
        elif d['mask'] == 0:
            msg, col = ('监听中，未检测到对白', muted)
        else:
            msg, col = ('正在记录下方字幕', green)
        state.config(text='●  ' + msg, fg=col)
        active = d.get("ocr", "windows")
        notice = "（备用）" if d.get("ocr_fallback") else ""
        if time.time() - now > 5 or Path('stop.flag').exists():
            notice = "（已停止）"
        elif active != settings.ocr_config()[0] and not notice:
            notice = "（切换中）"
        ocr_status.set(game + "  /  " + paddle_rec.ENGINES.get(active, active) + notice)
        loaded = d.get('model_file', '')
        runtime.set('未运行' if time.time() - now > 5 or Path('stop.flag').exists() else d['model'] + ('  ·  ' + loaded if loaded else ''))
        enabled.set(not off.exists() and bool(settings.read()['model']))
        foot.config(text=f"{game_size()}检测 {d['frames']} 帧   正文 {d['calls']} 次   人名 {d['names']} 次")
        info.config(text=f"本地模型 · {d['model']}     已记 {d['count']} 条     " + time.strftime('%H:%M:%S', time.localtime(now)))
        a, b = [Path(d['prefix'] + '_' + k + '.txt') for k in ['对白', '大白话']]
        key = (d['prefix'], enabled.get()) + tuple((p.stat().st_size if p.exists() else 0 for p in (a, b)))
        if key != prev:
            lines = tail(a)
            simple = {x[:12]: x.split('：', 1)[-1] for x in tail(b)}
            follow = not rows or box.yview()[1] > 0.97
            pos = box.yview()[0]
            box.config(state='normal')
            box.delete('1.0', 'end')
            for line in lines:
                who, _, body = line[13:].partition('：')
                box.insert('end', line[:8] + '   ' + who + '\n', 'stamp')
                box.insert('end', body + '\n', 'new' if line == lines[-1] else 'normal')
                if enabled.get() and line[:12] in simple:
                    box.insert('end', '白话  ' + simple[line[:12]] + '\n', 'simple')
            box.config(state='disabled')
            if follow:
                box.see('end')
            else:
                box.yview_moveto(pos)
            rows = lines
            prev = key
        if running and not stopping and enabled.get() and rows and time.time() - now < 3:
            caption = subtitle.current(d, rows[-1][:12], simple)
    except (OSError, ValueError, KeyError):
        state.config(text='●  已停止' if Path('stop.flag').exists() else '●  等待启动记录', fg=muted)
    if not running:
        state.config(text="●  已停止，点击「开始记录」继续", fg=muted)
    elif stopping:
        state.config(text="●  正在停止记录", fg=muted)
    overlay.text = caption
    root.after(250 if enabled.get() else 500, refresh)
refresh()
root.update_idletasks()
hwnd = subtitle.protect(root)
style = u.GetWindowLongW(hwnd, -20)
u.SetWindowLongW(hwnd, -20, style | 134217728)
root.deiconify()
root.update()
u.SetWindowLongW(hwnd, -20, style)
root.after(200, lambda: box.see('end'))
if "--start" in sys.argv:
    root.after(100, start_recording)
root.mainloop()

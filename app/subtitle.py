"""Click-through plain Chinese subtitles. Coordinates are physical client pixels."""
import ctypes as c
from ctypes import wintypes as wt
import tkinter as tk
from tkinter import font
import time

u = c.windll.user32


def placement(width, height, profile):
    ref = min(height, int(width / profile["referenceAspect"]))
    # Mirror the capture origin and integer rounding in capture.ps1.
    y = height - int(ref * (1 - profile["top"])) + int(ref * (profile["bottom"] - profile["top"]))
    return min(width - 8, int(ref * 1.64)), y + 1, max(12, min(32, round(ref / 51)))


def current(state, latest, translations):
    # Old recorders lack an active line ID. Never guess for a delayed reply.
    if state.get("mask", 0) <= 0 or not latest or latest != state.get("live_id"):
        return ""
    return translations.get(latest, "")


def protect(window):
    window.update_idletasks()
    hwnd = u.GetParent(window.winfo_id())
    try:
        u.SetWindowDisplayAffinity(hwnd, 0x11)
    except AttributeError:
        pass
    return hwnd


class Subtitle:
    def __init__(self, parent, profile):
        self.profile = profile
        self.text = ""
        self.key = None
        self.win = win = tk.Toplevel(parent)
        win.withdraw()
        win.title("GameStoryReader.PlainSubtitle")
        win.overrideredirect(True)
        win.attributes("-alpha", .94)
        self.font = font.Font(family="Microsoft YaHei UI", size=-18, weight="bold")
        self.label = tk.Label(win, bg="#101925", fg="#78f3ce", font=self.font,
                              bd=0, padx=0, pady=0, takefocus=False)
        self.label.pack(fill="both", expand=True)
        win.geometry("1x1+0+0")
        self.hwnd = protect(win)
        # WS_EX_NOACTIVATE | TOOLWINDOW | LAYERED | TRANSPARENT
        style = u.GetWindowLongW(self.hwnd, -20)
        u.SetWindowLongW(self.hwnd, -20, style | 0x080800A0)
        self.tick()

    def tick(self):
        try:
            self.draw()
        finally:
            self.win.after(125 if self.text else 400, self.tick)

    def draw(self):
        if self.text:
            h = u.GetForegroundWindow()
            if h and any(h == u.FindWindowW(None, t) for t in self.profile["titles"]):
                r, point = wt.RECT(), wt.POINT()
                if u.GetClientRect(h, c.byref(r)) and u.ClientToScreen(h, c.byref(point)) and r.right >= 320 and r.bottom >= 180:
                    self.show(point.x, point.y, r.right, r.bottom)
                    return
        if self.key is not None:
            self.win.withdraw()
            self.key = None

    def show(self, x, y, width, height):
        key = self.text, x, y, width, height
        if key != self.key:
            self.key = key
            span, top, size = placement(width, height, self.profile)
            self.font.configure(size=-size)
            # Fit one row in the reserved lower margin. Page long replies.
            while size > 12 and (self.font.metrics("linespace") + 2 > height - top or
                                 self.font.measure(self.text) > span - 12):
                size -= 1
                self.font.configure(size=-size)
            line = ""
            self.pages = []
            for ch in self.text:
                if line and self.font.measure(line + ch) > span - 12:
                    self.pages.append(line)
                    line = ""
                line += ch
            self.pages.append(line)
            self.start = time.monotonic()
            self.page = -1
            self.rect = (x + (width - span) // 2, y + top, span, self.font.metrics("linespace") + 2)
        page = int((time.monotonic() - self.start) / 3) % len(self.pages)
        if page != self.page:
            self.page = page
            self.label.configure(text=self.pages[page])
            self.win.update_idletasks()
            left, top, w, h = self.rect
            self.win.geometry(f"{w}x{h}+{left}+{top}")
            if self.win.state() == "withdrawn":
                self.win.deiconify()
                self.win.update_idletasks()
            u.SetWindowPos(self.hwnd, -1, *self.rect, 0x0050)

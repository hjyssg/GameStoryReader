"""Engine details and optional local model selection."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from importlib.util import find_spec
import paddle_rec
from pathlib import Path

import settings


def show(parent, game, profile, runtime, ocr_status):
    existing = parent.children.get("preferences")
    if existing:
        existing.lift()
        return
    window = tk.Toplevel(parent, name="preferences")
    window.title("设置 · " + settings.APP)
    window.transient(parent)
    bg, panel, white, accent = "#101925", "#1a293c", "#f4f7fb", "#83e3c2"
    window.configure(bg=bg, padx=20, pady=16)
    window.resizable(False, False)
    cfg = settings.read_all()
    fields = {}

    def line(text, color=white, size=10, bold=False):
        label = tk.Label(window, text=text, fg=color, bg=bg, anchor="w",
                         justify="left", wraplength=435,
                         font=("Microsoft YaHei UI", size, "bold" if bold else "normal"))
        label.pack(fill="x", pady=3)
        return label

    def field(key, title, pattern):
        line(title, "#adc1d6")
        row = tk.Frame(window, bg=bg)
        row.pack(fill="x", pady=(0, 6))
        value = tk.StringVar(value=cfg[key])
        fields[key] = value
        entry = tk.Entry(row, textvariable=value, width=43, bg=panel, fg=white,
                         relief="flat", insertbackground=white, font=("Segoe UI", 10))
        entry.pack(side="left", fill="both", expand=True)
        entry.xview_moveto(1)

        def browse():
            if not pattern:
                path = filedialog.askdirectory(parent=window, title=title)
            else:
                path = filedialog.askopenfilename(parent=window, title=title, filetypes=[(title, pattern)])
            if path:
                value.set(path)
                entry.xview_moveto(1)

        tk.Button(row, text="选择…", command=browse, bg="#304764", fg=white,
                  relief="flat", padx=10).pack(side="right", padx=(6, 0))

    line("字幕识别", accent, 12, True)
    line("", white, 10, True).config(textvariable=ocr_status)
    options = paddle_rec.ENGINES
    engine = ttk.Combobox(window, values=list(options.values()), state="readonly",
                          font=("Microsoft YaHei UI", 10))
    engine.set(options.get(cfg["ocr"], options["windows"]))
    engine.pack(fill="x", pady=4)
    hint = line("", "#adc1d6", 9)
    field("rec_dir", "PP-OCR 模型目录（留空查找 BetterGI）", None)

    def version():
        return list(options)[engine.current()]

    def describe(event=None):
        if version() == "windows":
            hint.config(text="Windows.Media.Ocr.OcrEngine · 简体中文")
        else:
            hint.config(text="ONNX Runtime · CPU 双线程 · 仅识别字幕行")

    engine.bind("<<ComboboxSelected>>", describe)
    describe()
    line(f"{game}  ·  仅窗口下方  ·  采样间隔 {profile['intervalMs']} ms")
    tk.Frame(window, height=1, bg="#314359").pack(fill="x", pady=12)
    line("大白话改写", accent, 12, True)
    line("llama.cpp  ·  本机推理  ·  可选")
    line("", white, 10, True).config(textvariable=runtime)
    field("model", "模型文件（GGUF）", "*.gguf")
    field("server", "llama-server.exe（留空自动查找）", "llama-server.exe")
    line("保存后自动应用。关闭改写仍会记录原文。", "#adc1d6", 9)

    def save():
        model, server = [fields[k].get().strip().strip('"') for k in ("model", "server")]
        if model and (not Path(model).is_file() or not model.lower().endswith(".gguf")):
            messagebox.showerror("模型文件无效", "请选择本机的 GGUF 文件。", parent=window)
            return
        if server and (not Path(server).is_file() or Path(server).name.lower() != "llama-server.exe"):
            messagebox.showerror("推理程序无效", "请选择 llama-server.exe。", parent=window)
            return
        try:
            folder = fields["rec_dir"].get().strip().strip('"')
            if version() != "windows":
                if any(find_spec(m) is None for m in ("numpy", "PIL", "onnxruntime", "yaml")):
                    messagebox.showerror("缺少依赖", "请先安装 requirements-ocr.txt 中的依赖。", parent=window)
                    return
                paddle_rec.resolve(version(), folder)
            settings.save(model, server, version(), folder)
        except OSError as exc:
            messagebox.showerror("无法保存", str(exc), parent=window)
            return
        window.destroy()

    tk.Button(window, text="保存设置", command=save, bg=accent, fg=bg, pady=6,
              font=("Microsoft YaHei UI", 10, "bold"), relief="flat").pack(fill="x", pady=(10, 0))
    window.update_idletasks()
    x = max(0, min(parent.winfo_rootx(), window.winfo_screenwidth() - window.winfo_reqwidth() - 20))
    y = max(28, min(parent.winfo_rooty(), window.winfo_screenheight() - window.winfo_reqheight() - 65))
    window.geometry(f"+{x}+{y}")

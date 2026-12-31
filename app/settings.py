"""Local-only settings. Both the recorder and the panel read the same file."""
import json
import os
import re
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
CONFIG = BASE / "local.json"
BACKENDS = Path.home() / ".lmstudio/extensions/backends"
APP = "二游剧情阅读器"


def read_all():
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
        return {key: str(data.get(key) or "") for key in ("server", "model", "ocr", "rec_dir")}
    except (OSError, ValueError, AttributeError):
        return {"server": "", "model": "", "ocr": "", "rec_dir": ""}


def read():
    data = read_all()
    return {k: data[k] for k in ("server", "model")}


def ocr_config():
    data = read_all()
    return data["ocr"] or "windows", data["rec_dir"]


def save(model, server, ocr=None, rec_dir=None):
    data = read_all()
    data.update(model=model, server=server)
    if ocr is not None:
        data.update(ocr=ocr, rec_dir=rec_dir or "")
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(CONFIG)


def server_path(data):
    if data["server"]:
        return data["server"]
    found = shutil.which("llama-server.exe", path=os.environ.get("PATH", ""))
    if found:
        return found
    candidates = BACKENDS.glob("llama.cpp-win-x86_64-nvidia-cuda12-avx2-*/llama-server.exe")
    latest = max(candidates, key=lambda p: tuple(map(int, re.findall(r"\d+", p.parent.name))), default=None)
    return str(latest or "")


def selected(data):
    return Path(data["model"]).name or "未选择模型"


def available(data):
    return (data["model"].lower().endswith(".gguf") and Path(data["model"]).is_file()
            and Path(server_path(data)).is_file())

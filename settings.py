"""Local-only settings. Both the recorder and the panel read the same file."""
import json
import os
import re
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent
CONFIG = BASE / "local.json"
BACKENDS = Path.home() / ".lmstudio/extensions/backends"
APP = "二游剧情阅读器"


def read():
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
        return {key: str(data.get(key) or "") for key in ("server", "model")}
    except (OSError, ValueError, AttributeError):
        return {"server": "", "model": ""}


def save(model, server):
    data = {"model": model, "server": server}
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

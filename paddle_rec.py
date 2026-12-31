"""Optional CPU-only PP-OCR recognition for already located subtitle bands."""
import base64
import os
from pathlib import Path

ENGINES = {"windows": "Windows 自带 OCR", "v4": "PP-OCRv4 Mobile",
           "v5": "PP-OCRv5 Mobile", "v6": "PP-OCRv6 Small"}


def resolve(version, folder=""):
    if version not in ("v4", "v5", "v6"):
        raise ValueError("未知的 PP-OCR 版本")
    root = Path(folder) if folder else Path(os.getenv("ProgramFiles", "C:/Program Files")) / "BetterGI/Assets/Model/PaddleOCR/Rec"
    scale = "small" if version == "v6" else "mobile"
    directory = root / version.upper() / f"PP-OCR{version}_{scale}_rec_infer"
    for path in (directory, root):
        if (path / "slim.onnx").is_file() and (path / "inference.yml").is_file():
            return path
    raise FileNotFoundError(f"找不到 {version} 的 slim.onnx 和 inference.yml，请指定 Rec 或模型目录")


class Recognizer:
    def __init__(self, version, folder=""):
        import numpy as np
        import onnxruntime as ort
        import yaml
        from PIL import Image
        self.np, self.image = np, Image
        path = resolve(version, folder)
        loader = getattr(yaml, "CBaseLoader", yaml.BaseLoader)
        config = yaml.load((path / "inference.yml").read_text(encoding="utf-8-sig"), Loader=loader)
        if not config["Global"]["model_name"].startswith("PP-OCR" + version + "_"):
            raise ValueError("所选版本与模型不匹配")
        self.labels = [""] + config["PostProcess"]["character_dict"] + [" "]
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        options.enable_cpu_mem_arena = False
        self.session = ort.InferenceSession(str(path / "slim.onnx"), options, providers=["CPUExecutionProvider"])
        self.input = self.session.get_inputs()[0].name
        if self.session.get_outputs()[0].shape[-1] != len(self.labels):
            raise ValueError("字典和模型输出维度不匹配")

    def decode(self, pixels):
        np = self.np
        h, w = pixels.shape
        width = min(3200, max(16, round(w * 48 / h)))
        dst = self.image.fromarray(pixels).resize((width, 48), self.image.Resampling.BILINEAR)
        x = np.zeros((1, 3, 48, max(160, (width + 7) // 8 * 8)), dtype=np.float32)
        x[0, :, :, :width] = np.asarray(dst, dtype=np.float32) / 127.5 - 1
        scores = self.session.run(None, {self.input: x})[0][0]
        ids = scores.argmax(axis=1)
        keep = (ids != 0) & (ids != np.roll(ids, 1))
        keep[0] = ids[0] != 0
        if not keep.any() or scores[keep, ids[keep]].mean() < .55:
            return ""
        return "".join(self.labels[i] for i in ids[keep]).replace(" ", "")

    def band(self, pixels):
        np = self.np
        mask = pixels < 128
        rows = np.flatnonzero(mask.sum(axis=1) >= 3)
        out = []
        for run in np.split(rows, np.flatnonzero(np.diff(rows) > 4) + 1):
            if not len(run) or run[-1] - run[0] < 8:
                continue
            a, b = run[0], run[-1] + 1
            cols = np.flatnonzero(mask[a:b].any(axis=0))
            if len(cols) < 6:
                continue
            margin = max(2, round((b - a) * .15))
            crop = pixels[a:b, cols[0]:cols[-1] + 1]
            out.append(self.decode(np.pad(crop, margin, constant_values=255)))
        return "".join(out)

    def unpack(self, data, width, height):
        bits = self.np.frombuffer(base64.b64decode(data), dtype='uint8')
        return self.band(self.np.unpackbits(bits, count=width * height).reshape(height, width) * 255)

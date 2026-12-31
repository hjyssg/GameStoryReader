import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import notes
import settings


class ReaderTests(unittest.TestCase):
    def test_dialogue(self):
        self.assertEqual(notes.clean("诺艾句", "请放心吧。"), ("诺艾尔", "请放心吧。"))
        self.assertTrue(notes.same("快看", "快看，船到了！"))
        self.assertFalse(notes.same("等我一下。", "船到了。"))

    def test_ui_noise(self):
        for speaker, body in [("", "打开地图"), ("派蒙", "自动播放"), ("派蒙", "角色Lv.90")]:
            self.assertIsNone(notes.clean(speaker, body))

    def test_model_preferences(self):
        with TemporaryDirectory() as temp, patch.object(settings, "CONFIG", Path(temp) / "local.json"):
            self.assertFalse(settings.available(settings.read()))
            settings.save("models/测试.gguf", "")
            self.assertEqual(settings.selected(settings.read()), "测试.gguf")
            self.assertFalse(settings.available(settings.read()))


    def test_ocr_settings(self):
        with TemporaryDirectory() as temp, patch.object(settings, "CONFIG", Path(temp) / "local.json"):
            self.assertEqual(settings.ocr_config(), ("windows", ""))
            settings.save("test.gguf", "", "v6", "rec")
            settings.save("other.gguf", "")
            self.assertEqual(settings.ocr_config(), ("v6", "rec"))
            settings.save("other.gguf", "", "windows", "")
            self.assertEqual(settings.read()["model"], "other.gguf")

    def test_rec_directory(self):
        from paddle_rec import resolve
        with TemporaryDirectory() as temp:
            with self.assertRaises(FileNotFoundError):
                resolve("v6", temp)
            folder = Path(temp) / "V6/PP-OCRv6_small_rec_infer"
            folder.mkdir(parents=True)
            for name in ("slim.onnx", "inference.yml"):
                (folder / name).touch()
            self.assertEqual(resolve("v6", temp), folder)
            self.assertEqual(resolve("v6", str(folder)), folder)


if __name__ == "__main__":
    unittest.main()

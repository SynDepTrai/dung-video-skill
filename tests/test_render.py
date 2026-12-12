import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

RENDER = Path(__file__).resolve().parents[1] / ".agents" / "skills" / "dung-video" / "scripts" / "render.py"

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools required")
class RenderTest(unittest.TestCase):
    def call(self, plan, out):
        return subprocess.run([sys.executable, str(RENDER), str(plan), str(out)], capture_output=True, text=True)

    def test_clip_then_title_preserves_audio_and_timing(self):
        with tempfile.TemporaryDirectory(prefix="dung video thử ") as d:
            root = Path(d)
            media = root / "clip.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=4",
                            "-f", "lavfi", "-i", "sine=frequency=700:sample_rate=48000:d=4",
                            "-c:v", "libx264", "-c:a", "aac", "-shortest", str(media)], check=True)
            before = media.read_bytes()
            plan = root / "plan.json"
            plan.write_text(json.dumps({"scenes": [
                {"source": "clip.mp4", "start": 1, "seconds": 2, "title": "Cảnh thật", "caption": "Giữ tiếng gốc"},
                {"seconds": 2, "title": "Kết", "caption": "Thử phụ đề có dấu"}
            ]}, ensure_ascii=False), encoding="utf-8")
            out = root / "output"
            result = self.call(plan, out)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            streams = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                "stream=codec_type,nb_frames", "-of", "json", str(out / "preview.mp4")]))["streams"]
            self.assertTrue(any(s["codec_type"] == "audio" for s in streams), "real clip audio was discarded")
            self.assertEqual(int(next(s["nb_frames"] for s in streams if s["codec_type"] == "video")), 120)
            srt = (out / "captions.srt").read_text(encoding="utf-8")
            self.assertIn("00:00:02,000 --> 00:00:04,000", srt)
            self.assertIn("Thử phụ đề có dấu", srt)
            self.assertEqual(media.read_bytes(), before)
            self.assertNotEqual(self.call(plan, out).returncode, 0)

    def test_refuses_media_outside_manifest_folder(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan = root / "plan.json"
            plan.write_text(json.dumps({"scenes":[{"source":"../outside.mp4","seconds":2,"title":"X","caption":"Y"}]}), encoding="utf-8")
            out = root / "output"
            self.assertNotEqual(self.call(plan, out).returncode, 0)
            self.assertFalse(out.exists())

if __name__ == "__main__":
    unittest.main()

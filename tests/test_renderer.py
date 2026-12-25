import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from studio.render_timeline import render_timeline


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is required")
class RendererSmokeTests(unittest.TestCase):
    def test_renders_a_scene_with_voiceover_and_animated_title(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "scene.mp4"
            voice = root / "voice.wav"
            output = root / "final.mp4"
            subprocess.run([
                "ffmpeg", "-y", "-f", "lavfi", "-i",
                "color=c=navy:s=360x640:r=24:d=2", "-an",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)
            ], check=True, capture_output=True)
            subprocess.run([
                "ffmpeg", "-y", "-f", "lavfi", "-i",
                "sine=frequency=440:duration=2", "-c:a", "pcm_s16le", str(voice)
            ], check=True, capture_output=True)
            timeline = {
                "format": "9:16",
                "fps": 24,
                "language": "en",
                "scenes": [{
                    "source": str(source),
                    "duration": 2,
                    "voiceover": str(voice),
                    "overlay": {"text": "Studio test", "animation": "fade",
                                "position": "center", "font_size": 32}
                }]
            }
            config = root / "timeline.json"
            config.write_text(json.dumps(timeline), encoding="utf-8")
            render_timeline(str(config), str(output))
            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 1000)
            probe = subprocess.run([
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(output)
            ], check=True, capture_output=True, text=True)
            self.assertGreater(float(probe.stdout.strip()), 1.5)


if __name__ == "__main__":
    unittest.main()

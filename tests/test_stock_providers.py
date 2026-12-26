import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import stock_sources


def make_fixture(path, seconds=2):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    f"testsrc=size=320x568:rate=25:duration={seconds}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


HAS_FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")


class ProbeTests(unittest.TestCase):
    @unittest.skipUnless(HAS_FFMPEG, "ffmpeg required")
    def test_valid_mp4_reports_dimensions(self):
        with tempfile.TemporaryDirectory() as d:
            clip = make_fixture(Path(d) / "ok.mp4")
            info = stock_sources.probe_video(clip)
            self.assertEqual((info["width"], info["height"]), (320, 568))
            self.assertGreater(info["duration"], 1)

    def test_html_error_page_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            fake = Path(d) / "fake.mp4"
            fake.write_text("<html>403 Forbidden</html>")
            self.assertIsNone(stock_sources.probe_video(fake))

    def test_missing_file_is_rejected(self):
        self.assertIsNone(stock_sources.probe_video("does-not-exist.mp4"))


class DownloadValidationTests(unittest.TestCase):
    def test_html_response_is_not_saved_as_clip(self):
        response = Mock()
        response.iter_content.return_value = [b"<html>Forbidden</html>"]
        response.__enter__ = lambda s: s
        response.__exit__ = lambda s, *a: False
        with tempfile.TemporaryDirectory() as d, patch("stock_sources.requests.get",
                                                       return_value=response):
            target = Path(d) / "pexels_1.mp4"
            with self.assertRaises(RuntimeError):
                stock_sources._download("https://videos.pexels.com/x.mp4", target)
            self.assertFalse(target.exists())
            self.assertFalse(target.with_suffix(".mp4.part").exists())


class PixabayManifestTests(unittest.TestCase):
    @unittest.skipUnless(HAS_FFMPEG, "ffmpeg required")
    def test_pixabay_search_writes_manifest_with_license(self):
        search = Mock()
        search.json.return_value = {"hits": [{
            "id": 77, "pageURL": "https://pixabay.com/videos/santorini-77/",
            "tags": "santorini, sea", "user": "Traveler",
            "videos": {"large": {"url": "https://cdn.pixabay.com/77.mp4",
                                 "width": 320, "height": 568}},
        }]}
        search.raise_for_status = lambda: None

        def fake_download(url, target, timeout=120):
            make_fixture(target)
            return str(target)

        with tempfile.TemporaryDirectory() as d, \
             patch.dict(os.environ, {"PIXABAY_API_KEY": "k"}), \
             patch("stock_sources.requests.get", return_value=search), \
             patch("stock_sources._download", side_effect=fake_download):
            saved = stock_sources.search_pixabay_videos("santorini", d)
            self.assertEqual(len(saved), 1)
            entry = json.loads((Path(d) / "sources.json").read_text(encoding="utf-8"))[0]
            self.assertEqual(entry["provider"], "Pixabay")
            self.assertEqual(entry["creator"], "Traveler")
            self.assertIn("license_url", entry)


class MontageTests(unittest.TestCase):
    @unittest.skipUnless(HAS_FFMPEG, "ffmpeg required")
    def test_local_montage_builds_vertical_mp4(self):
        with tempfile.TemporaryDirectory() as d, \
             patch.dict(os.environ, {}), \
             patch.object(stock_sources, "LOCAL_DIRS", {
                 "coverr": Path(d) / "coverr", "mixkit": Path(d) / "mixkit",
                 "local": Path(d) / "local"}):
            folder = Path(d) / "coverr"
            folder.mkdir()
            for i in range(2):
                make_fixture(folder / f"clip{i}.mp4")
            out = Path(d) / "out" / "montage.mp4"
            result = stock_sources.build_alternative_stock_montage(
                "test", str(out), "9:16", provider="coverr", seconds_per_scene=1)
            info = stock_sources.probe_video(result)
            self.assertIsNotNone(info)
            self.assertEqual((info["width"], info["height"]), (1080, 1920))


class AutoProviderTests(unittest.TestCase):
    @unittest.skipUnless(HAS_FFMPEG, "ffmpeg required")
    def test_auto_skips_unavailable_apis_and_uses_coverr(self):
        with tempfile.TemporaryDirectory() as d:
            folders = {
                "coverr": Path(d) / "coverr",
                "mixkit": Path(d) / "mixkit",
                "local": Path(d) / "local",
            }
            with patch.object(stock_sources, "LOCAL_DIRS", folders):
                with patch.object(stock_sources, "search_pexels_videos",
                                  side_effect=RuntimeError("missing PEXELS_API_KEY")):
                    with patch.object(stock_sources, "search_pixabay_videos",
                                      side_effect=RuntimeError("missing PIXABAY_API_KEY")):
                        folders["coverr"].mkdir()
                        make_fixture(folders["coverr"] / "clip.mp4")
                        output = Path(d) / "out" / "auto.mp4"
                        result = stock_sources.build_alternative_stock_montage(
                            "test travel reel", str(output), "9:16",
                            provider="auto", seconds_per_scene=1)
                        self.assertEqual(result, str(output))
                        self.assertTrue(output.exists())
                        self.assertIsNotNone(stock_sources.probe_video(output))


if __name__ == "__main__":
    unittest.main()

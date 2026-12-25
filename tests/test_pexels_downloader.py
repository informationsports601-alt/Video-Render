import os
import tempfile
import unittest
from unittest.mock import Mock, patch

import stock_sources


class PexelsDownloaderTests(unittest.TestCase):
    def test_requires_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "PEXELS_API_KEY"):
                stock_sources.search_pexels_videos("Santorini")

    @patch("stock_sources._download")
    @patch("stock_sources.requests.get")
    def test_search_saves_mp4_and_source_manifest(self, get, download):
        response = Mock()
        response.json.return_value = {
            "videos": [{
                "id": 123,
                "url": "https://www.pexels.com/video/example/",
                "duration": 8,
                "user": {"name": "Creator", "url": "https://www.pexels.com/@creator"},
                "video_files": [
                    {"link": "https://videos.pexels.com/low.mp4",
                     "file_type": "video/mp4", "width": 640, "height": 360},
                    {"link": "https://videos.pexels.com/high.mp4",
                     "file_type": "video/mp4", "width": 1080, "height": 1920},
                ],
            }]
        }
        get.return_value = response
        download.side_effect = lambda url, target: str(target)
        with tempfile.TemporaryDirectory() as folder, patch.dict(
            os.environ, {"PEXELS_API_KEY": "test-key"}
        ):
            saved = stock_sources.search_pexels_videos("Santorini", folder)
            self.assertEqual(len(saved), 1)
            self.assertIn("pexels_123.mp4", saved[0])
            self.assertEqual(download.call_args.args[0],
                             "https://videos.pexels.com/high.mp4")
            import json
            manifest = json.loads(
                (stock_sources.Path(folder) / "sources.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest[0]["provider"], "Pexels")
            self.assertEqual(manifest[0]["creator"], "Creator")
        get.assert_called_once()
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "test-key")


if __name__ == "__main__":
    unittest.main()

from pathlib import Path

from captions import _stamp
from pipeline import read_script
from tts import _write_word_srt


def test_read_script_reads_utf8_file(tmp_path):
    script = tmp_path / "script.txt"
    script.write_text("বাংলাদেশ থেকে ইউরোপ ভ্রমণ", encoding="utf-8")
    assert read_script(str(script)) == "বাংলাদেশ থেকে ইউরোপ ভ্রমণ"


def test_read_script_keeps_inline_text():
    assert read_script("Hello from ShohorFly") == "Hello from ShohorFly"


def test_timestamp_format():
    assert _stamp(65.432) == "00:01:05,432"


def test_word_boundary_srt(tmp_path):
    target = tmp_path / "captions.srt"
    result = _write_word_srt([
        {"text": "Hello", "start": 0.0, "duration": 0.4},
        {"text": "world", "start": 0.5, "duration": 0.5},
    ], target, words_per_caption=2)
    content = Path(result).read_text(encoding="utf-8")
    assert "00:00:00,000 --> 00:00:01,000" in content
    assert "Hello world" in content

from runway_video import split_into_scenes


def test_scene_split_preserves_all_sentences():
    scenes = split_into_scenes("One shot. Two shot! Three shot?")
    assert scenes == ["One shot.", "Two shot!", "Three shot?"]


def test_scene_split_caps_scene_count():
    scenes = split_into_scenes("One. Two. Three. Four. Five. Six. Seven.", max_scenes=3)
    assert len(scenes) == 3
    assert "One." in scenes[0]
    assert "Seven." in scenes[-1]

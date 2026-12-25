from pathlib import Path

from stock_sources import LOCAL_DIRS, _local_clips, search_pixabay_videos


def test_coverr_and_mixkit_local_folders_are_configured():
    assert LOCAL_DIRS["coverr"] == Path("assets/stock/coverr")
    assert LOCAL_DIRS["mixkit"] == Path("assets/stock/mixkit")


def test_local_provider_returns_mp4_files_only(tmp_path, monkeypatch):
    coverr = tmp_path / "coverr"
    mixkit = tmp_path / "mixkit"
    coverr.mkdir()
    mixkit.mkdir()
    (coverr / "travel.mp4").write_bytes(b"")
    (coverr / "notes.txt").write_text("not a clip")
    (mixkit / "mountains.mp4").write_bytes(b"")
    monkeypatch.setitem(LOCAL_DIRS, "coverr", coverr)
    monkeypatch.setitem(LOCAL_DIRS, "mixkit", mixkit)
    assert _local_clips("coverr") == [str(coverr / "travel.mp4")]
    assert _local_clips("mixkit") == [str(mixkit / "mountains.mp4")]
    assert len(_local_clips("local")) == 2


def test_pixabay_requires_api_key(monkeypatch):
    monkeypatch.delenv("PIXABAY_API_KEY", raising=False)
    try:
        search_pixabay_videos("switzerland")
    except RuntimeError as exc:
        assert "PIXABAY_API_KEY" in str(exc)
    else:
        raise AssertionError("Missing Pixabay key should be reported")

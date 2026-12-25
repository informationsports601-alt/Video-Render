"""Validate and register manually downloaded Coverr/Mixkit stock clips.

These sites do not expose a public search/download API used by this project.
Download from their official pages, review the current license, then run:
python register_stock.py --provider mixkit --source-url "..." --license-note "..."
"""
import argparse
import json
import subprocess
from pathlib import Path

FOLDERS = {
    "coverr": Path("assets/stock/coverr"),
    "mixkit": Path("assets/stock/mixkit"),
}


def register(provider, source_url="", license_note="Review provider license before use"):
    if provider not in FOLDERS:
        raise ValueError("provider must be coverr or mixkit")
    folder = FOLDERS[provider]
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = folder / "sources.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        manifest = []
    known = {item.get("file") for item in manifest}
    added = []
    for path in sorted(folder.rglob("*.mp4")):
        if path.name == "sources.json" or str(path) in known:
            continue
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=codec_name,width,height",
             "-of", "json", str(path)],
            capture_output=True, text=True,
        )
        if probe.returncode != 0:
            print(f"SKIP invalid video: {path}")
            continue
        try:
            stream = json.loads(probe.stdout)["streams"][0]
        except (ValueError, KeyError, IndexError):
            print(f"SKIP no video stream: {path}")
            continue
        item = {
            "provider": provider.title(),
            "file": str(path),
            "source_url": source_url or None,
            "license_note": license_note,
            "codec": stream.get("codec_name"),
            "width": stream.get("width"),
            "height": stream.get("height"),
        }
        manifest.append(item)
        added.append(item)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Registered {len(added)} valid {provider.title()} clip(s).")
    print(f"Manifest: {manifest_path}")
    return added


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", required=True, choices=sorted(FOLDERS))
    parser.add_argument("--source-url", default="")
    parser.add_argument("--license-note", default="Review provider license before use")
    args = parser.parse_args()
    register(args.provider, args.source_url, args.license_note)

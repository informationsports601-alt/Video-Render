"""Optional Pexels stock-video search/download. Requires a free Pexels API key."""
import os, requests
from pathlib import Path
API="https://api.pexels.com/videos/search"

def download_stock(query, output_dir="assets/stock", per_page=3):
    key=os.getenv("PEXELS_API_KEY")
    if not key: raise RuntimeError("Set PEXELS_API_KEY to download Pexels stock footage. Local animation works without it.")
    response=requests.get(API,headers={"Authorization":key},params={"query":query,"per_page":per_page,"orientation":"portrait"},timeout=30)
    response.raise_for_status(); out=Path(output_dir); out.mkdir(parents=True,exist_ok=True); saved=[]
    for video in response.json().get("videos",[]):
        variants=sorted(video.get("video_files",[]),key=lambda f:(f.get("height",0),f.get("width",0)),reverse=True)
        if not variants or not variants[0].get("link"): continue
        target=out/f"pexels_{video['id']}.mp4"
        if not target.exists():
            with requests.get(variants[0]["link"],stream=True,timeout=90) as r:
                r.raise_for_status()
                with target.open("wb") as f:
                    for chunk in r.iter_content(1024*1024):
                        if chunk: f.write(chunk)
        saved.append(str(target))
    return saved

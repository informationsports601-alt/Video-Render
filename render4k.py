#!/usr/bin/env python3
"""Upscale a rendered vertical master to 2160x3840 using FFmpeg."""
import argparse, shutil, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("input", nargs="?", default="output/reel.mp4")
p.add_argument("output", nargs="?", default="output/reel_4k.mp4")
a=p.parse_args()
if not shutil.which("ffmpeg"): raise SystemExit("FFmpeg is required.")
Path(a.output).parent.mkdir(parents=True,exist_ok=True)
subprocess.run(["ffmpeg","-y","-i",a.input,"-vf","scale=2160:3840:flags=lanczos","-c:v","libx264","-preset","slow","-crf","18","-pix_fmt","yuv420p","-c:a","copy",a.output],check=True)
print("4K upscale complete:",a.output)

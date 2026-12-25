import subprocess, sys
from PIL import Image
import reel

UW, UH = 2160, 3840

def render(f0, f1, out):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{UW}x{UH}", "-r", "30", "-i", "-", "-c:v", "libx264",
                          "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out],
                         stdin=subprocess.PIPE)
    for f in range(f0, f1):
        im = reel.frame(f).convert("RGB").resize((UW, UH), Image.LANCZOS)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    p.wait()

render(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])

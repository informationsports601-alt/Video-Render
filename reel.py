import sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
GOLD, WHITE, NAVY = (232, 190, 96), (255, 255, 255), (11, 16, 48)

_fc = {}
def font(sz, bold=True):
    sz = max(8, int(sz))
    if (sz, bold) not in _fc:
        try:
            _fc[(sz, bold)] = ImageFont.truetype(BOLD, sz)
        except OSError:
            _fc[(sz, bold)] = ImageFont.load_default(size=sz)
    return _fc[(sz, bold)]

def fit(s, sz, maxw):
    while sz > 20 and font(sz).getlength(s) > maxw:
        sz -= 2
    return int(sz)

def E(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3

def clamp(x):
    return min(max(x, 0.0), 1.0)

def rise(t, st, dur, dist):
    p = E((t - st) / dur)
    return (1 - p) * dist, p

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1.0 - 0.45 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2.0, 0.55, 1.0)[..., None]
GY = (yy / H)[..., None]
GR = np.random.default_rng(11).normal(0, 6, (H, W, 1)).astype(np.float32)

def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)

def bg(top, bot, glow, t, seed):
    base = hexc(top) * (1 - GY) + hexc(bot) * GY
    rng = np.random.default_rng(seed)
    acc = np.zeros((H, W, 1), np.float32)
    for i in range(4):
        cx = W * rng.uniform(0.15, 0.85) + 60 * np.sin(t * 0.7 + i)
        cy = H * rng.uniform(0.1, 0.8) + 80 * np.cos(t * 0.5 + i * 1.3)
        r = rng.uniform(300, 520)
        acc += np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))[..., None] * 0.5
    base = base + acc * hexc(glow) * 0.35
    base = np.clip((base - 128) * 1.08 + 128, 0, 255)  # contrast grade
    return base * VIG

def comp(base, t):
    g = np.roll(GR, (int(t * FPS) * 53) % W, axis=1)
    arr = np.clip(base + g, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")

def text(img, s, cx, cy, sz, col, alpha=1.0, maxw=980, stroke=4, ref=None):
    if alpha <= 0 or not s:
        return
    sz = fit(ref or s, sz, maxw)
    f = font(sz)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    l, t0, r, b = d.textbbox((0, 0), ref or s, font=f, stroke_width=stroke)
    full_w, h = r - l, b - t0
    if ref:  # left-aligned partial reveal inside full-width box
        x = cx - full_w / 2 - l
    else:
        x = cx - full_w / 2 - l
    d.text((x, cy - h / 2 - t0), s, font=f, fill=tuple(col) + (255,),
           stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
    if alpha < 1:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(layer)

def rect(img, x0, y0, x1, y1, col, alpha=1.0, r=30):
    if alpha <= 0 or x1 <= x0:
        return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle((x0, y0, x1, y1), radius=r,
                                            fill=tuple(col) + (int(255 * alpha),))
    img.alpha_composite(layer)

def snow(img, t, n=45):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(n):
        x = (i * 197 + 40 * np.sin(t + i)) % W
        y = (t * (90 + (i % 5) * 20) + i * 97) % H
        rr = 3 + (i % 4)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 255, 255, 170))
    img.alpha_composite(layer)

# ---------- scenes (local time t) ----------
def s_hook(t):
    img = comp(bg("#0b1030", "#6b4a14", "#ffd27a", t, 1), t)
    dy, a = rise(t, 0.05, 0.35, 260)
    text(img, "7 DAYS  \u2022  6 NIGHTS", W / 2, 700 + dy, 70, GOLD, a)
    p = E((t - 0.15) / 0.35)
    text(img, "EUROPE", W / 2, 930, 120 + 200 * p, WHITE, clamp((t - 0.1) / 0.2))
    dy2, _ = rise(t, 1.0, 0.35, 120)
    text(img, "199,999 BDT", W / 2, 1180 + dy2, 110, GOLD, clamp((t - 1.0) / 0.3))
    text(img, "Italy  \u2022  France  \u2022  Switzerland", W / 2, 1330, 56, WHITE, clamp((t - 1.4) / 0.3))
    if t < 0.12:  # opening flash for the 2-second hook
        img = Image.blend(img, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 0.8 * (1 - t / 0.12))
    return img

def s_italy(t):
    img = comp(bg("#3a1408", "#e07b39", "#ffb347", t, 2), t)
    text(img, "01  \u2022  DESTINATION", W / 2, 300, 44, GOLD, clamp(t / 0.4), stroke=0)
    dy, a = rise(t, 0.1, 0.5, 200)
    text(img, "ITALY", W / 2, 900 + dy, 260, WHITE, a)
    w = max(1, 600 * E((t - 0.6) / 0.6))
    rect(img, W / 2 - w / 2, 1040, W / 2 + w / 2, 1050, GOLD, 1, r=5)
    text(img, "Rome  \u2022  Florence  \u2022  Venice", W / 2, 1120, 54, WHITE, clamp((t - 1.0) / 0.4))
    return img

def s_france(t):
    img = comp(bg("#0a1a3a", "#c0527a", "#ff9ec4", t, 3), t)
    text(img, "02  \u2022  DESTINATION", W / 2, 300, 44, GOLD, clamp(t / 0.4), stroke=0)
    s = "FRANCE"
    k = int(np.clip((t - 0.1) / 0.6 * len(s), 0, len(s)))
    if k > 0:
        text(img, s[:k], W / 2, 900, 230, WHITE, ref=s, maxw=980)
    text(img, "Paris  \u2022  Lyon  \u2022  Nice", W / 2, 1120, 54, WHITE, clamp((t - 1.2) / 0.4))
    return img

def s_swiss(t):
    img = comp(bg("#0f2a33", "#4d8fa6", "#bfe9ff", t, 4), t)
    snow(img, t)
    text(img, "03  \u2022  DESTINATION", W / 2, 300, 44, GOLD, clamp(t / 0.4), stroke=0)
    dy, a = rise(t, 0.1, 0.5, 200)
    text(img, "SWITZERLAND", W / 2, 900 + dy, 200, WHITE, a, maxw=980)
    text(img, "Zurich  \u2022  Lucerne  \u2022  Interlaken", W / 2, 1080, 50, WHITE, clamp((t - 0.9) / 0.4))
    return img

def s_incl(t):
    img = comp(bg("#15110a", "#3b2a12", "#c9a24a", t, 5), t)
    text(img, "WHAT'S INCLUDED", W / 2, 420, 90, GOLD, clamp(t / 0.4))
    for i, it in enumerate(["VISA", "FLIGHT", "HOTEL"]):
        dy, a = rise(t, 0.6 + i * 0.6, 0.45, 140)
        y = 760 + i * 240 + dy
        rect(img, 130, y - 100, 950, y + 100, WHITE, 0.12 * a, r=40)
        text(img, "\u2713  " + it + " INCLUDED", W / 2, y, 80, WHITE, a, maxw=860)
    text(img, "7 Days  \u2022  6 Nights", W / 2, 1450, 64, GOLD, clamp((t - 2.6) / 0.4))
    return img

def s_price(t):
    img = comp(bg("#06170f", "#1f7a4f", "#7fffc1", t, 6), t)
    text(img, "ONLY", W / 2, 640, 80, WHITE, clamp(t / 0.3))
    p = E((t - 0.2) / 0.5)
    text(img, "199,999 BDT", W / 2, 880, 150 * (0.7 + 0.3 * p), GOLD, clamp((t - 0.2) / 0.3))
    dy, a = rise(t, 1.0, 0.4, 120)
    rect(img, 150, 1090 + dy, 930, 1220 + dy, WHITE, 0.14 * a, r=65)
    text(img, "EMI Available", W / 2, 1155 + dy, 80, WHITE, a, maxw=760)
    text(img, "No Hidden Charge", W / 2, 1320, 74, WHITE, clamp((t - 1.8) / 0.4))
    return img

def s_cta(t):
    img = comp(bg("#0b1030", "#6b4a14", "#ffd27a", t, 7), t)
    p = E(t / 0.4)
    text(img, "BOOKING NOW", W / 2, 760, 150 * (0.8 + 0.2 * p), WHITE, clamp(t / 0.3))
    dy, a = rise(t, 0.7, 0.4, 120)
    rect(img, 190, 1000 + dy, 890, 1140 + dy, GOLD, a, r=70)
    text(img, "DM US TO BOOK", W / 2, 1070 + dy, 84, NAVY, a, maxw=660)
    text(img, "Europe Tour Package", W / 2, 1330, 60, WHITE, clamp((t - 1.2) / 0.4))
    text(img, "ShohorFly International", W / 2, 1700, 70, GOLD, clamp((t - 1.6) / 0.4))
    fade = clamp((t - 4.5) / 0.5)
    if fade > 0:
        img = Image.blend(img, Image.new("RGBA", (W, H), (0, 0, 0, 255)), fade)
    return img

SC = [(0, 2, s_hook), (2, 6, s_italy), (6, 10, s_france), (10, 14, s_swiss),
      (14, 20, s_incl), (20, 25, s_price), (25, 30, s_cta)]

def frame(f):
    t = f / FPS
    i = max(j for j, (a, b, _) in enumerate(SC) if a <= t + 1e-9)
    a, b, fn = SC[i]
    local = t - a
    img = fn(local)
    if local < 0.3 and i > 0:  # crossfade transition, cut lands on the beat grid
        pa, pb, pf = SC[i - 1]
        prev = pf((pb - pa) + local)
        img = Image.blend(prev, img, local / 0.3)
    return img

def render(f0, f1, out):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                          "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", out],
                         stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(frame(f).convert("RGB").tobytes())
    p.stdin.close()
    p.wait()

def audio(path="audio.wav"):
    import wave
    SR, D = 44100, 30.0
    N = int(SR * D)
    L = np.zeros(N, np.float32)
    rng = np.random.default_rng(7)
    def add(sig, start):
        i = int(start * SR)
        if i >= N:
            return
        n = min(len(sig), N - i)
        L[i:i + n] += sig[:n]
    for k in range(60):  # kick on every beat, 120 BPM
        n = int(0.4 * SR); tt = np.arange(n) / SR
        ph = 2 * np.pi * np.cumsum(45 + 90 * np.exp(-tt * 30)) / SR
        add(0.85 * np.sin(ph) * np.exp(-tt * 10), k * 0.5)
    for k in range(120):  # hi-hat on 8th offbeats
        n = int(0.08 * SR); tt = np.arange(n) / SR
        add((0.06 * rng.standard_normal(n) * np.exp(-tt * 80)).astype(np.float32), k * 0.25 + 0.125)
    CH = {(0, 2): [220, 277.18, 329.63], (2, 6): [174.61, 220, 261.63], (6, 10): [146.83, 174.61, 220],
          (10, 14): [130.81, 164.81, 196], (14, 20): [196, 246.94, 293.66],
          (20, 25): [220, 261.63, 329.63], (25, 30): [174.61, 220, 261.63]}
    for (a, b), fs in CH.items():  # pad chord per scene with fades
        n = int((b - a) * SR); tt = np.arange(n) / SR
        sig = sum(np.sin(2 * np.pi * f * tt) for f in fs) / len(fs)
        env = np.minimum(1, tt / 0.4) * np.minimum(1, (n / SR - tt) / 0.4)
        add(0.12 * sig * env, a)
    for ts in [2, 6, 10, 14, 20, 25]:  # whoosh transitions
        n = int(0.7 * SR)
        sm = np.convolve(rng.standard_normal(n), np.ones(40) / 40, mode="same")
        add(0.22 * sm * np.sin(np.pi * np.linspace(0, 1, n)) ** 2, ts)
    n = int(1.2 * SR); tt = np.arange(n) / SR  # price chime
    chime = (np.sin(2 * np.pi * 1318.5 * tt) + 0.5 * np.sin(2 * np.pi * 1975.5 * tt)) * np.exp(-tt * 6)
    add(0.2 * chime, 20.3)
    L = np.tanh(L * 1.2) * 0.85
    pcm = (np.column_stack([L, L]).ravel() * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

if __name__ == "__main__":
    if sys.argv[1] == "audio":
        audio()
    elif sys.argv[1] == "seg":
        render(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif sys.argv[1] == "still":
        frame(int(sys.argv[2])).convert("RGB").save(sys.argv[3])

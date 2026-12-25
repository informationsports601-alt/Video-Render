"""Local animated video generators. No paid AI API is required for these modes."""
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont
import numpy as np

SIZES = {"9:16": (1080,1920), "16:9": (1920,1080), "1:1": (1080,1080)}
FONT_CANDIDATES = ["/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"]

def _font(size):
    for p in FONT_CANDIDATES:
        try: return ImageFont.truetype(p, size)
        except OSError: pass
    return ImageFont.load_default()

def _draw_frame(text, size, frame, total, image=None):
    w,h=size
    if image and Path(image).exists():
        base=Image.open(image).convert("RGB")
        scale=max(w/base.width,h/base.height)
        base=base.resize((int(base.width*scale),int(base.height*scale)))
        x=(base.width-w)//2; y=(base.height-h)//2
        im=base.crop((x,y,x+w,y+h)).convert("RGBA")
    else:
        y,x=np.mgrid[0:h,0:w]; phase=frame/max(total,1)
        a=np.clip(.5+.5*np.sin(x/w*3+phase*6),0,1)
        b=np.clip(.5+.5*np.cos(y/h*4-phase*5),0,1)
        arr=np.zeros((h,w,3),dtype=np.uint8)
        arr[:,:,0]=(15+35*a).astype("uint8"); arr[:,:,1]=(20+55*b).astype("uint8"); arr[:,:,2]=(55+100*(1-a*.5)).astype("uint8")
        im=Image.fromarray(arr).convert("RGBA")
    overlay=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(overlay)
    sweep=int((frame/max(total,1))*w)
    d.ellipse((sweep-w//2,h//5,sweep+w//2,h//5+w//2),fill=(255,210,120,24))
    d.rectangle((int(w*.06),int(h*.28),int(w*.94),int(h*.72)),fill=(0,0,0,105))
    im=Image.alpha_composite(im,overlay); draw=ImageDraw.Draw(im)
    max_width=int(w*.82); font_size=int(min(w,h)*.075)
    lines=[]; line=""
    for word in text.split():
        candidate=(line+" "+word).strip()
        if draw.textbbox((0,0),candidate,font=_font(font_size))[2] <= max_width: line=candidate
        else:
            if line: lines.append(line)
            line=word
    if line: lines.append(line)
    lines=lines[:6]; line_h=int(font_size*1.35); y0=(h-line_h*len(lines))//2
    progress=min(1,max(0,(frame/max(total,1))*4)); alpha=int(255*progress)
    for i,line in enumerate(lines):
        f=_font(font_size); box=draw.textbbox((0,0),line,font=f,stroke_width=2)
        xx=(w-(box[2]-box[0]))//2; yy=y0+i*line_h+int((1-progress)*45)
        draw.text((xx,yy),line,font=f,fill=(255,255,255,alpha),stroke_width=2,stroke_fill=(0,0,0,alpha))
    draw.rounded_rectangle((int(w*.12),int(h*.82),int(w*.88),int(h*.826)),radius=8,fill=(255,255,255,65))
    draw.rounded_rectangle((int(w*.12),int(h*.82),int(w*(.12+.76*(frame+1)/max(total,1))),int(h*.826)),radius=8,fill=(232,190,96,230))
    return im.convert("RGB")

def _render_frames(text, output, duration, aspect, image=None, fps=30):
    if not text.strip(): raise ValueError("Text/script cannot be empty")
    if duration <= 0: raise ValueError("Duration must be positive")
    out=Path(output); out.parent.mkdir(parents=True,exist_ok=True); size=SIZES[aspect]; total=int(duration*fps)
    cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{size[0]}x{size[1]}","-r",str(fps),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",str(out)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(total): p.stdin.write(_draw_frame(text,size,i,total,image).tobytes())
    finally: p.stdin.close()
    if p.wait()!=0: raise RuntimeError("FFmpeg failed while rendering video")
    if not out.exists() or out.stat().st_size==0: raise RuntimeError("Video output was not created")
    return str(out)

def text_to_video(text, output="outputs/text.mp4", duration=5, size="9:16", language="en"):
    return _render_frames(text,output,duration,size)

def image_to_video(image, output="outputs/image.mp4", duration=5, size="9:16"):
    return _render_frames(Path(image).stem.replace("_"," "),output,duration,size,image=image)

def script_to_reel(script, output="outputs/reel.mp4", size="9:16", language="bn"):
    p=Path(script)
    try:
        is_file=p.is_file() and len(script)<240
    except OSError:
        is_file=False
    content=p.read_text(encoding="utf-8") if is_file else script
    duration=max(8,min(60,len(content.split())//2+5))
    return _render_frames(content,output,duration,size)

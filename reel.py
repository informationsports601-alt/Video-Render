#!/usr/bin/env python3
"""Stock-first vertical reel renderer with animated-graphics fallback."""
import argparse, asyncio, json, math, os, random, shutil, subprocess, sys, tempfile, textwrap
from pathlib import Path
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
W, H, FPS = 1080, 1920, 30
BG = (7, 15, 34)
BENGALI_FONT_CANDIDATES = [
 "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
 "/usr/share/fonts/truetype/noto/NotoSansBengaliUI-Regular.ttf",
]
LATIN_FONT_CANDIDATES = [
 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_CANDIDATES = BENGALI_FONT_CANDIDATES + LATIN_FONT_CANDIDATES

def require_bengali_font():
    for candidate in BENGALI_FONT_CANDIDATES:
        if Path(candidate).exists():
            try:
                ImageFont.truetype(candidate, 24)
                print(f"Bangla font OK: {candidate}")
                return candidate
            except Exception:
                pass
    raise RuntimeError("No Bangla-capable font found. Install fonts-noto-core (Noto Sans Bengali).")

def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode: raise RuntimeError(p.stderr[-2500:])
    return p

def require_latin_font():
    for candidate in LATIN_FONT_CANDIDATES:
        if Path(candidate).exists():
            try:
                ImageFont.truetype(candidate, 24)
                print(f"Latin font OK: {candidate}")
                return candidate
            except Exception:
                pass
    raise RuntimeError("No Latin font found. Install fonts-dejavu-core.")

def font(size, bold=False, language="bn"):
    candidates = list(BENGALI_FONT_CANDIDATES if language == "bn" else LATIN_FONT_CANDIDATES)
    if bold:
        candidates = [p.replace("Regular", "Bold") for p in candidates] + candidates
    for p in candidates:
        if Path(p).exists():
            try: return ImageFont.truetype(p, size)
            except Exception: pass
    return ImageFont.load_default()

def load_config(path):
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg.setdefault("width",1080); cfg.setdefault("height",1920); cfg.setdefault("fps",30)
    cfg.setdefault("duration",20); cfg.setdefault("language","bn")
    cfg.setdefault("scenes",[]); cfg.setdefault("stock_queries",[])
    return cfg

def _download_stock(url, dest):
    """Download a remote stock clip to a local MP4 file."""
    if not url:
        return None
    try:
        with requests.get(url, stream=True, timeout=(15, 90), headers={"User-Agent":"Video-Render/1.0"}) as response:
            response.raise_for_status()
            with open(dest, "wb") as handle:
                for chunk in response.iter_content(chunk_size=1024*1024):
                    if chunk:
                        handle.write(chunk)
        if Path(dest).exists() and Path(dest).stat().st_size > 100_000:
            return Path(dest)
    except Exception as exc:
        print(f"Stock download failed: {exc}")
    try: Path(dest).unlink(missing_ok=True)
    except Exception: pass
    return None


def _coverr_items(payload):
    """Normalize the Coverr API's paginated response shapes."""
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for key in ("hits", "videos", "data", "results"):
        value = payload.get(key)
        if isinstance(value, list):
            return value
    return []


def stock_search(query, cfg, work, source="coverr"):
    """Search and download one licensed stock clip from Coverr or Pixabay."""
    if source == "coverr":
        api_key = os.getenv("COVERR_API_KEY", "").strip()
        if not api_key:
            return None
        try:
            response = requests.get(
                "https://api.coverr.co/videos",
                params={"query": query, "filter": "is_vertical:true,is_premium:false",
                        "urls": "true", "page_size": 12, "sort": "popular"},
                headers={"x-api-key": api_key, "Accept": "application/json"},
                timeout=25,
            )
            response.raise_for_status()
            items = _coverr_items(response.json())
            # If vertical-only search has no matches, retry without orientation filter.
            if not items:
                response = requests.get(
                    "https://api.coverr.co/videos",
                    params={"query": query, "filter": "is_premium:false",
                            "urls": "true", "page_size": 12, "sort": "popular"},
                    headers={"x-api-key": api_key, "Accept": "application/json"},
                    timeout=25,
                )
                response.raise_for_status()
                items = _coverr_items(response.json())
            random.shuffle(items)
            for item in items:
                urls = item.get("urls") or {}
                url = (urls.get("mp4_download") or urls.get("mp4") or
                       item.get("mp4_download") or item.get("download_url"))
                if not url:
                    continue
                dest = work / f"coverr_{item.get('id','clip')}_{random.randrange(1_000_000)}.mp4"
                downloaded = _download_stock(url, dest)
                if downloaded:
                    print(f"Coverr clip: {item.get('title') or query}")
                    return downloaded
        except Exception as exc:
            print(f"Coverr search failed for '{query}': {exc}")
        return None

    if source == "pixabay":
        api_key = os.getenv("PIXABAY_API_KEY", "").strip()
        if not api_key:
            return None
        try:
            response = requests.get(
                "https://pixabay.com/api/videos/",
                params={"key": api_key, "q": query, "per_page": 12, "safesearch": "true"},
                timeout=25,
            )
            response.raise_for_status()
            items = response.json().get("hits", [])
            random.shuffle(items)
            for item in items:
                variants = item.get("videos") or {}
                variant = variants.get("large") or variants.get("medium") or variants.get("small") or {}
                url = variant.get("url")
                if not url:
                    continue
                dest = work / f"pixabay_{item.get('id','clip')}_{random.randrange(1_000_000)}.mp4"
                downloaded = _download_stock(url, dest)
                if downloaded:
                    print(f"Pixabay clip: {item.get('tags') or query}")
                    return downloaded
        except Exception as exc:
            print(f"Pixabay search failed for '{query}': {exc}")
    return None


def fetch_stock(cfg, work):
    """Coverr first, Pixabay second, then optional local licensed footage."""
    clips = []
    local_dir = Path(cfg.get("local_stock_dir", ROOT / "assets" / "stock"))
    if local_dir.exists():
        clips.extend(sorted(p for p in local_dir.iterdir() if p.suffix.lower() in (".mp4", ".mov", ".m4v")))
    queries = cfg.get("stock_queries") or [s.get("stock_query") for s in cfg.get("scenes", []) if s.get("stock_query")]
    queries = [str(q).strip() for q in queries if str(q).strip()]
    for query in queries:
        clip = stock_search(query, cfg, work, "coverr")
        if clip is None:
            clip = stock_search(query, cfg, work, "pixabay")
        if clip is not None:
            clips.append(clip)
    return clips

def probe_duration(path):
    try:
        out=run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(path)]).stdout.strip()
        return max(0.1,float(out))
    except Exception: return 5.0

def prepare_stock(clips, cfg, work):
    prepared=[]
    w,h=cfg["width"],cfg["height"]
    for i,clip in enumerate(clips):
        dest=work/f"clip_{i:03}.mp4"
        overlap=float(cfg.get("transitions",{}).get("duration",0.35))
        clip_duration=max(2.0,(float(cfg["duration"])+overlap*(len(clips)-1))/max(1,len(clips)))
        try:
            run(["ffmpeg","-y","-loglevel","error","-stream_loop","-1","-i",str(clip),"-t",str(clip_duration),
                 "-vf",f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={cfg['fps']},setsar=1",
                 "-an","-c:v","libx264","-preset","veryfast","-crf","22","-pix_fmt","yuv420p",str(dest)])
            prepared.append(dest)
        except Exception as e: print("Clip skipped:",clip,e)
    return prepared

def _rgb(value, fallback):
    """Accept #RRGGBB, [r,g,b], or an RGB tuple."""
    if isinstance(value, str):
        raw=value.strip().lstrip("#")
        if len(raw)==6:
            try: return tuple(int(raw[i:i+2],16) for i in (0,2,4))
            except ValueError: pass
    if isinstance(value, (list,tuple)) and len(value)==3:
        try: return tuple(max(0,min(255,int(v))) for v in value)
        except (TypeError,ValueError): pass
    return fallback

def resolve_palette(value):
    """Palettes are data-driven: users can supply arbitrary colours, not just named presets."""
    presets = {
        "ocean": ((7,15,34),(28,82,116),(100,210,220)),
        "sunset": ((42,15,54),(178,65,82),(255,176,105)),
        "emerald": ((4,35,35),(12,112,91),(142,218,164)),
        "sand": ((48,35,24),(150,103,62),(242,202,139)),
        "violet": ((24,16,55),(93,57,145),(194,145,235)),
        "mono": ((12,15,22),(62,69,78),(180,190,200))
    }
    if isinstance(value, dict):
        return (_rgb(value.get("top"),(7,15,34)), _rgb(value.get("bottom"),(28,82,116)), _rgb(value.get("glow"),(100,210,220)))
    if isinstance(value, (list,tuple)) and len(value)>=2:
        return (_rgb(value[0],(7,15,34)), _rgb(value[1],(28,82,116)), _rgb(value[2] if len(value)>2 else value[1],(100,210,220)))
    if isinstance(value,str) and value.startswith("#"):
        c=_rgb(value,(7,15,34)); return (tuple(int(v*.28) for v in c),c,tuple(min(255,int(v*1.25+30)) for v in c))
    return presets.get(str(value),presets["ocean"])

def resolve_texture(value, cfg=None):
    """Any mix of procedural layers is allowed; tune density, scale, speed and opacity in JSON."""
    cfg=cfg or {}
    if isinstance(value, dict):
        layers=value.get("layers",["grain"])
        return list(layers), value
    if isinstance(value,(list,tuple)):
        return list(value), {}
    if isinstance(value,str):
        return [x.strip() for x in value.replace("+",",").split(",") if x.strip()], {}
    return ["grain"], {}

def gradient_frame(t, w, h, seed=1, palette="ocean", texture="grain"):
    topc, botc, glowc = resolve_palette(palette)
    texture_layers, texture_cfg = resolve_texture(texture)
    y,x=np.mgrid[0:h,0:w].astype(np.float32)
    p=(y/h)[...,None]
    top=np.array(topc,np.float32); bot=np.array(botc,np.float32)
    a=top*(1-p)+bot*p
    for i in range(4):
        cx=w*(.18+.22*i)+math.sin(t*.55+i)*w*.12
        cy=h*(.18+.19*i)+math.cos(t*.4+i)*h*.1
        r=(x-cx)**2+(y-cy)**2
        glow=np.exp(-r/(2*(w*.34)**2))[...,None]
        a += glow*np.array(glowc,np.float32)*.28
    a=np.clip(a,0,255).astype(np.uint8)
    im=Image.fromarray(a,"RGB").convert("RGBA")
    d=ImageDraw.Draw(im,"RGBA")
    density=max(0,int(texture_cfg.get("density",34)))
    opacity=max(0,min(255,int(texture_cfg.get("opacity",65))))
    speed=float(texture_cfg.get("speed",1.0))
    scale=max(.05,float(texture_cfg.get("scale",1.0)))
    rng=np.random.default_rng(int(t*FPS)+seed)
    for layer in texture_layers:
        layer=str(layer).lower()
        if layer in ("grain","noise"):
            noise=rng.normal(0,float(texture_cfg.get("grain_amount",2.8)),(h,w,1)).astype(np.float32)
            arr=np.clip(np.asarray(im.convert("RGB"),dtype=np.float32)+noise,0,255).astype(np.uint8)
            im=Image.fromarray(arr,"RGB").convert("RGBA"); d=ImageDraw.Draw(im,"RGBA")
        elif layer in ("grid","mesh"):
            step=max(8,int(texture_cfg.get("grid_spacing",max(48,w//12))))
            alpha=max(0,min(255,int(texture_cfg.get("line_opacity",18))))
            for xx in range(0,w,step): d.line((xx,0,xx,h),fill=(*glowc,alpha),width=max(1,int(scale)))
            for yy in range(0,h,step): d.line((0,yy,w,yy),fill=(*glowc,alpha),width=max(1,int(scale)))
        elif layer in ("scanlines","lines"):
            step=max(2,int(texture_cfg.get("line_spacing",6)))
            for yy in range(0,h,step): d.line((0,yy,w,yy),fill=(0,0,0,max(0,min(255,int(texture_cfg.get("line_opacity",22))))),width=1)
        elif layer in ("bokeh","particles","dots","stars"):
            for i in range(density):
                px=(i*173+int(t*speed*(24+i%5)*3))%w
                py=(i*311-int(t*speed*(30+i%7)*2))%h
                rr=max(1,int((2+i%5)*scale))
                d.ellipse((px-rr,py-rr,px+rr,py+rr),fill=(*glowc,opacity))
        elif layer in ("rings","ripples"):
            for i in range(max(1,int(texture_cfg.get("ring_count",3)))):
                r=int((t*float(texture_cfg.get("ring_speed",70))*speed+i*170*scale)%(w*.8))
                d.ellipse((w/2-r,h*.48-r,w/2+r,h*.48+r),outline=(*glowc,max(0,min(255,int(texture_cfg.get("ring_opacity",35))))),width=max(1,int(scale*2)))
        elif layer in ("wave","waves"):
            import math as _math
            points=[(x,int(h*.5+_math.sin(x/max(1,w)*_math.pi*texture_cfg.get("wave_count",5)+t*speed)*h*.08)) for x in range(0,w,8)]
            if len(points)>1: d.line(points,fill=(*glowc,opacity),width=max(1,int(scale*2)))
        elif layer in ("vignette",):
            shade=Image.new("RGBA",(w,h),(0,0,0,0)); sd=ImageDraw.Draw(shade)
            for k in range(12,0,-1):
                pad=int(k*min(w,h)*.025); sd.rectangle((pad,pad,w-pad,h-pad),outline=(0,0,0,int(texture_cfg.get("vignette_opacity",8))),width=max(1,pad//3))
            im=Image.alpha_composite(im,shade); d=ImageDraw.Draw(im,"RGBA")
        elif layer in ("glow","aurora"):
            for i in range(max(1,int(texture_cfg.get("glow_count",4)))):
                cx=int(w*(.15+.2*i)+math.sin(t*speed+i)*w*.1); cy=int(h*(.2+.18*i))
                rr=int(w*float(texture_cfg.get("glow_scale",.18))*scale)
                d.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),fill=(*glowc,max(0,min(255,int(texture_cfg.get("glow_opacity",12))))))
    return im

def text_layer(scene, t, cfg):
    w,h=cfg["width"],cfg["height"]
    im=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    lang=cfg.get("language","both")
    lines=[]
    if lang in ("bn","both") and scene.get("bn"): lines.append((scene["bn"],"bn"))
    if lang in ("en","both") and scene.get("en"): lines.append((scene["en"],"en"))
    anim_cfg=scene.get("animation","fade")
    anim=(anim_cfg.get("type","custom") if isinstance(anim_cfg,dict) else (anim_cfg[0] if isinstance(anim_cfg,list) and anim_cfg else anim_cfg))
    if not isinstance(anim,str): anim="fade"
    custom_anim=anim_cfg if isinstance(anim_cfg,dict) else {}
    start=float(scene.get("start",0)); dur=max(.1,float(scene.get("end",start+3))-start)
    anim_duration=max(.05,float(custom_anim.get("duration",min(.7,dur*.35))))
    delay=max(0.0,float(custom_anim.get("delay",0)))
    p=max(0,min(1,(t-start-delay)/anim_duration))
    ease=1-(1-p)**3
    exit_duration=max(.05,float(custom_anim.get("exit_duration",.38)))
    fade_out=max(0.0,min(1.0,(float(scene.get("end",start+3))-t)/exit_duration))
    alpha=int(255*min(1,p*3)*fade_out)
    if anim=="fade" or custom_anim.get("entrance")=="fade": alpha=int(255*p*fade_out)
    elif custom_anim: alpha=int(255*(p if custom_anim.get("entrance","fade")=="fade" else 1)*fade_out)
    elif anim in ("slide","pop","bounce","wipe","typewriter","zoom","glitch"): pass
    style=scene.get("style","modern")
    palettes={"ocean":(100,225,235),"sunset":(255,190,112),"emerald":(144,235,174),"sand":(255,218,157),"violet":(207,170,255),"mono":(235,240,245)}
    palette_value=scene.get("palette",cfg.get("palette","ocean"))
    if isinstance(palette_value,str) and palette_value in palettes: accent_rgb=palettes[palette_value]
    else: accent_rgb=resolve_palette(palette_value)[2]
    color=(255,255,255,alpha); accent=(*accent_rgb,alpha)
    sizes={"hero":78,"modern":62,"minimal":54,"bold":72}
    entrance=custom_anim.get("entrance","slide-up" if anim=="slide" else anim)
    size=int(sizes.get(style,62)*(.72+.28*ease)) if anim in ("pop","zoom") or entrance in ("pop","zoom") else sizes.get(style,62)
    distance=float(custom_anim.get("distance",150))
    y0=int(h*.43 + (1-ease)*distance) if entrance in ("slide","slide-up","rise","drop") else int(h*.43)
    if entrance=="drop": y0=int(h*.43-(1-ease)*distance)
    if anim=="zoom" or entrance=="zoom": y0 += int((1-ease)*float(custom_anim.get("zoom_distance",70)))
    if anim=="bounce": y0=int(h*.43-(1-ease)*math.sin(ease*math.pi)*130)
    line_gap=int(size*1.45)
    y=y0-(len(lines)-1)*line_gap//2
    for idx,(s,kind) in enumerate(lines):
        f=font(size,style in ("hero","bold"),kind)
        maxw=w*.88
        wrapped=[]
        for para in s.split("\n"):
            words=para.split(" "); cur=""
            for word in words:
                test=(cur+" "+word).strip()
                if d.textbbox((0,0),test,font=f)[2] <= maxw: cur=test
                elif cur: wrapped.append(cur); cur=word
                else: wrapped.append(word); cur=""
            if cur: wrapped.append(cur)
        for line in wrapped:
            shown=line
            if anim=="typewriter":
                count=max(0,min(len(line),int(len(line)*p))); shown=line[:count]
            box=d.textbbox((0,0),shown,font=f,stroke_width=3)
            tw=box[2]-box[0]; x=(w-tw)//2
            if anim=="slide" or entrance in ("slide-left","slide-right"): x += int((1-ease)*w*.3)*(1 if entrance!="slide-left" else -1)
            if anim=="glitch" and p < .9: x += int(math.sin(t*75+idx)*12*(1-p))
            if anim=="wipe":
                # Clip reveal grows from the center.
                pass
            fill=accent if (idx==0 and len(lines)>1) else color
            d.text((x,y),shown,font=f,fill=fill,stroke_width=3,stroke_fill=(0,0,0,int(alpha*.72)))
            y += int(size*1.2)
        y += int(size*.2)
    if anim=="wipe":
        mask=Image.new("L",(w,h),0); md=ImageDraw.Draw(mask)
        md.rectangle((0,0,int(w*p),h),fill=255); im.putalpha(ImageChops.multiply(im.getchannel("A"),mask))
    return im

def voice_segments(scene,cfg):
    """Return language-specific narration so each language uses a suitable neural voice."""
    lang=cfg.get("language","both")
    segments=[]
    if lang in ("bn","both"):
        value=scene.get("voice_bn") or scene.get("bn","")
        if value: segments.append(("bn",value))
    if lang in ("en","both"):
        value=scene.get("voice_en") or scene.get("en","")
        if value: segments.append(("en",value))
    return segments

async def edge_voice(text,path,voice,rate,volume):
    import edge_tts
    await edge_tts.Communicate(text,voice,rate=rate,volume=volume).save(str(path))

def make_voice(cfg,work):
    vcfg=cfg.get("voice",{})
    if not vcfg.get("enabled",True):
        print("Voiceover disabled in config.")
        return None
    chunks=[]
    # Female neural voices only, as requested.
    voices_by_lang={
        "bn":["bn-BD-NabanitaNeural"],
        "en":["en-US-JennyNeural"]
    }
    voice_map=vcfg.get("voices", {})
    for i,scene in enumerate(cfg["scenes"]):
        offset=float(scene.get("start",0))
        for lang,text in voice_segments(scene,cfg):
            dest=work/f"voice_{i}_{lang}.mp3"
            configured=voice_map.get(lang)
            candidates=([configured] if configured else []) + voices_by_lang[lang]
            generated=False
            for voice_name in dict.fromkeys(candidates):
                try:
                    asyncio.run(edge_voice(text,dest,voice_name,vcfg.get("rate","+0%"),vcfg.get("volume","+0%")))
                    if dest.exists() and dest.stat().st_size>1000 and probe_duration(dest)>0.15:
                        generated=True
                        print(f"Voiceover OK: scene {i+1}, {lang}, {voice_name}")
                        break
                except Exception as e:
                    print(f"Edge TTS failed ({voice_name}): {e}")
            if not generated:
                engine=shutil.which("espeak-ng") or shutil.which("espeak")
                if engine:
                    wav=work/f"voice_{i}_{lang}.wav"
                    p=subprocess.run([engine,"-v",lang,"-s","145","-w",str(wav),text],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True)
                    if p.returncode==0 and wav.exists() and wav.stat().st_size>1000 and probe_duration(wav)>0.15:
                        dest=wav
                        generated=True
                        print(f"Voiceover fallback OK: scene {i+1}, {lang}, eSpeak")
                    else:
                        print(f"eSpeak {lang} voice unavailable: {(p.stderr or '')[-400:]}")
                else:
                    print(f"No local speech engine for {lang}.")
            if generated:
                chunks.append((offset,dest))
                # Bilingual lines are spoken sequentially, not simultaneously.
                offset += probe_duration(dest)+float(vcfg.get("language_gap",0.18))
    if not chunks:
        print("WARNING: No voiceover audio was generated. Rendering continues without narration.")
        return None
    inputs=[]
    filters=[]
    for i,(start,path) in enumerate(chunks):
        inputs += ["-i",str(path)]
        delay=max(0,int(start*1000))
        filters.append(f"[{i}:a]adelay={delay}|{delay},aresample=44100,volume=1.0[v{i}]")
    mix=";".join(filters)+";"+"".join(f"[v{i}]" for i in range(len(chunks)))+f"amix=inputs={len(chunks)}:normalize=0:dropout_transition=0,alimiter=limit=0.95[v]"
    out=work/"voice_mix.wav"
    run(["ffmpeg","-y","-loglevel","error",*inputs,"-filter_complex",mix,"-map","[v]","-t",str(cfg["duration"]),"-ar","44100",str(out)])
    if not out.exists() or out.stat().st_size<1000 or probe_duration(out)<=0.15:
        print("WARNING: Voiceover mix is invalid; narration will be omitted.")
        return None
    print(f"Voiceover mix ready: {len(chunks)} narration segment(s).")
    return out

def make_music(cfg,work):
    if not cfg.get("music",{}).get("enabled",True): return None
    sr=44100; n=int(sr*cfg["duration"]); t=np.arange(n)/sr
    style=cfg.get("music",{}).get("style","cinematic")
    freqs=[110,164.81,220] if style=="cinematic" else [130.81,196,261.63]
    music=sum(np.sin(2*np.pi*f*t) for f in freqs)/len(freqs)
    pulse=(.72+.28*np.sin(2*np.pi*.5*t)) if style!="ambient" else np.ones(n)
    music=music*pulse*.15
    # soft percussion pulse
    for sec in np.arange(0,cfg["duration"],.5):
        i=int(sec*sr); m=min(int(.12*sr),n-i)
        if m>0: music[i:i+m] += .12*np.sin(2*np.pi*np.linspace(70,25,m))*np.exp(-np.linspace(0,7,m))
    path=work/"music.wav"
    pcm=(np.clip(music,-.95,.95)*32767).astype(np.int16)
    import wave
    with wave.open(str(path),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes(pcm.tobytes())
    return path

def make_sfx(cfg,work):
    if not cfg.get("sfx",{}).get("enabled",True): return None
    sr=44100; n=int(sr*cfg["duration"]); audio=np.zeros(n,np.float32); rng=np.random.default_rng(22)
    for scene in cfg["scenes"]:
        typ=scene.get("sfx","whoosh"); start=float(scene.get("start",0)); i=int(start*sr)
        length=min(int(.55*sr),n-i)
        if length<=0: continue
        t=np.arange(length)/sr
        if typ=="hit": sig=np.sin(2*np.pi*(90-55*t)*t)*np.exp(-t*10)
        else: sig=rng.normal(0,1,length)*np.sin(np.pi*np.arange(length)/length)**2
        audio[i:i+length] += sig.astype(np.float32)*(.34 if typ=="hit" else .12)
    path=work/"sfx.wav"
    import wave
    pcm=(np.clip(audio,-1,1)*32767).astype(np.int16)
    with wave.open(str(path),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes(pcm.tobytes())
    return path

def render_graphics(cfg,work,out):
    w,h,fps=cfg["width"],cfg["height"],cfg["fps"]
    raw=work/"graphics.rgb"
    with raw.open("wb") as f:
        for frame in range(int(cfg["duration"]*fps)):
            t=frame/fps; im=gradient_frame(t,w,h,palette=cfg.get("palette","ocean"),texture=cfg.get("texture","grain"))
            for s in cfg["scenes"]:
                if float(s.get("start",0)) <= t < float(s.get("end",0)):
                    overlay=text_layer(s,t,cfg); im.alpha_composite(overlay); break
            f.write(im.convert("RGB").tobytes())
    run(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(fps),"-i",str(raw),"-an","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",str(out)])

def render_stock(clips,cfg,work,out):
    # Join prepared segments with short crossfades instead of hard cuts.
    if not clips: return False
    inputs=[]
    for p in clips: inputs += ["-i",str(p)]
    w,h=cfg["width"],cfg["height"]
    overlap=min(0.6,max(0.15,float(cfg.get("transitions",{}).get("duration",0.35))))
    count=len(clips)
    segment=(float(cfg["duration"])+overlap*(count-1))/count
    filt=[]
    for i in range(count):
        filt.append(f"[{i}:v]trim=duration={segment:.4f},setpts=PTS-STARTPTS,scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={cfg['fps']},format=yuv420p[v{i}]")
    current="v0"
    for i in range(1,count):
        label=f"x{i}"
        offset=segment*i-overlap*i
        filt.append(f"[{current}][v{i}]xfade=transition=fade:duration={overlap:.3f}:offset={offset:.4f}[{label}]")
        current=label
    filt.append(f"[{current}]trim=duration={cfg['duration']},setpts=PTS-STARTPTS[v]")
    try:
        run(["ffmpeg","-y","-loglevel","error",*inputs,"-filter_complex",";".join(filt),"-map","[v]","-an","-t",str(cfg["duration"]),"-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p",str(out)])
        return True
    except Exception as e: print("Stock composition failed; graphics fallback:",e); return False

def overlay_text(video,cfg,work,out):
    # Per frame: palette/texture tint over stock footage, then animated text on top.
    w,h,fps=cfg["width"],cfg["height"],cfg["fps"]
    tint_alpha=int(255*float(cfg.get("style_opacity",0.35)))
    raw=work/"overlay.rgba"
    with raw.open("wb") as f:
        for frame in range(int(cfg["duration"]*fps)):
            t=frame/fps
            layer=gradient_frame(t,w,h,palette=cfg.get("palette","ocean"),texture=cfg.get("texture","grain")).convert("RGBA")
            layer.putalpha(tint_alpha)
            for s in cfg["scenes"]:
                if float(s.get("start",0)) <= t < float(s.get("end",0)):
                    layer.alpha_composite(text_layer(s,t,cfg))
                    break
            f.write(layer.tobytes())
    run(["ffmpeg","-y","-loglevel","error","-i",str(video),"-f","rawvideo","-pix_fmt","rgba","-s",f"{w}x{h}","-r",str(fps),"-i",str(raw),"-filter_complex","[0:v][1:v]overlay=0:0:shortest=1[v]","-map","[v]","-an","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",str(out)])


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--config",default="example.json")
    args=ap.parse_args()
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"): raise SystemExit("Install FFmpeg and ffprobe first.")
    cfg=load_config(args.config); OUT.mkdir(exist_ok=True)
    if cfg.get("language", "bn") in ("bn", "both"):
        require_bengali_font()
    elif cfg.get("language") == "en":
        require_latin_font()
    with tempfile.TemporaryDirectory(prefix="reel_") as td:
        work=Path(td)
        print("Searching stock footage (Coverr -> Pixabay -> local clips -> generated graphics)...")
        stock=prepare_stock(fetch_stock(cfg,work),cfg,work)
        base=work/"base.mp4"
        if stock and render_stock(stock,cfg,work,base):
            print(f"Using {len(stock)} stock clip(s).")
            overlay=work/"overlayed.mp4"; overlay_text(base,cfg,work,overlay); base=overlay
        else:
            print("No usable stock footage. Rendering animated motion graphics fallback.")
            render_graphics(cfg,work,base)
        voice=make_voice(cfg,work); music=make_music(cfg,work); sfx=make_sfx(cfg,work)
        inputs=["-i",str(base)]; filters=[]; labels=[]
        music_input=None
        for name,path,vol in [("voice",voice,1.0),("music",music,cfg.get("music",{}).get("volume",.18)),("sfx",sfx,cfg.get("sfx",{}).get("volume",.55))]:
            if path:
                idx=len(inputs)//2; inputs += ["-i",str(path)]
                if name=="music":
                    filters.append(f"[{idx}:a]volume={vol}[music_src]")
                    music_input=idx
                else:
                    filters.append(f"[{idx}:a]volume={vol}[{name}]")
                    labels.append(f"[{name}]")
        if music_input is not None:
            if voice is not None:
                # FFmpeg filter labels are single-consumer; split narration for
                # both the sidechain detector and the final audible mix.
                filters.append("[voice]asplit=2[voice_key][voice_mix]")
                filters.append("[music_src][voice_key]sidechaincompress=threshold=0.025:ratio=8:attack=20:release=350:makeup=1[music_ducked]")
                labels = ["[voice_mix]" if label == "[voice]" else label for label in labels]
                labels.append("[music_ducked]")
            else:
                filters.append("[music_src]anull[music]")
                labels.append("[music]")
        if labels:
            fc=";".join(filters)+f";{''.join(labels)}amix=inputs={len(labels)}:duration=longest:dropout_transition=1:normalize=0,alimiter=limit=0.95[a]"
            cmd=["ffmpeg","-y","-loglevel","error",*inputs,"-filter_complex",fc,"-map","0:v","-map","[a]","-t",str(cfg["duration"]),"-c:v","copy","-c:a","aac","-b:a","192k","-shortest",str(cfg["output"])]
        else:
            cmd=["ffmpeg","-y","-loglevel","error","-i",str(base),"-t",str(cfg["duration"]),"-c:v","copy","-an",str(cfg["output"])]
        Path(cfg["output"]).parent.mkdir(parents=True,exist_ok=True); run(cmd)
        print("DONE:",cfg["output"])

if __name__=="__main__":
    try: main()
    except Exception as e:
        print("RENDER FAILED:",e,file=sys.stderr); raise

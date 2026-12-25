"""One-command script -> animated MP4 with optional Bangla/English voiceover."""
import argparse, subprocess
from pathlib import Path
from generator import script_to_reel
from tts import generate_voiceover

def build(script, output, language="bn", voiceover=True, aspect="9:16"):
    out=Path(output); out.parent.mkdir(parents=True,exist_ok=True)
    video=script_to_reel(script,str(out),aspect,language)
    if voiceover:
        audio=out.with_suffix(".voice.mp3")
        try:
            generate_voiceover(script,str(audio),language)
            mux=out.with_name(out.stem+"_final"+out.suffix)
            subprocess.run(["ffmpeg","-y","-loglevel","error","-i",video,"-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k","-shortest",str(mux)],check=True)
            return str(mux)
        except Exception as exc:
            print(f"Voiceover skipped: {exc}")
    return video

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--script",required=True,help="Text or path to UTF-8 script")
    ap.add_argument("--output",default="outputs/animated_reel.mp4")
    ap.add_argument("--language",choices=["bn","en"],default="bn")
    ap.add_argument("--no-voice",action="store_true")
    ap.add_argument("--size",choices=["9:16","16:9","1:1"],default="9:16")
    a=ap.parse_args()
    print(build(a.script,a.output,a.language,not a.no_voice,a.size))

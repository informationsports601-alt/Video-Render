"""FFmpeg-based editing helpers used by the Video-Render CLI."""
from pathlib import Path
import subprocess

class VideoEditor:
    def __init__(self, source):
        self.source=str(source)
        if not Path(self.source).exists(): raise FileNotFoundError(self.source)
        self.start=0.0; self.end=None; self.music=None; self.subtitle=None; self.logo=None
    def trim(self,start=0,end=None):
        self.start=max(0,float(start)); self.end=None if end is None else float(end); return self
    def add_music(self,path):
        if not Path(path).exists(): raise FileNotFoundError(path)
        self.music=str(path); return self
    def add_subtitle(self,path):
        if not Path(path).exists(): raise FileNotFoundError(path)
        self.subtitle=str(path); return self
    def add_logo(self,path):
        if not Path(path).exists(): raise FileNotFoundError(path)
        self.logo=str(path); return self
    def export(self,output="outputs/final.mp4",size="9:16"):
        Path(output).parent.mkdir(parents=True,exist_ok=True)
        cmd=["ffmpeg","-y","-ss",str(self.start),"-i",self.source]
        if self.music: cmd += ["-stream_loop","-1","-i",self.music]
        vf=[]
        if size=="9:16": vf.append("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920")
        elif size=="16:9": vf.append("scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080")
        elif size=="1:1": vf.append("scale=1080:1080:force_original_aspect_ratio=increase,crop=1080:1080")
        if self.subtitle: vf.append("subtitles="+self.subtitle.replace("\\","/").replace(":","\\:"))
        if vf: cmd += ["-vf",",".join(vf)]
        if self.end is not None: cmd += ["-t",str(max(.1,self.end-self.start))]
        if self.music: cmd += ["-map","0:v:0","-map","1:a:0","-shortest","-c:a","aac","-b:a","192k"]
        cmd += ["-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p",str(output)]
        subprocess.run(cmd,check=True)
        if not Path(output).exists() or Path(output).stat().st_size==0: raise RuntimeError("Export failed")
        return str(output)

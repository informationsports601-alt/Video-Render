"""FFmpeg editor with speech-led mix, subtitles, logo and 1080p/4K export."""
from pathlib import Path
import subprocess


class VideoEditor:
    def __init__(self, source):
        self.source = str(source)
        if not Path(self.source).exists():
            raise FileNotFoundError(self.source)
        self.start = 0.0
        self.end = None
        self.music = None
        self.voiceover = None
        self.subtitle = None
        self.logo = None

    def trim(self, start=0, end=None):
        self.start = max(0.0, float(start))
        self.end = None if end is None else float(end)
        return self

    def add_music(self, path):
        if not Path(path).exists():
            raise FileNotFoundError(path)
        self.music = str(path)
        return self

    def add_voiceover(self, path):
        if not Path(path).exists():
            raise FileNotFoundError(path)
        self.voiceover = str(path)
        return self

    def add_subtitle(self, path):
        if not Path(path).exists():
            raise FileNotFoundError(path)
        self.subtitle = str(path)
        return self

    def add_logo(self, path):
        if not Path(path).exists():
            raise FileNotFoundError(path)
        self.logo = str(path)
        return self

    def export(self, output="outputs/final.mp4", size="9:16", resolution="1080p"):
        target = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}
        if size not in target:
            raise ValueError("size must be 9:16, 16:9 or 1:1")
        w, h = target[size]
        if resolution == "4k":
            w, h = w * 2, h * 2
        elif resolution != "1080p":
            raise ValueError("resolution must be 1080p or 4k")
        Path(output).parent.mkdir(parents=True, exist_ok=True)

        cmd = ["ffmpeg", "-y", "-ss", str(self.start), "-i", self.source]
        next_input = 1
        music_idx = voice_idx = logo_idx = None
        if self.music:
            cmd += ["-stream_loop", "-1", "-i", self.music]
            music_idx = next_input
            next_input += 1
        if self.voiceover:
            cmd += ["-i", self.voiceover]
            voice_idx = next_input
            next_input += 1
        if self.logo:
            cmd += ["-i", self.logo]
            logo_idx = next_input
            next_input += 1

        filters = [f"scale={w}:{h}:force_original_aspect_ratio=increase",
                   f"crop={w}:{h}", "setsar=1"]
        if self.subtitle:
            subtitle_file = Path(self.subtitle).resolve()
            if subtitle_file.is_file() and subtitle_file.stat().st_size > 0:
                sub = str(subtitle_file).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
                style = "FontName=Noto Sans Bengali\\,FontSize=24\\,PrimaryColour=&H00FFFFFF\\,OutlineColour=&H80000000\\,BorderStyle=1\\,Outline=3\\,Shadow=1\\,Alignment=2\\,MarginV=150"
                filters.append("subtitles=filename='" + sub + "':charenc=UTF-8:force_style='" + style + "'")
            else:
                print(f"Subtitle file missing or empty; exporting without captions: {subtitle_file}")
        graph = ["[0:v]" + ",".join(filters) + "[vbase]"]
        video_out = "[vbase]"
        if logo_idx is not None:
            graph.append(f"[{logo_idx}:v]scale={int(w*.18)}:-1[logo]")
            graph.append("[vbase][logo]overlay=W-w-(W*0.05):H-h-(H*0.04)[vout]")
            video_out = "[vout]"

        audio_out = None
        if voice_idx is not None and music_idx is not None:
            graph.append(f"[{voice_idx}:a]aresample=48000,volume=1.0[voice]")
            graph.append(f"[{music_idx}:a]aresample=48000,volume=0.22[music]")
            graph.append("[music][voice]sidechaincompress=threshold=0.025:ratio=8:attack=20:release=450[ducked]")
            graph.append("[voice][ducked]amix=inputs=2:duration=first:dropout_transition=2[aout]")
            audio_out = "[aout]"
        elif voice_idx is not None:
            graph.append(f"[{voice_idx}:a]aresample=48000[voice]")
            audio_out = "[voice]"
        elif music_idx is not None:
            graph.append(f"[{music_idx}:a]aresample=48000,volume=0.20[music]")
            audio_out = "[music]"

        if self.end is not None:
            cmd += ["-t", str(max(0.1, self.end - self.start))]
        cmd += ["-filter_complex", ";".join(graph), "-map", video_out]
        if audio_out:
            cmd += ["-map", audio_out]
        else:
            cmd += ["-map", "0:a?"]
        cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "19",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
        if audio_out:
            cmd += ["-c:a", "aac", "-b:a", "192k"]
        cmd.append(str(output))
        subprocess.run(cmd, check=True)
        if not Path(output).exists() or Path(output).stat().st_size == 0:
            raise RuntimeError("Export failed: output file is empty")
        return str(output)

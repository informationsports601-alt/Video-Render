import subprocess
from pathlib import Path


class VideoEditor:
    def __init__(self, input_path: str):
        self.input_path = str(input_path)
        self._filters = []
        self._audio_inputs = []
        self._subtitle = None
        self._logo = None

        if not Path(input_path).is_file():
            raise FileNotFoundError(input_path)

    def trim(self, start: float = 0, end: float | None = None):
        self._filters.append(f"trim=start={start}" + (f":end={end}" if end is not None else ""))
        self._filters.append("setpts=PTS-STARTPTS")
        return self

    def add_music(self, music_path: str, volume: float = 0.15):
        if not Path(music_path).is_file():
            raise FileNotFoundError(music_path)
        self._audio_inputs.append((str(music_path), volume))
        return self

    def add_subtitle(self, subtitle: str):
        if not Path(subtitle).is_file():
            subtitle_path = Path(".video-render-temp")
            subtitle_path.mkdir(parents=True, exist_ok=True)
            subtitle_path = subtitle_path / "generated.srt"
            subtitle_path.write_text(
                "1\n00:00:00,000 --> 00:00:15,000\n" + subtitle + "\n",
                encoding="utf-8",
            )
            subtitle = str(subtitle_path)
        self._subtitle = str(subtitle)
        return self

    def add_logo(self, logo_path: str):
        if not Path(logo_path).is_file():
            raise FileNotFoundError(logo_path)
        self._logo = str(logo_path)
        return self

    def add_transition(self, transition: str = "zoom"):
        if transition in ("zoom", "fade"):
            self._filters.append(
                "scale=1080:1920:force_original_aspect_ratio=increase,"
                "crop=1080:1920"
            )
        return self

    def export(self, output: str, size: str = "9:16"):
        dimensions = {"9:16": "1080x1920", "16:9": "1920x1080", "1:1": "1080x1080"}
        if size not in dimensions:
            raise ValueError("size must be 9:16, 16:9, or 1:1")

        width, height = dimensions[size].split("x")
        video_filters = list(self._filters)
        video_filters.append(
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height}"
        )
        if self._subtitle:
            video_filters.append(f"subtitles={self._subtitle}")

        command = ["ffmpeg", "-y", "-i", self.input_path]
        for music_path, _ in self._audio_inputs:
            command.extend(["-i", music_path])
        logo_input_index = None
        if self._logo:
            logo_input_index = len(self._audio_inputs) + 1
            command.extend(["-i", self._logo])

        filter_parts = []
        if video_filters:
            filter_parts.append(f"[0:v]{','.join(video_filters)}[v]")

        if self._audio_inputs:
            filter_parts.append(
                "[0:a]aformat=sample_fmts=fltp:channel_layouts=stereo[base]"
            )
            for index, (_, volume) in enumerate(self._audio_inputs, start=1):
                filter_parts.append(
                    f"[{index}:a]volume={volume},aformat=sample_fmts=fltp:"
                    f"channel_layouts=stereo[music{index}]"
                )
            mix_inputs = "[base]" + "".join(
                f"[music{index}]" for index in range(1, len(self._audio_inputs) + 1)
            )
            filter_parts.append(
                f"{mix_inputs}amix=inputs={len(self._audio_inputs) + 1}:duration=first[a]"
            )

        if logo_input_index is not None:
            filter_parts.append(
                f"[v][{logo_input_index}:v]overlay=W-w-30:30[vout]"
            )
            final_video = "vout"
        else:
            final_video = "v"

        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        command.extend(["-filter_complex", ";".join(filter_parts)])
        command.extend(["-map", f"[{final_video}]"])
        if self._audio_inputs:
            command.extend(["-map", "[a]"])
        else:
            command.extend(["-map", "0:a?"])
        command.extend(["-c:v", "libx264", "-c:a", "aac", "-pix_fmt", "yuv420p", str(output_path)])
        subprocess.run(command, check=True)
        return str(output_path)

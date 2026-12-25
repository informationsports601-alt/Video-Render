import argparse
from pathlib import Path

from editor import VideoEditor
from generator import image_to_video, script_to_reel, text_to_video
from tts import generate_voiceover


def main():
    parser = argparse.ArgumentParser(description="Video-Render CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    text = sub.add_parser("text")
    text.add_argument("--text", required=True)
    text.add_argument("--output", default="outputs/text.mp4")
    text.add_argument("--duration", type=int, default=5)
    text.add_argument("--size", choices=["9:16", "16:9", "1:1"], default="9:16")
    text.add_argument("--language", choices=["bn", "en"], default="en")

    image = sub.add_parser("image")
    image.add_argument("--image", required=True)
    image.add_argument("--output", default="outputs/image.mp4")
    image.add_argument("--duration", type=float, default=5)
    image.add_argument("--size", choices=["9:16", "16:9", "1:1"], default="9:16")

    script = sub.add_parser("script")
    script.add_argument("--script", required=True)
    script.add_argument("--output", default="outputs/reel.mp4")
    script.add_argument("--size", choices=["9:16", "16:9", "1:1"], default="9:16")
    script.add_argument("--language", choices=["bn", "en"], default="bn")

    voice = sub.add_parser("voiceover", help="Generate a Bangla or English MP3 voiceover")
    voice.add_argument("--text", required=True)
    voice.add_argument("--output", default="outputs/voiceover.mp3")
    voice.add_argument("--language", choices=["bn", "en"], default="bn")
    voice.add_argument("--voice")
    voice.add_argument("--rate", default="+0%")
    voice.add_argument("--volume", default="+0%")

    edit = sub.add_parser("edit")
    edit.add_argument("--input", required=True)
    edit.add_argument("--output", default="outputs/final.mp4")
    edit.add_argument("--start", type=float, default=0)
    edit.add_argument("--end", type=float)
    edit.add_argument("--music")
    edit.add_argument("--subtitle")
    edit.add_argument("--logo")
    edit.add_argument("--size", choices=["9:16", "16:9", "1:1"], default="9:16")

    args = parser.parse_args()
    Path("outputs").mkdir(exist_ok=True)

    if args.command == "text":
        print(text_to_video(args.text, args.output, args.duration, args.size, language=args.language))
    elif args.command == "image":
        print(image_to_video(args.image, args.output, args.duration, args.size))
    elif args.command == "script":
        print(script_to_reel(args.script, args.output, args.size, args.language))
    elif args.command == "voiceover":
        print(generate_voiceover(args.text, args.output, args.language, args.voice, args.rate, args.volume))
    else:
        editor = VideoEditor(args.input).trim(args.start, args.end)
        if args.music:
            editor.add_music(args.music)
        if args.subtitle:
            editor.add_subtitle(args.subtitle)
        if args.logo:
            editor.add_logo(args.logo)
        print(editor.export(args.output, args.size))


if __name__ == "__main__":
    main()

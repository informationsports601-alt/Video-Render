from pathlib import Path


def generate_voice(text: str, output: str, language: str = "en") -> str:
    from gtts import gTTS

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    language_code = "bn" if language.lower() in ("bn", "bangla", "bengali") else "en"
    gTTS(text=text, lang=language_code).save(str(output_path))
    return str(output_path)

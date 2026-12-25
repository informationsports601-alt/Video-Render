from pathlib import Path
from uuid import uuid4
from flask import Flask, jsonify, render_template_string, request, send_from_directory
from werkzeug.utils import secure_filename

from editor import VideoEditor
from generator import image_to_video, script_to_reel, text_to_video

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["OUTPUT_FOLDER"] = "outputs"
Path(app.config["UPLOAD_FOLDER"]).mkdir(exist_ok=True)
Path(app.config["OUTPUT_FOLDER"]).mkdir(exist_ok=True)

# The original lightweight tools remain available; the complete project studio
# is exposed at /studio.
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024
from studio.web import studio
app.register_blueprint(studio)

PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Video Render</title>
  <style>
    body { max-width: 760px; margin: 40px auto; font-family: system-ui; padding: 20px; }
    section { margin: 24px 0; padding: 20px; border: 1px solid #ddd; border-radius: 12px; }
    input, textarea, select, button { width: 100%; margin: 8px 0; padding: 10px; box-sizing: border-box; }
  </style>
</head>
<body>
  <h1>Video Render</h1>
  <section>
    <h2>Text to video</h2>
    <form action="/api/text" method="post">
      <textarea name="text" placeholder="Write Bangla or English text" required></textarea>
      <select name="language"><option value="bn">Bangla</option><option value="en">English</option></select>
      <select name="size"><option value="9:16">9:16</option><option value="16:9">16:9</option><option value="1:1">1:1</option></select>
      <button type="submit">Generate</button>
    </form>
  </section>
  <section>
    <h2>Script to reel</h2>
    <form action="/api/script" method="post">
      <textarea name="script" placeholder="Paste a full script" required></textarea>
      <select name="language"><option value="bn">Bangla</option><option value="en">English</option></select>
      <button type="submit">Generate reel</button>
    </form>
  </section>
  <section>
    <h2>Edit video</h2>
    <form action="/api/edit" method="post" enctype="multipart/form-data">
      <input type="file" name="video" accept="video/*" required>
      <input type="number" name="start" value="0" step="0.1" placeholder="Start (seconds)">
      <input type="number" name="end" step="0.1" placeholder="End (seconds)">
      <select name="size"><option value="9:16">9:16</option><option value="16:9">16:9</option><option value="1:1">1:1</option></select>
      <button type="submit">Edit</button>
    </form>
  </section>
</body>
</html>
"""


@app.get("/")
def index():
    return render_template_string(PAGE)


@app.post("/api/text")
def api_text():
    text = request.values.get("text", "").strip()
    language = request.values.get("language", "en")
    size = request.values.get("size", "9:16")
    if not text:
        return jsonify(error="Text is required"), 400
    output = text_to_video(text, "outputs/text.mp4", size=size, language=language)
    return jsonify(output=output)


@app.post("/api/script")
def api_script():
    script = request.values.get("script", "").strip()
    language = request.values.get("language", "bn")
    if not script:
        return jsonify(error="Script is required"), 400
    output = script_to_reel(script, "outputs/reel.mp4", language=language)
    return jsonify(output=output)


@app.post("/api/edit")
def api_edit():
    video = request.files.get("video")
    if not video:
        return jsonify(error="Video is required"), 400
    filename = secure_filename(video.filename or "")
    if not filename:
        return jsonify(error="Uploaded video must have a filename"), 400
    upload = Path(app.config["UPLOAD_FOLDER"]) / f"{uuid4().hex}-{filename}"
    video.save(upload)
    start = float(request.values.get("start", 0))
    end_value = request.values.get("end")
    end = float(end_value) if end_value else None
    size = request.values.get("size", "9:16")
    output = str(Path(app.config["OUTPUT_FOLDER"]) / "edited.mp4")
    result = VideoEditor(str(upload)).trim(start, end).export(output, size)
    return jsonify(output=result)


@app.get("/outputs/<path:name>")
def download(name):
    return send_from_directory(app.config["OUTPUT_FOLDER"], name)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)

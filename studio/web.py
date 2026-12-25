"""Mobile-friendly Video Studio Flask blueprint."""
from __future__ import annotations

import json
import re
from pathlib import Path
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, render_template_string, request, send_from_directory
from werkzeug.utils import secure_filename

from .director import build_plan
from .render_timeline import render_timeline

studio = Blueprint("studio", __name__, url_prefix="/studio")
ALLOWED = {".mp4", ".mov", ".m4v", ".webm", ".jpg", ".jpeg", ".png", ".webp",
           ".mp3", ".wav", ".m4a", ".aac", ".srt"}

PAGE = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#101827"><title>Video Studio</title>
<style>
:root{color-scheme:dark;--bg:#0b1220;--panel:#121e30;--line:#293a52;--muted:#9fb0c5;--accent:#70e0bd}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:#f4f7fb;font:15px/1.5 system-ui,sans-serif}
main{max-width:980px;margin:auto;padding:22px 16px 60px}header{padding:20px 0 12px}
h1{font-size:clamp(28px,6vw,42px);margin:0}h2{font-size:19px;margin:0 0 12px}
p,.muted{color:var(--muted)}.tag{color:var(--accent);font-weight:700;font-size:12px;letter-spacing:.12em}
.card{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px;margin:14px 0}
label{display:block;font-weight:600;margin:12px 0 5px}
input,select,textarea,button{font:inherit;width:100%;border-radius:10px;padding:12px;border:1px solid var(--line);background:#0c1727;color:#fff}
textarea{min-height:100px;resize:vertical}button{background:var(--accent);color:#092018;border:0;font-weight:800;cursor:pointer;margin-top:12px}
button.secondary{background:#263a54;color:#fff}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#091321;padding:12px;border-radius:10px;color:#d8e5f4}
#timeline{min-height:330px;font:13px/1.45 ui-monospace,monospace}
#status{white-space:pre-wrap;color:var(--accent);margin-top:12px}
.asset{display:flex;justify-content:space-between;gap:8px;align-items:center;border-top:1px solid var(--line);padding:9px 0}
.asset button{width:auto;margin:0;padding:7px 10px}
@media(max-width:620px){.grid{grid-template-columns:1fr}.card{padding:14px}main{padding:14px 12px 40px}}
</style></head>
<body><main>
<header><div class="tag">VIDEO-RENDER / COMPLETE STUDIO</div><h1>AI Video Studio</h1>
<p>Plan scenes, prepare prompts, upload your media, then render a finished edit.</p></header>
<section class="card"><h2>01 · AI Director — brief to storyboard</h2>
<label>Project idea / brief</label><textarea id="brief" placeholder="Example: 20-second cinematic Thailand travel film, golden-hour island, boat ride and resort experience."></textarea>
<div class="grid"><div><label>Workflow</label><select id="workflow"><option value="cinematic">Cinematic story</option><option value="shohorfly">ShohorFly travel ad</option></select></div>
<div><label>Duration (seconds)</label><input id="duration" type="number" min="5" max="120" value="20"></div>
<div><label>Language</label><select id="language"><option value="bn">Bangla</option><option value="banglish">Banglish overlays / Bangla voice plan</option><option value="en">English</option></select></div>
<div><label>Aspect ratio</label><select id="format"><option>9:16</option><option>16:9</option><option>1:1</option></select></div></div>
<label>Verified package facts (optional — do not add guesses)</label><textarea id="facts" placeholder="Only confirmed price, travel dates, inclusions, hotel, visa and flight facts."></textarea>
<button id="plan">Create storyboard & scene prompts</button><div id="planout"></div>
</section>
<section class="card"><h2>02 · Upload your media</h2><p class="muted">Upload the actual video/image clips, voiceovers, music or SFX that the renderer should use.</p>
<input id="files" type="file" multiple accept="video/*,image/*,audio/*,.srt">
<button class="secondary" id="upload">Upload selected assets</button><div id="assets"></div>
</section>
<section class="card"><h2>03 · Edit timeline JSON</h2><p class="muted">Assign an uploaded asset path to each scene's source. Add voiceover paths and overlay text. Keep the JSON valid.</p>
<textarea id="timeline" spellcheck="false" placeholder="Create a storyboard first. The editable timeline JSON appears here."></textarea>
<button id="render">Render MP4</button><div id="status"></div>
</section>
<footer class="muted">Local FFmpeg assembly · 9:16 / 16:9 / 1:1 · AI footage generation requires a separate model or supplied clips.</footer>
</main>
<script>
let projectId=null;
const $=id=>document.getElementById(id);
const status=t=>$("status").textContent=t;
async function api(url,opts={}){const r=await fetch(url,opts);const d=await r.json();if(!r.ok)throw Error(d.error||"Request failed");return d}
$("plan").onclick=async()=>{try{status("Building storyboard…");const d=await api("/studio/api/plan",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({brief:$("brief").value,workflow:$("workflow").value,duration:$("duration").value,language:$("language").value,format:$("format").value,verified_facts:$("facts").value})});projectId=d.project_id;$("timeline").value=JSON.stringify(d.plan,null,2);$("planout").innerHTML="<p>Storyboard ready: "+d.plan.scenes.length+" scenes. Prompts are editable; no footage has been generated yet.</p><pre>"+d.plan.scenes.map(s=>s.beat+" ("+s.start+"–"+s.end+"s)\n"+s.footage_prompt).join("\n\n")+"</pre>";status("Storyboard created. Upload assets and assign their paths in the JSON.");}catch(e){status(e.message)}};
$("upload").onclick=async()=>{try{if(!projectId)throw Error("Create a storyboard first.");const files=$("files").files;if(!files.length)throw Error("Choose one or more files.");const fd=new FormData();fd.append("project_id",projectId);for(const f of files)fd.append("files",f);const d=await api("/studio/api/upload",{method:"POST",body:fd});$("assets").innerHTML=d.assets.map(a=>'<div class="asset"><span>'+a.name+'<br><small>'+a.path+'</small></span><button type="button" data-path="'+a.path+'">Copy path</button></div>').join("");$("assets").querySelectorAll("button").forEach(b=>b.onclick=()=>navigator.clipboard.writeText(b.dataset.path));status("Uploaded "+d.assets.length+" asset(s). Paste each path into the timeline JSON.");}catch(e){status(e.message)}};
$("render").onclick=async()=>{try{if(!projectId)throw Error("Create a storyboard first.");const timeline=JSON.parse($("timeline").value);status("Rendering… keep this page open while FFmpeg works.");const d=await api("/studio/api/render",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({project_id:projectId,timeline})});status("Render complete: "+d.filename);const a=document.createElement("a");a.href=d.download_url;a.textContent="Download final MP4";a.style.display="block";a.style.marginTop="12px";a.style.color="#70e0bd";$("status").appendChild(a);}catch(e){status(e.message)}};
</script></body></html>
"""


def _root() -> Path:
    return Path(current_app.root_path).resolve()


def _project_dir(project_id: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{32}", project_id or ""):
        raise ValueError("Invalid project id")
    root = (_root() / "uploads" / "studio" / project_id).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


@studio.get("/")
def home():
    return render_template_string(PAGE)


@studio.post("/api/plan")
def api_plan():
    data = request.get_json(silent=True) or {}
    try:
        plan = build_plan(data.get("brief", ""), data.get("workflow", "cinematic"),
                          int(data.get("duration", 20)), data.get("language", "bn"),
                          data.get("format", "9:16"), data.get("verified_facts", ""))
        project_id = uuid4().hex
        folder = _project_dir(project_id)
        (folder / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        return jsonify(project_id=project_id, plan=plan)
    except (ValueError, TypeError) as exc:
        return jsonify(error=str(exc)), 400


@studio.post("/api/upload")
def api_upload():
    project_id = request.form.get("project_id", "")
    try:
        folder = _project_dir(project_id)
        assets_dir = folder / "assets"
        assets_dir.mkdir(exist_ok=True)
        uploaded = []
        for item in request.files.getlist("files"):
            suffix = Path(item.filename or "").suffix.lower()
            if suffix not in ALLOWED:
                return jsonify(error=f"Unsupported file type: {suffix or 'unknown'}"), 400
            safe = secure_filename(Path(item.filename).stem)[:60] or "asset"
            name = f"{uuid4().hex[:8]}-{safe}{suffix}"
            target = assets_dir / name
            item.save(target)
            uploaded.append({"name": name, "path": f"assets/{name}"})
        if not uploaded:
            return jsonify(error="No files were uploaded"), 400
        return jsonify(assets=uploaded)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


@studio.post("/api/render")
def api_render():
    data = request.get_json(silent=True) or {}
    try:
        folder = _project_dir(data.get("project_id", ""))
        timeline = data.get("timeline")
        if not isinstance(timeline, dict) or not isinstance(timeline.get("scenes"), list):
            return jsonify(error="A valid timeline with scenes is required"), 400

        # Only allow asset paths inside this project's assets directory.
        asset_root = (folder / "assets").resolve()
        for scene in timeline["scenes"]:
            for key in ("source", "voiceover"):
                value = scene.get(key)
                if value:
                    candidate = (folder / value).resolve()
                    if asset_root not in candidate.parents or not candidate.is_file():
                        return jsonify(error=f"{key} must point to an uploaded project asset: {value}"), 400
                    scene[key] = str(candidate)
            for item in scene.get("sfx", []):
                candidate = (folder / item.get("path", "")).resolve()
                if asset_root not in candidate.parents or not candidate.is_file():
                    return jsonify(error=f"SFX must point to an uploaded project asset: {item.get('path')}"), 400
                item["path"] = str(candidate)
        music = timeline.get("music")
        if music and music.get("path"):
            candidate = (folder / music["path"]).resolve()
            if asset_root not in candidate.parents or not candidate.is_file():
                return jsonify(error="Music must point to an uploaded project asset"), 400
            music["path"] = str(candidate)

        config_path = folder / "render-timeline.json"
        config_path.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
        output_dir = (_root() / "outputs" / "studio").resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{data['project_id']}.mp4"
        output = output_dir / filename
        render_timeline(str(config_path), str(output))
        return jsonify(filename=filename, download_url=f"/studio/outputs/{filename}")
    except (ValueError, TypeError, KeyError, FileNotFoundError, OSError, RuntimeError) as exc:
        return jsonify(error=str(exc)), 400


@studio.get("/outputs/<path:name>")
def studio_download(name):
    return send_from_directory(_root() / "outputs" / "studio", name, as_attachment=True)

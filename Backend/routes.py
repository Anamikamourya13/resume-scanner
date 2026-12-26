from flask import Blueprint, request, jsonify, render_template
from verifier import verify

bp = Blueprint("verify", __name__)

@bp.get("/verify")
def page():
    return render_template("verify.html")

@bp.post("/verify")
def run():
    file = request.files.get("resume")
    skills = list(dict.fromkeys(
        s.strip() for s in request.form.get("skills", "").split(",") if s.strip()))[:30]
    if not file or not file.filename.lower().endswith(".pdf") or not skills:
        return jsonify(error="PDF resume aur skills dono do."), 400
    try:
        return jsonify(verify(file, skills, request.form.get("name", "").strip()))
    except Exception as e:
        print("verify failed:", repr(e))
        return jsonify(error="Resume check nahi ho paya. Dusri PDF try karo."), 500

"""FamilyShield AI — backend API (prototype).

Run:  uvicorn app.main:app --reload --port 8000   (from the backend/ folder)
Docs: http://localhost:8000/docs
"""
import os
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import family, pdf_report, pipeline

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)
REPORTS_DIR = DATA_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
ROOT = Path(__file__).resolve().parent.parent.parent
MAX_UPLOAD = 25 * 1024 * 1024  # 25 MB
ALLOWED = {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac", ".mp4"}

app = FastAPI(title="FamilyShield AI API", version="0.3.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

AUDIO: dict[str, dict] = {}     # audio_id -> {path, filename, size, created_at}
ANALYSES: dict[str, dict] = {}  # analysis_id -> result


class ContactIn(BaseModel):
    name: str
    relation: str = "Family Member"
    email: str


class EmailConfigIn(BaseModel):
    smtp_user: str
    smtp_password: str
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587


class NotifyIn(BaseModel):
    analysis_id: str
    contact_ids: list[str] | None = None


class RespondIn(BaseModel):
    answer: str  # "yes" (genuine) | "no" (not me)
    contact_id: str | None = None


@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version, "time": time.time()}


# ---------- Audio input ----------
@app.post("/api/audio")
async def upload_audio(file: UploadFile = File(...)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED:
        raise HTTPException(415, f"Unsupported audio type '{ext}'. Allowed: {sorted(ALLOWED)}")
    content = await file.read()
    if len(content) > MAX_UPLOAD:
        raise HTTPException(413, "File too large (max 25 MB)")
    if not content:
        raise HTTPException(400, "Empty file")
    audio_id = uuid.uuid4().hex[:12]
    path = DATA_DIR / f"{audio_id}{ext}"
    path.write_bytes(content)
    AUDIO[audio_id] = {"path": str(path), "filename": file.filename, "size": len(content), "created_at": time.time()}
    return {"audio_id": audio_id, "filename": file.filename, "size": len(content)}


# ---------- Analysis ----------
@app.post("/api/analyze")
def analyze(audio_id: str | None = None):
    """Analyse an uploaded recording. With no audio_id, analyses the built-in sample call."""
    path = None
    if audio_id:
        if audio_id in AUDIO:
            path = AUDIO[audio_id]["path"]
        else:
            matches = list(DATA_DIR.glob(f"{audio_id}.*"))
            if matches:
                path = str(matches[0])
            else:
                raise HTTPException(404, "Unknown audio_id")

    result = pipeline.analyze(path)
    analysis_id = uuid.uuid4().hex[:12]
    result.update(analysis_id=analysis_id, audio_id=audio_id, created_at=time.time())
    ANALYSES[analysis_id] = result
    return result


@app.get("/api/analysis/{analysis_id}")
def get_analysis(analysis_id: str):
    if analysis_id not in ANALYSES:
        raise HTTPException(404, "Analysis not found")
    return ANALYSES[analysis_id]


@app.get("/api/report/{analysis_id}")
def report(analysis_id: str):
    a = ANALYSES.get(analysis_id)
    if not a:
        raise HTTPException(404, "Analysis not found")
    return {
        "analysis_id": analysis_id,
        "verdict": a["verdict"],
        "overall_risk": a["overall_risk"],
        "language": a["language"],
        "indicators": a["indicators"],
        "scores": a["scores"],
        "reason": a["reason"],
        "simulated_scores": a.get("simulated", False),
        "privacy": "No OTP, PIN or bank details are stored. Audio can be deleted at any time.",
    }


@app.delete("/api/analysis/{analysis_id}")
def delete_analysis(analysis_id: str):
    a = ANALYSES.pop(analysis_id, None)
    if not a:
        raise HTTPException(404, "Analysis not found")
    aid = a.get("audio_id")
    if aid and aid in AUDIO:
        Path(AUDIO.pop(aid)["path"]).unlink(missing_ok=True)
    return {"deleted": True, "audio_removed": bool(aid)}


# ---------- Family verification ----------
@app.get("/api/family/contacts")
def contacts():
    return family.get_contacts()


@app.post("/api/family/contacts")
def add_contact(contact: ContactIn):
    if not contact.name.strip():
        raise HTTPException(400, "Name cannot be empty")
    if not contact.email.strip() or "@" not in contact.email:
        raise HTTPException(400, "Invalid email address")
    return family.add_contact(contact.name, contact.relation, contact.email)


@app.get("/api/family/email-config")
def get_email_config():
    from . import mailer
    return mailer.get_email_config()


@app.post("/api/family/email-config")
def update_email_config(cfg: EmailConfigIn):
    from . import mailer
    if not cfg.smtp_user.strip() or "@" not in cfg.smtp_user:
        raise HTTPException(400, "Invalid sender Gmail address")
    if not cfg.smtp_password.strip():
        raise HTTPException(400, "App password cannot be empty")
    return mailer.save_email_config(cfg.smtp_user, cfg.smtp_password, cfg.smtp_server, cfg.smtp_port)


@app.post("/api/family/notify")
def notify(body: NotifyIn):
    a_data = None
    if body.analysis_id in ANALYSES:
        a_data = ANALYSES[body.analysis_id]
    elif body.analysis_id == "demo":
        # Built-in demo fallback
        a_data = {
            "analysis_id": "demo",
            "verdict": "HIGH RISK",
            "overall_risk": 93,
            "reason": "Possible AI-generated family impersonation combined with an urgent financial request.",
            "indicators": ["Family impersonation", "Emergency claim", "Money request", "Urgency", "Secrecy"],
            "scores": {"voice_deepfake": 87, "speaker_mismatch": 91, "scam_intent": 94},
            "evidence": ["Claimed family identity", "Emergency situation", "₹20,000 money request", "Urgent action", "Secrecy request"],
            "transcript": [
                {"ta": "Paati, naan Karthika pesuren.", "en": "Grandma, I am Karthika speaking."},
                {"ta": "Enakku accident aayiduchu.", "en": "I had an accident."},
                {"ta": "Hospital-la irukken.", "en": "I am in the hospital."},
                {"ta": "Seekiram ₹20,000 anuppu.", "en": "Send ₹20,000 quickly."},
                {"ta": "Yaarukkum solladhe.", "en": "Don't tell anyone."}
            ],
        }
    else:
        raise HTTPException(404, "Analysis not found")
    return family.notify(body.analysis_id, body.contact_ids, analysis_data=a_data)


@app.get("/api/report/pdf/{analysis_id}")
def download_pdf_report(analysis_id: str):
    a = None
    if analysis_id in ANALYSES:
        a = ANALYSES[analysis_id]
    elif analysis_id == "demo":
        a = {
            "analysis_id": "demo",
            "verdict": "HIGH RISK",
            "overall_risk": 93,
            "reason": "Possible AI-generated family impersonation combined with an urgent financial request.",
            "indicators": ["Family impersonation", "Emergency claim", "Money request", "Urgency", "Secrecy"],
            "scores": {"voice_deepfake": 87, "speaker_mismatch": 91, "scam_intent": 94},
            "evidence": ["Claimed family identity", "Emergency situation", "₹20,000 money request", "Urgent action", "Secrecy request"],
            "transcript": [
                {"ta": "Paati, naan Karthika pesuren.", "en": "Grandma, I am Karthika speaking."},
                {"ta": "Enakku accident aayiduchu.", "en": "I had an accident."},
                {"ta": "Hospital-la irukken.", "en": "I am in the hospital."},
                {"ta": "Seekiram ₹20,000 anuppu.", "en": "Send ₹20,000 quickly."},
                {"ta": "Yaarukkum solladhe.", "en": "Don't tell anyone."}
            ],
        }
    else:
        raise HTTPException(404, "Analysis not found")

    pdf_file = REPORTS_DIR / f"FamilyShield_Report_{analysis_id}.pdf"
    if not pdf_file.exists():
        pdf_path = pdf_report.generate_pdf_report(a)
        pdf_file = Path(pdf_path)

    return FileResponse(
        str(pdf_file),
        media_type="application/pdf",
        filename=f"FamilyShield_Report_{analysis_id}.pdf"
    )


@app.get("/api/family/status/{request_id}")
def family_status(request_id: str):
    req = family.get(request_id)
    if not req:
        raise HTTPException(404, "Verification request not found")
    return req


@app.post("/api/family/respond/{request_id}")
def family_respond(request_id: str, body: RespondIn):
    if body.answer not in ("yes", "no"):
        raise HTTPException(422, "answer must be 'yes' or 'no'")
    req = family.respond(request_id, body.answer, body.contact_id)
    if not req:
        raise HTTPException(404, "Verification request not found")
    return req


# ---------- Frontend (so one command runs everything) ----------
@app.get("/")
def index():
    for candidate in [ROOT / "frontend" / "index.html", ROOT / "index.html"]:
        if candidate.exists():
            return FileResponse(candidate)
    raise HTTPException(404, "index.html not found")


@app.get("/details")
@app.get("/details.html")
def details():
    for candidate in [ROOT / "frontend" / "details.html", ROOT / "details.html"]:
        if candidate.exists():
            return FileResponse(candidate)
    raise HTTPException(404, "details.html not found")



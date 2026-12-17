"""Trusted-family verification workflow with email alerting & PDF reports."""
import re
import time
import uuid

from . import mailer, pdf_report

CONTACTS: list[dict] = [
    {
        "id": "karthika_personal",
        "name": "Karthika",
        "relation": "Granddaughter",
        "email": "karthikav929@gmail.com",
    },
    {
        "id": "karthika_college",
        "name": "Karthika (College)",
        "relation": "Granddaughter",
        "email": "karthika_23aia46@kgkite.ac.in",
    },
    {
        "id": "kenn",
        "name": "Kenn",
        "relation": "Family Member",
        "email": "kenn62612@gmail.com",
    },
]

_requests: dict[str, dict] = {}


def get_contacts() -> list[dict]:
    return CONTACTS


def add_contact(name: str, relation: str, email: str) -> dict:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", name.lower()).strip("_") or "contact"
    contact = {
        "id": f"{slug}_{uuid.uuid4().hex[:4]}",
        "name": name.strip(),
        "relation": relation.strip() or "Family Member",
        "email": email.strip(),
    }
    CONTACTS.append(contact)
    return contact


def notify(analysis_id: str, contact_ids: list[str] | None = None, analysis_data: dict | None = None) -> dict:
    ids = contact_ids or [c["id"] for c in CONTACTS]
    target_contacts = [c for c in CONTACTS if c["id"] in ids]
    if not target_contacts:
        target_contacts = list(CONTACTS)

    recipients = [c["email"] for c in target_contacts if c.get("email")]
    if not recipients:
        recipients = list(mailer.DEFAULT_RECIPIENTS)

    # Use actual analysis data or minimal fallback
    a_data = analysis_data or {
        "analysis_id": analysis_id,
        "verdict": "HIGH RISK",
        "overall_risk": 93,
        "reason": "Suspected voice impersonation and emergency fund solicitation.",
        "indicators": ["Family impersonation", "Emergency claim", "Money request"],
        "scores": {"voice_deepfake": 87, "speaker_mismatch": 91, "scam_intent": 94},
        "evidence": ["Claimed family identity", "Urgent transfer demand"],
        "transcript": [],
    }

    # 1. Generate PDF Report
    pdf_path = None
    try:
        pdf_path = pdf_report.generate_pdf_report(a_data)
    except Exception as e:
        pdf_path = f"error: {e}"

    # 2. Dispatch Email Alert with PDF
    mail_result = None
    if pdf_path and not str(pdf_path).startswith("error:"):
        mail_result = mailer.send_alert_email(recipients, a_data, pdf_path)
    else:
        mail_result = {
            "success": False,
            "mode": "failed",
            "recipients": recipients,
            "error": "Failed to generate PDF report",
        }

    req = {
        "request_id": uuid.uuid4().hex[:10],
        "analysis_id": analysis_id,
        "contacts": target_contacts,
        "recipients": recipients,
        "pdf_url": f"/api/report/pdf/{analysis_id}",
        "pdf_path": str(pdf_path),
        "email_status": mail_result,
        "status": "pending",  # pending | not_me | genuine
        "answered_by": None,
        "created_at": time.time(),
        "answered_at": None,
    }
    _requests[req["request_id"]] = req
    return req


def get(request_id: str) -> dict | None:
    return _requests.get(request_id)


def respond(request_id: str, answer: str, contact_id: str | None = None) -> dict | None:
    req = _requests.get(request_id)
    if not req:
        return None
    req["status"] = "not_me" if answer == "no" else "genuine"
    req["answered_by"] = contact_id or (req["contacts"][0]["id"] if req.get("contacts") else "unknown")
    req["answered_at"] = time.time()
    return req

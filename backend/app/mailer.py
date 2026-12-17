"""FamilyShield AI — Alert Mailer Service.

Sends urgent family notification emails with attached incident PDF reports
when a call is flagged as malicious (HIGH RISK).
"""
import email
from email.message import EmailMessage
import logging
import os
from pathlib import Path
import smtplib

logger = logging.getLogger("familyshield.mailer")

DEFAULT_RECIPIENTS = [
    "kenn62612@gmail.com",
    "karthikav929@gmail.com",
    "karthika_23aia46@kgkite.ac.in",
]

ALERT_SUBJECT = "[URGENT ALERT] FamilyShield AI Detected Potential Scam Call for Paati / Grandma"

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def load_env():
    """Load environment variables from backend/.env or root .env if present."""
    candidates = [ENV_FILE, Path(__file__).resolve().parent.parent.parent / ".env"]
    for path in candidates:
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k, v = k.strip(), v.strip().strip("'\"")
                    os.environ[k] = v


load_env()


def get_email_config() -> dict:
    load_env()
    user = os.getenv("SMTP_USER", "").strip()
    pwd = os.getenv("SMTP_PASSWORD", "").strip()
    return {
        "smtp_server": os.getenv("SMTP_SERVER", "smtp.gmail.com"),
        "smtp_port": int(os.getenv("SMTP_PORT", "587")),
        "smtp_user": user,
        "is_configured": bool(user and pwd),
    }


def save_email_config(user: str, password: str, server: str = "smtp.gmail.com", port: int = 587) -> dict:
    os.environ["SMTP_USER"] = user.strip()
    os.environ["SMTP_PASSWORD"] = password.strip()
    os.environ["SMTP_SERVER"] = server.strip()
    os.environ["SMTP_PORT"] = str(port)

    # Persist to backend/.env
    content = (
        f"# FamilyShield AI - Email Sender Configuration\n"
        f"SMTP_SERVER={server.strip()}\n"
        f"SMTP_PORT={port}\n"
        f"SMTP_USER={user.strip()}\n"
        f"SMTP_PASSWORD={password.strip()}\n"
    )
    ENV_FILE.write_text(content, encoding="utf-8")
    return get_email_config()


def build_email_message(recipients: list[str], analysis: dict, pdf_path: str) -> EmailMessage:
    aid = analysis.get("analysis_id", "unknown")
    verdict = analysis.get("verdict", "HIGH RISK")
    overall = analysis.get("overall_risk", 93)
    reason = analysis.get("reason", "Suspected voice impersonation and emergency fund solicitation.")
    indicators = ", ".join(analysis.get("indicators", [])) or "Family impersonation, Money request"

    msg = EmailMessage()
    msg["Subject"] = ALERT_SUBJECT
    sender = os.getenv("SMTP_USER") or "alerts@familyshield.ai"
    msg["From"] = f"FamilyShield AI <{sender}>"
    msg["To"] = ", ".join(recipients)

    plain_text = f"""[URGENT ALERT] FamilyShield AI Security Notification

Case ID: {aid}
Status: {verdict} ({overall}% Risk)
Summary: {reason}
Threat Indicators: {indicators}

IMMEDIATE SAFETY ACTIONS:
1. DO NOT transfer any funds, UPI payments, or share OTP/PIN.
2. Call Grandma/Paati directly on her trusted personal phone number.
3. Check directly with the family member named in the call.
4. If suspicious, report to the National Cyber Crime Helpline (1930).

The full forensic incident report is attached as a PDF ({Path(pdf_path).name}).
"""
    msg.set_content(plain_text)

    html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f8fafc; margin: 0; padding: 24px; color: #1e293b; }}
  .container {{ max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 12px; overflow: hidden; border: 1px solid #e2e8f0; box-shadow: 0 4px 12px rgba(0,0,0,0.06); }}
  .header {{ background: #4f46e5; padding: 24px; color: #ffffff; text-align: center; }}
  .header h1 {{ margin: 0; font-size: 20px; font-weight: 700; }}
  .header p {{ margin: 6px 0 0; opacity: 0.88; font-size: 13px; }}
  .alert-banner {{ background: #fef2f2; border-left: 5px solid #dc2626; padding: 16px 20px; margin: 20px; border-radius: 6px; }}
  .alert-title {{ font-size: 16px; font-weight: 700; color: #b91c1c; margin-bottom: 6px; }}
  .alert-body {{ font-size: 14px; color: #7f1d1d; line-height: 1.4; }}
  .section {{ padding: 0 20px 20px; }}
  .meta-table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13.5px; }}
  .meta-table td {{ padding: 8px 10px; border-bottom: 1px solid #f1f5f9; }}
  .meta-table td.label {{ color: #64748b; font-weight: 600; width: 35%; }}
  .actions-box {{ background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 8px; padding: 16px; margin: 20px; }}
  .actions-title {{ font-weight: 700; color: #1d4ed8; font-size: 14.5px; margin-bottom: 8px; }}
  .actions-box ol {{ margin: 0; padding-left: 20px; font-size: 13.5px; color: #1e3a8a; line-height: 1.6; }}
  .footer {{ background: #f8fafc; padding: 16px; text-align: center; font-size: 12px; color: #94a3b8; border-top: 1px solid #e2e8f0; }}
  .badge {{ display: inline-block; padding: 3px 8px; background: #dc2626; color: #fff; font-weight: 700; font-size: 12px; border-radius: 4px; }}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>🛡️ FamilyShield AI — Emergency Security Alert</h1>
    <p>Voice-Cloning & Scam Detection System for Elderly Protection</p>
  </div>
  
  <div class="alert-banner">
    <div class="alert-title">⚠️ HIGH RISK CALL DETECTED</div>
    <div class="alert-body">
      A call to Grandma / Paati was flagged with <span class="badge">{overall}% RISK</span>.
      <br><strong>Reason:</strong> {reason}
    </div>
  </div>

  <div class="section">
    <table class="meta-table">
      <tr>
        <td class="label">Incident Case ID</td>
        <td><strong>{aid}</strong></td>
      </tr>
      <tr>
        <td class="label">Verdict</td>
        <td><strong style="color: #dc2626;">{verdict}</strong></td>
      </tr>
      <tr>
        <td class="label">Flagged Indicators</td>
        <td>{indicators}</td>
      </tr>
      <tr>
        <td class="label">PDF Report</td>
        <td>Attached ({Path(pdf_path).name})</td>
      </tr>
    </table>
  </div>

  <div class="actions-box">
    <div class="actions-title">Recommended Immediate Actions:</div>
    <ol>
      <li><strong>Do not send money:</strong> Instruct family not to make any UPI / NetBanking transfers.</li>
      <li><strong>Call Grandma directly:</strong> Contact her immediately via regular phone to confirm her safety.</li>
      <li><strong>Verify claimed relative:</strong> Speak with the family member who was impersonated.</li>
      <li><strong>Cyber Crime reporting:</strong> Dial <strong>1930</strong> (National Cybercrime Helpline).</li>
    </ol>
  </div>

  <div class="footer">
    This is an automated safety alert generated by FamilyShield AI prototype.<br>
    Audio data is processed privately and protected under user data retention limits.
  </div>
</div>
</body>
</html>
"""
    msg.add_alternative(html_content, subtype="html")

    # Attach PDF report
    pdf_file = Path(pdf_path)
    if pdf_file.exists():
        pdf_bytes = pdf_file.read_bytes()
        msg.add_attachment(
            pdf_bytes,
            maintype="application",
            subtype="pdf",
            filename=pdf_file.name,
        )

    return msg


def send_alert_email(recipients: list[str], analysis: dict, pdf_path: str) -> dict:
    """Send alert email with PDF attachment to trusted family members."""
    load_env()
    if not recipients:
        recipients = list(DEFAULT_RECIPIENTS)

    msg = build_email_message(recipients, analysis, pdf_path)
    server_host = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    server_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASSWORD", "").strip()

    if smtp_user and smtp_pass:
        try:
            logger.info("Connecting to SMTP %s:%d to send alert...", server_host, server_port)
            with smtplib.SMTP(server_host, server_port, timeout=20) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            return {
                "success": True,
                "mode": "smtp",
                "recipients": recipients,
                "pdf_path": pdf_path,
                "subject": ALERT_SUBJECT,
                "message": f"Alert email with PDF report successfully delivered via Gmail SMTP to {len(recipients)} contacts.",
            }
        except Exception as e:
            logger.warning("SMTP delivery error: %s. Falling back to simulated dispatch.", e)
            return {
                "success": False,
                "mode": "smtp_failed",
                "smtp_error": str(e),
                "recipients": recipients,
                "pdf_path": pdf_path,
                "subject": ALERT_SUBJECT,
                "message": f"SMTP delivery failed: {e}. Check sender Gmail or App Password.",
            }

    # Simulation mode (credentials not configured)
    logger.info("SMTP credentials not configured. Dispatching simulated alert email with PDF.")
    return {
        "success": True,
        "mode": "simulated",
        "recipients": recipients,
        "pdf_path": pdf_path,
        "subject": ALERT_SUBJECT,
        "message": (
            f"Alert email compiled with PDF. To deliver real emails, configure your Gmail SMTP sender credentials "
            f"in backend/.env (SMTP_USER and SMTP_PASSWORD)."
        ),
    }

"""FamilyShield AI — Incident PDF Report Generator.

Generates professional, elderly-protection incident reports with risk scores,
threat indicators, call transcript (Tamil + English), evidence list, and
emergency family instructions.
"""
import os
import time
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

REPORTS_DIR = Path(__file__).resolve().parent.parent / "data" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Register Unicode Indic font if available on Windows, else Arial, else Helvetica
FONT_NAME = "Helvetica"
FONT_NAME_BOLD = "Helvetica-Bold"

try:
    if os.path.exists("C:/Windows/Fonts/Nirmala.ttc"):
        pdfmetrics.registerFont(TTFont("Nirmala", "C:/Windows/Fonts/Nirmala.ttc", subfontIndex=0))
        pdfmetrics.registerFont(TTFont("Nirmala-Bold", "C:/Windows/Fonts/Nirmalab.ttf") if os.path.exists("C:/Windows/Fonts/Nirmalab.ttf") else TTFont("Nirmala-Bold", "C:/Windows/Fonts/Nirmala.ttc", subfontIndex=0))
        FONT_NAME = "Nirmala"
        FONT_NAME_BOLD = "Nirmala-Bold"
    elif os.path.exists("C:/Windows/Fonts/arial.ttf"):
        pdfmetrics.registerFont(TTFont("Arial", "C:/Windows/Fonts/arial.ttf"))
        pdfmetrics.registerFont(TTFont("Arial-Bold", "C:/Windows/Fonts/arialbd.ttf") if os.path.exists("C:/Windows/Fonts/arialbd.ttf") else TTFont("Arial-Bold", "C:/Windows/Fonts/arial.ttf"))
        FONT_NAME = "Arial"
        FONT_NAME_BOLD = "Arial-Bold"
except Exception:
    FONT_NAME = "Helvetica"
    FONT_NAME_BOLD = "Helvetica-Bold"


def _safe(text: str) -> str:
    if not text:
        return ""
    clean = escape(str(text))
    return clean


def generate_pdf_report(analysis: dict) -> str:
    aid = analysis.get("analysis_id", "incident")
    output_path = REPORTS_DIR / f"FamilyShield_Report_{aid}.pdf"

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = getSampleStyleSheet()

    # Custom typography styles
    brand_style = ParagraphStyle(
        "Brand",
        fontName=FONT_NAME_BOLD,
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#4f46e5"),
    )
    title_style = ParagraphStyle(
        "DocTitle",
        fontName=FONT_NAME_BOLD,
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#0f172a"),
    )
    meta_style = ParagraphStyle(
        "Meta",
        fontName=FONT_NAME,
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#64748b"),
    )
    section_h1 = ParagraphStyle(
        "SectionH1",
        fontName=FONT_NAME_BOLD,
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "Body",
        fontName=FONT_NAME,
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#334155"),
    )
    body_bold = ParagraphStyle(
        "BodyBold",
        fontName=FONT_NAME_BOLD,
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1e293b"),
    )
    table_cell = ParagraphStyle(
        "TableCell",
        fontName=FONT_NAME,
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#1e293b"),
    )
    table_head = ParagraphStyle(
        "TableHead",
        fontName=FONT_NAME_BOLD,
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#0f172a"),
    )

    story = []

    # 1. Header with logo text and reference
    header_data = [
        [
            Paragraph("<b>FamilyShield AI</b> · Safety Net", brand_style),
            Paragraph(f"<b>CASE ID:</b> {_safe(aid)}<br/><b>DATE:</b> {time.strftime('%Y-%m-%d %H:%M')}", meta_style),
        ]
    ]
    t_header = Table(header_data, colWidths=[3.8 * inch, 3.4 * inch])
    t_header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(t_header)
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#4f46e5"), spaceBefore=4, spaceAfter=10))

    # 2. Incident Summary / Alert Banner
    verdict = analysis.get("verdict", "HIGH RISK").upper()
    overall = analysis.get("overall_risk", 90)
    bg_color = "#fef2f2" if "HIGH" in verdict else "#fffbeb" if "MEDIUM" in verdict else "#f0fdf4"
    border_color = "#dc2626" if "HIGH" in verdict else "#d97706" if "MEDIUM" in verdict else "#16a34a"
    text_color = "#b91c1c" if "HIGH" in verdict else "#b45309" if "MEDIUM" in verdict else "#15803d"

    alert_style = ParagraphStyle(
        "AlertTitle",
        fontName=FONT_NAME_BOLD,
        fontSize=13,
        leading=16,
        textColor=colors.HexColor(text_color),
    )
    reason = analysis.get("reason", "Suspected voice impersonation and emergency fund solicitation.")
    banner_data = [
        [
            Paragraph(f"ALERT STATUS: {verdict} — {overall}% RISK DETECTED", alert_style),
        ],
        [
            Paragraph(f"<b>Analysis Summary:</b> {_safe(reason)}", body_style),
        ]
    ]
    t_banner = Table(banner_data, colWidths=[7.2 * inch])
    t_banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg_color)),
        ("BOX", (0, 0), (-1, -1), 1.5, colors.HexColor(border_color)),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
    ]))
    story.append(t_banner)
    story.append(Spacer(1, 10))

    # 3. Risk Breakdown Scores
    story.append(Paragraph("Detailed Risk Assessment", section_h1))
    sc = analysis.get("scores", {})
    v_score = sc.get("voice_deepfake", 0)
    s_score = sc.get("speaker_mismatch", 0)
    i_score = sc.get("scam_intent", 0)

    score_data = [
        [Paragraph("<b>Evaluation Vector</b>", table_head), Paragraph("<b>Risk Probability</b>", table_head), Paragraph("<b>Assessment Finding</b>", table_head)],
        [
            Paragraph("AI Voice Deepfake Synthesis", table_cell),
            Paragraph(f"<b>{v_score}%</b>", table_cell),
            Paragraph("High probability of generative voice synthesis model" if v_score >= 60 else "Natural human speech characteristics", table_cell),
        ],
        [
            Paragraph("Family Speaker Voice Mismatch", table_cell),
            Paragraph(f"<b>{s_score}%</b>", table_cell),
            Paragraph("Acoustic features do NOT match registered family profile" if s_score >= 60 else "Consistent with family profile", table_cell),
        ],
        [
            Paragraph("Scam Intent & Urgency Extraction", table_cell),
            Paragraph(f"<b>{i_score}%</b>", table_cell),
            Paragraph("Critical urgency, accident claim, and money transfer request" if i_score >= 60 else "Standard conversational speech", table_cell),
        ],
    ]
    t_scores = Table(score_data, colWidths=[2.2 * inch, 1.3 * inch, 3.7 * inch])
    t_scores.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(t_scores)
    story.append(Spacer(1, 10))

    # 4. Indicators & Evidence
    story.append(Paragraph("Detected Threat Indicators & Forensic Evidence", section_h1))
    indicators = analysis.get("indicators", [])
    evidence = analysis.get("evidence", [])
    ind_str = ", ".join(indicators) if indicators else "None"
    ev_list = [f"• {_safe(item)}" for item in evidence] if evidence else ["• No explicit flags"]
    ev_content = "<br/>".join(ev_list)

    findings_data = [
        [
            Paragraph(f"<b>Flagged Patterns:</b> {_safe(ind_str)}", body_style),
        ],
        [
            Paragraph(f"<b>Key Evidence Points:</b><br/>{ev_content}", body_style),
        ]
    ]
    t_findings = Table(findings_data, colWidths=[7.2 * inch])
    t_findings.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(t_findings)
    story.append(Spacer(1, 10))

    # 5. Full Call Transcript
    transcript = analysis.get("transcript", [])
    if transcript:
        story.append(Paragraph("Full Audio Call Transcript (Tamil / Tanglish & English Translation)", section_h1))
        tx_rows = [
            [Paragraph("<b>#</b>", table_head), Paragraph("<b>Original Audio Speech</b>", table_head), Paragraph("<b>English Translation / Meaning</b>", table_head)]
        ]
        for i, line in enumerate(transcript, 1):
            ta = _safe(line.get("ta", ""))
            en = _safe(line.get("en", ""))
            tx_rows.append([
                Paragraph(str(i), table_cell),
                Paragraph(f'"{ta}"', table_cell),
                Paragraph(en or "-", table_cell),
            ])
        t_tx = Table(tx_rows, colWidths=[0.4 * inch, 3.4 * inch, 3.4 * inch])
        t_tx.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(t_tx)
        story.append(Spacer(1, 10))

    # 6. Actionable Advice for Family Members
    story.append(KeepTogether([
        Paragraph("Immediate Action Protocol for Family Members", section_h1),
        Table([
            [
                Paragraph(
                    "<b>1. DO NOT SEND MONEY:</b> Do not transfer money via UPI, NetBanking, IMPS or gift cards.<br/>"
                    "<b>2. CALL GRANDMA DIRECTLY:</b> Speak with Grandma on her known phone or landline immediately to reassure her.<br/>"
                    "<b>3. VERIFY FAMILY MEMBER:</b> Check directly with the real family member claimed in the call.<br/>"
                    "<b>4. CYBERCRIME HELPLINE:</b> Report fraudulent numbers to the National Cyber Crime Portal or call <b>1930</b> (India).",
                    body_style
                )
            ]
        ], colWidths=[7.2 * inch], style=[
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eff6ff")),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#3b82f6")),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ]),
        Spacer(1, 10),
        Paragraph("<i>Confidential incident report generated by FamilyShield AI. Audio data is protected under end-to-end privacy standards.</i>", meta_style)
    ]))

    doc.build(story)
    return str(output_path)

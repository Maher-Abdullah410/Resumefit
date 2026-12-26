"""Server-side PDF export (ReportLab) for Tailored Resumes, ATS-Safe & Designed Builder PDFs, and Invoices."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _safe(text: str) -> str:
    return escape(str(text or ""))


def build_tailored_resume_pdf(job_title: str, resume_text: str, accepted_rewrites: list[dict]) -> bytes:
    """Export the tailored resume text with accepted/edited rewrites applied as a clean ATS PDF."""
    updated = resume_text
    for rw in accepted_rewrites:
        replacement = rw.get("edited_bullet") or rw.get("rewritten_bullet")
        orig = rw.get("original_bullet")
        if orig and replacement and orig in updated:
            updated = updated.replace(orig, replacement)

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=LETTER,
        leftMargin=0.65 * inch, rightMargin=0.65 * inch,
        topMargin=0.6 * inch, bottomMargin=0.6 * inch,
        title=f"Tailored Resume - {job_title}",
    )
    styles = getSampleStyleSheet()
    body = ParagraphStyle("Body", parent=styles["Normal"], fontName="Helvetica", fontSize=10, leading=14, textColor=colors.HexColor("#0F172A"))
    heading = ParagraphStyle("Heading", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, spaceBefore=10, spaceAfter=4, textColor=colors.HexColor("#1E1B4B"))

    story = []
    for raw_line in updated.splitlines():
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 5))
        elif line.isupper() and 3 <= len(line) <= 40:
            story.append(Paragraph(_safe(line), heading))
        else:
            story.append(Paragraph(_safe(line), body))

    doc.build(story)
    return buf.getvalue()


def build_builder_pdf(
    *,
    title: str,
    template: str,
    sections: dict,
    mode: str = "ats_safe",
    photo_bytes: bytes | None = None,
) -> bytes:
    """Generate ATS-Safe (single-column, no photo/tables/icons) or Designed PDF."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=LETTER,
        leftMargin=0.6 * inch, rightMargin=0.6 * inch,
        topMargin=0.55 * inch, bottomMargin=0.55 * inch,
        title=title,
    )
    styles = getSampleStyleSheet()
    accent = colors.HexColor("#4F46E5") if (mode == "designed" and template == "modern") else colors.HexColor("#0F172A")

    name_style = ParagraphStyle("Name", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=accent, alignment=0)
    sub_style = ParagraphStyle("Sub", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5, leading=13, textColor=colors.HexColor("#475569"))
    sec_style = ParagraphStyle("Sec", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14, spaceBefore=10, spaceAfter=4, textColor=accent)
    item_head = ParagraphStyle("ItemHead", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=10, leading=13, spaceBefore=4, textColor=colors.HexColor("#0F172A"))
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontName="Helvetica", fontSize=9.8, leading=13.5, textColor=colors.HexColor("#1E293B"))
    bullet_style = ParagraphStyle("Bullet", parent=body_style, leftIndent=12)

    p = sections.get("personal_info") or {}
    full_name = p.get("full_name") or title
    contact_parts = [p.get("email"), p.get("phone"), p.get("city"), p.get("linkedin"), p.get("github"), p.get("portfolio")]
    contact_line = " | ".join(str(x).strip() for x in contact_parts if x and str(x).strip())

    story = []

    # ATS-Safe MUST omit photo and tables strictly
    if mode == "designed" and template in ("classic", "modern") and photo_bytes:
        img = Image(BytesIO(photo_bytes), width=0.85 * inch, height=0.85 * inch)
        header_left = [Paragraph(_safe(full_name), name_style), Paragraph(_safe(contact_line), sub_style)]
        tbl = Table([[header_left, img]], colWidths=[5.9 * inch, 1.1 * inch])
        tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        story.append(tbl)
    else:
        story.append(Paragraph(_safe(full_name), name_style))
        if contact_line:
            story.append(Paragraph(_safe(contact_line), sub_style))

    if mode == "designed":
        story.append(Spacer(1, 4))
        story.append(HRFlowable(width="100%", thickness=1, color=accent))

    summary = (sections.get("summary") or "").strip()
    if summary:
        story.append(Paragraph("SUMMARY", sec_style))
        story.append(Paragraph(_safe(summary), body_style))

    education = sections.get("education") or []
    if education:
        story.append(Paragraph("EDUCATION", sec_style))
        for ed in education:
            line = " — ".join(x for x in [ed.get("degree"), ed.get("institution"), ed.get("graduation_date")] if x)
            if line:
                story.append(Paragraph(_safe(line), item_head))
            extras = []
            if ed.get("cgpa"):
                extras.append(f"CGPA: {ed['cgpa']}")
            if ed.get("coursework"):
                extras.append(f"Coursework: {ed['coursework']}")
            if extras:
                story.append(Paragraph(_safe(" | ".join(extras)), body_style))

    projects = sections.get("projects") or []
    if projects:
        story.append(Paragraph("PROJECTS", sec_style))
        for proj in projects:
            head = " | ".join(x for x in [proj.get("name"), proj.get("tech_stack"), proj.get("link")] if x)
            if head:
                story.append(Paragraph(_safe(head), item_head))
            for b in proj.get("bullets") or []:
                if str(b).strip():
                    story.append(Paragraph(f"• {_safe(str(b).strip())}", bullet_style))

    experience = sections.get("experience") or []
    if experience:
        story.append(Paragraph("EXPERIENCE", sec_style))
        for exp in experience:
            head = " | ".join(x for x in [exp.get("role"), exp.get("organization"), exp.get("dates")] if x)
            if head:
                story.append(Paragraph(_safe(head), item_head))
            for b in exp.get("bullets") or []:
                if str(b).strip():
                    story.append(Paragraph(f"• {_safe(str(b).strip())}", bullet_style))

    skills = sections.get("skills") or {}
    if isinstance(skills, dict) and any(skills.values()):
        story.append(Paragraph("SKILLS", sec_style))
        for cat, items in skills.items():
            if items:
                label = cat.replace("_", " ").title()
                story.append(Paragraph(f"<b>{_safe(label)}:</b> {_safe(', '.join(str(i) for i in items))}", body_style))

    opt = sections.get("optional_sections") or {}
    for key, heading_txt in (
        ("certifications", "CERTIFICATIONS"),
        ("achievements", "ACHIEVEMENTS"),
        ("extracurriculars", "EXTRACURRICULAR ACTIVITIES"),
    ):
        vals = [str(v).strip() for v in (opt.get(key) or []) if str(v).strip()]
        if vals:
            story.append(Paragraph(heading_txt, sec_style))
            for v in vals:
                story.append(Paragraph(f"• {_safe(v)}", bullet_style))

    if opt.get("references_enabled") and opt.get("references"):
        story.append(Paragraph("REFERENCES", sec_style))
        for ref in opt.get("references") or []:
            if str(ref).strip():
                story.append(Paragraph(f"• {_safe(str(ref).strip())}", bullet_style))

    doc.build(story)
    return buf.getvalue()


def build_invoice_pdf(
    *,
    invoice_number: str,
    plan_name: str,
    amount_label: str,
    provider: str,
    status: str,
    created_at_str: str,
    user_email: str,
) -> bytes:
    """Generate a downloadable Billing Invoice / Receipt PDF."""
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=LETTER, leftMargin=0.75 * inch, rightMargin=0.75 * inch, topMargin=0.75 * inch)
    styles = getSampleStyleSheet()
    title = ParagraphStyle("InvTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, textColor=colors.HexColor("#4F46E5"), alignment=0)
    normal = styles["Normal"]

    story = [
        Paragraph("ResumeFit Invoice / Payment Receipt", title),
        Spacer(1, 8),
        Paragraph("<b>TEST MODE NOTICE:</b> No real money was charged for this university project transaction.", normal),
        Spacer(1, 16),
        Paragraph(f"<b>Invoice Number:</b> {_safe(invoice_number)}", normal),
        Paragraph(f"<b>Date:</b> {_safe(created_at_str)}", normal),
        Paragraph(f"<b>Customer:</b> {_safe(user_email)}", normal),
        Paragraph(f"<b>Plan:</b> {_safe(plan_name)}", normal),
        Paragraph(f"<b>Amount:</b> {_safe(amount_label)}", normal),
        Paragraph(f"<b>Payment Gateway:</b> {_safe(provider)}", normal),
        Paragraph(f"<b>Status:</b> {_safe(status.upper())}", normal),
    ]
    doc.build(story)
    return buf.getvalue()

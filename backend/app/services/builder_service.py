"""Beginner Resume Builder content-rule validator and plain-text renderer."""
import re

_CNIC_RE = re.compile(r"\b\d{5}-\d{7}-\d\b")
_SENSITIVE_TERMS = (
    ("date of birth", "Leave out date of birth; employers do not need your age on an ATS resume."),
    ("dob", "Leave out date of birth (DOB)."),
    ("marital status", "Leave out marital status."),
    ("married", "Leave out marital status."),
    ("religion", "Leave out religion."),
    ("passport", "Leave out passport/CNIC numbers for privacy."),
    ("cnic", "Leave out CNIC numbers for privacy."),
    ("house no", "Use City/Country only instead of a full street address."),
    ("street", "Use City/Country only instead of a full street address."),
    ("references available upon request", "Leave out 'References available upon request'."),
)
_BASIC_TOOLS = ("ms word", "microsoft word", "typing", "internet browsing", "ms office", "powerpoint")
_WEAK_STARTS = ("worked on", "helped with", "responsible for", "did ", "made a", "assisted with")
_SKILL_RATING_RE = re.compile(r"\b\d{1,3}\s*%|/\s*10\b")


def validate_builder_content(sections: dict) -> list[dict]:
    """Inspect Resume Builder sections and return non-blocking guidance warnings (FR-26)."""
    warnings: list[dict] = []
    personal = sections.get("personal_info") or {}
    summary = sections.get("summary") or ""
    education = sections.get("education") or []
    projects = sections.get("projects") or []
    experience = sections.get("experience") or []
    skills = sections.get("skills") or {}
    optional_sections = sections.get("optional_sections") or {}

    all_free_text = " ".join([
        str(personal.get("city", "")),
        summary,
        " ".join(str(p.get("description", "")) + " " + " ".join(p.get("bullets", [])) for p in projects),
        " ".join(str(e.get("description", "")) + " " + " ".join(e.get("bullets", [])) for e in experience),
    ]).casefold()

    if _CNIC_RE.search(all_free_text):
        warnings.append({
            "section": "general",
            "severity": "warning",
            "message": "Detected a CNIC-like ID number. Remove national ID numbers from your resume.",
        })

    for term, msg in _SENSITIVE_TERMS:
        if re.search(rf"\b{re.escape(term)}\b", all_free_text):
            warnings.append({"section": "general", "severity": "warning", "message": msg})

    # Education checks (weak CGPA & high school once in university)
    has_university = any(
        any(k in str(ed.get("degree", "")).lower() for k in ("bachelor", "bs", "bsc", "master", "ms", "be"))
        for ed in education
    )
    for ed in education:
        cgpa_raw = str(ed.get("cgpa", "")).strip()
        if cgpa_raw:
            try:
                val = float(cgpa_raw.split("/")[0].strip())
                if val < 3.0:
                    warnings.append({
                        "section": "education",
                        "severity": "tip",
                        "message": "Consider leaving CGPA out if it is below 3.0.",
                    })
            except ValueError:
                pass
        deg_lower = str(ed.get("degree", "")).lower()
        if has_university and any(k in deg_lower for k in ("matric", "high school", "o-level", "a-level", "intermediate", "fsc")):
            warnings.append({
                "section": "education",
                "severity": "tip",
                "message": "You can omit high school/matriculation grades once enrolled in university.",
            })

    # Weak or vague bullets in Projects & Experience
    for sec_name, entries in (("projects", projects), ("experience", experience)):
        for entry in entries:
            bullets = entry.get("bullets") or []
            for b in bullets:
                b_str = str(b).strip()
                b_low = b_str.casefold()
                if b_str and (len(b_str.split()) < 6 or any(b_low.startswith(w) for w in _WEAK_STARTS)):
                    warnings.append({
                        "section": sec_name,
                        "severity": "tip",
                        "message": (
                            f"Bullet '{b_str[:50]}...' looks vague. Try: Action verb + what you built + "
                            "technology + measurable result."
                        ),
                    })

    # Skills checks (basic office tools & percentage bars)
    flat_skills = []
    if isinstance(skills, dict):
        for vals in skills.values():
            if isinstance(vals, list):
                flat_skills.extend(str(v) for v in vals)
    for sk in flat_skills:
        low = sk.casefold().strip()
        if any(tool in low for tool in _BASIC_TOOLS):
            warnings.append({
                "section": "skills",
                "severity": "warning",
                "message": f"Remove basic office tool '{sk}'; focus on programming, frameworks, databases, and dev tools.",
            })
        if _SKILL_RATING_RE.search(low):
            warnings.append({
                "section": "skills",
                "severity": "warning",
                "message": f"Avoid skill percentages/ratings ('{sk}'). Use plain skill names instead.",
            })

    if optional_sections.get("references_enabled"):
        warnings.append({
            "section": "optional",
            "severity": "tip",
            "message": "Add references only if the job posting explicitly asks for them.",
        })

    # Deduplicate identical messages
    seen: set[str] = set()
    unique: list[dict] = []
    for w in warnings:
        if w["message"] not in seen:
            seen.add(w["message"])
            unique.append(w)
    return unique


def render_builder_resume_text(title: str, sections: dict) -> str:
    """Render structured Resume Builder sections into clean ATS text (Projects before Experience)."""
    lines: list[str] = []
    p = sections.get("personal_info") or {}
    name = p.get("full_name") or title
    if name:
        lines.append(str(name).strip())
    contact_parts = [
        p.get("email"), p.get("phone"), p.get("city"),
        p.get("linkedin"), p.get("github"), p.get("portfolio"),
    ]
    contact_line = " | ".join(str(c).strip() for c in contact_parts if c and str(c).strip())
    if contact_line:
        lines.append(contact_line)

    summary = (sections.get("summary") or "").strip()
    if summary:
        lines.extend(["", "SUMMARY", summary])

    education = sections.get("education") or []
    if education:
        lines.extend(["", "EDUCATION"])
        for ed in education:
            head = " - ".join(x for x in [ed.get("degree"), ed.get("institution"), ed.get("graduation_date")] if x)
            if head:
                lines.append(head)
            if ed.get("cgpa"):
                lines.append(f"CGPA: {ed['cgpa']}")
            if ed.get("coursework"):
                lines.append(f"Relevant Coursework: {ed['coursework']}")

    projects = sections.get("projects") or []
    if projects:
        lines.extend(["", "PROJECTS"])
        for proj in projects:
            header = " | ".join(x for x in [proj.get("name"), proj.get("tech_stack"), proj.get("link")] if x)
            if header:
                lines.append(header)
            for b in proj.get("bullets") or []:
                if str(b).strip():
                    lines.append(f"- {str(b).strip()}")

    experience = sections.get("experience") or []
    if experience:
        lines.extend(["", "EXPERIENCE"])
        for exp in experience:
            header = " | ".join(x for x in [exp.get("role"), exp.get("organization"), exp.get("dates")] if x)
            if header:
                lines.append(header)
            for b in exp.get("bullets") or []:
                if str(b).strip():
                    lines.append(f"- {str(b).strip()}")

    skills = sections.get("skills") or {}
    if isinstance(skills, dict) and any(skills.values()):
        lines.extend(["", "SKILLS"])
        for category, items in skills.items():
            if items:
                label = category.replace("_", " ").title()
                lines.append(f"{label}: {', '.join(str(i) for i in items if str(i).strip())}")

    opt = sections.get("optional_sections") or {}
    for key, heading in (
        ("certifications", "CERTIFICATIONS"),
        ("achievements", "ACHIEVEMENTS"),
        ("extracurriculars", "EXTRACURRICULAR ACTIVITIES"),
    ):
        vals = [str(v).strip() for v in (opt.get(key) or []) if str(v).strip()]
        if vals:
            lines.extend(["", heading])
            for v in vals:
                lines.append(f"- {v}")

    if opt.get("references_enabled") and opt.get("references"):
        lines.extend(["", "REFERENCES"])
        for ref in opt.get("references") or []:
            if str(ref).strip():
                lines.append(f"- {str(ref).strip()}")

    return "\n".join(lines).strip()

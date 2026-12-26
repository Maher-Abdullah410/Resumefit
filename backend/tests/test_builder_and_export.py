from io import BytesIO

from PIL import Image
from PyPDF2 import PdfReader

from tests.conftest import login, register


def _auth_headers(client, email="builder@example.com"):
    register(client, email=email)
    token = login(client, email=email).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _upgrade_to_pro(client, db, email="builder@example.com"):
    from datetime import timedelta
    from sqlalchemy import select
    from app.cli import ensure_default_plans
    from app.core.security import utcnow
    from app.models.billing import Plan, Subscription
    from app.models.user import User

    ensure_default_plans(db)
    user = db.scalar(select(User).where(User.email == email))
    pro = db.scalar(select(Plan).where(Plan.code == "pro_monthly"))
    now = utcnow()
    db.add(
        Subscription(
            user_id=user.id,
            plan_id=pro.id,
            provider="local_sandbox",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )
    )
    db.commit()


def _make_png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (100, 100), color=(79, 70, 229)).save(buf, format="PNG")
    return buf.getvalue()


def test_builder_ai_assist_returns_generated_content(client, monkeypatch):
    headers = _auth_headers(client, email="builder-ai@example.com")
    calls = {}

    def fake_builder_ai_assist(mode, target_role, supplied_data, **kwargs):
        calls.update(mode=mode, target_role=target_role, supplied_data=supplied_data)
        return {
            "content": "Entry-level Python developer with practical API experience.",
            "items": [],
            "questions": [],
            "hallucination_flags": [],
        }

    monkeypatch.setattr("app.api.v1.builder.builder_ai_assist", fake_builder_ai_assist)
    response = client.post(
        "/api/v1/builder/ai/assist",
        headers=headers,
        json={
            "mode": "summary",
            "target_role": "Junior Python Developer",
            "supplied_data": {"experience": "Built a small practice API using Python."},
        },
    )

    assert response.status_code == 200
    assert response.json()["content"].startswith("Entry-level Python")
    assert calls["mode"] == "summary"
    assert calls["target_role"] == "Junior Python Developer"


def test_builder_crud_duplicate_warnings_and_ats_safe_export(client):
    headers = _auth_headers(client)
    payload = {
        "title": "Fresh Grad SWE Resume",
        "target_role": "Junior Backend Developer",
        "template": "ats_safe",
        "include_photo": False,
        "sections": {
            "personal_info": {
                "full_name": "Ali Raza",
                "email": "ali@example.com",
                "phone": "+92-300-1234567",
                "city": "Lahore",
                "github": "https://github.com/aliraza",
            },
            "summary": "Computer science graduate building Python and FastAPI web services.",
            "education": [
                {"degree": "BS Software Engineering", "institution": "PTUT", "graduation_date": "2026", "cgpa": "2.8"}
            ],
            "projects": [
                {
                    "name": "ResumeFit",
                    "tech_stack": "FastAPI, React, PostgreSQL",
                    "bullets": ["Worked on a website", "Engineered REST APIs with FastAPI and PostgreSQL handling 100 users."],
                }
            ],
            "experience": [],
            "skills": {"languages": ["Python", "SQL"], "tools": ["MS Word"]},
            "optional_sections": {"references_enabled": True, "references": ["Dr. Khan"]},
        },
    }

    created = client.post("/api/v1/builder/resumes", headers=headers, json=payload)
    assert created.status_code == 201
    data = created.json()
    rid = data["id"]
    msgs = " ".join(w["message"] for w in data["warnings"]).lower()
    assert "below 3.0" in msgs
    assert "ms word" in msgs
    assert "vague" in msgs
    assert "references" in msgs
    # Projects appear before Experience in rendered text
    assert "PROJECTS" in data["rendered_text"]

    # Free plan allows 1 saved resume -> 2nd duplicate returns 402
    dup = client.post(f"/api/v1/builder/resumes/{rid}/duplicate", headers=headers)
    assert dup.status_code == 402

    # ATS-Safe PDF export succeeds on Free plan
    pdf_resp = client.get(f"/api/v1/builder/resumes/{rid}/pdf?mode=ats_safe", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF-")
    reader = PdfReader(BytesIO(pdf_resp.content))
    assert "Ali Raza" in reader.pages[0].extract_text()

    # Designed PDF export requires Pro plan
    designed_resp = client.get(f"/api/v1/builder/resumes/{rid}/pdf?mode=designed", headers=headers)
    assert designed_resp.status_code == 402


def test_builder_pro_photo_upload_encryption_and_send_to_analyzer(client, db, monkeypatch):
    headers = _auth_headers(client, "probuilder@example.com")
    _upgrade_to_pro(client, db, "probuilder@example.com")

    created = client.post(
        "/api/v1/builder/resumes",
        headers=headers,
        json={
            "title": "Modern Pro Resume",
            "target_role": "Full-Stack Developer",
            "template": "modern",
            "include_photo": False,
            "sections": {
                "personal_info": {"full_name": "Sara Khan", "email": "sara@example.com", "phone": "+923001112233"},
                "summary": "Full-stack developer experienced in Python, React, Docker, and PostgreSQL.",
                "education": [{"degree": "BS Computer Science", "institution": "PTUT", "graduation_date": "2026"}],
                "projects": [{"name": "ShopAPI", "tech_stack": "FastAPI, Docker", "bullets": ["Built REST APIs with FastAPI, PostgreSQL, and Docker."]}],
                "skills": {"languages": ["Python", "JavaScript"], "frameworks": ["React", "FastAPI"]},
            },
        },
    )
    assert created.status_code == 201
    rid = created.json()["id"]

    # Reject non-image photo
    bad = client.post(
        f"/api/v1/builder/resumes/{rid}/photo",
        headers=headers,
        files={"file": ("hack.txt", b"not-an-image", "text/plain")},
    )
    assert bad.status_code == 400

    # Upload valid PNG
    up = client.post(
        f"/api/v1/builder/resumes/{rid}/photo",
        headers=headers,
        data={"crop_shape": "circle"},
        files={"file": ("avatar.png", _make_png_bytes(), "image/png")},
    )
    assert up.status_code == 200
    assert up.json()["crop_shape"] == "circle"

    # Fetch decrypted photo
    got = client.get(f"/api/v1/builder/resumes/{rid}/photo", headers=headers)
    assert got.status_code == 200 and got.content.startswith(b"\x89PNG")

    # Export Designed PDF with photo
    designed = client.get(f"/api/v1/builder/resumes/{rid}/pdf?mode=designed", headers=headers)
    assert designed.status_code == 200 and designed.content.startswith(b"%PDF-")

    # Send to ATS Analyzer
    monkeypatch.setattr(
        "app.api.v1.builder.generate_resume_suggestions",
        lambda _r, _j: ["Add Docker metrics."],
    )
    analyzed = client.post(
        f"/api/v1/builder/resumes/{rid}/send-to-analyzer",
        headers=headers,
        json={
            "job_title": "Backend Intern",
            "job_description": "Looking for a developer skilled in Python, FastAPI, React, PostgreSQL, Docker, and REST APIs.",
        },
    )
    assert analyzed.status_code == 201
    body = analyzed.json()
    assert body["source"] == "built"
    assert body["template_used"] == "modern"
    assert body["ats_score"] > 0
    assert "keyword_score" in body and "formatting_score" in body and "completeness_score" in body

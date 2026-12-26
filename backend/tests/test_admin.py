import pyotp
from sqlalchemy import select

from app.core.security import hash_password, utcnow
from app.models.user import User
from tests.conftest import GOOD_PASSWORD, login, register


def _user_headers(client, email="normal@example.com"):
    register(client, email=email)
    token = login(client, email=email).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _make_admin(client, db, email="admin@example.com", password="Admin!StrongPass99"):
    admin = User(
        email=email,
        full_name="Admin User",
        password_hash=hash_password(password),
        role="admin",
        consent_at=utcnow(),
    )
    db.add(admin)
    db.commit()
    token = login(client, email=email, password=password).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, admin


def test_normal_user_gets_403_on_all_admin_endpoints(client):
    headers = _user_headers(client)
    endpoints = [
        ("GET", "/api/v1/admin/dashboard"),
        ("GET", "/api/v1/admin/reviews"),
        ("GET", "/api/v1/admin/analytics"),
        ("GET", "/api/v1/admin/scoring-config"),
        ("GET", "/api/v1/admin/users"),
        ("GET", "/api/v1/admin/payments"),
        ("GET", "/api/v1/admin/audit-logs"),
        ("GET", "/api/v1/admin/audit-logs/export.csv"),
    ]
    for method, url in endpoints:
        resp = client.request(method, url, headers=headers)
        assert resp.status_code == 403, f"Expected 403 on {method} {url}, got {resp.status_code}"


def test_admin_totp_2fa_and_review_quality_check_and_reveal_audit(client, db, monkeypatch):
    user_headers = _user_headers(client, "student@ptut.edu.pk")
    monkeypatch.setattr("app.api.v1.analyses.generate_resume_suggestions", lambda _r, _j: ["Add metrics."])

    created = client.post(
        "/api/v1/analyses",
        headers=user_headers,
        json={
            "job_title": "Python Intern",
            "resume_text": (
                "Student Name\nstudent@ptut.edu.pk | +92-300-5551234\n"
                "SUMMARY\nCS student with Python and SQL projects.\n"
                "EDUCATION\nBS Software Engineering, PTUT\n"
                "SKILLS\nPython, SQL, Git\n"
                "PROJECTS\n- Built REST API with Python and SQL."
            ),
            "job_description": "Seeking Python, FastAPI, Docker, PostgreSQL intern with Git skills.",
        },
    )
    assert created.status_code == 201
    analysis_id = created.json()["id"]

    admin_headers, admin = _make_admin(client, db)

    # Enable TOTP 2FA for admin and verify login requires TOTP
    setup = client.post("/api/v1/auth/2fa/setup", headers=admin_headers).json()
    totp = pyotp.TOTP(setup["secret"])
    verify = client.post("/api/v1/auth/2fa/verify", headers=admin_headers, json={"code": totp.now()})
    assert verify.status_code == 200 and verify.json()["totp_enabled"] is True

    no_code_login = login(client, email=admin.email, password="Admin!StrongPass99")
    assert no_code_login.status_code == 401 and no_code_login.json()["error"]["code"] == "TOTP_REQUIRED"
    ok_login = login(client, email=admin.email, password="Admin!StrongPass99", totp_code=totp.now())
    assert ok_login.status_code == 200

    # Dashboard KPIs
    dash = client.get("/api/v1/admin/dashboard", headers=admin_headers)
    assert dash.status_code == 200 and dash.json()["total_analyses"] == 1

    # Masked reviews list
    reviews = client.get("/api/v1/admin/reviews", headers=admin_headers)
    assert reviews.status_code == 200
    item = reviews.json()["items"][0]
    assert "student@ptut.edu.pk" not in item["user_masked"]
    assert "***" in item["user_masked"]

    # Score Quality Check (masked by default)
    detail = client.get(f"/api/v1/admin/reviews/{analysis_id}", headers=admin_headers)
    assert detail.status_code == 200
    dq = detail.json()
    assert dq["is_consistent"] is True
    assert dq["is_masked"] is True
    assert "[EMAIL REDACTED]" in dq["masked_resume_text"]
    assert dq["improvement_potential"]["max_achievable_score"] >= dq["stored_score"]

    # Reveal requires reason and creates AuditLog entry
    revealed = client.post(
        f"/api/v1/admin/reviews/{analysis_id}/reveal",
        headers=admin_headers,
        json={"reason": "Investigating student support ticket #42"},
    )
    assert revealed.status_code == 200
    assert "student@ptut.edu.pk" in revealed.json()["unmasked_resume_text"]

    # Mark reviewed & check audit logs + CSV export
    marked = client.patch(
        f"/api/v1/admin/reviews/{analysis_id}/status",
        headers=admin_headers,
        json={"review_status": "reviewed", "admin_note": "Score verified accurate."},
    )
    assert marked.status_code == 200

    logs = client.get("/api/v1/admin/audit-logs", headers=admin_headers).json()["items"]
    actions = {entry["action"] for entry in logs}
    assert {"reveal_resume_content", "mark_review_reviewed"} <= actions

    csv_resp = client.get("/api/v1/admin/audit-logs/export.csv", headers=admin_headers)
    assert csv_resp.status_code == 200 and "reveal_resume_content" in csv_resp.text


def test_admin_manual_payment_approval_user_suspend_and_scoring_weights(client, db):
    user_headers = _user_headers(client, "buyer@ptut.edu.pk")
    payment = client.post(
        "/api/v1/billing/manual-payment",
        headers=user_headers,
        data={"plan_code": "pro_monthly", "reference_note": "Bank TX 777"},
        files={"file": ("receipt.png", b"\x89PNG\r\n\x1a\n" + b"0" * 32, "image/png")},
    ).json()

    admin_headers, _ = _make_admin(client, db)
    approved = client.post(
        f"/api/v1/admin/payments/{payment['id']}/approve-manual",
        headers=admin_headers,
        json={"note": "Verified bank slip"},
    )
    assert approved.status_code == 200 and approved.json()["status"] == "succeeded"

    # Buyer now has active Pro subscription
    sub = client.get("/api/v1/billing/subscription", headers=user_headers)
    assert sub.json()["plan_code"] == "pro_monthly"

    # Suspend user -> blocks login
    buyer = db.scalar(select(User).where(User.email == "buyer@ptut.edu.pk"))
    susp = client.patch(
        f"/api/v1/admin/users/{buyer.id}/suspend",
        headers=admin_headers,
        json={"is_suspended": True, "reason": "Policy test"},
    )
    assert susp.status_code == 200
    assert login(client, email="buyer@ptut.edu.pk", password=GOOD_PASSWORD).status_code == 403

    # Update scoring weights with confirmation & inspect analytics
    w = client.put(
        "/api/v1/admin/scoring-config",
        headers=admin_headers,
        json={"keyword_weight": 0.6, "formatting_weight": 0.2, "completeness_weight": 0.2, "confirm": True},
    )
    assert w.status_code == 200
    analytics = client.get("/api/v1/admin/analytics", headers=admin_headers)
    assert analytics.status_code == 200 and "histogram" in analytics.json()

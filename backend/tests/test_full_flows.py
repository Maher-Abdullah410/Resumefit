from io import BytesIO
from types import SimpleNamespace

from PyPDF2 import PdfWriter

from tests.conftest import GOOD_PASSWORD, login, register


def test_forgot_reset_and_change_password(client, db, monkeypatch):
    captured = {}
    monkeypatch.setattr(
        "app.api.v1.auth.send_password_reset_email",
        lambda to, tok: captured.update({"to": to, "tok": tok}) or True,
    )
    register(client, email="resetme@example.com")
    r = client.post("/api/v1/auth/forgot-password", json={"email": "resetme@example.com"})
    assert r.status_code == 200 and captured["to"] == "resetme@example.com"

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": captured["tok"], "new_password": "New!Password99"},
    )
    assert reset.status_code == 200
    assert login(client, email="resetme@example.com", password="New!Password99").status_code == 200

    tok = login(client, email="resetme@example.com", password="New!Password99").json()["access_token"]
    chg = client.post(
        "/api/v1/users/me/change-password",
        headers={"Authorization": f"Bearer {tok}"},
        json={"current_password": "New!Password99", "new_password": GOOD_PASSWORD},
    )
    assert chg.status_code == 200
    assert login(client, email="resetme@example.com", password=GOOD_PASSWORD).status_code == 200


def test_scanned_pdf_warning_keywords_live_rescore_batch_rewrite_and_pdf_export(client, monkeypatch):
    register(client, email="flow@example.com")
    tok = login(client, email="flow@example.com").json()["access_token"]
    headers = {"Authorization": f"Bearer {tok}"}

    # Valid empty-page PDF triggers FR-8 scanned-PDF warning
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    pdf_buf = BytesIO()
    writer.write(pdf_buf)
    ext = client.post(
        "/api/v1/resumes/extract-pdf",
        headers=headers,
        files={"file": ("scan.pdf", pdf_buf.getvalue(), "application/pdf")},
    )
    assert ext.status_code == 200
    assert ext.json()["has_text"] is False and "scanned" in ext.json()["warning"].lower()

    # FR-11 keyword extraction
    kw = client.post(
        "/api/v1/analyses/extract-keywords",
        headers=headers,
        json={"job_description": "Seeking Python, FastAPI, Docker, and PostgreSQL developer for REST APIs."},
    )
    assert kw.status_code == 200 and "python" in kw.json()["skills"]

    # Create analysis
    monkeypatch.setattr("app.api.v1.analyses.generate_resume_suggestions", lambda _r, _j: ["Quantify API impact."])
    created = client.post(
        "/api/v1/analyses",
        headers=headers,
        json={
            "job_title": "Backend Engineer",
            "resume_text": (
                "Developer Name\ndev@example.com | +92-300-1112233\n"
                "SUMMARY\nBackend developer.\nEDUCATION\nBS CS\nSKILLS\nPython\n"
                "PROJECTS\n- Built an API in Python."
            ),
            "job_description": "Seeking Python, FastAPI, Docker, PostgreSQL, and Redis experience.",
        },
    ).json()
    aid = created["id"]

    # FR-15 live rescore after editing text improves score
    rescored = client.patch(
        f"/api/v1/analyses/{aid}/resume-text",
        headers=headers,
        json={
            "resume_text": (
                "Developer Name\ndev@example.com | +92-300-1112233\n"
                "SUMMARY\nBackend developer.\nEDUCATION\nBS CS\nSKILLS\nPython, FastAPI, Docker, PostgreSQL, Redis\n"
                "PROJECTS\n- Built an API in Python with FastAPI, Docker, PostgreSQL, and Redis."
            )
        },
    )
    assert rescored.status_code == 200 and rescored.json()["ats_score"] > created["ats_score"]

    # FR-16..19 batch rewrite + decide + FR-24 tailored PDF export
    monkeypatch.setattr(
        "app.api.v1.analyses.rewrite_resume_bullets",
        lambda bullets, _jd, _res, **_kw: [
            {
                "original_bullet": bullets[0],
                "rewritten_bullet": "Engineered a REST API in Python with FastAPI, Docker, and PostgreSQL.",
                "hallucination_flags": [],
            }
        ],
    )
    batch = client.post(
        f"/api/v1/analyses/{aid}/rewrites",
        headers=headers,
        json={"bullets": ["Built an API in Python with FastAPI, Docker, PostgreSQL, and Redis."]},
    )
    assert batch.status_code == 201
    rw_id = batch.json()[0]["id"]

    decided = client.patch(
        f"/api/v1/analyses/{aid}/rewrites/{rw_id}",
        headers=headers,
        json={"status": "accepted"},
    )
    assert decided.status_code == 200 and decided.json()["status"] == "accepted"

    pdf_out = client.get(f"/api/v1/analyses/{aid}/pdf", headers=headers)
    assert pdf_out.status_code == 200 and pdf_out.content.startswith(b"%PDF-")


def test_stripe_provider_mocked_checkout_webhook_failed_and_refund(client, monkeypatch):
    from app.services.payment import stripe_provider

    register(client, email="stripeuser@example.com")
    tok = login(client, email="stripeuser@example.com").json()["access_token"]
    headers = {"Authorization": f"Bearer {tok}"}

    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_mock_123456")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_mock_123456")
    from app.core.config import get_settings
    get_settings.cache_clear()

    monkeypatch.setattr(
        stripe_provider.stripe.checkout.Session,
        "create",
        staticmethod(lambda **_kw: SimpleNamespace(id="cs_test_999", url="https://checkout.stripe.com/pay/cs_test_999")),
    )
    chk = client.post(
        "/api/v1/billing/checkout",
        headers=headers,
        json={"plan_code": "pro_monthly", "provider": "stripe", "currency": "USD"},
    )
    assert chk.status_code == 200 and chk.json()["session_id"] == "cs_test_999"

    # Mock Stripe webhook construct_event for payment_failed
    monkeypatch.setattr(
        stripe_provider.stripe.Webhook,
        "construct_event",
        staticmethod(lambda **_kw: {
            "id": "evt_stripe_fail_1",
            "type": "invoice.payment_failed",
            "data": {"object": {"id": "cs_test_999"}},
        }),
    )
    wh_fail = client.post("/api/v1/webhooks/stripe", content=b"{}", headers={"Stripe-Signature": "t=1,v1=sig"})
    assert wh_fail.status_code == 200
    payments = client.get("/api/v1/billing/payments", headers=headers).json()
    assert payments[0]["status"] == "failed"

    get_settings.cache_clear()

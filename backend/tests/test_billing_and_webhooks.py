import json
from io import BytesIO

from app.services.payment.local_sandbox import LocalSandboxProvider
from tests.conftest import GOOD_PASSWORD, login, register


def _auth(client, email="payer@example.com"):
    register(client, email=email)
    token = login(client, email=email).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_plans_usage_limits_and_free_quota_enforcement(client, monkeypatch):
    headers = _auth(client)
    plans = client.get("/api/v1/billing/plans")
    assert plans.status_code == 200
    assert {p["code"] for p in plans.json()} == {"free", "pro_monthly", "pro_yearly"}

    monkeypatch.setattr("app.api.v1.analyses.generate_resume_suggestions", lambda _r, _j: [])
    payload = {
        "resume_text": "Python FastAPI developer with PostgreSQL and Docker experience building scalable backend services and APIs.",
        "job_description": "Seeking a Python FastAPI developer with PostgreSQL, Docker, and REST API experience.",
    }
    # Free tier allows 3 analyses per month
    for _ in range(3):
        r = client.post("/api/v1/analyses", headers=headers, json=payload)
        assert r.status_code == 201
    blocked = client.post("/api/v1/analyses", headers=headers, json=payload)
    assert blocked.status_code == 402
    assert blocked.json()["error"]["code"] == "PLAN_LIMIT_REACHED"


def test_local_sandbox_checkout_webhook_idempotency_cancel_and_invoice(client):
    headers = _auth(client, "pro@example.com")
    chk = client.post(
        "/api/v1/billing/checkout",
        headers=headers,
        json={"plan_code": "pro_monthly", "provider": "local_sandbox", "currency": "PKR"},
    )
    assert chk.status_code == 200
    session_id = chk.json()["session_id"]

    # Unsigned webhook is rejected
    bad_wh = client.post("/api/v1/webhooks/local", content=b"{}", headers={"X-Local-Signature": "wrong"})
    assert bad_wh.status_code == 400

    # Valid signed webhook activates Pro subscription
    event_body = json.dumps({
        "event_id": "evt_local_001",
        "event_type": "checkout.session.completed",
        "data": {"id": session_id, "metadata": {"plan_code": "pro_monthly"}},
    }).encode("utf-8")
    sig = LocalSandboxProvider().sign_payload(event_body)
    wh1 = client.post("/api/v1/webhooks/local", content=event_body, headers={"X-Local-Signature": sig})
    assert wh1.status_code == 200 and wh1.json()["duplicate"] is False

    # Replay same event_id is idempotent
    wh2 = client.post("/api/v1/webhooks/local", content=event_body, headers={"X-Local-Signature": sig})
    assert wh2.status_code == 200 and wh2.json()["duplicate"] is True

    # Verify subscription is active
    sub = client.get("/api/v1/billing/subscription", headers=headers)
    assert sub.status_code == 200 and sub.json()["plan_code"] == "pro_monthly"

    # Download invoice PDF
    payments = client.get("/api/v1/billing/payments", headers=headers).json()
    assert len(payments) == 1 and payments[0]["status"] == "succeeded"
    inv = client.get(f"/api/v1/billing/payments/{payments[0]['id']}/invoice.pdf", headers=headers)
    assert inv.status_code == 200 and inv.content.startswith(b"%PDF-")

    # Cancel subscription -> access remains until period end
    cancel = client.post("/api/v1/billing/cancel", headers=headers)
    assert cancel.status_code == 200 and cancel.json()["cancel_at_period_end"] is True
    sub_after = client.get("/api/v1/billing/subscription", headers=headers)
    assert sub_after.json()["plan_code"] == "pro_monthly"

    # Account deletion cancels subscription, anonymizes payment record, and removes user
    deleted = client.request("DELETE", "/api/v1/users/me", headers=headers, json={"password": GOOD_PASSWORD})
    assert deleted.status_code == 204
    assert client.post("/api/v1/auth/login", json={"email": "pro@example.com", "password": GOOD_PASSWORD}).status_code == 401


def test_manual_payment_upload_validation(client):
    headers = _auth(client, "manual@example.com")
    bad = client.post(
        "/api/v1/billing/manual-payment",
        headers=headers,
        data={"plan_code": "pro_monthly", "reference_note": "Easypaisa TX 123"},
        files={"file": ("proof.txt", b"invalid", "text/plain")},
    )
    assert bad.status_code == 400

    ok = client.post(
        "/api/v1/billing/manual-payment",
        headers=headers,
        data={"plan_code": "pro_monthly", "reference_note": "Easypaisa TX 9988"},
        files={"file": ("proof.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF", "application/pdf")},
    )
    assert ok.status_code == 201 and ok.json()["status"] == "pending"

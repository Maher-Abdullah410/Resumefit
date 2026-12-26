# ResumeFit — AI Resume Tailorer, Real-Time ATS Simulator & Beginner Resume Builder

Final Year Project — Department of Software Engineering Technology, Punjab Tianjin University of Technology (PTUT).

ResumeFit helps job seekers, students, and fresh graduates evaluate resumes against job descriptions using a deterministic **50/25/25 ATS Simulator**, factual **LangChain + Google Gemini** bullet rewriting (with an automatic invented-facts post-check), an **8-step Beginner Resume Builder**, Freemium **Test-Mode Subscriptions** (Stripe Test Mode, Local Pakistan Safepay Sandbox, Manual Bank/Easypaisa Transfer), and a role-protected **Admin Panel** with privacy masking and immutable audit logs.

> **Disclaimers:**
> - ATS scores are deterministic preparation estimates, not hiring guarantees.
> - All payment gateways operate strictly in **Test Mode** (no real money is charged).

---

## Tech Stack
- **Frontend:** React 18 (Vite) + Tailwind CSS (Light & Dark Mode) + React Router + Lucide Icons + Vitest / React Testing Library
- **Backend:** FastAPI (Python 3.12), SQLAlchemy 2.x, Alembic migrations
- **PDF Extraction & Export:** PyPDF2 (extraction + magic-byte checks), ReportLab (ATS-Safe PDF, Designed PDF, Tailored Resume PDF, Billing Invoice PDF)
- **AI:** Google Gemini API via LangChain (`langchain-google-genai`), 3x retry, explicit no-invented-facts rule + post-check
- **Database:** PostgreSQL 15+
- **Security:** JWT (`<= 60` min access tokens), bcrypt cost 12, HttpOnly/Strict refresh token rotation with reuse detection, 5-attempt lockout, AES-256-GCM encryption at rest (resumes, photos, TOTP secrets, payment proofs), optional TOTP 2FA
- **DevOps:** Docker Compose (`frontend`, `backend`, `postgres`), daily PostgreSQL backup scripts (`scripts/backup_db.sh` & `scripts/backup_db.ps1`)

---

## Quick Start (Docker Compose)

1. Copy `.env.example` to `.env` (and `backend/.env`) and set `JWT_SECRET`, `ENCRYPTION_KEY`, `GEMINI_API_KEY`, and `ADMIN_PASSWORD`.
2. Start all services:
```bash
docker compose up --build
```
- Frontend: `http://localhost:5173`
- Backend API & OpenAPI Docs: `http://localhost:8000/docs`

---

## Local Development (Without Docker)

### 1. Database
Ensure PostgreSQL 15+ is running locally with `resumefit` and `resumefit_test` databases.

### 2. Backend
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.cli seed-defaults
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

To create or promote an initial Admin account (requires `ADMIN_EMAIL` and a strong `ADMIN_PASSWORD` in `backend/.env`):
```powershell
python -m app.cli seed-admin
```

### 3. Frontend
```powershell
cd frontend
npm install
npm run dev
```

---

## Running Automated Tests

### Backend (`pytest` against `TEST_DATABASE_URL`)
```powershell
cd backend
$env:TEST_DATABASE_URL = "postgresql+psycopg://resumefit:YOUR_PASSWORD@localhost:5432/resumefit_test"
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-fail-under=70
```

### Frontend (`Vitest`)
```powershell
cd frontend
npm test
npm run build
```

---

## Production Deployment & TLS 1.2+ Notes
- Terminate HTTPS/TLS 1.2+ at Nginx, Caddy, or a cloud load balancer in front of `frontend` and `backend`.
- Set `COOKIE_SECURE=true`, strong 32+ char `JWT_SECRET`, 32-byte base64 `ENCRYPTION_KEY`, and production `CORS_ORIGINS`.
- Schedule `scripts/backup_db.sh` (Linux) or `scripts/backup_db.ps1` (Windows) via cron / Task Scheduler daily (7-day retention).

---

## Documentation & Traceability
See [docs/SRS_ADDENDUM.md](docs/SRS_ADDENDUM.md) for use cases `UC-10`–`UC-16` and the complete `FR-1`–`FR-49` / `NFR-1`–`NFR-32` traceability matrix.

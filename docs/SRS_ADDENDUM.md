# ResumeFit — SRS Addendum & Traceability Matrix

**Institution:** Department of Software Engineering Technology, Punjab Tianjin University of Technology (PTUT)

## 1. Actors
- **Visitor:** Unauthenticated user browsing Landing, Pricing, About, Contact, Privacy, and Terms pages.
- **Registered User:** Authenticated job seeker / student / fresh graduate using the ATS Analyzer, Beginner Resume Builder, AI Rewriting, PDF Export, and Billing.
- **Admin:** Role-protected platform operator (`users.role = 'admin'`) managing users, masked resume reviews, Score Quality Checks, scoring rules, payments, analytics, and audit logs.
- **Payment Gateway (External):** Stripe Checkout (Test Mode) and pluggable local Pakistan gateway sandbox (`LocalSandboxProvider` / Safepay) sending signed webhooks.

---

## 2. Use Cases (Addendum UC-10 to UC-16)

### UC-10: Upgrade to Pro and Pay
- **Actor:** Registered User, Payment Gateway
- **Goal:** Upgrade from Free to Pro Monthly or Pro Yearly in Test Mode.
- **Preconditions:** User is logged in; active plan is Free (or canceled).
- **Postconditions:** Pending `Payment` recorded; upon verified webhook or admin approval, `Subscription` is `active` and Pro entitlements are unlocked.
- **Main Flow:**
  1. User opens `/pricing` and reviews Free vs Pro plans (USD/PKR).
  2. User selects Stripe Test Mode or Local Gateway Sandbox and clicks Upgrade.
  3. Backend creates a hosted checkout session (`POST /api/v1/billing/checkout`) with an idempotency key without collecting card numbers.
  4. User completes hosted test checkout; gateway sends signed webhook to `/api/v1/webhooks/stripe` or `/api/v1/webhooks/local`.
  5. Backend verifies signature, records `WebhookEvent` idempotently, activates `Subscription`, marks `Payment` succeeded, and emails receipt.
- **Alternative Flow:** User submits a manual bank/Easypaisa screenshot via `POST /api/v1/billing/manual-payment` for Admin approval (`UC-15`).
- **Exceptions:** Invalid signature returns `400 INVALID_SIGNATURE`; duplicate webhook event returns `{duplicate: true}` without double-charging.
- **Linked Requirements:** FR-33, FR-34, FR-35, FR-36, FR-39, NFR-27, NFR-32.

### UC-11: Manage Subscription and View Billing
- **Actor:** Registered User
- **Goal:** View current plan, payment history, download invoice PDFs, or cancel subscription.
- **Preconditions:** User is authenticated.
- **Postconditions:** If canceled, `cancel_at_period_end = true` and Pro access continues until `current_period_end`.
- **Main Flow:**
  1. User opens `/billing` (`GET /api/v1/billing/subscription`, `GET /api/v1/billing/payments`).
  2. User clicks PDF receipt to download ReportLab invoice (`GET /api/v1/billing/payments/{id}/invoice.pdf`).
  3. Optionally user clicks Cancel Subscription (`POST /api/v1/billing/cancel`).
- **Alternative Flow:** User deletes account in `/settings`, which cancels subscriptions and anonymizes payment records (`FR-40`).
- **Exceptions:** Canceling without an active subscription returns `404 NO_ACTIVE_SUBSCRIPTION`.
- **Linked Requirements:** FR-36, FR-37, FR-38, FR-40.

### UC-12: Admin Reviews Resume Scores
- **Actor:** Admin
- **Goal:** Filter, search, and audit user analyses and built resumes without exposing PII by default.
- **Preconditions:** Admin is authenticated with `role = 'admin'`.
- **Postconditions:** Filtered paginated review list returned with masked user emails/names.
- **Main Flow:**
  1. Admin navigates to `/admin/reviews` (`GET /api/v1/admin/reviews`).
  2. Admin filters by score range (`<50`, `50-79`, `80+`), source (`uploaded` vs `built`), template, review status, or search term.
- **Exceptions:** Normal user calling `/api/v1/admin/*` receives `403 FORBIDDEN`.
- **Linked Requirements:** FR-41, FR-42, NFR-29, NFR-30.

### UC-13: Admin Runs Score Quality Check
- **Actor:** Admin
- **Goal:** Verify deterministic scorer consistency, inspect deductions and improvement potential, and optionally reveal masked content with an audit-logged reason.
- **Preconditions:** Admin opens an analysis in `/admin/reviews/:id`.
- **Postconditions:** Review status updated (`reviewed` / `flagged`) and logged in `audit_logs`.
- **Main Flow:**
  1. System re-runs `analyze_resume` and compares `recomputed_score` against `stored_score` (`GET /api/v1/admin/reviews/{id}`).
  2. System displays verdict (`Strong (80+)`, `Needs improvement (50-79)`, `Weak (<50)`), deduction reasons, and `Improvement potential` (max achievable score + top 5 fixes).
  3. If needed for support/flag investigation, Admin enters a mandatory reason and clicks Reveal Content (`POST /api/v1/admin/reviews/{id}/reveal`), writing an immutable `AuditLog` entry.
  4. Admin marks item Reviewed or Flagged with an internal note (`PATCH /api/v1/admin/reviews/{id}/status`).
- **Exceptions:** Empty reveal reason fails validation (`422`).
- **Linked Requirements:** FR-43, NFR-29, NFR-31.

### UC-14: Admin Manages Users
- **Actor:** Admin
- **Goal:** Search accounts, inspect plan usage, suspend/reactivate, force password reset, or delete on user request.
- **Preconditions:** Admin authenticated.
- **Postconditions:** Account state updated and action recorded in `audit_logs`.
- **Main Flow:** Admin uses `/admin/users` (`GET /api/v1/admin/users`, `PATCH .../suspend`, `POST .../force-password-reset`, `DELETE ...`).
- **Exceptions:** Admin cannot suspend or delete their own active admin account (`400`).
- **Linked Requirements:** FR-46, NFR-29, NFR-31.

### UC-15: Admin Manages Payments
- **Actor:** Admin
- **Goal:** Review pending manual bank/Easypaisa transfers, approve or reject them, and issue test-mode refunds.
- **Preconditions:** Admin authenticated.
- **Postconditions:** Manual payment approved/rejected or test refund issued; user subscription activated/canceled; `audit_logs` updated.
- **Main Flow:** Admin opens `/admin/payments`, inspects encrypted proof (`GET .../proof`, audit logged), and clicks Approve, Reject, or Test Refund.
- **Exceptions:** Approving non-pending payment returns `400 INVALID_PAYMENT_STATE`.
- **Linked Requirements:** FR-47, NFR-29, NFR-31.

### UC-16: Admin Views Analytics and Audit Log
- **Actor:** Admin
- **Goal:** Inspect score distribution, template averages, top missing keywords/formatting issues, AI reliability monitor, scoring weights, and export audit logs.
- **Preconditions:** Admin authenticated.
- **Postconditions:** Analytics rendered; any scoring-weight change requires confirmation and is audit logged.
- **Main Flow:**
  1. Admin views `/admin/analytics` (`GET /api/v1/admin/analytics`) and tests/updates scoring weights (`PUT /api/v1/admin/scoring-config`, `POST .../test`).
  2. Admin views `/admin/audit-logs` and downloads CSV (`GET /api/v1/admin/audit-logs/export.csv`).
- **Exceptions:** Weights not summing to `1.00` return `422 INVALID_WEIGHTS`.
- **Linked Requirements:** FR-44, FR-45, FR-48, FR-49, NFR-31.

---

## 3. Requirements Traceability Matrix

| ID | Requirement Summary | Backend Implementation | Frontend Implementation |
|---|---|---|---|
| FR-1..FR-4 | Signup, JWT Login, Logout, Password Reset | `backend/app/api/v1/auth.py`, `core/security.py`, `services/email_service.py` | `Signup.jsx`, `Login.jsx`, `ForgotPassword.jsx`, `ResetPassword.jsx` |
| FR-5..FR-9 | PDF Upload (<=5MB), PyPDF2, magic bytes, scanned warning, preview | `backend/app/services/pdf_service.py`, `api/v1/resumes.py`, `api/v1/analyses.py` | `frontend/src/pages/Analyze.jsx` |
| FR-10..FR-11 | JD box (<=10k chars), skill/keyword extraction & edit | `backend/app/services/keyword_service.py`, `schemas/analysis.py` | `frontend/src/pages/Analyze.jsx` |
| FR-12..FR-15 | 0-100 ATS score, matched/missing chips, 50/25/25 breakdown, live re-score | `backend/app/services/ats_scoring_service.py`, `api/v1/analyses.py` | `Results.jsx`, `components/ui/ScoreGauge.jsx` |
| FR-16..FR-20 | Batch bullet rewrite, side-by-side Accept/Edit/Reject, no-invented-facts check, cover letter | `backend/app/services/ai_service.py`, `api/v1/analyses.py` | `Results.jsx`, `Rewrite.jsx` |
| FR-21..FR-24 | Analysis history, open/delete, account deletion, tailored PDF export | `api/v1/analyses.py`, `api/v1/users.py`, `services/export_service.py` | `Dashboard.jsx`, `Settings.jsx`, `Results.jsx` |
| FR-25..FR-32 | 8-step Beginner Resume Builder, content warnings, encrypted photo + crop, 3 templates, AI assist, duplicate, send to analyzer, ATS-Safe/Designed PDFs | `api/v1/builder.py`, `services/builder_service.py`, `services/export_service.py`, `models/resume.py` | `pages/Builder.jsx`, `components/builder/ResumePreview.jsx`, `PhotoControl.jsx` |
| FR-33..FR-40 | Pricing, hosted Stripe/Local Sandbox checkout, signed idempotent webhooks, cancel-at-period-end, server entitlements, Billing/Invoices, account deletion billing cleanup | `api/v1/billing.py`, `services/entitlement_service.py`, `services/payment/*`, `models/billing.py` | `Pricing.jsx`, `Billing.jsx`, `CheckoutStatus.jsx`, `UpgradeModal.jsx` |
| FR-41..FR-49 | Admin KPIs, masked review list, Score Quality Check + reveal audit, analytics, scoring weights sandbox, user/payment management, CSV audit log, AI monitor | `api/v1/admin.py`, `services/audit_service.py`, `models/admin.py`, `cli.py` | `pages/admin/Admin*.jsx` |
| NFR-1..NFR-26 | Bcrypt cost 12, JWT <=60m, 5-attempt lockout, AES-256-GCM at rest, PyPDF2 magic bytes, 3x AI retry, deterministic fallback, 7-day DB backup, WCAG AA light/dark UI, Docker Compose | `core/security.py`, `services/encryption_service.py`, `scripts/backup_db.*`, `docker-compose.yml` | `ThemeContext.jsx`, `index.css`, `SiteLayout.jsx` |
| NFR-27..NFR-32 | No card data stored, webhook signatures, <=50ms entitlement check, 100% admin 403 tests, paginated queries, append-only audit logs, >=80% billing tests | `api/deps.py`, `api/v1/billing.py`, `tests/test_admin.py`, `tests/test_billing_and_webhooks.py` | `ProtectedRoute.jsx` |

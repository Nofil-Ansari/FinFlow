---
phase: 2-sec
plan: 1
wave: 1
gap_closure: false
---

# Plan 2.1: Outbound Network, Auth & Runtime Hardening

## Objective
Remediate all remaining High and Medium application vulnerabilities identified in the source audit: Webhook SSRF, Login Open Redirect, OAuth error disclosure, and `0.0.0.0` dev server exposure.

## Context
Load these files for context:
- finance_app/app/budgets/forms.py
- finance_app/app/budgets/routes.py
- finance_app/app/services/webhook_dispatcher.py
- finance_app/app/auth/routes.py
- finance_app/run.py

## Tasks

<task type="auto" effort="high">
  <name>Implement SSRF guardrails on webhook URLs and response handling</name>
  <files>
    finance_app/app/services/webhook_dispatcher.py
    finance_app/app/budgets/forms.py
    finance_app/app/budgets/routes.py
    finance_app/tests/test_webhook_alerts.py
  </files>
  <action>
    Steps:
    1. Add `validate_webhook_url(url)` helper using `urllib.parse.urlparse`, `socket.getaddrinfo`, and `ipaddress` to require `http`/`https` (prefer `https`), reject credentials in URL, and block loopback, private, link-local, multicast, and reserved IP addresses.
    2. Call `validate_webhook_url()` in `WebhookConfigForm` validation and again right before `session.post()` in `send_webhook_request()`.
    3. Pass `allow_redirects=False` to `session.post()` and stop flashing raw `response.text[:200]` in `test_webhook()`.
    4. Add unit tests in `tests/test_webhook_alerts.py` verifying `127.0.0.1`, `169.254.169.254`, `10.0.0.1`, and `file://` URLs are rejected.

    AVOID: Relying solely on regex host checks, which can be bypassed by alternate IP encodings or DNS resolution.
    USE: `socket.getaddrinfo()` + `ipaddress.ip_address()` checks on resolved addresses.
  </action>
  <verify>cd finance_app && .\venv\Scripts\python.exe -m unittest tests/test_webhook_alerts.py</verify>
  <done>Private/loopback/metadata webhook URLs are blocked at form validation and dispatch time, and tests pass.</done>
</task>

<task type="auto" effort="medium">
  <name>Fix Open Redirect and OAuth exception disclosure in auth routes</name>
  <files>
    finance_app/app/auth/routes.py
    finance_app/tests/test_finance_app.py
  </files>
  <action>
    Steps:
    1. Add `_is_safe_redirect_url(target)` helper using `urllib.parse.urlparse()` ensuring `scheme == ""` and `netloc == ""` and path starts with `/` (not `//` or `\`).
    2. Validate `next_page` in `login()` before calling `redirect(...)`, falling back to `url_for("dashboard.index")`.
    3. In `google_callback()`, log `exc` server-side via `logger.exception(...)` and flash a generic user-facing message instead of `str(e)`.
    4. Add unit tests verifying `/auth/login?next=https://evil.example` and `//evil.example` redirect to `/dashboard/` rather than the external domain.
  </action>
  <verify>cd finance_app && .\venv\Scripts\python.exe -m unittest tests/test_finance_app.py</verify>
  <done>External `next` URLs are rejected and OAuth exceptions no longer expose raw error strings.</done>
</task>

<task type="auto" effort="low">
  <name>Restrict dev server default bind address in run.py</name>
  <files>
    finance_app/run.py
  </files>
  <action>
    Change default `host` in `run.py` from `"0.0.0.0"` to `os.getenv("FLASK_HOST", "127.0.0.1")` so local development does not expose the server or Werkzeug debugger on the LAN unless explicitly opted in.
  </action>
  <verify>Select-String -Path finance_app\run.py -Pattern "127\.0\.0\.1"</verify>
  <done>`run.py` defaults to `127.0.0.1`.</done>
</task>

## Must-Haves
- [x] Webhook SSRF blocked for loopback, RFC1918, and link-local metadata IPs
- [x] Login `next` Open Redirect patched and tested
- [x] `run.py` binds to `127.0.0.1` by default

## Success Criteria
- [x] All tasks verified passing
- [x] No regressions in `tests/test_webhook_alerts.py` or `tests/test_finance_app.py` (`28/28` tests passing)

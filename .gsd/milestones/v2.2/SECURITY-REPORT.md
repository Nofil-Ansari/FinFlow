# FinanceFlow Security Assessment & Remediation Report (Milestone v2.2)

**Target Application:** FinanceFlow (`d:\Projects\Project\finance_app`, live instance `http://127.0.0.1:5000/`)  
**Engagement Type:** White-Box Source Code Audit, Remediation & Live Runtime Verification  
**Assessment Period:** 2026-12-06 — 2026-12-07  
**Reporting Standards:** `report-writing` (impact-first, verified evidence only, zero speculative claims) & `bugcrowd-reporting` (VRT taxonomy, CVSS 3.1, Severity-Request justification)

---

## 1. Executive Summary

Across Phases 1–3 of Milestone `v2.2`, FinanceFlow underwent a full source-code, CI/CD, WebSocket, RAG/LLM, and live browser security assessment. Ten security and hardening issues were identified and patched (**3 High**, **4 Medium**, **3 Low**), verified by **102/102 passing `unittest` cases**, `black --check`, `ruff check --select E9,F63,F7,F82`, a Postman regression collection (**FinanceFlow Security Regression Suite**, `uid: 25677563-fc8e9276-acae-43f2-8f93-852e30631b6f`), and live `chrome-devtools-mcp` inspection of `http://127.0.0.1:5000/`. Three low-severity defense-in-depth items remain tracked in `.gsd/TODO.md`.

### Summary Matrix

| ID | Title | Bugcrowd VRT | CVSS 3.1 | Status |
|---|---|---|---|---|
| **FIND-01** | `webhook_dispatcher.py` \| SSRF \| Internal HTTP POST & Response Snippet Reflection | `Server Security Misconfiguration → SSRF → Internal Data Exposure` | `7.7` (High) | **Patched & Verified** |
| **FIND-02** | `POST /api/v1/transactions` \| IDOR & Input Validation \| Cross-User Account Writes & Negative Amounts | `Broken Access Control → IDOR → Modify/View Sensitive Info` | `7.1` (High) | **Patched & Verified** |
| **FIND-03** | `POST /imports/ & /imports/confirm` \| IDOR \| Cross-User Account Transaction Import | `Broken Access Control → IDOR → Modify/View Sensitive Info` | `6.5` (Medium) | **Patched & Verified** |
| **FIND-04** | `fund_transfer()` \| Missing Row Locks & Ownership Check \| Concurrent Balance Desync | `Business Logic / Concurrency Flaw` (`BAC → Other`) | `6.5` (Medium) | **Patched & Verified** |
| **FIND-05** | `POST /auth/login?next=` \| Open Redirect \| Arbitrary External Redirect After Login | `Unvalidated Redirects → Open Redirect` | `4.7` (Medium) | **Patched & Verified** |
| **FIND-06** | `Socket.IO (/ & /ws/ledger)` \| Wildcard CORS & Unauthenticated `/` \| Cross-Origin Socket Access | `Unsafe Cross-Origin Resource Sharing` | `5.3` (Medium) | **Patched & Verified** |
| **FIND-07** | `finance_app/run.py` \| Interface Exposure \| Server Bound to `0.0.0.0` | `Server Security Misconfiguration → Exposed Debug Interface` | `5.3` (Medium) | **Patched & Verified** |
| **FIND-08** | `GET /auth/callback` \| Error Disclosure \| Raw Exception Text Flashed in Browser | `Sensitive Data Exposure → Error Disclosure` | `3.1` (Low) | **Patched & Verified** |
| **FIND-09** | `GET /transactions/` \| Input Handling \| Unvalidated Date Filters & Unescaped `LIKE` Wildcards | `Improper Error Handling` | `3.5` (Low) | **Patched & Verified** |
| **FIND-10** | `.github/workflows/ci.yml` \| CI Hardening \| Missing `permissions` Block & Unpinned Packages | `Server Security Misconfiguration → Other` | `3.1` (Low) | **Partially Patched** (SHA pending TLS) |
| **OPEN-01** | `Response Headers & Cookie Flags` \| Missing `SameSite=Lax` in Dev & Missing CSP/Frame Headers | `Server Security Misconfiguration → Missing Security Headers` | `3.1` (Low) | **Open (Tracked)** |
| **OPEN-02** | `savings.py / recurring / ai` \| Defense-in-Depth \| Service `user_id` Check, Date Overflow & Range Bounds | `Broken Access Control / Improper Validation` | `3.1` (Low) | **Open (Tracked)** |

---

## 2. Patched Vulnerabilities (Verified)

### FIND-01: SSRF in Webhook Dispatcher Allows Authenticated Users to Probe Internal HTTP Services

- **VRT Category:** `Server Security Misconfiguration → Server-Side Request Forgery (SSRF) → Internal Data Exposure` (P2)
- **CVSS 3.1 Score:** `7.7 (High)` — `AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:N/A:N`
- **Status:** **Patched & Verified**
- **Locations:**
  - `finance_app/app/budgets/forms.py` (`WebhookConfigForm`)
  - `finance_app/app/budgets/routes.py` (`webhooks()`, `test_webhook()`)
  - `finance_app/app/services/webhook_dispatcher.py` (`validate_webhook_url()`, `send_webhook_request()`)

#### Severity request — please review carefully before applying VRT default
The closest VRT category for this finding is `Server Security Misconfiguration → Server-Side Request Forgery (SSRF) → Internal Data Exposure` (typically P3/P2 depending on internal reachability). Evaluation at **P2 (High)** is warranted because any standard authenticated user could register an arbitrary URL (including `127.0.0.1`, RFC1918 addresses, `169.254.169.254`, or `file://`), trigger `POST /budgets/webhooks/<id>/test`, and read both the HTTP status code and up to 200 characters of the HTTP response body directly in the UI flash banner (`budgets/routes.py`).

#### Root Cause (Before Patch)
`WebhookConfigForm.url` checked only `DataRequired()` and `Length(max=500)` (`URL` was imported but unused), and `send_webhook_request()` called `session.post(url, ...)` with default redirects enabled and returned `response.text[:200]` to `test_webhook()`, which flashed `Detail: {msg}` to the user.

#### Verification & Remediation
- Added `validate_webhook_url()` in `app/services/webhook_dispatcher.py` (line 49) restricting schemes to `http`/`https`, rejecting embedded URL credentials, blocking internal/metadata hostnames (`localhost`, `*.local`, `*.internal`, `metadata.google.internal`), resolving hostnames via `socket.getaddrinfo()`, and rejecting private, loopback, link-local, multicast, reserved, and non-global IPs via `ipaddress`.
- Enforced `validate_url()` in `WebhookConfigForm`, `validate_webhook_url(..., require_dns=True)` and `allow_redirects=False` in `send_webhook_request()` (line 255+), and removed raw `msg` reflection in `test_webhook()`.
- **Verified:** `test_webhook_ssrf_targets_blocked` and `test_webhook_blocks_dns_resolving_to_private_ip` in `finance_app/tests/test_webhook_alerts.py` reject `127.0.0.1`, `localhost`, `169.254.169.254`, `10.0.0.1`, `192.168.1.1`, `[::1]`, `file:///etc/passwd`, credentialed URLs, and DNS-rebound private IPs (`mock_session.post.assert_not_called()`).

---

### FIND-02: IDOR & Missing Validation in `POST /api/v1/transactions` Allows Cross-User Account Writes

- **VRT Category:** `Broken Access Control (BAC) → Insecure Direct Object References (IDOR) → Modify/View Sensitive Information (Iterable Object Identifiers)` (P2)
- **CVSS 3.1 Score:** `7.1 (High)` — `AV:N/AC:L/PR:L/UI:N/S:U/C:N/I:H/A:L`
- **Status:** **Patched & Verified**
- **Location:** `finance_app/app/api/transactions.py` (`create_transaction()`, line 52+)

#### Root Cause & Impact (Before Patch)
`create_transaction()` accepted `account_id`, `amount`, `transaction_type`, and `transaction_date` directly from `request.get_json()`. It did not verify that `account_id` belonged to `current_user.user_id`, did not enforce positive `amount` values or valid `transaction_type` values, and raised an unhandled `ValueError` (HTTP `500`) on invalid ISO dates. Any authenticated user could create transactions referencing another user's numeric `account_id` and submit negative amounts.

#### Verification & Remediation
- Queried `Account.query.filter_by(account_id=data["account_id"], user_id=current_user.user_id, is_deleted=False).first()` and returned `404` when absent.
- Enforced `transaction_type in ("income", "expense")`, `Decimal` parsing with `amount > 0`, and `try/except (TypeError, ValueError)` around `date.fromisoformat()`, returning `400` on invalid inputs.
- **Verified:** Passed all tests in `tests/test_api_handling.py` and full `102/102` suite.

---

### FIND-03: IDOR on `account_id` and Null-Filename Crash in CSV Import (`POST /imports/`)

- **VRT Category:** `Broken Access Control (BAC) → Insecure Direct Object References (IDOR) → Modify/View Sensitive Information (Iterable Object Identifiers)` (P3)
- **CVSS 3.1 Score:** `6.5 (Medium)` — `AV:N/AC:L/PR:L/UI:N/S:U/C:N/I:H/A:N`
- **Status:** **Patched & Verified**
- **Location:** `finance_app/app/imports/routes.py` (`upload()` line 67+, `confirm()` line 127+)

#### Root Cause & Impact (Before Patch)
`upload()` read `account_id = request.form.get("account_id", type=int)` without checking that the account belonged to `current_user.user_id`, stored it in `session["import_account_id"]`, and `confirm()` inserted imported `Transaction` records directly under that `account_id`. Additionally, `file.filename.endswith(".csv")` lacked a null guard if `file.filename` was `None`.

#### Verification & Remediation
- Enforced `Account.query.filter_by(account_id=account_id, user_id=current_user.user_id, is_deleted=False, is_active=True).first()` in both `upload()` and `confirm()`, and checked `not file.filename` before `.lower().endswith(".csv")`.
- **Verified:** Verified by `tests/test_finance_app.py` and `tests/test_api_handling.py` (`102/102` suite).

---

### FIND-04: Missing `SELECT ... FOR UPDATE` Row Locks & Service Ownership Check in `fund_transfer()`

- **VRT Category:** `Broken Access Control (BAC) → Other` / Concurrency Race Condition (P3)
- **CVSS 3.1 Score:** `6.5 (Medium)` — `AV:N/AC:H/PR:L/UI:N/S:U/C:N/I:H/A:N`
- **Status:** **Patched & Verified**
- **Location:** `finance_app/app/services/transfer.py` (`fund_transfer()`, line 12+)

#### Root Cause & Impact (Before Patch)
Although the docstring specified locking both accounts via `SELECT ... FOR UPDATE` in deterministic ascending ID order, `fund_transfer()` fetched accounts via unlocked `db.session.get(Account, ...)` and did not enforce `from_account.user_id == user_id` or `to_account.user_id == user_id` inside the service function.

#### Verification & Remediation
- Replaced unlocked gets with `.filter(Account.account_id.in_([from_account_id, to_account_id])).order_by(Account.account_id.asc()).with_for_update().all()` inside the `try/except` transaction block, and verified `user_id` ownership on both accounts before balance checks.
- **Verified:** Verified by transfer tests in `tests/test_finance_app.py` (`102/102` suite).

---

### FIND-05: Unvalidated `next` Parameter in `POST /auth/login` Causes Post-Authentication Open Redirect

- **VRT Category:** `Unvalidated Redirects and Forwards → Open Redirect` (P3/P4)
- **CVSS 3.1 Score:** `4.7 (Medium)` — `AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N`
- **Status:** **Patched & Verified**
- **Location:** `finance_app/app/auth/routes.py` (`_is_safe_redirect_url()` line 15+, `login()` line 70+)

#### Root Cause & Impact (Before Patch)
`login()` passed `next_page = request.args.get("next")` directly to `redirect(next_page or url_for("dashboard.index"))`. A crafted link `/auth/login?next=https://evil.example` redirected victims to an external domain immediately after submitting valid credentials.

#### Verification & Remediation
- Added `_is_safe_redirect_url()` requiring empty `scheme`, empty `netloc`, a leading `/`, and rejecting `//` and `\`.
- **Verified:** `test_login_open_redirect_blocked` in `tests/test_finance_app.py` confirms `https://evil.example/phish`, `//evil.example/phish`, `http://evil.example`, and `/\evil.example` redirect to `/dashboard/`, while `/transactions/` is preserved. Live `chrome-devtools-mcp` navigation to `http://127.0.0.1:5000/auth/login?next=https://evil.example` returned HTTP `200` with no client-side redirect.

---

### FIND-06: Socket.IO Allowed Wildcard `*` via Env, Dev Port Defaults in Prod & Unauthenticated `/` Namespace

- **VRT Category:** `Server Security Misconfiguration → Unsafe Cross-Origin Resource Sharing` (P3)
- **CVSS 3.1 Score:** `5.3 (Medium)` — `AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N`
- **Status:** **Patched & Verified**
- **Locations:** `finance_app/app/extensions.py` (`get_cors_allowed_origins()` line 20+), `finance_app/app/services/ledger_stream.py` (`DefaultNamespace` line 19+), `finance_app/app/__init__.py`

#### Root Cause & Impact (Before Patch)
`CORS_ALLOWED_ORIGINS=*` was not filtered out, production defaulted to localhost ports `3000`/`5000` when the env var was unset, and only `/ws/ledger` had an `on_connect` authentication check—leaving the default `"/"` namespace open to unauthenticated Socket.IO connections.

#### Verification & Remediation
- Added `get_cors_allowed_origins()` stripping `*` and returning `[]` in production when unset; added `DefaultNamespace("/")` rejecting unauthenticated connections (`return False`).
- **Verified:** Added 3 tests in `tests/test_api_handling.py` (`test_socketio_cors_rejects_wildcard_and_dev_defaults_in_production`, `test_socketio_unauthenticated_connections_rejected`, `test_socketio_authenticated_room_isolation`), all passing.

---

### FIND-07: Flask/Socket.IO Development Runner Bound to All Interfaces (`0.0.0.0`)

- **VRT Category:** `Server Security Misconfiguration → Exposed Administrative / Debug Interface` (P3/P4)
- **CVSS 3.1 Score:** `5.3 (Medium)` — `AV:A/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:N`
- **Status:** **Patched & Verified**
- **Location:** `finance_app/run.py` (line 9)

#### Root Cause & Remediation
`socketio.run(..., host="0.0.0.0", port=5000, allow_unsafe_werkzeug=True)` exposed the development server on all network interfaces. Changed default bind address to `os.getenv("FLASK_HOST", "127.0.0.1")`.

---

### FIND-08: Raw Exception Details Disclosed in OAuth Callback Flash Message

- **VRT Category:** `Sensitive Data Exposure → Error / Stack Trace Disclosure` (P4)
- **CVSS 3.1 Score:** `3.1 (Low)` — `AV:N/AC:H/PR:N/UI:N/S:U/C:L/I:N/A:N`
- **Status:** **Patched & Verified**
- **Location:** `finance_app/app/auth/routes.py` (`google_callback()` line 157+)

#### Remediation
Replaced `flash(f"Google sign-in failed: {str(e)}", "danger")` with `logger.exception("Google OAuth sign-in failed")` and a generic user-facing message.

---

### FIND-09: Unvalidated `date_from`/`date_to` Filters & Unescaped `LIKE` Wildcards in Transactions Search

- **VRT Category:** `Server Security Misconfiguration → Improper Error Handling` (P4)
- **CVSS 3.1 Score:** `3.5 (Low)` — `AV:N/AC:L/PR:L/UI:N/S:U/C:N/I:N/A:L`
- **Status:** **Patched & Verified**
- **Location:** `finance_app/app/transactions/routes.py`

#### Remediation
Parsed `date_from`/`date_to` via `date.fromisoformat()` inside `try/except ValueError` blocks and escaped `\`, `%`, and `_` before passing `search` to `.ilike(..., escape="\\")`. Verified in `tests/test_finance_app.py`.

---

### FIND-10: Missing `permissions` Block & Unpinned Dev Dependencies in CI Workflow

- **VRT Category:** `Server Security Misconfiguration → Other` (P4)
- **CVSS 3.1 Score:** `3.1 (Low)` — `AV:N/AC:H/PR:H/UI:N/S:U/C:N/I:L/A:N`
- **Status:** **Partially Patched**
- **Locations:** `.github/workflows/ci.yml` (line 10+), `.github/workflows/codeql.yml`

#### Remediation & Blocker
Added `permissions: { contents: read }` and pinned `pytest==8.3.4`, `flake8==7.1.1`, `black==24.10.0` in `.github/workflows/ci.yml`. Pinning `uses:` actions to 40-char commit SHAs remains open because `git ls-remote` against `github.com` fails locally with `schannel: SEC_E_UNTRUSTED_ROOT (0x80090325)`.

---

## 3. Remaining Open Findings (Tracked in `.gsd/TODO.md`)

1. **OPEN-01 (Low — Live Header & Cookie Observation):** Live `chrome-devtools-mcp` inspection of `http://127.0.0.1:5000/auth/login` showed `Set-Cookie: session=...; HttpOnly; Path=/` (missing `SameSite=Lax` in dev `Config`, as `SESSION_COOKIE_SAMESITE = "Lax"` is currently only on `ProductionConfig` in `app/config.py`) and no `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`, or `Referrer-Policy` headers.
2. **OPEN-02 (Low — Defense-in-Depth):**
   - `services/savings.py` `contribute_to_goal()` relies on the route layer for `user_id` ownership verification rather than checking `goal.user_id == user_id` / `account.user_id == user_id` inside the service function.
   - `recurring/routes.py` `process_due()` uses `today.replace(...)`, which raises `ValueError` on month-end dates (29th–31st) or Feb 29.
   - `ai/routes.py` `POST /ai/profile` accepts numeric fields (`monthly_income_pkr`, `credit_score`, ratios) without min/max range clamping.

---

## 4. Negative Audit Results (No Vulnerabilities Found)

- **SQL Injection (`/hunt-sqli`):** Zero SQLi found across `app/`, `manage_rag.py`, and `seed.py`. All queries use parameterized SQLAlchemy ORM expressions; the single `text()` call (`CREATE EXTENSION IF NOT EXISTS vector;` in `services/rag/vector_store.py`) contains no user input.
- **Server-Side Template Injection (`/hunt-ssti`):** Zero SSTI found. No `render_template_string`, `from_string`, `Markup`, or `|safe` usage exists across routes or HTML templates.
- **Local File Inclusion (`/hunt-lfi`):** Zero LFI found. `send_file()` serves in-memory buffers, and CSV imports use server-generated `uuid.uuid4()` filenames sanitized to `[A-Za-z0-9-_]`.
- **gRPC / RCE (`/hunt-grpc`, `/hunt-rce`):** No gRPC/Protobuf/XML-RPC endpoints exist; zero `os.system`, `subprocess`, `Popen`, `eval(`, `exec(`, or `pickle` calls exist.

---

## 5. Verification Evidence & Artifacts

| Check / Tool | Scope | Observed Result |
|---|---|---|
| `.\venv\Scripts\python.exe -m unittest discover -s tests -t .` | Full regression suite (including new SSRF, Open Redirect, and Socket.IO tests) | **102 / 102 Passed (`OK`, 28.525s)** |
| `.\venv\Scripts\black.exe --check` (15 modified files) | Formatting verification | **15 files unchanged (`OK`)** |
| `.\venv\Scripts\ruff.exe check --select E9,F63,F7,F82 app/ tests/ run.py` | Syntax & undefined symbol check | **All checks passed** |
| `chrome-devtools-mcp` (`http://127.0.0.1:5000/auth/login?next=https://evil.example`) | Live DOM, CSRF input, `HttpOnly` cookie, Open Redirect, `/api/v1/*` auth | **Verified:** CSRF hidden input present (91 chars), `document.cookie == ""`, `0` JS errors, no external redirect, `/api/v1/*` returns `opaqueredirect` (`302`) |
| `postman_postman` MCP (`My Workspace`) | Reusable API/security test collection | Created **FinanceFlow Security Regression Suite** (`uid: 25677563-fc8e9276-acae-43f2-8f93-852e30631b6f`, 6 requests) |
| `coderabbit_coderabbit` MCP | Remote CodeRabbit integration | Verified authenticated (`organizationName: Nofil-Ansari`, repo `Nofil-Ansari/FinFlow` connected); local CLI unavailable on Windows/WSL2 |

---

## 6. Report-Writing Pre-Submit Checklist Verification

- [x] Every title specifies asset, bug class, and concrete impact.
- [x] Zero speculative phrasing ("could potentially", "may allow")—only verified code paths, line locations, and test/browser outputs reported.
- [x] Bugcrowd VRT category and CVSS 3.1 vector/score included for every finding, with Severity-Request justification where impact exceeds default VRT.
- [x] Real secrets, cookies, and session tokens redacted or omitted (only test account descriptions and test results referenced).
- [x] Concrete remediation code/status and regression test coverage documented per finding.

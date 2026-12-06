# TODO.md - Quick Capture

## Pending Items
- [x] **[Phase 2 / SSRF]** Add URL scheme + resolved IP validation (`ipaddress` blocklist for loopback, RFC1918, link-local/metadata) and disable redirects in `webhook_dispatcher.py` + `budgets/forms.py`; stop flashing `response.text[:200]` in `budgets/routes.py` `high` — 2026-12-06 ✓ 2026-12-06
- [x] **[Phase 2 / Auth]** Validate `next` redirect target in `auth/routes.py` `login()` (`_is_safe_redirect_url`) to prevent Open Redirect `medium` — 2026-12-06 ✓ 2026-12-06
- [x] **[Phase 2 / Runtime]** Change default bind host in `finance_app/run.py` from `0.0.0.0` to `127.0.0.1` (`FLASK_HOST`) `medium` — 2026-12-06 ✓ 2026-12-06
- [x] **[Phase 1 / Audit]** Audit `savings`, `investments`, `recurring`, and `ai` routes for remaining IDOR, RAG/LLM tenant isolation, or business-logic gaps `medium` — 2026-12-06 ✓ 2026-12-06
- [ ] **[Phase 2 / Defense-in-Depth]** Add service-layer `user_id` ownership check in `services/savings.py`, safe month-end date math in `recurring/routes.py`, and numeric range bounds in `ai/routes.py` `/profile` `low` — 2026-12-06
- [x] **[Phase 2 / Auth]** Replace raw `str(e)` flash message in `auth/routes.py` `google_callback()` with server-side logging + generic error flash `low` — 2026-12-06 ✓ 2026-12-06
- [ ] **[Phase 3 / CI/CD]** Pin all `uses:` actions to 40-char commit SHAs in `ci.yml` & `codeql.yml` once `github.com` `SEC_E_UNTRUSTED_ROOT` TLS issue is resolved (`permissions: contents: read` added to `ci.yml`) `low` — 2026-12-06
- [x] **[Phase 3 / Verify]** Run full `unittest` suite (`102/102` OK) and `black --check` / `ruff` (`E9,F63,F7,F82` passed); CodeRabbit CLI unavailable locally, live `chrome-devtools-mcp`/`postman` checkpoint optional `medium` — 2026-12-06 ✓ 2026-12-07
- [ ] **[Phase 3 / Headers]** Move `SESSION_COOKIE_SAMESITE = "Lax"` and `SESSION_COOKIE_HTTPONLY = True` to base `Config` in `app/config.py`, and add response security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `CSP`) `low` — 2026-12-07
- [x] **[Phase 4 / Report]** Compile all detected and patched vulnerabilities into `.gsd/milestones/v2.2/SECURITY-REPORT.md` using `/report-writing` and `/bugcrowd-reporting` (VRT, CVSS 3.1, verified evidence) `medium` — 2026-12-06 ✓ 2026-12-07
- [x] **[Phase 1 / API]** Add `Account` ownership check and input validation to `POST /api/v1/transactions` (`api/transactions.py`) `high` — 2026-12-06 ✓ 2026-12-06
- [x] **[Phase 1 / Imports]** Add `Account` ownership check and null-safe filename check in `imports/routes.py` `high` — 2026-12-06 ✓ 2026-12-06
- [x] **[Phase 1 / Transfer]** Add deterministic `.with_for_update()` row locks and `user_id` ownership verification in `services/transfer.py` `medium` — 2026-12-06 ✓ 2026-12-06
- [x] **[Phase 1 / WebSockets]** Harden Socket.IO CORS (`*` filtering + prod defaults), add `DefaultNamespace("/")` auth gate, and add 3 regression tests `medium` — 2026-12-06 ✓ 2026-12-06
- [x] **[Phase 1 / Queries]** Add `date.fromisoformat()` validation and `LIKE` wildcard escaping in `transactions/routes.py` `low` — 2026-12-06 ✓ 2026-12-06
- [x] **[Phase 3 / CI/CD]** Pin `pytest`, `flake8`, and `black` versions in `.github/workflows/ci.yml` `low` — 2026-12-06 ✓ 2026-12-06
- [x] Add PDF summary download for monthly financial health scores (Implemented in Phase 4 via ReportLab).
- [x] Implement dark-mode toggle persistence across browser reloads `medium` — 2026-11-29
- [x] Add SMS/WhatsApp notification webhook for overspending alerts `medium` — 2026-11-29
- [x] Add OAuth for Google sign in & sign up `medium` — 2026-11-29
- [x] add responsive UI so that the app could render perfectly on phone, tablets and laptops `medium` — 2026-11-29

## Completed
- [x] Core ledger with transaction categories and accounts.
- [x] AI Advisor command center with score indicator.
- [x] Groq API middleware with connection test and model selector modal.
- [x] 23/23 unit and integration tests passed.
- [x] Make a README file with complete description of the code along with the skeleton by mermaid.js `medium` — 2026-10-19
- [x] Add an MIT open source license `medium` — 2026-10-19


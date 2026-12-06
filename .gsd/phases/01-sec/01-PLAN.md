---
phase: 1-sec
plan: 1
wave: 1
gap_closure: false
---

# Plan 1.1: Threat Surface Mapping & Core Hardening

## Objective
Complete white-box vulnerability discovery across FinanceFlow's web routes, REST APIs, WebSockets, and RAG/LLM pipeline, and enforce tenant isolation and query safety on core financial endpoints.

## Context
Load these files for context:
- .gsd/ROADMAP.md
- finance_app/app/api/transactions.py
- finance_app/app/imports/routes.py
- finance_app/app/services/transfer.py
- finance_app/app/services/ledger_stream.py
- finance_app/app/ai/routes.py

## Tasks

<task type="auto" effort="medium">
  <name>Harden transaction API, CSV import, and fund transfer isolation</name>
  <files>
    finance_app/app/api/transactions.py
    finance_app/app/imports/routes.py
    finance_app/app/transactions/routes.py
    finance_app/app/services/transfer.py
  </files>
  <action>
    Enforce server-side `Account` ownership checks in `POST /api/v1/transactions` and CSV `upload()`/`confirm()`, validate `amount`, `transaction_type`, and ISO dates, escape `LIKE` wildcards, and add deterministic `.with_for_update()` row locking in `fund_transfer()`.
    Status: Completed on 2026-12-06.
  </action>
  <verify>cd finance_app && .\venv\Scripts\python.exe -m unittest tests/test_finance_app.py tests/test_api_handling.py</verify>
  <done>All 40 tests in `test_finance_app.py` and `test_api_handling.py` pass.</done>
</task>

<task type="auto" effort="medium">
  <name>Harden Socket.IO CORS and namespace authentication</name>
  <files>
    finance_app/app/extensions.py
    finance_app/app/services/ledger_stream.py
    finance_app/app/__init__.py
    finance_app/tests/test_api_handling.py
  </files>
  <action>
    Filter wildcard `*` from `CORS_ALLOWED_ORIGINS`, remove dev port defaults in production, add `DefaultNamespace("/")` auth gate, and add regression tests for unauthenticated rejection and per-user room isolation.
    Status: Completed on 2026-12-06.
  </action>
  <verify>cd finance_app && .\venv\Scripts\python.exe -m unittest tests/test_api_handling.py tests/test_reporting_and_sync.py</verify>
  <done>All 28 tests pass including 3 new Socket.IO security tests.</done>
</task>

<task type="auto" effort="medium">
  <name>Audit remaining RAG/LLM, savings, investments, and recurring modules</name>
  <files>
    finance_app/app/ai/routes.py
    finance_app/app/services/recommender.py
    finance_app/app/savings/routes.py
    finance_app/app/investments/routes.py
    finance_app/app/recurring/routes.py
  </files>
  <action>
    Run `/hunt-rag-vector`, `/hunt-llm-ai`, `/hunt-idor`, and `/hunt-business-logic` checks across AI advisor routes and secondary financial blueprints:
    1. Verify all `SavingsGoal`, `Investment`, and `RecurringTransaction` queries filter by `user_id=current_user.user_id`.
    2. Verify `ai/routes.py` does not leak `GROQ_API_KEY` or cross-user financial context in `/ai/chat` or `/ai/api-key/*`.
    3. Verify negative amounts or invalid state transitions are rejected on savings contributions and investment sell operations.
  </action>
  <verify>cd finance_app && .\venv\Scripts\python.exe -m unittest discover -s tests -t .</verify>
  <done>Audit findings documented and any discovered ownership or validation gaps logged in `.gsd/TODO.md`.</done>
</task>

## Must-Haves
- [x] Core API, CSV import, transfer locking, and Socket.IO hardening verified passing
- [x] Secondary blueprints (`savings`, `investments`, `recurring`, `ai`) audited with zero unverified endpoints

## Success Criteria
- [x] All tasks verified passing
- [x] No regressions in existing test suite (`99/99` tests passing)

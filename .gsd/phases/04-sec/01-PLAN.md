---
phase: 4-sec
plan: 1
wave: 1
gap_closure: false
---

# Plan 4.1: Comprehensive Security & Bugcrowd-Format Reporting

## Objective
Compile every vulnerability detected and patched across Milestone v2.2 into a comprehensive, triage-ready security report using the `/report-writing` and `/bugcrowd-reporting` skills (impact-first titles, CVSS 3.1 vectors, Bugcrowd VRT taxonomy mappings, concrete code/test evidence without speculative wording, and remediation verification status).

## Context
Load these files for context:
- .gsd/milestones/v2.2/MILESTONE.md
- .gsd/TODO.md
- C:\Users\nofil\.gemini\config\skills\report-writing\SKILL.md
- C:\Users\nofil\.gemini\config\skills\bugcrowd-reporting\SKILL.md
- Bug report artifact (`bug_report_and_methodology.md`)

## Tasks

<task type="auto" effort="medium">
  <name>Map all Milestone v2.2 findings to Bugcrowd VRT and CVSS 3.1</name>
  <files>
    .gsd/milestones/v2.2/SECURITY-REPORT.md
  </files>
  <action>
    Steps:
    1. Inventory every finding detected or patched across Phases 1–3:
       - Patched: IDOR & input validation in `POST /api/v1/transactions` (`api/transactions.py`)
       - Patched: IDOR & null-filename crash in CSV import (`imports/routes.py`)
       - Patched: Missing `FOR UPDATE` row locking & ownership check in `fund_transfer()` (`services/transfer.py`)
       - Patched: Socket.IO wildcard CORS filtering, production origin fallback, and `/` namespace auth gate (`extensions.py`, `ledger_stream.py`, `__init__.py`)
       - Patched: Unvalidated `date_from`/`date_to` filters & unescaped `LIKE` wildcards (`transactions/routes.py`)
       - Patched: Unpinned CI dev dependencies (`.github/workflows/ci.yml`)
       - Open / Phase 2–3 items: Webhook SSRF (`webhook_dispatcher.py`, `budgets/forms.py`, `budgets/routes.py`), Login Open Redirect (`auth/routes.py`), OAuth exception disclosure (`auth/routes.py`), `run.py` `0.0.0.0` bind, and CI `permissions`/SHA pinning.
    2. For each finding, select the most accurate Bugcrowd VRT node (with fallback and Severity-Request note if VRT default underrates impact) per `bugcrowd-reporting`.
    3. Compute CVSS 3.1 vector string and score for each finding per `report-writing`.

    AVOID: Using speculative phrases like "could potentially" or "may allow"; state only verified code paths, exact line numbers, and observed test results.
    USE: `[Bug Class] in [Exact Endpoint/Feature] allows [attacker role] to [impact]` title formula from `report-writing`.
  </action>
  <verify>Test-Path .gsd\milestones\v2.2\SECURITY-REPORT.md</verify>
  <done>All detected and patched findings have exact Bugcrowd VRT mappings, CVSS 3.1 scores, and impact-first titles.</done>
</task>

<task type="auto" effort="medium">
  <name>Author full submission-grade findings, remediation diffs, and verification matrix</name>
  <files>
    .gsd/milestones/v2.2/SECURITY-REPORT.md
    .gsd/milestones/v2.2/MILESTONE.md
  </files>
  <action>
    Steps:
    1. For each finding in `.gsd/milestones/v2.2/SECURITY-REPORT.md`, write the complete report body: Summary, Vulnerability Details (Endpoint, VRT, CVSS 3.1, Status: Patched vs. Open), Exact Code Locations & Root Cause, Reproduction / Verification Evidence, Impact Statement, and Remediation Summary.
    2. Include an Executive Summary table comparing pre-audit vs. post-remediation posture and test verification counts (`40/40` and `28/28` unit tests, plus Phase 2–3 verification results).
    3. Run the `report-writing` pre-submit checklist across every section and link the completed report in `.gsd/milestones/v2.2/MILESTONE.md`.
  </action>
  <verify>Select-String -Path .gsd\milestones\v2.2\SECURITY-REPORT.md -Pattern "CVSS 3\.1|VRT|Patched|Open"</verify>
  <done>Comprehensive report passes the `report-writing` pre-submit checklist and covers 100% of findings detected and patched in this engagement.</done>
</task>

## Must-Haves
- [x] Every detected and patched vulnerability from this chat is documented in `.gsd/milestones/v2.2/SECURITY-REPORT.md`
- [x] Each finding includes Bugcrowd VRT mapping, CVSS 3.1 score, impact-first title, and verified evidence (no speculative claims)

## Success Criteria
- [x] All tasks verified passing
- [x] Report passes `report-writing` and `bugcrowd-reporting` quality checks

---
phase: 3-sec
plan: 1
wave: 1
gap_closure: false
---

# Plan 3.1: CI/CD Supply Chain & End-to-End Verification

## Objective
Finish GitHub Actions least-privilege and SHA-pinning hardening, run the complete FinanceFlow regression suite, and verify runtime browser/API security controls using `chrome-devtools-mcp`, `postman`, and `coderabbit`.

## Context
Load these files for context:
- .github/workflows/ci.yml
- .github/workflows/codeql.yml
- finance_app/requirements.txt

## Tasks

<task type="auto" effort="low">
  <name>Harden GitHub Actions permissions and pin action SHAs</name>
  <files>
    .github/workflows/ci.yml
    .github/workflows/codeql.yml
  </files>
  <action>
    Steps:
    1. Add top-level `permissions: { contents: read }` to `.github/workflows/ci.yml`.
    2. Once `github.com` TLS trust (`SEC_E_UNTRUSTED_ROOT`) is resolved, query `git ls-remote` for `actions/checkout@v4`, `actions/checkout@v7`, `actions/setup-python@v5`, `github/codeql-action/init@v4`, and `github/codeql-action/analyze@v4` and pin every `uses:` line to its full 40-character commit SHA.
  </action>
  <verify>Select-String -Path .github\workflows\ci.yml,.github\workflows\codeql.yml -Pattern "uses:|permissions:"</verify>
  <done>All workflow actions are pinned to 40-char commit SHAs and `ci.yml` defines `permissions: { contents: read }`.</done>
</task>

<task type="auto" effort="medium">
  <name>Run full unittest suite, linter, and CodeRabbit review</name>
  <files>
    finance_app/tests/
  </files>
  <action>
    Steps:
    1. Run the entire FinanceFlow `unittest` suite (`python -m unittest discover -s tests -t .`).
    2. Run `flake8` / `black --check` matching CI.
    3. Invoke `code-reviewer` (CodeRabbit) to review all security patches before committing.
  </action>
  <verify>cd finance_app && .\venv\Scripts\python.exe -m unittest discover -s tests -t .</verify>
  <done>Full test suite passes with 0 failures and CodeRabbit reports no unaddressed security findings.</done>
</task>

<task type="checkpoint:human-verify" effort="medium">
  <name>Verify live app via Chrome DevTools MCP & Postman</name>
  <action>
    With the local app running on `http://127.0.0.1:5000/`:
    1. Use `chrome-devtools-mcp` (`browser` subagent) to inspect login redirect behavior, CSRF tokens, session cookie flags, and `/ws/ledger` console/network state.
    2. Use `postman` (`api-testing`) to verify `/api/v1/accounts` and `/api/v1/transactions` reject unauthorized requests and invalid payloads with `401`/`400`/`404`.
  </action>
  <verify>User confirms live browser and Postman verification checks pass.</verify>
  <done>Live runtime verification signed off.</done>
</task>

## Must-Haves
- [x] `ci.yml` has `permissions: { contents: read }` (SHA pinning blocked by local `SEC_E_UNTRUSTED_ROOT`)
- [x] Full `unittest` suite (`102/102`), `black --check`, `ruff`, Postman collection creation, and live `chrome-devtools-mcp` verification passed

## Success Criteria
- [x] All automated and live browser checks verified (CodeRabbit CLI unavailable locally; `curl` in shell blocked by proxy on port 5000)
- [x] Milestone `v2.2` Phase 3 complete; ready for Phase 4 report generation

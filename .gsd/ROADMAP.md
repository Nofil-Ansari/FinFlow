# ROADMAP.md

> **Active Milestone**: v2.2 - Security Audit, Remediation & Verification  
> **Goal**: Audit FinanceFlow's web routes, REST APIs, WebSockets, RAG/LLM pipeline, and CI/CD workflows, remediate identified vulnerabilities, and verify all fixes with automated tests and runtime inspection.

## Must-Haves (Milestone v2.2)
- [x] Core ledger & API ownership/validation hardened (`api/transactions.py`, `imports/routes.py`, `transactions/routes.py`, `services/transfer.py`).
- [x] Socket.IO hardened against wildcard CORS, unauthenticated `/` connections, and cross-user room leakage.
- [x] SSRF protection implemented for outbound webhook URLs (`webhook_dispatcher.py`, `budgets/forms.py`, `budgets/routes.py`).
- [x] Open Redirect (`next` parameter) and verbose OAuth exception disclosure fixed in `auth/routes.py`.
- [x] Dev server default interface restricted (`run.py`) and GitHub Actions `permissions: { contents: read }` / package pinning applied (SHA pinning deferred pending TLS).
- [x] Full `unittest` regression suite (`102/102`), linters, Postman collection, and live `chrome-devtools-mcp` verification completed.
- [x] Comprehensive security report authored at `.gsd/milestones/v2.2/SECURITY-REPORT.md` using `/report-writing` and `/bugcrowd-reporting`.

## Milestone v2.2 Phases (Security & Hardening)

### Phase 1: Threat Surface Mapping & Core Hardening
**Status**: ✅ Completed (2026-12-06) (`.gsd/phases/01-sec/01-PLAN.md`)  
**Objective**: Map attack surface, complete static audits across all blueprints (IDOR, SQLi, SSTI, LFI, WebSocket, RAG/LLM), and patch core ledger/socket isolation gaps.

### Phase 2: Outbound Network, Auth & Runtime Hardening
**Status**: ✅ Completed (2026-12-06) (`.gsd/phases/02-sec/01-PLAN.md`)  
**Objective**: Remediate webhook SSRF, login Open Redirect, OAuth error disclosure, and `run.py` `0.0.0.0` binding.

### Phase 3: CI/CD Supply Chain & End-to-End Verification
**Status**: ✅ Completed (2026-12-07) (`.gsd/phases/03-sec/01-PLAN.md`)  
**Objective**: Add `permissions: { contents: read }` and SHA pinning in `.github/workflows/`, run full `unittest` suite, and verify live behavior via `chrome-devtools-mcp`, `postman`, and `coderabbit`.

### Phase 4: Comprehensive Security & Bugcrowd-Format Reporting
**Status**: ✅ Completed (2026-12-07) (`.gsd/phases/04-sec/01-PLAN.md`)  
**Objective**: Compile all vulnerabilities detected and patched across Milestone v2.2 into a comprehensive report (`.gsd/milestones/v2.2/SECURITY-REPORT.md`) using `/report-writing` and `/bugcrowd-reporting` with Bugcrowd VRT mappings, CVSS 3.1 scores, and verified evidence.

---

## Completed Milestones

### ✅ Milestone v2.1 - Localized Financial RAG & Vector Intelligence Engine
**Goal**: Build an end-to-end Retrieval-Augmented Generation (RAG) system for FinanceFlow to ground the AI financial advisor in Pakistani market financial rules (FBR tax slabs, SBP regulations, National Savings schemes, Zakat calculations, and verified local product substitutions) using vector embeddings and similarity search.

## Must-Haves (Milestone v2.1)
- [x] Document Ingestion & Chunking Pipeline for Pakistani financial regulations, tax laws, investment products, and product substitution databases.
- [x] Embedding generation pipeline with cost-effective, high-accuracy embeddings (Google text-embedding-004 + zero-dependency local TF-IDF fallback).
- [x] Vector database integration (Dual-mode: Local NumPy/JSON for dev, pgvector for PostgreSQL / Supabase).
- [x] Hybrid Semantic Retrieval & Re-ranking Layer (BM25 + Dense RRF fusion, Pakistani query normalization, authority weighting, relevance gating).
- [x] Context Augmentation & Prompt Synthesis integrated into `GroqMiddleware` alongside existing user ledger/financial profile data.
- [x] Web UI citation display in `/ai/advisor` chat showing source reference badges and confidence.
- [x] RAG evaluation and test suite verifying source citation, retrieval accuracy, and guardrails against hallucinated tax/interest rates.

## Milestone v2.1 Phases (RAG Architecture)

### Phase 1: Knowledge Corpus Curation & Ingestion Pipeline
**Status**: ✅ Completed (2026-11-10)  
**Objective**: Curate markdown/JSON source documents for Pakistani tax slabs (income/sales tax), SBP policy rates & banking rules, National Savings schemes (rates & terms), Zakat rules, and curated market alternatives. Implement an automated document loader, normalizer, and chunking service.

### Phase 2: Embedding Engine, Dual-Mode Vector Store & Two-Tier Redis Cache
**Status**: ✅ Completed (2026-11-10)  
**Objective**: Build a 768-dimensional pluggable embedding engine (Google Gemini `text-embedding-004` + zero-dependency local fallback), a two-tier L1 Redis + L2 Disk embedding cache with content-hash keys, and a Dual-Mode Vector Store supporting both local NumPy/JSON indexing and `pgvector` on Supabase for serverless Docker/Cloud Run deployment.

### Phase 3: Semantic Retrieval & Re-ranking Layer
**Status**: ✅ Completed (2026-11-13)  
**Objective**: Build a query processor that generates query embeddings, performs hybrid search (semantic similarity + keyword/tag filtering by category/merchant), and ranks retrieved chunks with relevance thresholds.

### Phase 4: Groq Advisor RAG Integration & Prompt Synthesis
**Status**: ✅ Completed (2026-11-13)  
**Objective**: Connect the retrieval layer into `GroqMiddleware.chat()` and `recommender.py`. Dynamically augment system prompts with top-k retrieved context chunks, enforce citation markers (`[Source: ...]`), and handle fallback when relevance is low.

### Phase 5: UI Citations, Verification & Benchmark Testing
**Status**: ✅ Completed (2026-11-20)  
**Objective**: Update the chat frontend (`ai/advisor.html`) to render collapsible citation pills and source snippets. Author automated test cases validating retrieval relevance and hallucination prevention.

---

## Paused Milestones

### ⏸️ Milestone v2.0 - Production Deployment & Continuous Delivery (GCP Cloud Run + Supabase + Redis)
**Status**: ⏸️ PAUSED (Paused on 2026-11-10 to prioritize RAG engine development)  
**Goal**: Automated CD pipeline deploying FinanceFlow to Google Cloud Run with Redis caching & Supabase PostgreSQL.

#### Paused Phases:
- **Phase 1: GCP Environment, Cloud Project Provisioning & API Setup** (Plan 01-01 prepared, paused at authentication checkpoint)
- **Phase 2: Production Containerization & Redis Caching Layer Architecture**
- **Phase 3: Hosted PostgreSQL Database Setup & Migration Automation**
- **Phase 4: Google Cloud Run Service Configuration & Artifact Registry Setup**
- **Phase 5: GitHub Actions Continuous Deployment (CD) Pipeline for Cloud Run**
- **Phase 6: Production Hardening & Technical Debt Resolution (Gap Closure)**

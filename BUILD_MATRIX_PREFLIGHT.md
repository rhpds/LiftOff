# Preflight Build Matrix

**Component:** `/preflight` skill — demo readiness verification  
**Rubric:** `rubrics/preflight.yaml`  
**Total Tests:** 80 | **Passed:** 80 | **Failed:** 0  
**Status:** GREEN (all gates passing)

## Platform Gates

| # | Gate | Status | Evidence |
|---|------|--------|----------|
| 1 | Argument parsing (repo/live/full/default/invalid) | GREEN | test_preflight_args.py (8) |
| 2 | NovaScan integration (scan, tier, models, failure, missing) | GREEN | test_preflight_repo.py (5) |
| 3 | DarkScope integration (scan, grade, counts, failure, missing) | GREEN | test_preflight_repo.py (5) |
| 4 | Parallel scanning (both succeed, one fails, both fail) | GREEN | test_preflight_parallel.py (4) |
| 5 | Health checks (up, down, timeout, degraded, URLs, defaults, concurrent, partial) | GREEN | test_preflight_live.py (8) |
| 6 | Model endpoints (all reachable, partial, none, unreachable, hardware) | GREEN | test_preflight_models.py (5) |
| 7 | LLM synthesis (prompt load, narrative, tokens, latency, fallback, empty) | GREEN | test_preflight_llm.py (8) |
| 8 | LLM trend (find receipt, trend narrative, degradation, unavailable) | GREEN | test_preflight_trend.py (6) |
| 9 | Verdict logic (READY, NOT READY x4, warnings, LLM supplement x2) | GREEN | test_preflight_verdict.py (10) |
| 10 | Receipt generation (schema, scan data, LLM, save, valid JSON) | GREEN | test_preflight_receipt.py (5) |
| 11 | StarGate feedback (publish, event type, unreachable, lab code) | GREEN | test_preflight_feedback.py (4) |
| 12 | Graceful degradation (no config, repo-only, live-only, partial, LLM down, SG down, scanners missing) | GREEN | test_preflight_degradation.py (8) |
| 13 | Output formatting (scanners, services, verdict, receipt path) | GREEN | test_preflight_output.py (4) |

## Signal → Decision → Execute → Validate → Learn

| Stage | Implementation | LLM | Status |
|-------|---------------|-----|--------|
| Signal | NovaScan + DarkScope + health + models | — | GREEN |
| Decision | LLM synthesis (preflight-synthesis.yaml) | Granite 3.2 8B (micro) | GREEN |
| Execute | (read-only) | — | — |
| Validate | LLM trend (preflight-trend.yaml) | Granite 3.2 8B (micro) | GREEN |
| Learn | StarGate POST /integration/external-evidence | — | GREEN |

## Files

| File | Purpose | Lines |
|------|---------|-------|
| `rubrics/preflight.yaml` | EDD rubric (11 dimensions) | 130 |
| `prompts/preflight-synthesis.yaml` | Cross-scanner correlation prompt | 30 |
| `prompts/preflight-trend.yaml` | Historical baseline comparison prompt | 25 |
| `backend/preflight/__init__.py` | Module init | 4 |
| `backend/preflight/args.py` | Argument parsing | 40 |
| `backend/preflight/scanners.py` | NovaScan + DarkScope wrappers | 80 |
| `backend/preflight/health.py` | Service + model health checks | 70 |
| `backend/preflight/llm.py` | LLM synthesis + trend | 65 |
| `backend/preflight/verdict.py` | Deterministic verdict logic | 35 |
| `backend/preflight/receipt.py` | Receipt + StarGate feedback | 50 |
| `backend/preflight/output.py` | Terminal formatting | 20 |
| `backend/tests/test_preflight_*.py` | 13 test files | 77 tests |

# Onboard Build Matrix

**Component:** `/onboard` skill — partner demo self-service pipeline  
**Rubric:** `rubrics/onboard.yaml`  
**Total Tests:** 85 | **Passed:** 85 | **Failed:** 0  
**Status:** GREEN (all gates passing)

## Platform Gates

| # | Gate | Status | Evidence |
|---|------|--------|----------|
| 1 | Input handling (local path, URL, invalid, empty, injection, git, non-git) | GREEN | test_onboard_input.py (7) |
| 2 | Phase 1 scan (tier, grade, blockers, failures, resources, unsupported) | GREEN | test_onboard_scan.py (10) |
| 3 | LLM classification (auto-fixable, needs-human, false-positive, confidence, context, fallback, batch) | GREEN | test_onboard_classify.py (10) |
| 4 | Phase 2 remediate (auto-fix, needs-human, false-positive, skip, count, confidence, reasoning, failure) | GREEN | test_onboard_remediate.py (8) |
| 5 | Phase 3 configure (generate, namespace, workloads, yaml, slug, custom-slug, seats, structural, missing-workloads, wrong-type, llm-fallback, write) | GREEN | test_onboard_configure.py (12) |
| 6 | LLM config validation (prompt, over-provision, under-provision, correct, reference, shown, fallback, ratio) | GREEN | test_onboard_validate_llm.py (8) |
| 7 | Phase 4 scaffold (existing detected, no content, nav, index, getting-started, file-list) | GREEN | test_onboard_scaffold.py (6) |
| 8 | Phase 5 publish (local files, no-git, gh-missing, pr-mode, lp-success, lp-unreachable, outcome-fields, outcome-models) | GREEN | test_onboard_publish.py (8) |
| 9 | Launchpad feedback (event-type, catalog-id, unreachable, pr-url) | GREEN | test_onboard_feedback.py (4) |
| 10 | End-to-end (full pipeline, idempotent, no-findings, outcome, scaffold-skip, receipt) | GREEN | test_onboard_e2e.py (6) |
| 11 | Graceful degradation (novascan-missing, darkscope-missing, gh-missing, llm-down-classify, llm-down-validate, launchpad-down) | GREEN | test_onboard_degradation.py (6) |

## Signal -> Decision -> Execute -> Validate -> Learn

| Stage | Implementation | LLM | Status |
|-------|---------------|-----|--------|
| Signal | NovaScan + DarkScope scans | — | GREEN |
| Decision | LLM classify findings (onboard-classify.yaml) | Granite 3.2 8B (micro) | GREEN |
| Execute | Claude applies fixes + NovaScan generates AgnosticV | — | GREEN |
| Validate | LLM review config (onboard-validate.yaml) | Granite 3.2 8B (micro) | GREEN |
| Learn | Launchpad POST /callbacks/ | — | GREEN |

## Workflow Rubric

| # | Workflow Step | GREEN (pass) | RED (fail) | Status |
|---|-------------|--------------|------------|--------|
| 1 | Parse local repo path | Path resolved, git detected | Invalid path error | GREEN |
| 2 | Parse GitHub URL | Cloned to tmp, path resolved | Clone fails gracefully | GREEN |
| 3 | NovaScan scan | Tier + resources returned | Scanner error, partial report | GREEN |
| 4 | DarkScope scan | Grade + findings returned | Scanner error, grade unknown | GREEN |
| 5 | Combined report | Both results merged | One scanner failed, partial | GREEN |
| 6 | Blocker detection | Critical findings flagged | No blockers on clean repo | GREEN |
| 7 | LLM finding classify | Auto-fixable/human/FP classified | LLM down, severity fallback | GREEN |
| 8 | Finding remediation | Fix applied, re-scan improves | Fix rejected, grade unchanged | GREEN |
| 9 | AgnosticV generation | Valid common.yaml produced | Generation fails gracefully | GREEN |
| 10 | LLM config review | Over/under-provision flagged | LLM down, structural only | GREEN |
| 11 | Showroom scaffold | Antora structure created | Existing content preserved | GREEN |
| 12 | Local publish | Files written, receipt generated | Write error handled | GREEN |
| 13 | PR publish | Branch + commit + PR created | gh error handled | GREEN |
| 14 | Launchpad feedback | Outcome published | Launchpad unreachable, local | GREEN |

## Files

| File | Purpose | Lines |
|------|---------|-------|
| `rubrics/onboard.yaml` | EDD rubric (11 dimensions) | 125 |
| `prompts/onboard-classify.yaml` | Finding classification prompt | 30 |
| `prompts/onboard-validate.yaml` | Config review prompt | 30 |
| `backend/onboard/__init__.py` | Module init | 4 |
| `backend/onboard/input.py` | Input parsing + URL cloning | 65 |
| `backend/onboard/scan.py` | Phase 1 orchestration | 50 |
| `backend/onboard/classify.py` | LLM classification + fallback | 95 |
| `backend/onboard/configure.py` | AgnosticV generation + LLM validation | 110 |
| `backend/onboard/scaffold.py` | Showroom content scaffolding | 50 |
| `backend/onboard/publish.py` | Local/PR publish + Launchpad feedback | 100 |
| `~/.claude/commands/onboard.md` | Skill file | 130 |
| `backend/tests/test_onboard_*.py` | 11 test files | 85 tests |

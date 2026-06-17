# BUILD_MATRIX_XEON6 — Intel Xeon 6 Model Alignment + Quality

**Date:** 2026-06-15 (Trial Run #2 — all models swapped to granite-3-2-8b-instruct)
**Constraint:** All models ≤8B, Xeon 6 only, no Gaudi
**Model:** granite-3-2-8b-instruct via MAAS (426-532ms on Xeon 6)
**Repos:** 25 | **Probes run:** 123 | **Probes passed:** 119

## Red/Green Matrix

| Lab | Security | Model | Routing | Live | Resources | Brand | Quality | Ready |
|---|---|---|---|---|---|---|---|---|
| LB1216-auto | 🟢 A | 🟢 | 🟢 | 🟢 532ms | 🟢 | 🔴 F | 🟢 A 4/4 | ✅ |
| LB1216-show | 🟢 A | 🟢 | 🟢 | 🟢 446ms | 🟢 | 🟢 C | 🟢 A 4/4 | ✅ |
| LB1401-qs | 🟢 A | 🟢 | 🔴 | 🔴 | 🔴 | 🔴 F | 🟢 A 4/4 | |
| LB1401-auto | 🟡 C | 🟢 | 🔴 | 🔴 | 🟢 | 🔴 F | 🟢 A 5/5 | |
| LB1401-show | 🟢 A | 🟢 | 🔴 | 🔴 | 🟢 | 🟢 C | — | |
| LB1464-show | 🟢 A | 🟢 | 🔴 | 🟢 435ms | 🟢 | 🟢 C | 🟢 A 4/4 | |
| LB2759-auto | 🟢 A | 🟢 | 🔴 | 🟢 428ms | 🟢 | 🔴 F | 🟡 B 12/14 | |
| LB2759-show | 🟢 A | 🟢 | 🟢 | 🟢 440ms | 🟢 | 🟢 C | — | ✅ |
| LB1758-auto | 🟡 C | 🟢 | 🔴 | 🟢 438ms | 🟢 | 🔴 F | — | |
| LB1758-show | 🟢 B | 🟢 | 🟢 | 🟢 438ms | 🟢 | 🟢 C | 🟢 A 5/5 | ✅ |
| LB2010-auto | 🟢 A | 🟢 | 🔴 | 🟢 443ms | 🟢 | 🔴 F | — | |
| LB2010-show | 🟢 B | 🟢 | 🔴 | 🟢 426ms | 🟢 | 🔴 F | — | |
| LB2862-auto | 🟡 C | 🟢 | 🔴 | 🟢 435ms | 🟢 | 🔴 F | — | |
| LB2862-show | 🟢 A | 🟢 | 🔴 | 🟢 432ms | 🟢 | 🟢 C | 🟢 A 4/4 | |
| LB2863-role | 🟢 A | 🟢 | 🟢 | 🟢 438ms | 🟢 | 🔴 F | 🟢 A 4/4 | ✅ |
| LB2863-charts | 🔴 D | 🟢 | 🟢 | 🟢 436ms | 🟢 | 🔴 F | — | |
| qs-data-gov | 🟡 C | 🔴 | 🟢 | 🟢 442ms | 🔴 | 🔴 F | 🟢 A 4/4 | |
| qs-it-self-svc | 🔴 F | 🟢 | 🔴 | 🟢 431ms | 🔴 | 🔴 F | 🟢 A 28/29 | |
| qs-ppe-comp | 🔴 D | 🟢 | 🔴 | 🟢 436ms | 🔴 | 🔴 F | 🟢 A 4/4 | |
| qs-product-rec | 🟡 C | 🟢 | 🔴 | 🟢 440ms | 🟢 | 🔴 F | 🟢 A 4/4 | |
| qs-rag | 🟡 C | 🟢 | 🔴 | 🔴 | 🔴 | 🔴 F | 🟢 A 4/4 | |
| LB2144-auto | 🟡 C | 🟢 | 🔴 | 🟢 428ms | 🟢 | 🔴 F | 🟢 A 4/4 | |
| LB2144-show | 🟢 B | 🟢 | 🔴 | 🟢 439ms | 🟢 | 🟢 B | — | |
| LB2861-show | 🟢 A | 🟢 | 🔴 | 🟢 430ms | 🟢 | 🟢 B | 🟢 A 4/4 | |
| LB2645 | 🟢 A | 🟢 | 🔴 | 🟢 429ms | 🟢 | 🔴 F | 🟢 A 4/4 | |

## Summary

| Dimension | 🟢 GREEN | 🟡 WARN | 🔴 RED |
|-----------|----------|---------|--------|
| Security | 14 | 7 | 4 |
| Model Compliance | 24 | — | 1 |
| Routing | 8 | — | 17 |
| Live Inference | 21 | — | 4 |
| Resources | 20 | — | 5 |
| Branding | 8 | — | 17 |
| Quality Probes | 16 (A) | 1 (B) | 0 |
| **ALL GREEN** | **5** | | |

## Quality Probe Results

| Lab | Grade | Pass/Total | Probes Tested | Notable |
|-----|-------|------------|---------------|---------|
| LB1216 (both) | A | 8/8 | Standard | Clean |
| LB1401 (qs+auto) | A | 9/9 | Standard + PeachPal | Chatbot works on granite |
| LB1464 | A | 4/4 | Standard | External MAAS |
| **LB2759-auto** | **B** | **12/14** | 6 SRE agents + standard | 235B→8B: structured output works, minor keyword drift |
| LB1758-show | A | 5/5 | Standard + RAG config | 14B→8B: clean |
| LB2862-show | A | 4/4 | Standard | Clean |
| LB2863-role | A | 4/4 | Standard | External LiteLLM |
| qs-data-gov | A | 4/4 | Standard | 14B in sub-charts (skip at deploy) |
| **qs-it-self-svc** | **A** | **28/29** | 29 probes (agents + states) | 17B→8B: all flows work, 1 terse response |
| qs-ppe-comp | A | 4/4 | Standard (text only) | Image analysis untestable |
| qs-product-rec | A | 4/4 | Standard | 70B→8B: clean |
| qs-rag | A | 4/4 | Standard | Clean |
| LB2144-auto | A | 4/4 | Standard | 120B→8B: clean |
| LB2861-show | A | 4/4 | Standard | Was Tier 4, actually 8B |
| LB2645 | A | 4/4 | Standard | Gemini→granite: clean |

## Legend

- 🟢 = PASS
- 🟡 = WARNING (acceptable but has findings)
- 🔴 = FAIL (needs remediation)
- ✅ = ALL GREEN — ready for agnosticv discussion
- Quality grades: A (≥90%), B (≥75%), C (≥50%), F (<50%)

## Promotion Gate

Repos that are ALL GREEN across Security + Model + Routing + Live + Resources = ready for agnosticv catalog creation (pending Nate Stephany approval).

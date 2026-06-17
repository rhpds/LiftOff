# Brand Audit Build Matrix

**Component:** `/brand-audit` skill — Intel + Red Hat co-branding alignment  
**Rubric:** `rubrics/brand-audit.yaml`  
**Total Tests:** 32 | **Passed:** 32 | **Failed:** 0  
**Status:** GREEN (all gates passing)

## Platform Gates

| # | Gate | Status | Evidence |
|---|------|--------|----------|
| 1 | Input handling (agnosticv dir, deploy dir, showroom, common.yaml, empty) | GREEN | test_brand_audit.py (5) |
| 2 | Catalog branding (display name, keywords, description, hardware, models) | GREEN | test_brand_audit.py (7) |
| 3 | Showroom branding (index, architecture, performance, info message) | GREEN | test_brand_audit.py (5) |
| 4 | Model hardware verification (MAAS, unknown, routing, no routing, weights) | GREEN | test_brand_audit.py (6) |
| 5 | Partnership messaging (Intel, Red Hat, IBM, consistent, inconsistent) | GREEN | test_brand_audit.py (5) |
| 6 | Report generation (full audit, strong grade, low grade, suggestions) | GREEN | test_brand_audit.py (4) |

## Checks Per Category

| Category | Checks | What It Validates |
|----------|--------|-------------------|
| Catalog Branding | 7 | display_name, keywords, models, description (Intel refs, hardware, model-hw mapping) |
| Showroom Content | 5 | index Intel refs, architecture hardware, performance data, info message |
| Model Hardware | 4+ | MAAS catalog membership, LITELLM routing, no local weights |
| Partnership | 5 | Intel role, Red Hat role, IBM role, cross-document consistency |

## Grading Scale

| Grade | Score % | Meaning |
|-------|---------|---------|
| A | 90%+ | Strong co-branding alignment |
| B | 75-89% | Good with minor gaps |
| C | 60-74% | Weak areas need attention |
| D | 40-59% | Significant branding gaps |
| F | <40% | No Intel co-branding |

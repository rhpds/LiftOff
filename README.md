# LiftOff — Demo Readiness Pipeline

Pipeline tools that verify demo repos are ready for the Red Hat Demo Platform (RHDP). LiftOff scans, validates, and generates everything RHDP needs to provision a demo — then hands it off. LiftOff does not provision or deploy.

```
Developer has a demo repo
        │
        ▼
  /onboard ~/my-demo          ← NovaScan + DarkScope + LLM → AgnosticV config
  /preflight ~/my-demo        ← readiness check + receipt → StarGate
  /brand-audit ~/my-demo      ← Intel co-branding alignment
        │
        ▼
  AgnosticV config ready       ← LiftOff's output
        │
        ▼
  ═══ HANDOFF TO RHDP ═══
  Sandbox API → Babylon → AgnosticD → Deployed
```

## What LiftOff Does

| Tool | Purpose | What It Uses |
|------|---------|-------------|
| `/onboard` | Take a repo from code to RHDP-ready | NovaScan (capacity), DarkScope (security), LLM (classify + validate) |
| `/preflight` | Verify demo readiness before sessions | NovaScan, DarkScope, service health checks, LLM synthesis |
| `/brand-audit` | Check Intel + Red Hat co-branding alignment | NovaScan model catalog, content pattern matching |

## What LiftOff Does NOT Do

- Provision namespaces — RHDP does this via Sandbox API
- Deploy workloads — RHDP does this via AgnosticD
- Run Ansible — RHDP handles all Ansible execution
- Manage clusters — RHDP infra team manages clusters

## Directory Structure

```
pipeline/              # Demo readiness tools
  preflight/           # /preflight skill — readiness verification
  onboard/             # /onboard skill — repo → RHDP-ready pipeline
  brand_audit/         # /brand-audit skill — Intel co-branding check

agnosticv/             # OUTPUT: AgnosticV catalog configs for RHDP
  ai-qs-intel-inference-pilot/     # Tier 1: MAAS API key only
  ai-qs-intel-inference-tenant/    # Tier 2: Full demo on shared cluster
  ai-qs-intel-inference-dedicated/ # Tier 3: Demo + local CPU inference
  ai-qs-intel-inference-cluster/   # Base cluster infra

rubrics/               # EDD specs for pipeline tools
prompts/               # LLM prompt templates

tests/                 # All tests (catalog + pipeline)
```

## Provisioning Tiers

Right-sized by NovaScan based on demo requirements:

| Tier | What Gets Provisioned | Resources | When |
|------|----------------------|-----------|------|
| **Pilot** | LiteLLM API key only | 2 CPU, 4Gi | API-only access to MAAS models |
| **Partner** | App + frontend + database | 8-20 CPU, 16-32Gi | Standard demo with UI and MAAS inference |
| **Dedicated** | Partner + local inference pods | 20-40+ CPU, 32-64Gi | Demos needing local model serving |

## Onboarding a New Demo

```bash
# 1. Scan and generate config
/onboard ~/Documents/my-demo

# 2. Verify readiness
/preflight ~/Documents/my-demo

# 3. Check branding
/brand-audit ~/Documents/my-demo

# 4. PR the AgnosticV config to RHDP
```

## Testing

```bash
make test            # All tests (catalog + pipeline)
make test-catalog    # AgnosticV catalog structure validation
make test-pipeline   # Pipeline tools (preflight, onboard, brand-audit)
```

## External Dependencies

| Tool | Location | Purpose |
|------|----------|---------|
| [NovaScan](https://github.com/rhpds/novascan) | `~/Documents/novascan` | Repo scanning, tier recommendation, AgnosticV generation |
| [DarkScope](https://github.com/rhpds/darkscope) | `~/Documents/darkscope` | Security scanning, risk grading |
| LiteLLM/MAAS | Remote | LLM calls for finding classification, config validation, risk synthesis |

## Related Projects

- **[Platform Dashboard](https://github.com/rhpds/platform-dashboard)** — Visualization of Launchpad, StarGate, DeepField, GeoLux
- **[InferMark](https://github.com/rhpds/infermark)** — Intel inference benchmarking (Gaudi vs Xeon vs CPU)
- **[Triforce](https://github.com/rhpds/triforce)** — Multi-agent AI demo (first product through the pipeline)

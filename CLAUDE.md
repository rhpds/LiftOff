# CLAUDE.md — Agent Instructions for LiftOff

## What This Is

Demo readiness pipeline for RHDP. LiftOff verifies demo repos are ready for the Red Hat Demo Platform and generates the AgnosticV configs that RHDP needs to provision them. LiftOff does NOT provision, deploy, or run Ansible — RHDP handles all of that.

Three pipeline tools: `/preflight` (readiness check), `/onboard` (repo → RHDP-ready), `/brand-audit` (Intel co-branding alignment).

## Architecture

```
/onboard     → NovaScan + DarkScope + LLM → AgnosticV config
/preflight   → NovaScan + DarkScope + health checks + LLM → verdict + receipt
/brand-audit → NovaScan catalog + content scan → branding grade
                    │
                    ▼
            agnosticv/ configs → HANDOFF TO RHDP
```

## Development

```bash
make test            # All tests
make test-catalog    # AgnosticV catalog validation
make test-pipeline   # Pipeline tools (preflight, onboard, brand-audit)
```

## Key Conventions

- **LiftOff does not provision** — it generates configs, RHDP provisions
- **No Ansible in this repo** — Ansible roles live in RHDP repos (agnosticd, agnosticv)
- **AgnosticV configs are the output** — `agnosticv/` contains what RHDP consumes
- **Pipeline tools use NovaScan + DarkScope** — via PYTHONPATH, not pip installed
- **LLM calls go through LiteLLM/MAAS** — same proxy as all platform products
- **Prompts in `prompts/`** — YAML templates following StarGate's pattern
- **Rubrics in `rubrics/`** — EDD specs written before implementation
- **AgnosticV YAML**: `#include` directives reference external files. Strip before parsing.
- **Unique labels**: Each tier must have distinct namespace suffix and sandbox lab label.

## File Structure

```
pipeline/              # Demo readiness tools
  preflight/           # 8 modules: args, scanners, health, llm, verdict, receipt, output
  onboard/             # 6 modules: input, scan, classify, configure, scaffold, publish
  brand_audit/         # 1 module: scanner

agnosticv/             # AgnosticV catalog configs (RHDP consumes these)
  ai-qs-intel-inference-cluster/    # Base cluster
  ai-qs-intel-inference-pilot/      # Tier 1: MAAS API key only
  ai-qs-intel-inference-tenant/     # Tier 2: Full demo
  ai-qs-intel-inference-dedicated/  # Tier 3: Demo + local CPU inference

rubrics/               # EDD specs
prompts/               # LLM prompt templates
tests/                 # All tests (catalog + pipeline)
```

## External Dependencies

- **NovaScan** at `~/Documents/novascan/src` — capacity scanning, tier recommendation, AgnosticV generation
- **DarkScope** at `~/Documents/darkscope/src` — security scanning, risk grading
- **LiteLLM/MAAS** — remote LLM calls (Granite 3.2 8B for classification/validation)

## Related Repos

- **[Platform Dashboard](https://github.com/rhpds/platform-dashboard)** — Visualization of Launchpad, StarGate, DeepField, GeoLux
- **[NovaScan](https://github.com/rhpds/novascan)** — Repo scanning + tier recommendation
- **[DarkScope](https://github.com/rhpds/darkscope)** — Security scanning
- **[InferMark](https://github.com/rhpds/infermark)** — Intel inference benchmarking
- **[Triforce](https://github.com/rhpds/triforce)** — Multi-agent AI demo (first product through the pipeline)

## What NOT To Do

- Don't add Ansible playbooks or roles — that's RHDP's domain
- Don't provision or deploy anything — LiftOff generates configs, RHDP provisions
- Don't modify AgnosticV configs by hand — use `/onboard` to generate them
- Don't commit API keys — `.env` files are gitignored

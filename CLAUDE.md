# CLAUDE.md — Agent Instructions for LiftOff

## What This Is

RHDP & RHAI provisioning engine. Manages multi-tenant deployment of AI demos on OpenShift via AgnosticD v2 and the OpenShift Sandbox API. Three-tier model: Pilot (MAAS API key), Partner (full demo), Dedicated (local CPU inference).

## Architecture

```
AgnosticV catalog items → Sandbox API → AgnosticD v2 → OpenShift cluster
                                            ↓
                              Ansible roles deploy per-tenant workloads
```

No application code here — just provisioning configs and Ansible roles.

## Development

```bash
# Run tests
python3 -m pytest tests/ -v

# Or use make
make test
```

## Key Conventions

- **AgnosticV YAML**: `#include` directives reference external files in the AgnosticV includes repo. Strip them before YAML parsing.
- **No invented `__meta__` keys**: New catalog items must use only keys that exist in the tenant reference (`ai-qs-intel-inference-tenant/common.yaml`).
- **Unique labels**: Each tier must have a distinct namespace suffix and sandbox lab label.
- **Jinja2 templates**: Ansible templates use `{{ }}` with Ansible filters (`| bool`, `| default()`). When testing with plain Jinja2, register the `bool` filter.

## File Structure

```
agnosticv/
  ai-qs-intel-inference-cluster/    # Base cluster (Keycloak, OpenShift AI)
  ai-qs-intel-inference-pilot/      # Tier 1: MAAS API key only
  ai-qs-intel-inference-tenant/     # Tier 2: Gateway + frontend + DB
  ai-qs-intel-inference-dedicated/  # Tier 3: Tier 2 + local vLLM CPU

ansible/collections/rhpds/intel_inference/
  roles/
    ocp4_workload_intel_rh_inference_demo/   # Gateway + frontend + postgres
    ocp4_workload_intel_cpu_inference/       # vLLM CPU pods (Tier 3)
```

## Testing

85 tests. Template rendering tests require `jinja2` with a custom `bool` filter registered. Variable chain tests validate agnosticv vars override role defaults correctly.

## Related Repos

- **NovaScan** ([rhpds/NovaScan](https://github.com/rhpds/NovaScan)): Scans repos → recommends tiers → generates the configs that go here
- **Intel Demo** ([rhpds/red-hat-intel-partnership-demo](https://github.com/rhpds/red-hat-intel-partnership-demo)): The demo app this provisions

# LiftOff — RHDP Provisioning Engine for AI Demos

Multi-tier provisioning engine for deploying AI inference demos on Red Hat Demo Platform (RHDP). Manages the full lifecycle from cluster setup through tenant provisioning via AgnosticD and the OpenShift Sandbox API.

## Three-Tier Model

| Tier | What Gets Deployed | Resources | Use Case |
|------|-------------------|-----------|----------|
| **Pilot** | LiteLLM API key only | 2 CPU, 4Gi | Quick model evaluation via MAAS |
| **Partner** | Gateway + Frontend + PostgreSQL | 20 CPU, 32Gi | Full demo with dashboards |
| **Dedicated** | Partner stack + vLLM CPU pods | 40 CPU, 64Gi | Local inference, no MAAS dependency for CPU |

## Architecture

```
RHDP Babylon Portal
    |
    |-- Orders "Pilot" ----> Namespace + LiteLLM virtual key
    |-- Orders "Partner" --> Namespace + Gateway + Frontend + DB (inference via MAAS)
    +-- Orders "Dedicated" -> Partner stack + local vLLM CPU pods
         |
         v
    Sandbox API matches cloud_selector --> OcpSandbox cluster
         |
         v
    AgnosticD v2 runs workloads in order:
      1. Keycloak user (Partner/Dedicated)
      2. Tenant namespace with quotas
      3. LiteLLM virtual key (7-day TTL)
      4. Inference demo (Gateway + Frontend + DB)
      5. CPU inference pods (Dedicated only)
      6. Showroom lab guide (Partner/Dedicated)
```

## Directory Structure

```
agnosticv/                          # RHDP catalog items
  ai-qs-intel-inference-cluster/    # Base cluster (Keycloak, GitOps, OpenShift AI)
  ai-qs-intel-inference-pilot/      # Tier 1: MAAS API key only
  ai-qs-intel-inference-tenant/     # Tier 2: Full demo on shared cluster
  ai-qs-intel-inference-dedicated/  # Tier 3: Demo + local CPU inference

ansible/
  collections/rhpds/intel_inference/  # Ansible collection (v0.2.0)
    roles/
      ocp4_workload_intel_rh_inference_demo/  # Gateway + Frontend + DB
      ocp4_workload_intel_cpu_inference/      # vLLM CPU pods (Tier 3)
  roles/tenant_onboard/              # Namespace isolation, quotas, network policies
  playbooks/                         # deploy-cpu, deploy-gaudi, teardown, etc.
```

## Prerequisites

- RHDP/Babylon access for ordering catalog items
- OpenShift Sandbox API credentials (for registering clusters)
- LiteLLM master API key (`litemaas-master_api` secret in AgnosticV includes)
- HuggingFace token (for Dedicated tier model downloads)

## AgnosticV `#include` Directives

The catalog YAML files reference shared includes managed by the RHDP platform team:

- `#include /includes/sandbox-api.yaml` — Sandbox API registration
- `#include /includes/secrets/litemaas-master_api.yaml` — LiteLLM admin credentials
- `#include /includes/access-restriction-*.yaml` — Access control policies

These files live in the AgnosticV includes repository, not in this repo.

## Sandbox Labels

| Tier | Lab Label | Namespace Suffix |
|------|-----------|-----------------|
| Cluster | `ai-qs-intel-inference` | (cluster-scoped) |
| Pilot | `ai-qs-intel-inference` | `intel-inference-pilot` |
| Partner | `ai-qs-intel-inference` | `intel-inference` |
| Dedicated | `ai-qs-intel-inference-dedicated` | `intel-inference-dedicated` |

Pilot and Partner share the same cluster. Dedicated targets a separate cluster with more CPU capacity.

## Related Projects

- **CheckSum** — Scans demo repos to recommend the right provisioning tier
- **Intel Demo** — The demo application this engine provisions

Flow: **CheckSum** scans a repo -> recommends tier -> **LiftOff** deploys it.

## Testing

```bash
make test
```

54 tests across 3 stages:
- Stage 1: Tiered provisioning (catalog structure, labels, tier validation)
- Stage 2: CPU inference role (Ansible role, templates, security)
- Tenant onboard + playbooks (role structure, playbook validation)

# LiftOff — RHDP & RHAI Provisioning Engine

Provisioning engine for Red Hat Demo Platform (RHDP) and Red Hat AI (RHAI) quickstarts. Manages multi-tenant deployment of AI demos on OpenShift via AgnosticD v2 and the OpenShift Sandbox API.

LiftOff provides the AgnosticV catalog items, Ansible roles, and playbooks that the Babylon provisioning pipeline uses to deploy AI demos onto shared clusters. It follows the standard RHDP `quickstart_deploy_via_make` pattern and integrates with MAAS/LiteLLM for model access.

## How It Works

```
RHDP Babylon Portal
    |
    +-- User orders an AI Quickstart
         |
         v
    Sandbox API matches cloud_selector --> shared OcpSandbox cluster
         |
         v
    AgnosticD v2 runs workloads:
      1. Keycloak user (SSO)
      2. Tenant namespace (quotas, limits, network policies)
      3. LiteLLM virtual key (scoped MAAS API key, 7-day TTL)
      4. App deployment (Helm via make, or custom Ansible role)
      5. Showroom lab guide
```

## Provisioning Tiers

Right-sized resource allocation based on demo requirements (use [CheckSum](https://github.com/rhpds/CheckSum) to determine the correct tier):

| Tier | What Gets Deployed | Resources | When to Use |
|------|-------------------|-----------|-------------|
| **Pilot** | LiteLLM API key only | 2 CPU, 4Gi | API-only access to MAAS models |
| **Partner** | App + frontend + database | 8-20 CPU, 16-32Gi | Standard demo with UI and MAAS inference |
| **Dedicated** | Partner stack + local inference pods | 20-40+ CPU, 32-64Gi | Demos needing local model serving |

## Directory Structure

```
agnosticv/                              # RHDP catalog items (AgnosticV configs)
  ai-qs-intel-inference-cluster/        # Base cluster infra (Keycloak, OpenShift AI, GitOps)
  ai-qs-intel-inference-pilot/          # Tier 1: MAAS API key only
  ai-qs-intel-inference-tenant/         # Tier 2: Full demo on shared cluster
  ai-qs-intel-inference-dedicated/      # Tier 3: Demo + local CPU inference

ansible/
  collections/rhpds/intel_inference/    # Ansible collection (roles for Intel demo)
  roles/tenant_onboard/                # Namespace isolation: quotas, limits, network policies
  playbooks/                           # Operational playbooks (deploy, teardown, health-check)
```

## Creating a New AI Quickstart

1. **Scan the demo repo** with CheckSum to determine tier and resource requirements:
   ```bash
   checksum plan ~/Documents/my-demo --seats 60
   ```

2. **Generate the agnosticv catalog item**:
   ```bash
   checksum plan ~/Documents/my-demo --seats 60 \
     --generate-agnosticv ./agnosticv/ai-qs-my-demo-tenant/ \
     --repo-url https://github.com/rh-ai-quickstart/my-demo
   ```

3. **Review and adjust** the generated `common.yaml` — verify quotas, model list, deploy params

4. **Add a cluster config** if needed (or reuse an existing shared cluster)

5. **Test** via the RHDP dev stage before promoting to prod

## RHDP Integration

### AgnosticV Includes

Catalog items reference shared includes from the AgnosticV platform repo:
- `#include /includes/sandbox-api.yaml` — Sandbox API registration
- `#include /includes/secrets/litemaas-master_api.yaml` — MAAS admin key for virtual key generation
- `#include /includes/access-restriction-*.yaml` — Access control (quickstarts-ai, admins-only)
- `#include /includes/parameters/purpose.yaml` — Stage selection (dev/test/prod)

### Sandbox API

Clusters register as `OcpSandbox` with cloud selectors. Tenants match via:
- `cloud: cnv-dedicated-shared` — shared CNV pool
- `lab: ai-qs-<name>` — pins to a specific quickstart's cluster (for events/prod)
- `purpose: dev|test|prod` — stage selection

### MAAS / LiteLLM

Each tenant gets a scoped virtual API key (7-day TTL) via the `rhpds.litellm_virtual_keys` collection. Keys are generated from the MAAS master key at provision time and scoped to only the models the demo needs.

## Related Projects

- **[CheckSum](https://github.com/rhpds/CheckSum)** — Scans demo repos, recommends provisioning tiers, generates right-sized agnosticv configs
- **[rh-ai-quickstart](https://github.com/rh-ai-quickstart)** — RHAI quickstart demo repos
- **[agnosticd-v2](https://github.com/agnosticd/agnosticd-v2)** — AgnosticD provisioning framework
- **[ai_quickstarts](https://github.com/agnosticd/ai_quickstarts)** — Shared AI quickstart Ansible collection

## Testing

```bash
make test        # 78 tests
make test-cov    # with coverage
```

Tests validate:
- Catalog item structure, label uniqueness, tier configurations
- Ansible role structure, task files, security hardening
- Template rendering with per-tier variables (Jinja2)
- Variable chain validation (agnosticv → role defaults)
- Deployment ordering (namespace → litellm → app → inference)
- Playbook structure and role references

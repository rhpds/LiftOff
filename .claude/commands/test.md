# Run LiftOff tests

Run the provisioning test suite.

## Instructions

```bash
python3 -m pytest tests/ -v
```

85 tests across:
- Stage 1: Tiered provisioning (catalog structure, labels, tiers)
- Stage 2: CPU inference role (Ansible, templates, security)
- Stage 3: Deployment validation (template rendering, variable chains, ordering)
- Tenant onboard + playbooks

Report pass/fail count.

## Arguments

$ARGUMENTS - Optional: specific test file.

# Claude Code Skills

LiftOff includes Claude Code slash commands for provisioning validation.

## Available Skills

### `/test`
Run the provisioning test suite.

```
/test                          # Run all 85 tests
/test test_tiered_provisioning # Run tier validation only
/test test_template_rendering  # Run template tests only
```

**Tests cover:**
- Stage 1: Catalog structure, label uniqueness, tier configurations
- Stage 2: CPU inference role, Ansible templates, security hardening
- Stage 3: Template rendering, variable chains, deployment ordering
- Tenant onboard and playbook validation

## Setup

Skills are in `.claude/commands/`. Claude Code loads them automatically when working in this directory.

## Related Tools

| Tool | Repo | Purpose |
|------|------|---------|
| **NovaScan** | [rhpds/NovaScan](https://github.com/rhpds/NovaScan) | Scan repos → recommend tiers → generate agnosticv configs |
| **Intel Demo** | [rhpds/red-hat-intel-partnership-demo](https://github.com/rhpds/red-hat-intel-partnership-demo) | The demo application LiftOff provisions |

# Claude Code Skills

LiftOff includes Claude Code slash commands for the demo readiness pipeline.

## Pipeline Skills (user-level, work from any repo)

### `/onboard`
Take a demo repo from code to RHDP-ready. 5-phase pipeline: scan → remediate → configure → scaffold → publish.

```
/onboard ~/Documents/my-demo
/onboard https://github.com/partner/their-demo
```

### `/preflight`
Verify demo readiness. Scans repo + checks live services + LLM risk synthesis.

```
/preflight ~/Documents/my-demo
/preflight --live enterprise-rag
/preflight ~/Documents/my-demo --live enterprise-rag
```

### `/brand-audit`
Check Intel + Red Hat co-branding alignment. Grades A-F with suggestions.

```
/brand-audit ~/Documents/my-demo
```

## Local Skills

### `/test`
Run the test suite.

```
/test                    # Run all tests (catalog + pipeline)
/test test-catalog       # AgnosticV catalog validation only
/test test-pipeline      # Pipeline tools only
```

## External Tools Used by Pipeline

| Tool | Repo | Purpose |
|------|------|---------|
| **NovaScan** | [rhpds/novascan](https://github.com/rhpds/novascan) | Repo scanning, tier recommendation, AgnosticV generation |
| **DarkScope** | [rhpds/darkscope](https://github.com/rhpds/darkscope) | Security scanning, risk grading |
| **LiteLLM/MAAS** | Remote | LLM calls for classification, validation, synthesis |

"""Brand audit applicator — applies Intel Xeon 6 branding to repos."""

from __future__ import annotations

import difflib
from dataclasses import dataclass, field
from pathlib import Path

from pipeline.brand_audit.scanner import BrandAuditResult, detect_quickstart_structure

HARDWARE_LINE = "Powered by Intel Xeon 6 processors for CPU-optimized AI inference"
PLATFORM_LINE = "Running on Red Hat OpenShift AI with LiteLLM model serving"


@dataclass
class BrandFix:
    check_name: str
    action: str = "skip"  # create | modify | skip
    file_path: str = ""
    content: str = ""
    diff: str = ""


@dataclass
class BrandApplyResult:
    repo_name: str = ""
    fixes: list[BrandFix] = field(default_factory=list)
    before_grade: str = ""
    after_grade: str = ""

    @property
    def applied_count(self) -> int:
        return sum(1 for f in self.fixes if f.action in ("create", "modify"))


def _make_diff(path: str, original: str, modified: str) -> str:
    return "".join(difflib.unified_diff(
        original.splitlines(keepends=True),
        modified.splitlines(keepends=True),
        fromfile=f"a/{path}",
        tofile=f"b/{path}",
    ))


def _model_table_rows(models: list[dict]) -> str:
    rows = []
    for m in models:
        name = m.get("name", "unknown")
        params = m.get("params_b", 0)
        hw = "Intel Xeon 6 (CPU)" if params <= 8 else "GPU"
        role = m.get("role", "inference")
        rows.append(f"| {name}\n| {hw}\n| {role}")
    return "\n\n".join(rows) if rows else "| (models served via MAAS)\n| Intel Xeon 6\n| inference"


def _create_description_adoc(repo_path: Path, template_vars: dict) -> BrandFix:
    structure = detect_quickstart_structure(repo_path)

    target_dir = structure.get("agnosticv_dir")
    if target_dir:
        target = target_dir / "description.adoc"
    else:
        target = repo_path / "description.adoc"

    if target.exists():
        return BrandFix("description_adoc", "skip", str(target))

    lab_name = template_vars.get("lab_display_name", repo_path.name)
    lab_desc = template_vars.get("lab_description", "")
    model_rows = _model_table_rows(template_vars.get("models", []))

    content = f"""= {lab_name}

{lab_desc}

== Hardware

This lab runs on *Intel Xeon 6* processors optimized for CPU-based AI inference.
All models are served through the MAAS (Model as a Service) platform via LiteLLM,
eliminating the need for local GPU resources.

{HARDWARE_LINE}.

== Models

[cols="2,2,1"]
|===
| Model | Hardware | Use Case

{model_rows}

|===

== Technology Stack

* *Red Hat OpenShift AI* -- Enterprise AI/ML platform
* *Intel Xeon 6* -- CPU-optimized AI inference
* *LiteLLM/MAAS* -- Model routing and API management
"""

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    return BrandFix("description_adoc", "create", str(target), content=content,
                     diff=_make_diff(str(target.relative_to(repo_path)), "", content))


def _inject_keywords(repo_path: Path, template_vars: dict) -> BrandFix:
    structure = detect_quickstart_structure(repo_path)
    common_path = structure.get("common_yaml")
    if not common_path:
        return BrandFix("keywords_intel", "skip", detail="No common.yaml found")

    import yaml
    original = common_path.read_text()
    config = yaml.safe_load(original)
    meta = config.get("__meta__", {})
    catalog = meta.get("catalog", {})
    keywords = catalog.get("keywords", [])

    intel_keywords = ["intel", "xeon", "xeon-6", "cpu-inference"]
    added = [k for k in intel_keywords if k not in [kw.lower() for kw in keywords]]
    if not added:
        return BrandFix("keywords_intel", "skip", str(common_path))

    keywords.extend(added)
    catalog["keywords"] = keywords
    meta["catalog"] = catalog
    config["__meta__"] = meta

    modified = yaml.dump(config, default_flow_style=False, sort_keys=False)
    common_path.write_text(modified)
    rel = str(common_path.relative_to(repo_path))
    return BrandFix("keywords_intel", "modify", str(common_path),
                     diff=_make_diff(rel, original, modified))


def _modify_showroom_index(repo_path: Path, template_vars: dict) -> BrandFix:
    structure = detect_quickstart_structure(repo_path)
    index_path = structure.get("index_adoc")
    if not index_path:
        return BrandFix("showroom_index", "skip", detail="No index.adoc found")

    original = index_path.read_text()
    if "Intel Xeon" in original or "intel xeon" in original.lower():
        return BrandFix("showroom_index", "skip", str(index_path))

    hardware_section = f"""

== Hardware Platform

This lab runs on *Intel Xeon 6* processors, demonstrating CPU-optimized AI inference
without dedicated GPU hardware. Models are served through the Red Hat AI MAAS platform.

{HARDWARE_LINE}.
"""

    lines = original.splitlines(keepends=True)
    insert_after = -1
    for i, line in enumerate(lines):
        if line.strip().startswith("== ") and i > 0:
            insert_after = i
            break

    if insert_after == -1:
        modified = original.rstrip() + "\n" + hardware_section
    else:
        modified = "".join(lines[:insert_after]) + hardware_section + "\n" + "".join(lines[insert_after:])

    index_path.write_text(modified)
    rel = str(index_path.relative_to(repo_path))
    return BrandFix("showroom_index", "modify", str(index_path),
                     diff=_make_diff(rel, original, modified))


def _create_architecture_page(repo_path: Path, template_vars: dict) -> BrandFix:
    structure = detect_quickstart_structure(repo_path)
    showroom_dir = structure.get("showroom_dir")
    if not showroom_dir:
        return BrandFix("architecture_page", "skip", detail="No Showroom directory")

    pages_dir = showroom_dir / "pages"
    arch_page = pages_dir / "architecture.adoc"
    if arch_page.exists():
        return BrandFix("architecture_page", "skip", str(arch_page))

    models = template_vars.get("models", [])
    model_rows = ""
    for m in models:
        name = m.get("name", "unknown")
        params = m.get("params_b", 0)
        hw = "Intel Xeon 6 (CPU)" if params <= 8 else "GPU"
        model_rows += f"\n| {name}\n| {hw}\n| {params}B"

    if not model_rows:
        model_rows = "\n| (via MAAS)\n| Intel Xeon 6\n| ≤8B"

    content = f"""= Architecture

== Infrastructure

[cols="1,2"]
|===
| Component | Technology

| Compute
| Intel Xeon 6 (CPU inference)

| Platform
| Red Hat OpenShift AI

| Model Serving
| LiteLLM / MAAS
|===

== Models
[cols="2,2,1"]
|===
| Model | Hardware | Size
{model_rows}
|===

== Inference Routing

All inference requests route through LiteLLM/MAAS to Intel Xeon 6 processors.
No local GPU hardware is required. Models are served as a service, enabling
cost-effective AI inference at scale.
"""

    pages_dir.mkdir(parents=True, exist_ok=True)
    arch_page.write_text(content)
    rel = str(arch_page.relative_to(repo_path))
    return BrandFix("architecture_page", "create", str(arch_page), content=content,
                     diff=_make_diff(rel, "", content))


def apply_branding(repo_path: Path, audit_result: BrandAuditResult, template_vars: dict) -> BrandApplyResult:
    """Apply Intel Xeon 6 branding based on audit results."""
    repo_path = Path(repo_path).resolve()
    result = BrandApplyResult(repo_name=repo_path.name, before_grade=audit_result.grade)

    missing_checks = {c.name for c in audit_result.checks if c.status == "missing"}

    if any(n.startswith("description") for n in missing_checks) or "description_present" in missing_checks:
        result.fixes.append(_create_description_adoc(repo_path, template_vars))

    if "keywords_intel" in missing_checks:
        result.fixes.append(_inject_keywords(repo_path, template_vars))

    if "index_intel" in missing_checks:
        result.fixes.append(_modify_showroom_index(repo_path, template_vars))

    if "architecture_page" in missing_checks or "architecture_hardware" in missing_checks:
        result.fixes.append(_create_architecture_page(repo_path, template_vars))

    return result

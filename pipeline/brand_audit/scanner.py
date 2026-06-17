"""Brand audit scanner — checks Intel co-branding across quickstart artifacts."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

INTEL_PATTERNS = [
    re.compile(r'\bintel\b', re.IGNORECASE),
    re.compile(r'\bxeon\b', re.IGNORECASE),
    re.compile(r'\bgaudi\b', re.IGNORECASE),
]

HARDWARE_PATTERNS = {
    "xeon_6": re.compile(r'xeon\s*6', re.IGNORECASE),
    "gaudi_3": re.compile(r'gaudi\s*3', re.IGNORECASE),
    "xeon_generic": re.compile(r'\bxeon\b', re.IGNORECASE),
    "gaudi_generic": re.compile(r'\bgaudi\b', re.IGNORECASE),
    "cpu_inference": re.compile(r'cpu\s*(?:inference|inferencing)', re.IGNORECASE),
}

RED_HAT_PATTERNS = [
    re.compile(r'\bred\s*hat\b', re.IGNORECASE),
    re.compile(r'\bopenshift\b', re.IGNORECASE),
    re.compile(r'\brhoai\b', re.IGNORECASE),
]

IBM_PATTERNS = [
    re.compile(r'\bibm\b', re.IGNORECASE),
    re.compile(r'\bkagenti\b', re.IGNORECASE),
    re.compile(r'\ba2a\b', re.IGNORECASE),
]


@dataclass
class BrandCheck:
    name: str
    status: str = "missing"  # strong | weak | missing
    detail: str = ""
    suggestion: str = ""


@dataclass
class BrandAuditResult:
    repo_name: str = ""
    checks: list[BrandCheck] = field(default_factory=list)
    score: int = 0
    max_score: int = 0
    grade: str = ""


def _count_matches(text: str, patterns: list) -> int:
    count = 0
    for p in patterns:
        count += len(p.findall(text))
    return count


def _read_file(path: Path) -> str:
    try:
        return path.read_text(errors="ignore")
    except (OSError, UnicodeDecodeError):
        return ""


def detect_quickstart_structure(repo_path: Path) -> dict:
    """Detect AgnosticV, Showroom, and config file locations."""
    structure = {
        "agnosticv_dir": None,
        "common_yaml": None,
        "description_adoc": None,
        "info_message": None,
        "showroom_dir": None,
        "index_adoc": None,
        "nav_adoc": None,
    }

    for candidate in [repo_path / "agnosticv", repo_path / "deploy" / "agnosticv"]:
        if candidate.exists():
            structure["agnosticv_dir"] = candidate
            common = candidate / "common.yaml"
            if common.exists():
                structure["common_yaml"] = common
            desc = candidate / "description.adoc"
            if desc.exists():
                structure["description_adoc"] = desc
            info = candidate / "info-message-template.adoc"
            if info.exists():
                structure["info_message"] = info
            break

    content_root = repo_path / "content" / "modules" / "ROOT"
    if content_root.exists():
        structure["showroom_dir"] = content_root
        index = content_root / "pages" / "index.adoc"
        if index.exists():
            structure["index_adoc"] = index
        nav = content_root / "nav.adoc"
        if nav.exists():
            structure["nav_adoc"] = nav

    return structure


def audit_catalog_branding(structure: dict) -> list[BrandCheck]:
    """Check AgnosticV catalog metadata for Intel co-branding."""
    checks = []

    common_path = structure.get("common_yaml")
    if not common_path:
        checks.append(BrandCheck("catalog_common_yaml", "missing", "No common.yaml found", "Create agnosticv/common.yaml"))
        return checks

    config = yaml.safe_load(_read_file(common_path))
    meta = config.get("__meta__", {})
    catalog = meta.get("catalog", {})

    display_name = catalog.get("display_name", "")
    if _count_matches(display_name, INTEL_PATTERNS) > 0:
        checks.append(BrandCheck("display_name_intel", "strong", f"Display name mentions Intel: '{display_name}'"))
    else:
        checks.append(BrandCheck("display_name_intel", "missing", f"Display name has no Intel reference: '{display_name}'",
                                 f"Suggest: '{display_name} on Intel Xeon 6'"))

    keywords = catalog.get("keywords", [])
    if "intel" in [k.lower() for k in keywords]:
        checks.append(BrandCheck("keywords_intel", "strong", "Keywords include 'intel'"))
    else:
        checks.append(BrandCheck("keywords_intel", "missing", f"Keywords missing 'intel': {keywords}",
                                 "Add 'intel' to keywords list"))

    models = config.get("ocp4_workload_litellm_virtual_keys_models", [])
    if models:
        checks.append(BrandCheck("models_present", "strong", f"{len(models)} models configured"))
    else:
        checks.append(BrandCheck("models_present", "missing", "No LiteLLM models configured",
                                 "Add ocp4_workload_litellm_virtual_keys_models to common.yaml"))

    desc_path = structure.get("description_adoc")
    if desc_path:
        desc_text = _read_file(desc_path)
        intel_refs = _count_matches(desc_text, INTEL_PATTERNS)
        if intel_refs >= 3:
            checks.append(BrandCheck("description_intel", "strong", f"description.adoc has {intel_refs} Intel references"))
        elif intel_refs >= 1:
            checks.append(BrandCheck("description_intel", "weak", f"description.adoc has only {intel_refs} Intel reference(s)",
                                     "Add hardware attribution: 'Intel Xeon 6 CPU inference' and 'Intel Gaudi 3 GPU acceleration'"))
        else:
            checks.append(BrandCheck("description_intel", "missing", "description.adoc has no Intel references",
                                     "Add: 'Powered by Intel Xeon 6 processors for CPU-optimized AI inference'"))

        hw_found = {k: bool(v.search(desc_text)) for k, v in HARDWARE_PATTERNS.items()}
        if hw_found.get("xeon_6") or hw_found.get("gaudi_3"):
            checks.append(BrandCheck("description_hardware_specific", "strong",
                                     f"Specific hardware mentioned: {[k for k,v in hw_found.items() if v]}"))
        elif hw_found.get("xeon_generic") or hw_found.get("gaudi_generic"):
            checks.append(BrandCheck("description_hardware_specific", "weak",
                                     "Generic Xeon/Gaudi mentioned without version",
                                     "Specify: 'Intel Xeon 6' and 'Intel Gaudi 3'"))
        else:
            checks.append(BrandCheck("description_hardware_specific", "missing",
                                     "No specific hardware mentioned in description",
                                     "Add: 'Intel Xeon 6 (CPU)' and/or 'Intel Gaudi 3 (GPU)'"))

        model_hw_lines = [l for l in desc_text.splitlines() if any(p.search(l) for p in INTEL_PATTERNS) and any(m in l.lower() for m in ["granite", "llama", "qwen", "deepseek", "phi", "nomic"])]
        if model_hw_lines:
            checks.append(BrandCheck("description_model_hardware", "strong", "Models listed with hardware attribution"))
        else:
            checks.append(BrandCheck("description_model_hardware", "weak", "Models not explicitly mapped to hardware in description",
                                     "Add model table: '| granite-4-0-h-tiny | Xeon 6 (CPU) | Classification |'"))
    else:
        checks.append(BrandCheck("description_present", "missing", "No description.adoc found", "Create agnosticv/description.adoc"))

    return checks


def audit_showroom_branding(structure: dict) -> list[BrandCheck]:
    """Check Showroom content for Intel co-branding."""
    checks = []

    if not structure.get("showroom_dir"):
        checks.append(BrandCheck("showroom_exists", "missing", "No Showroom content directory"))
        return checks

    index_path = structure.get("index_adoc")
    if index_path:
        text = _read_file(index_path)
        refs = _count_matches(text, INTEL_PATTERNS)
        if refs >= 2:
            checks.append(BrandCheck("index_intel", "strong", f"index.adoc has {refs} Intel references"))
        elif refs >= 1:
            checks.append(BrandCheck("index_intel", "weak", f"index.adoc has only {refs} Intel reference",
                                     "Add Intel co-branding to lab overview"))
        else:
            checks.append(BrandCheck("index_intel", "missing", "index.adoc has no Intel references",
                                     "Add: 'Running on Intel Xeon 6 processors' to overview"))

    pages_dir = structure["showroom_dir"] / "pages"
    if pages_dir.exists():
        arch_page = pages_dir / "architecture.adoc"
        if arch_page.exists():
            text = _read_file(arch_page)
            hw_refs = sum(1 for p in HARDWARE_PATTERNS.values() if p.search(text))
            if hw_refs >= 2:
                checks.append(BrandCheck("architecture_hardware", "strong", f"architecture.adoc has {hw_refs} hardware references"))
            elif hw_refs >= 1:
                checks.append(BrandCheck("architecture_hardware", "weak", "Architecture page mentions hardware generically",
                                         "Add specific: 'Intel Xeon 6 for CPU inference, Intel Gaudi 3 for GPU acceleration'"))
            else:
                checks.append(BrandCheck("architecture_hardware", "missing", "Architecture page has no hardware attribution",
                                         "Add hardware architecture section"))
        else:
            checks.append(BrandCheck("architecture_page", "missing", "No architecture.adoc page",
                                     "Create architecture page with hardware diagram"))

        all_pages_text = ""
        for page in pages_dir.glob("*.adoc"):
            all_pages_text += _read_file(page) + "\n"

        perf_patterns = [re.compile(r'tok(?:en)?s?/s', re.IGNORECASE), re.compile(r'latency', re.IGNORECASE),
                         re.compile(r'throughput', re.IGNORECASE), re.compile(r'p\d{2}', re.IGNORECASE)]
        perf_refs = sum(1 for p in perf_patterns if p.search(all_pages_text))
        if perf_refs >= 2:
            checks.append(BrandCheck("performance_data", "strong", "Showroom content includes performance metrics"))
        elif perf_refs >= 1:
            checks.append(BrandCheck("performance_data", "weak", "Minimal performance data in content",
                                     "Add: hardware-specific performance numbers (e.g., '15 tok/s on Xeon 6')"))
        else:
            checks.append(BrandCheck("performance_data", "missing", "No performance metrics in Showroom content",
                                     "Add performance comparison or benchmark results"))

    info_path = structure.get("info_message")
    if info_path:
        text = _read_file(info_path)
        if _count_matches(text, INTEL_PATTERNS) > 0:
            checks.append(BrandCheck("info_message_intel", "strong", "Info message references Intel"))
        else:
            checks.append(BrandCheck("info_message_intel", "weak", "Info message has no Intel branding",
                                     "Add hardware note to access info template"))

    return checks


def audit_model_hardware(structure: dict, repo_path: Path) -> list[BrandCheck]:
    """Verify models are correctly attributed to hardware."""
    checks = []

    common_path = structure.get("common_yaml")
    if not common_path:
        return checks

    config = yaml.safe_load(_read_file(common_path))
    models = config.get("ocp4_workload_litellm_virtual_keys_models", [])

    novascan_path = Path("~/Documents/novascan/src").expanduser()
    if str(novascan_path) not in sys.path:
        sys.path.insert(0, str(novascan_path))

    try:
        import importlib
        catalog_mod = importlib.import_module("novascan.catalog")
        maas_models = catalog_mod.MAAS_MODELS
        for model in models:
            if model in maas_models:
                checks.append(BrandCheck(f"model_maas_{model}", "strong", f"{model} is in MAAS catalog"))
            else:
                checks.append(BrandCheck(f"model_maas_{model}", "missing", f"{model} not in MAAS catalog",
                                         "Verify model is available on MAAS/LiteLLM"))
    except (ImportError, ModuleNotFoundError):
        checks.append(BrandCheck("novascan_available", "missing", "NovaScan not available for model verification",
                                 "Install NovaScan at ~/Documents/novascan for model verification"))

    source_files = list(repo_path.rglob("*.py")) + list(repo_path.rglob("*.java")) + list(repo_path.rglob("*.go"))
    has_litellm_ref = any("LITELLM_API_BASE" in _read_file(f) or "/v1/chat/completions" in _read_file(f)
                          for f in source_files[:50])
    if has_litellm_ref:
        checks.append(BrandCheck("maas_routing", "strong", "Code routes through LITELLM_API_BASE (MAAS)"))
    else:
        checks.append(BrandCheck("maas_routing", "missing", "No LITELLM_API_BASE reference found",
                                 "Verify models route through MAAS, not local inference"))

    exclude_dirs = {"node_modules", ".git", "__pycache__", ".venv", "venv"}
    local_weights = [f for f in list(repo_path.rglob("*.bin")) + list(repo_path.rglob("*.safetensors")) + list(repo_path.rglob("*.gguf"))
                     if f.is_file() and not any(d in f.parts for d in exclude_dirs)]
    if local_weights:
        checks.append(BrandCheck("no_local_weights", "missing", f"Found local model weights: {[f.name for f in local_weights[:3]]}",
                                 "Remove local weights — use MAAS for all inference"))
    else:
        checks.append(BrandCheck("no_local_weights", "strong", "No local model weights in repo"))

    return checks


def audit_partnership_messaging(structure: dict) -> list[BrandCheck]:
    """Check three-pillar partnership narrative."""
    checks = []

    all_text = ""
    for key in ["description_adoc", "index_adoc", "common_yaml"]:
        path = structure.get(key)
        if path:
            all_text += _read_file(path) + "\n"

    intel_refs = _count_matches(all_text, INTEL_PATTERNS)
    rh_refs = _count_matches(all_text, RED_HAT_PATTERNS)
    ibm_refs = _count_matches(all_text, IBM_PATTERNS)

    if intel_refs >= 3:
        checks.append(BrandCheck("intel_role", "strong", f"Intel mentioned {intel_refs} times"))
    elif intel_refs >= 1:
        checks.append(BrandCheck("intel_role", "weak", f"Intel mentioned only {intel_refs} time(s)",
                                 "Strengthen Intel messaging: hardware, inferencing, acceleration"))
    else:
        checks.append(BrandCheck("intel_role", "missing", "No Intel references",
                                 "Add: 'Powered by Intel Xeon 6 for CPU-optimized AI inference'"))

    if rh_refs >= 2:
        checks.append(BrandCheck("redhat_role", "strong", f"Red Hat mentioned {rh_refs} times"))
    elif rh_refs >= 1:
        checks.append(BrandCheck("redhat_role", "weak", f"Red Hat mentioned only {rh_refs} time(s)"))
    else:
        checks.append(BrandCheck("redhat_role", "missing", "No Red Hat/OpenShift references",
                                 "Add: 'Running on Red Hat OpenShift' or 'Red Hat OpenShift AI'"))

    if ibm_refs >= 1:
        checks.append(BrandCheck("ibm_role", "strong", f"IBM/Kagenti mentioned {ibm_refs} times"))
    else:
        checks.append(BrandCheck("ibm_role", "weak", "No IBM/Kagenti references (OK if not using agentic patterns)"))

    desc_path = structure.get("description_adoc")
    index_path = structure.get("index_adoc")
    if desc_path and index_path:
        desc_intel = _count_matches(_read_file(desc_path), INTEL_PATTERNS)
        index_intel = _count_matches(_read_file(index_path), INTEL_PATTERNS)
        if desc_intel > 0 and index_intel > 0:
            checks.append(BrandCheck("consistent_messaging", "strong", "Intel messaging in both description and showroom"))
        elif desc_intel > 0 or index_intel > 0:
            checks.append(BrandCheck("consistent_messaging", "weak", "Intel messaging inconsistent between description and showroom",
                                     "Ensure Intel branding appears in both catalog description and lab content"))
        else:
            checks.append(BrandCheck("consistent_messaging", "missing", "No Intel messaging in either description or showroom"))

    return checks


def run_brand_audit(repo_path: Path) -> BrandAuditResult:
    """Run full brand audit on a quickstart repo."""
    repo_path = Path(repo_path).resolve()
    structure = detect_quickstart_structure(repo_path)

    all_checks = []
    all_checks.extend(audit_catalog_branding(structure))
    all_checks.extend(audit_showroom_branding(structure))
    all_checks.extend(audit_model_hardware(structure, repo_path))
    all_checks.extend(audit_partnership_messaging(structure))

    max_score = len(all_checks) * 10
    score = sum(10 if c.status == "strong" else 5 if c.status == "weak" else 0 for c in all_checks)

    pct = (score / max_score * 100) if max_score > 0 else 0
    if pct >= 90:
        grade = "A"
    elif pct >= 75:
        grade = "B"
    elif pct >= 60:
        grade = "C"
    elif pct >= 40:
        grade = "D"
    else:
        grade = "F"

    return BrandAuditResult(
        repo_name=repo_path.name,
        checks=all_checks,
        score=score,
        max_score=max_score,
        grade=grade,
    )

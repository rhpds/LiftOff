#!/usr/bin/env python3
"""CPU Model Benchmark — test Intel Xeon CPU models across Summit Connect labs.

Clones 25 repos (if not already present), runs quality probes against
granite-2b-cpu, phi3-mini-cpu, and qwen25-3b-cpu in parallel per repo.
Saves per-model JSON results and generates a comparison markdown report.
"""

import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.onboard.quality_probe import run_quality_probe

REPOS_DIR = Path.home() / "Documents" / "liftoff-repos"
OUTPUT_DIR = Path.home() / "Documents" / "intel-partnership-pm" / "labs"

CPU_MODELS = ["granite-2b-cpu", "phi3-mini-cpu", "qwen25-3b-cpu"]

REPOS = [
    ("rhpds", "demystifying-aap-automation", "LB1216-auto"),
    ("rhpds", "demystifying-aap-on-ocp-showroom", "LB1216-show"),
    ("rh-ai-quickstart", "guardrailing-llms", "LB1401-qs"),
    ("rhpds", "sec-genai-guardrails-automation", "LB1401-auto"),
    ("rhpds", "sec-genai-guardrails-showroom", "LB1401-show"),
    ("rhpds", "unified-devsecops-delivery-showroom", "LB1464-show"),
    ("rhpds", "agentic-aiops-plays", "LB2759-auto"),
    ("rhpds", "agentic-aiops-showroom", "LB2759-show"),
    ("rhpds", "intelligent-apps-rag-automation", "LB1758-auto"),
    ("rhpds", "showroom-intelligent-apps-rag", "LB1758-show"),
    ("rhpds", "rhads-2026-automation", "LB2010-auto"),
    ("rhpds", "showroom-rhads", "LB2010-show"),
    ("rhpds", "ai-app-dev-automation", "LB2862-auto"),
    ("rhpds", "ai-app-dev-showroom", "LB2862-show"),
    ("rhpds", "summit-2026-app-platform-roi-agnosticd-role", "LB2863-role"),
    ("rhpds", "summit-2026-app-platform-roi-helm-charts", "LB2863-charts"),
    ("rh-ai-quickstart", "data-governance-co-pilot", "qs-data-gov"),
    ("rh-ai-quickstart", "it-self-service-agent", "qs-it-self-svc"),
    ("rh-ai-quickstart", "multimodal-compliance-monitor", "qs-ppe-comp"),
    ("rh-ai-quickstart", "product-recommender-system", "qs-product-rec"),
    ("rh-ai-quickstart", "RAG", "qs-rag"),
    ("rhpds", "agentops-in-prod-automation", "LB2144-auto"),
    ("rhpds", "agentops-in-prod-showroom", "LB2144-show"),
    ("rhpds", "llm-d-showroom", "LB2861-show"),
    ("rhpds", "Minerva", "LB2645"),
]


def clone_repos():
    REPOS_DIR.mkdir(parents=True, exist_ok=True)
    for org, name, lab_id in REPOS:
        dest = REPOS_DIR / name
        if dest.exists():
            continue
        print(f"  Cloning {org}/{name}...")
        subprocess.run(
            ["gh", "repo", "clone", f"{org}/{name}", str(dest), "--", "--depth", "1", "--quiet"],
            capture_output=True,
        )


def probe_model(repo_path: Path, model: str) -> dict:
    try:
        report = run_quality_probe(repo_path, model=model, timeout=120.0)
        report.compute_grade()
        return asdict(report)
    except Exception as e:
        return {
            "repo_name": repo_path.name,
            "model": model,
            "probes_run": 0, "probes_passed": 0, "probes_failed": 0,
            "results": [], "grade": "E",
            "error": str(e),
        }


def run_benchmarks():
    all_results = {m: {"model": m, "repos": [], "total_probes": 0, "total_passed": 0, "total_failed": 0}
                   for m in CPU_MODELS}

    for i, (org, name, lab_id) in enumerate(REPOS, 1):
        repo_path = REPOS_DIR / name
        if not repo_path.exists():
            print(f"[{i}/{len(REPOS)}] {lab_id}: SKIP (not cloned)")
            continue

        start = time.time()
        futures = {}
        with ThreadPoolExecutor(max_workers=len(CPU_MODELS)) as pool:
            for model in CPU_MODELS:
                futures[pool.submit(probe_model, repo_path, model)] = model
            results = {}
            for fut in as_completed(futures):
                model = futures[fut]
                results[model] = fut.result()

        elapsed = time.time() - start
        parts = []
        for model in CPU_MODELS:
            r = results[model]
            short = model.replace("-cpu", "").replace("phi3-mini", "phi3").replace("qwen25-3b", "qwen25")
            parts.append(f"{short}={r['grade']}({r['probes_passed']}/{r['probes_run']})")
            all_results[model]["repos"].append({"lab_id": lab_id, **r})
            all_results[model]["total_probes"] += r["probes_run"]
            all_results[model]["total_passed"] += r["probes_passed"]
            all_results[model]["total_failed"] += r["probes_failed"]

        print(f"[{i}/{len(REPOS)}] {lab_id}: {' | '.join(parts)} [{elapsed:.0f}s]", flush=True)

    return all_results


def save_results(all_results: dict):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for model, data in all_results.items():
        path = OUTPUT_DIR / f"cpu-benchmark-{model}.json"
        with open(path, "w") as f:
            json.dump(data, f, indent=2, default=str)
        print(f"Saved {path}")


def generate_comparison(all_results: dict):
    lines = [
        "# CPU Model Benchmark — Intel Xeon 6 Quality Comparison",
        "",
        f"**Date:** {time.strftime('%Y-%m-%d')}",
        "**Models tested:** granite-2b-cpu (2B), phi3-mini-cpu (3.8B), qwen25-3b-cpu (3B)",
        "**Baseline:** granite-3-2-8b-instruct (8B) on NVIDIA L40S GPU (Trial Run #2)",
        "**Repos:** 25 Summit Connect labs",
        "",
        "---",
        "",
        "## Summary",
        "",
    ]

    for model in CPU_MODELS:
        d = all_results[model]
        total = d["total_probes"]
        passed = d["total_passed"]
        pct = f"{passed/total*100:.0f}%" if total > 0 else "N/A"
        grades = {}
        for r in d["repos"]:
            g = r.get("grade", "?")
            grades[g] = grades.get(g, 0) + 1
        grade_str = ", ".join(f"{g}:{c}" for g, c in sorted(grades.items()))
        lines.append(f"**{model}:** {passed}/{total} probes pass ({pct}). Grades: {grade_str}")
        lines.append("")

    lines.extend(["", "## Per-Repo Results", "",
                   "| Lab | " + " | ".join(CPU_MODELS) + " | GPU baseline |",
                   "|-----|" + "|".join(["---"] * len(CPU_MODELS)) + "|---|"])

    gpu_baseline = {
        "LB1216-auto": "A 4/4", "LB1216-show": "A 4/4", "LB1401-qs": "A 4/4",
        "LB1401-auto": "A 5/5", "LB1464-show": "A 4/4", "LB2759-auto": "B 12/14",
        "LB2759-show": "—", "LB1758-auto": "—", "LB1758-show": "A 5/5",
        "LB2010-auto": "—", "LB2010-show": "—", "LB2862-auto": "—",
        "LB2862-show": "A 4/4", "LB2863-role": "A 4/4", "LB2863-charts": "—",
        "qs-data-gov": "A 4/4", "qs-it-self-svc": "A 28/29", "qs-ppe-comp": "A 4/4",
        "qs-product-rec": "A 4/4", "qs-rag": "A 4/4", "LB2144-auto": "A 16/16",
        "LB2144-show": "—", "LB2861-show": "A 4/4", "LB2645": "A 4/4",
        "LB1401-show": "—",
    }

    lab_ids = [lab_id for _, _, lab_id in REPOS]
    for lab_id in lab_ids:
        cols = []
        for model in CPU_MODELS:
            repo_data = next((r for r in all_results[model]["repos"] if r["lab_id"] == lab_id), None)
            if repo_data:
                cols.append(f"{repo_data['grade']} {repo_data['probes_passed']}/{repo_data['probes_run']}")
            else:
                cols.append("—")
        gpu = gpu_baseline.get(lab_id, "—")
        lines.append(f"| {lab_id} | " + " | ".join(cols) + f" | {gpu} |")

    lines.extend(["", "---", "",
                   "## Latency Analysis", "",
                   "| Model | Avg Latency (ms) | P95 Latency (ms) |",
                   "|-------|-----------------|------------------|"])

    for model in CPU_MODELS:
        latencies = []
        for r in all_results[model]["repos"]:
            for probe in r.get("results", []):
                if probe.get("latency_ms", 0) > 0:
                    latencies.append(probe["latency_ms"])
        if latencies:
            avg = sum(latencies) / len(latencies)
            p95 = sorted(latencies)[int(len(latencies) * 0.95)]
            lines.append(f"| {model} | {avg:.0f} | {p95:.0f} |")
        else:
            lines.append(f"| {model} | — | — |")

    lines.append(f"| granite-3-2-8b (GPU) | ~470 | ~532 |")
    lines.append("")

    path = OUTPUT_DIR / "cpu-benchmark-comparison.md"
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print(f"\nComparison report: {path}")


def main():
    print("=== CPU Model Benchmark ===")
    print(f"Models: {', '.join(CPU_MODELS)}")
    print(f"Repos: {len(REPOS)}")
    print()

    print("Phase 1: Checking repos...")
    clone_repos()
    print()

    print("Phase 2: Running quality probes...")
    start = time.time()
    all_results = run_benchmarks()
    elapsed = time.time() - start
    print(f"\nBenchmarks complete in {elapsed/60:.1f} minutes")
    print()

    print("Phase 3: Saving results...")
    save_results(all_results)
    print()

    print("Phase 4: Generating comparison...")
    generate_comparison(all_results)

    print("\n=== Done ===")
    for model in CPU_MODELS:
        d = all_results[model]
        print(f"  {model}: {d['total_passed']}/{d['total_probes']} pass")


if __name__ == "__main__":
    main()

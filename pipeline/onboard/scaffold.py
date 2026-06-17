"""Phase 4: Scaffold Showroom content structure."""

from __future__ import annotations

from pathlib import Path


def has_existing_content(repo_path: Path) -> bool:
    """Check if content/ directory already exists."""
    return (repo_path / "content").exists()


def scaffold_content(repo_path: Path, lab_name: str = "", lab_description: str = "") -> list[str]:
    """Scaffold Antora/Showroom content structure.

    Returns list of created file paths.
    """
    content_dir = repo_path / "content" / "modules" / "ROOT"
    pages_dir = content_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)

    created = []

    nav_path = content_dir / "nav.adoc"
    nav_path.write_text(
        f"* xref:index.adoc[{lab_name or 'Overview'}]\n"
        "** xref:01-getting-started.adoc[Getting Started]\n"
    )
    created.append(str(nav_path.relative_to(repo_path)))

    index_path = pages_dir / "index.adoc"
    index_path.write_text(
        f"= {lab_name or 'Lab Overview'}\n\n"
        f"{lab_description or 'Welcome to this hands-on lab.'}\n\n"
        "== Prerequisites\n\n"
        "* Access to an OpenShift cluster\n"
        "* A web browser\n\n"
        "== Modules\n\n"
        "* xref:01-getting-started.adoc[Getting Started]\n"
    )
    created.append(str(index_path.relative_to(repo_path)))

    getting_started = pages_dir / "01-getting-started.adoc"
    getting_started.write_text(
        "= Getting Started\n\n"
        "== Overview\n\n"
        "In this module, you will set up your environment.\n\n"
        "== Steps\n\n"
        "[start=1]\n"
        ". Log in to the OpenShift console\n"
        ". Navigate to your project namespace\n"
        ". Verify all pods are running\n"
    )
    created.append(str(getting_started.relative_to(repo_path)))

    return created

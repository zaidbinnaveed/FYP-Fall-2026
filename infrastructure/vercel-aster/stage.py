"""Package the built public frontend with the Aster-only Vercel entry point."""

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESEARCH_FILES = (
    "README.md",
    "docs/results/MODEL_SELECTION.md",
    "docs/SDS.md",
    "docs/results/TABULAR_RESULTS.md",
    "docs/results/ASSISTANT_REFERENCE.md",
    "docs/TABULAR_VS_CV_EXPLAINER.md",
    "docs/DATA_DOSSIER.md",
    "docs/results/FYP1_RUN_RECORD.md",
    "docs/results/baseline_fyp1.md",
)


def stage(destination: Path, project_link: Path) -> None:
    project = json.loads(project_link.read_text(encoding="utf-8"))
    dist = ROOT / "frontend" / "dist"
    if not (dist / "index.html").is_file():
        raise SystemExit("Build the frontend with VITE_LIVE_ASTER=true before staging.")
    destination.mkdir(parents=True)
    (destination / ".vercel").mkdir()
    # Keep only the project link. Environment credentials stay in the host's secret store.
    link = {name: project[name] for name in ("projectId", "orgId")}
    (destination / ".vercel" / "project.json").write_text(json.dumps(link), encoding="utf-8")

    templates = Path(__file__).resolve().parent
    (destination / "api").mkdir()
    shutil.copy2(templates / "aster.py", destination / "api" / "aster.py")
    for name in ("requirements.txt", "vercel.json"):
        shutil.copy2(templates / name, destination / name)
    shutil.copytree(dist, destination / "public")
    shutil.copytree(
        ROOT / "api" / "app",
        destination / "app",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    for name in RESEARCH_FILES:
        output = destination / name
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("project_link", type=Path)
    args = parser.parse_args()
    stage(args.destination, args.project_link)

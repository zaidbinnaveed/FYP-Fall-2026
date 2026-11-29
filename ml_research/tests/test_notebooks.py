"""The Kaggle runner notebook parses, its code compiles and it keeps its safety settings."""

from __future__ import annotations

import ast
import json
from pathlib import Path

NOTEBOOK = Path(__file__).parents[1] / "notebooks" / "kaggle_runner.ipynb"


def _code() -> str:
    notebook = json.loads(NOTEBOOK.read_text("utf-8"))
    return "\n".join("".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code")


def test_kaggle_notebook_compiles() -> None:
    ast.parse(_code())


def test_kaggle_notebook_safety_settings() -> None:
    code = _code()
    tree = ast.parse(code)
    values = {
        node.targets[0].id: node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
    }
    assert ast.literal_eval(values["MARGIN_MINUTES"]) >= 30
    assert ast.literal_eval(values["SAVE_EVERY_MINUTES"]) == 20
    assert ast.literal_eval(values["SESSION_LIMIT_HOURS"]) <= 12
    for needed in (
        '"check-manifest"',
        '"restore-progress"',
        '"--sha256"',
        '"--time-limit"',
        '"--progress-out"',
        "uni_setup.sh",
        '"checkout", "--detach", COMMIT',
    ):
        assert needed in code, needed

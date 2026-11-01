"""Garde-fous d'architecture (ENF-02, ADR-01)."""

import ast
from pathlib import Path

import mcda_core

CORE = Path(mcda_core.__file__).parent
FORBIDDEN = ("PySide6", "PyQt5", "PyQt6", "matplotlib", "plotly", "mcda_app")


def test_core_has_version() -> None:
    assert mcda_core.__version__ == "0.1.0"


def test_core_never_imports_gui() -> None:
    offenders = []
    for file in CORE.rglob("*.py"):
        tree = ast.parse(file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            offenders += [f"{file.name}: {n}" for n in names if n.split(".")[0] in FORBIDDEN]
    assert offenders == [], offenders

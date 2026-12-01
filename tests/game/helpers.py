"""Shared AST helpers for the GAME infra tests (GAME-INFRA-001.2)."""

import ast
from pathlib import Path


def imported_roots(module_path: Path) -> set[str]:
    """Top-level roots of all names imported (import / from) by a module."""
    tree = ast.parse(module_path.read_text())
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names

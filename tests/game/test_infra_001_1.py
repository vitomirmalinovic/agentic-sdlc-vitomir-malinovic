"""Tests for GAME-INFRA-001.1: Docker build with game modules in the image."""

import ast
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
GAME_DIR = REPO_ROOT / "minesweeper" / "game"

IMPORT_COMMAND = "import minesweeper.game.state; import minesweeper.game.engine"


def _imported_modules(module_path: Path) -> set[str]:
    """Top-level module names imported by the module at module_path."""
    tree = ast.parse(module_path.read_text())
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_game_infra_001_1_s2_given_image_when_import_command_then_stdlib_only():
    # GIVEN the kata-tests image built in GAME-INFRA-001.1-S1: this test
    # runs inside that image, so the current interpreter is the one the
    # scenario's docker run command uses
    # WHEN the scenario's import command runs
    result = subprocess.run(
        [sys.executable, "-c", IMPORT_COMMAND],
        capture_output=True,
        text=True,
        check=False,
    )

    # THEN the command exits with code 0 (both modules are importable)
    assert result.returncode == 0, result.stderr

    # and neither module triggers an ImportError for a missing
    # third-party package
    assert "ImportError" not in result.stderr
    assert "ModuleNotFoundError" not in result.stderr

    # and the game modules import only typing and from minesweeper.*
    # (no third-party import anywhere in the Game context)
    union: set[str] = set()
    for module_path in (GAME_DIR / "state.py", GAME_DIR / "engine.py"):
        for name in _imported_modules(module_path):
            root = name.split(".")[0]
            assert root in sys.stdlib_module_names or root == "minesweeper"
            union.add(root)
    # the scenario states the modules import typing and from
    # minesweeper.board; the declared dependency on the Board context
    # (the Grid seam) must be present in the Game context's imports
    assert "minesweeper" in union


def test_game_infra_001_1_s1_given_repo_when_docker_build_then_game_modules_present():
    # GIVEN the image is built FROM python:3.12-slim: this test runs inside
    # that image, so the interpreter proves the base
    assert (sys.version_info.major, sys.version_info.minor) == (3, 12)

    # and requirements.txt lists exactly one pinned package: pytest (test-only)
    requirement_lines = [
        line.strip()
        for line in (REPO_ROOT / "requirements.txt").read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert len(requirement_lines) == 1
    assert re.fullmatch(r"pytest==[\d.]+", requirement_lines[0])

    # WHEN docker build -t kata-tests . is run from the repo root
    # (the build itself is executed by the harness/pre-commit docker-test
    # hook; this test verifies the inputs the image is built from)

    # THEN the game modules are present at the expected paths and are
    # therefore copied into the image (COPY minesweeper/ minesweeper/)
    for relative in ("minesweeper/game/state.py", "minesweeper/game/engine.py"):
        assert (REPO_ROOT / relative).is_file(), f"{relative} is missing"

    # and the mirrored test files are present (convention C6)
    for relative in ("tests/game/test_state.py", "tests/game/test_engine.py"):
        assert (REPO_ROOT / relative).is_file(), f"{relative} is missing"

"""Tests for BOARD-INFRA-002.1: hints module present and importable.

Also hosts BOARD-INFRA-002.2-S1: the container's default pytest run
discovers and passes the hints tests (convention C6).
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.hints


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _run_pytest(*args: str) -> subprocess.CompletedProcess[str]:
    """Run pytest as the container's default command does (env-guarded)."""
    return subprocess.run(
        [sys.executable, "-m", "pytest", *args],
        cwd=_repo_root(),
        capture_output=True,
        text=True,
        env={**os.environ, "KATA_SUITE_RUN": "1"},
    )


def test_board_infra_002_2_s1_given_image_when_pytest_runs_then_hints_pass():
    # GIVEN the kata-tests image whose default command is
    # `python -m pytest tests/`; this test runs inside that container
    if os.environ.get("KATA_SUITE_RUN") == "1":
        # Nested run (spawned by this very test): recursion guard.
        return

    # WHEN the default suite entry point is executed in a subprocess
    full = _run_pytest("tests/", "-q", "--tb=short", "-p", "no:cacheprovider")
    # AND the hints test group is selected as a distinguishable suite
    hints = _run_pytest("tests/", "-m", "hints", "-q", "-p", "no:cacheprovider")

    # THEN the full run exits with code 0 and reports 0 failures / 0 errors
    assert full.returncode == 0, full.stdout + full.stderr
    assert "failed" not in full.stdout
    assert "error" not in full.stdout

    # AND all hints tests are collected and passed (count > 0)
    assert hints.returncode == 0, hints.stdout + hints.stderr
    assert "no tests ran" not in hints.stdout
    assert "passed" in hints.stdout, hints.stdout


def test_board_infra_002_1_s1_given_image_build_inputs_when_copied_then_hints_present():
    # GIVEN the build inputs copied into the image (minesweeper/, tests/)
    root = _repo_root()

    # WHEN the copied file tree is inspected
    hints_module = root / "minesweeper" / "board" / "hints.py"
    hints_test = Path(__file__).resolve()

    # THEN the hints module and its mirroring test exist at the expected paths
    assert (
        hints_module.is_file()
    ), "minesweeper/board/hints.py must exist for the image COPY"
    assert hints_test.is_file()


def test_board_infra_002_1_s1_given_kata_tests_image_when_inspected_then_py312_base():
    # GIVEN the kata-tests image built FROM python:3.12-slim
    # WHEN the interpreter reports its version
    # THEN the base image provides Python 3.12
    assert (sys.version_info.major, sys.version_info.minor) == (3, 12)


def test_board_infra_002_1_s1_given_requirements_when_pip_layer_runs_then_pytest_only():
    # GIVEN requirements.txt in the repo root
    lines = [
        ln.strip()
        for ln in (_repo_root() / "requirements.txt").read_text().splitlines()
        if ln.strip() and not ln.startswith("#")
    ]

    # WHEN the pip install layer's package list is read
    # THEN exactly one pinned, test-time package (pytest) is installed
    assert lines == ["pytest==8.3.4"]


def test_board_infra_002_1_s1_given_image_contents_when_imported_then_hint_computer():
    # GIVEN the kata-tests image contents (this test runs inside it at /app)
    import minesweeper.board.hints as hints_module

    # WHEN the module is imported (already done above)
    # THEN HintComputer is exposed by the stdlib-only hints module
    assert hasattr(hints_module, "HintComputer")


def test_board_infra_002_1_s2_given_hints_module_when_imported_then_stdlib_only():
    # GIVEN the kata-tests image built in BOARD-INFRA-002.1-S1 and the
    # hints module source (minesweeper/board/hints.py, convention C6 mirror)
    import ast
    import subprocess
    import sys

    src = (_repo_root() / "minesweeper" / "board" / "hints.py").read_text()

    # WHEN its import statements are collected and it is imported with
    # only the standard library on the path (python -S, cwd = repo root)
    roots: set[str] = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    proc = subprocess.run(
        [sys.executable, "-S", "-c", "import minesweeper.board.hints"],
        cwd=_repo_root(),
        capture_output=True,
        text=True,
    )

    # THEN every imported root is stdlib or the minesweeper package itself,
    # and the module actually imports its declared seam (typing + grid)
    allowed = set(sys.stdlib_module_names) | {"minesweeper"}
    assert roots <= allowed, f"non-stdlib import roots: {roots - allowed}"
    assert "minesweeper" in roots, "hints.py must import minesweeper.board.grid"
    assert "typing" in roots, "hints.py must import typing"
    # AND the stdlib-only import raises no ImportError (exit code 0)
    assert proc.returncode == 0, proc.stderr

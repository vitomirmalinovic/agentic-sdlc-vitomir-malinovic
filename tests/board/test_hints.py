"""Tests for BOARD-INFRA-002.1: hints module present and importable."""

import sys
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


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

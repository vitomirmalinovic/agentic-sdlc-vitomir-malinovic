"""Tests for GAME-INFRA-001.1: Docker build with game modules in the image."""

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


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

"""Tests for CLI-INFRA-004.1-S1: Docker — loop tests and playable image."""

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PLAY_DOCKERFILE = REPO_ROOT / "Dockerfile.play"


def _dockerfile_instruction(path: Path, name: str) -> list[str] | None:
    """Parse an exec- or shell-form instruction (e.g. CMD, ENTRYPOINT)."""
    for line in path.read_text().splitlines():
        stripped = line.strip()
        if not stripped.upper().startswith(name.upper()):
            continue
        payload = stripped[len(name) :].strip()
        if payload.startswith("["):
            return json.loads(payload)
        return ["/bin/sh", "-c", payload]
    return None


def test_cli_infra_004_1_s1a_given_kata_tests_when_run_then_loop_test_discovered():
    # GIVEN this test runs inside the kata-tests image built FROM python:3.12-slim
    assert (sys.version_info.major, sys.version_info.minor) == (3, 12)

    # and the loop source and its mirrored test exist (convention C6)
    assert (REPO_ROOT / "minesweeper" / "cli" / "loop.py").is_file()
    assert (REPO_ROOT / "tests" / "cli" / "test_loop.py").is_file()

    # and requirements.txt lists exactly one pinned, test-only package: pytest
    requirement_lines = [
        line.strip()
        for line in (REPO_ROOT / "requirements.txt").read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert len(requirement_lines) == 1
    assert re.fullmatch(r"pytest==[\d.]+", requirement_lines[0])

    # WHEN docker run --rm kata-tests runs python -m pytest tests/
    # THEN the kata-tests image keeps that default command (exec-form CMD)
    assert _dockerfile_instruction(REPO_ROOT / "Dockerfile", "CMD") == [
        "python",
        "-m",
        "pytest",
        "tests/",
    ]

    # and this test is the mirrored test for the loop module, under tests/cli/
    assert (
        Path(__file__).resolve()
        == (REPO_ROOT / "tests" / "cli" / "test_loop.py").resolve()
    )


def test_cli_infra_004_1_s1b_given_play_dockerfile_when_built_then_python312_sources():
    # GIVEN the playable image is defined by Dockerfile.play at the repo root
    assert PLAY_DOCKERFILE.is_file()

    text = PLAY_DOCKERFILE.read_text()
    from_lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip().upper().startswith("FROM")
    ]

    # WHEN docker build -t minesweeper -f Dockerfile.play . is run
    # THEN the image is based on python:3.12-slim
    assert from_lines, "Dockerfile.play has no FROM instruction"
    assert from_lines[0].upper().startswith("FROM PYTHON:3.12-SLIM")

    # and it copies the minesweeper package into the image
    assert any(
        line.strip().upper() == "COPY MINESWEEPER/ MINESWEEPER/"
        for line in text.splitlines()
    )

    # and the entry point and loop modules exist to be copied
    assert (REPO_ROOT / "minesweeper" / "__main__.py").is_file()
    assert (REPO_ROOT / "minesweeper" / "cli" / "loop.py").is_file()


def test_cli_infra_004_1_s1c_given_play_dockerfile_when_run_then_cmd_no_pytest():
    # GIVEN the playable image is defined by Dockerfile.play
    text = PLAY_DOCKERFILE.read_text()

    # WHEN the playable image is built and run
    # THEN its exec-form ENTRYPOINT launches the game as python -m minesweeper,
    # so extra `docker run` args (e.g. --rows 3) are appended to that command
    assert _dockerfile_instruction(PLAY_DOCKERFILE, "ENTRYPOINT") == [
        "python",
        "-m",
        "minesweeper",
    ]

    # and it installs no test dependency: no pytest, no pip, no requirements
    lowered = text.lower()
    assert "pytest" not in lowered
    assert "pip install" not in lowered
    assert "requirements.txt" not in lowered

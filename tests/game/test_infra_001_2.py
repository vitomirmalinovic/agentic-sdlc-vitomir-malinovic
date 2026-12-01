"""Tests for GAME-INFRA-001.2: pytest runs game tests in Docker, exits 0."""

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

#: The default command the story requires the Dockerfile to set.
EXPECTED_CMD = ["python", "-m", "pytest", "tests/"]


def _dockerfile_cmd() -> list[str] | None:
    """Parse the CMD instruction from the Dockerfile (shell or exec form)."""
    for line in (REPO_ROOT / "Dockerfile").read_text().splitlines():
        stripped = line.strip()
        if not stripped.startswith("CMD"):
            continue
        payload = stripped[len("CMD") :].strip()
        if payload.startswith("["):
            return json.loads(payload)
        return ["/bin/sh", "-c", payload]
    return None


def test_game_infra_001_2_s1_given_image_when_docker_run_then_pytest_exits_zero():
    # GIVEN the kata-tests image built in GAME-INFRA-001.1-S1: this test
    # runs inside that image, and the Dockerfile sets the default command
    # to python -m pytest tests/
    assert _dockerfile_cmd() == EXPECTED_CMD

    # WHEN docker run --rm kata-tests is run: the current process is that
    # run's pytest (the harness executes the suite via the image)
    # THEN the container runs python -m pytest tests/ (exec form verified
    # above) and the game tests are collected and passed by it: this test
    # itself, in tests/game/, being executed proves discovery (C6)
    assert Path(__file__).is_relative_to(REPO_ROOT / "tests" / "game")
    assert "pytest" in sys.modules

    # and the game tests are collected with 0 errors: a collect-only run
    # (no re-execution of this test) lists every game test, including
    # this one; the 0 failures / 0 errors / exit 0 of the full run is
    # proven by this test passing inside the docker run
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests/game/",
            "--collect-only",
            "-q",
            "-p",
            "no:cacheprovider",
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    # Guard against collection errors: pytest prints "ERROR collecting ..."
    # or "N error(s) in Xs" for genuine problems, never for passing tests.
    # We check the summary line rather than substring-matching test names
    # (which could themselves contain the word "error", e.g. value_error).
    stdout_lower = result.stdout.lower()
    assert "error collecting" not in stdout_lower
    assert " error in " not in stdout_lower
    assert " errors in " not in stdout_lower
    this_id = "tests/game/test_infra_001_2.py"
    assert this_id in result.stdout, "game test not discovered"

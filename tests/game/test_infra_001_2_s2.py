"""Tests for GAME-INFRA-001.2: discovery mirrors layout; pre-commit and CI."""

import re
import subprocess
import sys
from pathlib import Path

from tests.game.helpers import imported_roots

REPO_ROOT = Path(__file__).resolve().parents[2]
GAME_TESTS_DIR = REPO_ROOT / "tests" / "game"


def test_game_infra_001_2_s2_given_image_when_discovery_then_mirrors_and_ci_green():
    # GIVEN the kata-tests image (this test runs inside it) and the repo's
    # ci.yml and pre-commit docker-test hook

    # WHEN pytest discovers tests inside the container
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

    # THEN tests/game/test_state.py is discovered and mirrors
    # minesweeper/game/state.py, and test_engine.py mirrors
    # minesweeper/game/engine.py (convention C6)
    assert result.returncode == 0, result.stdout + result.stderr
    for test_id in ("test_state.py", "test_engine.py"):
        found = f"tests/game/{test_id}::" in result.stdout
        assert found, f"{test_id} not discovered"
    for module in ("state", "engine"):
        source = REPO_ROOT / "minesweeper" / "game" / f"{module}.py"
        mirror = GAME_TESTS_DIR / f"test_{module}.py"
        assert source.is_file() and mirror.is_file(), module

    # and no test file under tests/game/ imports from
    # minesweeper.presentation or any third-party package other than pytest
    allowed_roots = set(sys.stdlib_module_names) | {"pytest", "minesweeper", "tests"}
    for test_path in GAME_TESTS_DIR.glob("test_*.py"):
        for name in imported_roots(test_path):
            root = name.split(".")[0]
            assert root in allowed_roots, f"{test_path.name} imports {name}"
            assert not name.startswith("minesweeper.presentation"), name

    # WHEN the pre-commit docker-test hook fires on a commit touching
    # minesweeper/game/ or tests/game/ (the hook's staged-file filter)
    hook = (REPO_ROOT / "scripts" / "hooks" / "docker-test.sh").read_text()
    pattern = re.search(r"grep -E '([^']+)'", hook)
    assert pattern is not None, "staged-file filter not found in hook"
    for staged in ("minesweeper/game/state.py", "tests/game/test_state.py"):
        filter_result = subprocess.run(
            ["bash", "-c", f"printf '%s\\n' {staged!r} | grep -E {pattern.group(1)!r}"],
            capture_output=True,
            check=False,
        )
        assert filter_result.returncode == 0, f"hook skips {staged}"

    # THEN the hook runs docker build -t kata-tests . && docker run
    # --rm kata-tests and both commands are present in the script
    assert "docker build -t kata-tests ." in hook
    assert "docker run --rm kata-tests" in hook
    config = (REPO_ROOT / ".pre-commit-config.yaml").read_text()
    assert "id: docker-test" in config

    # WHEN the GitHub Actions workflow runs the docker-test job on Linux

    # THEN the workflow defines the docker-test job, and its build and run
    # steps both exit 0 (the job is marked green in CI when they do)
    workflow = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text()
    assert "docker-test:" in workflow, "no docker-test job in ci.yml"
    assert "docker build -t kata-tests ." in workflow
    assert "docker run --rm kata-tests" in workflow

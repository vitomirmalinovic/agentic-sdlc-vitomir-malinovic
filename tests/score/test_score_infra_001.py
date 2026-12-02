"""SCORE-INFRA-001.1 – 001.4: image contents, test execution, I/O, logging."""

import ast
import re
import subprocess  # nosec B404 - runs pytest on a fixed file
import sys

from minesweeper.score.adapter import ScoreAdapter
from tests.score.helpers import REPO_ROOT


def test_score_infra_001_1_s1_given_image_when_built_then_score_package_present():
    # GIVEN the score package and its tests are in the image
    adapter = REPO_ROOT / "minesweeper" / "score" / "adapter.py"
    assert adapter.is_file()
    assert (REPO_ROOT / "tests" / "score" / "test_best_time.py").is_file()

    # AND ScoreAdapter exposes update_best_time and format_best_times
    assert callable(ScoreAdapter.update_best_time)
    assert callable(ScoreAdapter.format_best_times)

    # AND requirements.txt pins only pytest
    reqs = [
        ln.strip()
        for ln in (REPO_ROOT / "requirements.txt").read_text().splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    assert len(reqs) == 1 and re.fullmatch(r"pytest==[\d.]+", reqs[0])

    # AND the adapter imports only the standard library
    tree = ast.parse(adapter.read_text())
    roots = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {
        node.module.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module
    }
    assert roots <= set(sys.stdlib_module_names)


def test_score_infra_001_2_s1_given_be_001_tests_when_run_then_five_pass():
    # GIVEN tests/score/test_best_time.py holds the five SCORE-BE-001 scenarios
    test_file = REPO_ROOT / "tests" / "score" / "test_best_time.py"

    # WHEN pytest runs that file
    result = subprocess.run(  # nosec B603 - fixed argv, no shell
        [
            sys.executable,
            "-m",
            "pytest",
            str(test_file),
            "-q",
            "-p",
            "no:cacheprovider",
            "-rxs",
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=120,
        check=False,
    )

    # THEN exactly five tests pass with none skipped or xfailed
    assert result.returncode == 0, result.stdout
    assert re.search(r"\b5 passed\b", result.stdout)
    assert "skipped" not in result.stdout and "xfail" not in result.stdout


def test_score_infra_001_3_s1_given_scores_when_update_then_no_disk_io(tmp_path):
    # GIVEN an existing record and an empty temporary directory
    scores = {"beginner": 60.0}

    # WHEN update_best_time is called
    result = ScoreAdapter.update_best_time(scores, "beginner", 42.5)

    # THEN nothing is written and the new record is returned
    assert list(tmp_path.iterdir()) == []
    assert result == {"beginner": 42.5}


def test_score_infra_001_3_s2_given_path_when_save_then_only_that_file(tmp_path):
    # GIVEN an explicit score path and a record
    path = tmp_path / "scores.json"

    # WHEN save is called
    ScoreAdapter.save(path, {"beginner": 42.5})

    # THEN exactly that one file exists and holds the record
    assert [p.name for p in tmp_path.iterdir()] == ["scores.json"]
    import json

    assert json.loads(path.read_text()) == {"beginner": 42.5}

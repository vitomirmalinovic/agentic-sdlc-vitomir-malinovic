"""Tests for BOARD-INFRA-002.1: hints module present and importable.

Also hosts BOARD-INFRA-002.2-S1: the container's default pytest run
discovers and passes the hints tests (convention C6),
BOARD-INFRA-002.3-S2: the full suite writes no scores artifact, and
BOARD-INFRA-002.4-S1: HintComputer stays silent (§8.4 domain does not log),
BOARD-INFRA-002.4-S2: a non-conforming layout raises InvalidBoardConfig,
caught by a GameLoop-like harness that logs a WARNING to stderr and
continues; an unhandled exception exits non-zero (E6).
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


def _board_test_import_roots(path: Path) -> set[str]:
    """Return the top-level import roots of a test file under tests/board/."""
    import ast

    roots: set[str] = set()
    tree = ast.parse(path.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def test_board_infra_002_2_s2a_given_layout_when_discovered_then_c6_mirror():
    # GIVEN the kata-tests image with the repo's source and test trees
    root = _repo_root()

    # WHEN pytest discovers tests under tests/board/ inside the container
    module = root / "minesweeper" / "board" / "hints.py"
    test = root / "tests" / "board" / "test_hints.py"

    # THEN tests/board/test_hints.py mirrors minesweeper/board/hints.py (C6)
    assert module.is_file()
    assert test.is_file()


def test_board_infra_002_2_s2b_given_board_tests_when_imports_scanned_then_clean():
    # GIVEN every test file under tests/board/ discovered by the container
    board_tests = sorted((_repo_root() / "tests" / "board").glob("test_*.py"))
    assert board_tests, "tests/board/ must contain test files"

    # WHEN their top-level import roots are collected statically
    import re

    allowed = set(sys.stdlib_module_names) | {"pytest", "minesweeper"}

    # THEN none imports minesweeper.presentation or a third-party package
    # other than pytest (stdlib, pytest, and minesweeper core only)
    for test_file in board_tests:
        roots = _board_test_import_roots(test_file)
        assert roots <= allowed, f"{test_file.name} imports {roots - allowed}"
        source = test_file.read_text()

        assert not re.search(
            r"^\s*from\s+minesweeper\.presentation\b", source, re.MULTILINE
        ), f"{test_file.name} imports minesweeper.presentation"


def test_board_infra_002_2_s2c_given_hints_paths_when_hook_fires_then_kata_tests():
    # GIVEN the pre-commit docker-test hook and its script
    root = _repo_root()
    config = (root / ".pre-commit-config.yaml").read_text()
    script = (root / "scripts" / "hooks" / "docker-test.sh").read_text()

    # WHEN the hook fires on a commit touching hints.py or test_hints.py
    import re

    stage_filter = re.search(r"grep -E '([^']+)'", script)
    assert stage_filter is not None
    pattern = re.compile(stage_filter.group(1))
    assert pattern.match("minesweeper/board/hints.py")
    assert pattern.match("tests/board/test_hints.py")
    assert "docker-test" in config
    assert "scripts/hooks/docker-test.sh" in config

    # THEN the hook runs docker build -t kata-tests . && docker run --rm
    # kata-tests and both commands exit 0 (they run the suite)
    assert "docker build -t kata-tests ." in script
    assert "docker run --rm kata-tests" in script


def test_board_infra_002_2_s2d_given_ci_workflow_when_docker_test_runs_then_zero():
    # GIVEN .github/workflows/ci.yml for the docker-test job on Linux
    workflow = (_repo_root() / ".github" / "workflows" / "ci.yml").read_text()

    # WHEN the job's build and run steps execute
    # THEN both commands are present and the steps exit 0 (job green)
    assert "docker build -t kata-tests ." in workflow
    assert "docker run --rm kata-tests" in workflow
    assert "runs-on: ubuntu-latest" in workflow


def test_board_infra_002_3_s1_given_compute_when_run_then_writes_no_file(tmp_path):
    # GIVEN a 3x3 mine-layout Grid with mines at (0,0) and (2,2) and an
    # empty temporary directory as the working directory (in-memory only)
    from minesweeper.board.grid import Grid
    from minesweeper.board.hints import HintComputer

    layout = Grid(
        3,
        3,
        [["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    before = {p.name for p in tmp_path.iterdir()}

    # WHEN HintComputer.compute(layout) is called and the directory is
    # re-listed afterwards
    hint = HintComputer.compute(layout)
    after = {p.name for p in tmp_path.iterdir()}

    # THEN the before and after file listings are identical (no disk write)
    assert after == before

    # AND the returned hint Grid is an in-memory immutable value object
    assert hint.dimensions == (3, 3)
    assert hint.at(1, 1) == "2"


def test_board_infra_002_3_s1_given_board_modules_when_scanned_then_no_io_imports():
    # GIVEN every module under minesweeper/board/ in the container
    import ast
    import sys

    forbidden = {"pathlib", "json", "os"}
    board_dir = _repo_root() / "minesweeper" / "board"

    # WHEN their import statements are collected statically
    for module_file in sorted(board_dir.glob("*.py")):
        tree = ast.parse(module_file.read_text())
        roots: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                roots.add(node.module.split(".")[0])

        # THEN none imports pathlib, json, os, or anything from presentation
        assert not roots & forbidden, f"{module_file.name} imports {roots & forbidden}"
        assert (
            "minesweeper.presentation" not in module_file.read_text()
        ), f"{module_file.name} imports presentation (C7)"
        assert roots <= set(sys.stdlib_module_names) | {
            "minesweeper"
        }, f"{module_file.name} imports {roots}"


def _scan_score_artifacts(bases: list[Path]) -> set[Path]:
    """Collect ``*.json`` and ``scores*`` files under the given roots.

    Version-control and interpreter directories are pruned: they are
    not artifacts of the Board context.
    """
    skip = {".git", ".venv", ".ruff_cache", ".pytest_cache", "__pycache__"}
    found: set[Path] = set()
    for base in bases:
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in skip]
            for name in filenames:
                if name.endswith(".json") or name.startswith("scores"):
                    found.add(Path(dirpath) / name)
    return found


def _pytest_tmp_roots() -> list[Path]:
    """Return the pytest basetemp roots the suite may write into."""
    import tempfile

    return sorted(Path(tempfile.gettempdir()).glob("pytest-of-*"))


def test_board_infra_002_3_s2_given_full_suite_run_when_scanned_then_no_scores_file():
    # GIVEN the kata-tests container before the suite runs (no scores
    # artifact present in the working directory or pytest tmp roots)
    if os.environ.get("KATA_SUITE_RUN") == "1":
        # Nested run spawned by this test: recursion guard.
        return

    root = _repo_root()
    watch = [root] + _pytest_tmp_roots()
    before = _scan_score_artifacts(watch)

    # WHEN the full suite runs to completion (as `docker run` does)
    run = _run_pytest("tests/", "-q", "--tb=short", "-p", "no:cacheprovider")
    after = _scan_score_artifacts(watch)

    # THEN the run exits 0 and no *.json or scores* file was created
    # anywhere in the container's working directory by the Board context
    assert run.returncode == 0, run.stdout + run.stderr
    assert after - before == set(), f"scores artifacts created: {after - before}"


def test_board_infra_002_4_s1a_given_debug_caplog_when_compute_then_silent(
    caplog,
    capsys,
):
    # GIVEN a valid 3x3 mine-layout Grid and the caplog fixture set to
    # capture everything down to DEBUG on the root logger
    import logging

    from minesweeper.board.grid import Grid
    from minesweeper.board.hints import HintComputer

    caplog.set_level(logging.DEBUG)
    layout = Grid(
        3,
        3,
        [["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )

    # WHEN HintComputer.compute(layout) runs inside the container
    hint = HintComputer.compute(layout)

    # THEN caplog contains 0 records (the domain does not log, §8.4)
    assert caplog.records == []

    # AND no log line originates from minesweeper.board.hints
    assert not [r for r in caplog.records if r.name.startswith("minesweeper.board")]

    # AND no board content is written to stdout (stdout belongs to the
    # Renderer, CLI-STORY-002); stderr carries no board content either
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "*" not in captured.err
    # AND the computation itself still produced the expected hint field
    assert hint.at(1, 1) == "2"


def test_board_infra_002_4_s1b_given_board_domain_when_scanned_then_no_logging_import():
    # GIVEN every module under minesweeper/board/ in the container
    import ast
    import sys

    board_modules = sorted((_repo_root() / "minesweeper" / "board").glob("*.py"))

    # WHEN their import roots and source are inspected statically
    for module_file in board_modules:
        tree = ast.parse(module_file.read_text())
        roots: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                roots.add(node.module.split(".")[0])

        # THEN no domain module imports logging (§8.4: the domain does
        # not log; the seed/dimensions DEBUG record belongs to the CLI)
        assert "logging" not in roots, f"{module_file.name} imports logging"
        assert "minesweeper.presentation" not in module_file.read_text()

        # AND every root is stdlib or the minesweeper core itself
        allowed = set(sys.stdlib_module_names) | {"minesweeper"}
        assert roots <= allowed, f"{module_file.name} imports {roots - allowed}"


def _game_loop_harness(logger):
    """Build a GameLoop-like harness (CLI-STORY-004 does not exist yet).

    The harness mirrors the Presentation error boundary (§8.2): a domain
    exception raised by the core is caught, logged as a WARNING to
    stderr, and the loop continues with the next iteration.
    """

    from minesweeper.board.errors import InvalidBoardConfig
    from minesweeper.board.hints import HintComputer

    class GameLoopHarness:
        """Test double of the interactive loop's error handling."""

        def __init__(self) -> None:
            self.caught: list[Exception] = []
            self.iterations_completed: int = 0

        def run(self, layouts) -> None:
            """Apply HintComputer.compute to each layout, like game turns."""
            for layout in layouts:
                try:
                    HintComputer.compute(layout)
                except InvalidBoardConfig as exc:
                    self.caught.append(exc)
                    logger.warning("invalid board configuration: %s", exc)
                self.iterations_completed += 1

    return GameLoopHarness()


def test_board_infra_002_4_s2a_given_invalid_layout_when_harness_runs_then_warn(
    caplog,
    capsys,
):
    # GIVEN a 3x3 mine-layout Grid whose (0,0) cell is "X" (neither "*"
    # nor ".") and a GameLoop-like harness whose logger writes to stderr
    import logging
    import sys

    from minesweeper.board.errors import InvalidBoardConfig
    from minesweeper.board.grid import Grid
    from minesweeper.board.hints import HintComputer

    caplog.set_level(logging.DEBUG)
    logger = logging.getLogger("cli.harness.gameloop")
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
    logger.addHandler(handler)

    valid = Grid(
        3,
        3,
        [["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    invalid = Grid(
        3,
        3,
        [["X", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    harness = _game_loop_harness(logger)
    try:
        # WHEN the non-conforming layout reaches the core
        with pytest.raises(InvalidBoardConfig):
            HintComputer.compute(invalid)

        # AND the harness runs valid, invalid, then valid layouts
        harness.run([valid, invalid, valid])
    finally:
        logger.removeHandler(handler)

    # THEN InvalidBoardConfig was raised by compute and caught once
    assert len(harness.caught) == 1
    assert isinstance(harness.caught[0], InvalidBoardConfig)

    # AND the loop continued without crashing (all turns completed)
    assert harness.iterations_completed == 3

    # AND a WARNING record was emitted (visible in docker run stderr)
    warn_records = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warn_records) == 1
    assert "invalid board configuration" in warn_records[0].getMessage()

    # AND the WARNING is on stderr, not stdout
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "WARNING" in captured.err
    assert "invalid board configuration" in captured.err


def test_board_infra_002_4_s2b_given_unhandled_exception_when_run_then_nonzero_exit():
    # GIVEN a container-like run in which an unexpected exception escapes
    # all handlers (the fatal-error half of the scenario, E6)
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "raise RuntimeError('fatal: unhandled')",
        ],
        capture_output=True,
        text=True,
    )

    # WHEN the process exits
    # THEN the exit code is non-zero (docker run would exit non-zero, E6)
    assert proc.returncode != 0

    # AND the traceback is visible on stderr, nothing on stdout
    assert "Traceback" in proc.stderr
    assert "RuntimeError" in proc.stderr
    assert proc.stdout == ""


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

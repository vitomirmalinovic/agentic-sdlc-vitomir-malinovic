"""Tests for minesweeper/game/engine.py (GAME-BE-001.2 scenarios follow)."""

import ast
import importlib
import importlib.util
import logging
from pathlib import Path

import pytest

from minesweeper.board.grid import Grid
from minesweeper.board.hints import HintComputer
from minesweeper.game.engine import CellOutOfBoundsError, Flag, GameEngine, Reveal
from minesweeper.game.state import GameState


def test_game_be_001_2_s1_given_initial_when_reveal_nonzero_hint_then_cell_revealed():
    # GIVEN state = GameState.initial(board, hints) for the 3x3 board
    # (mines at (0,0) and (2,2)), all cells hidden, status == "playing".
    # The hint at (0,1) is "1" (non-zero, so no flood-fill).
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = HintComputer.compute(board)
    state = GameState.initial(board=board, hints=hints)

    # WHEN next = GameEngine.apply(state, Reveal(0, 1))
    next_state = GameEngine.apply(state, Reveal(0, 1))

    # THEN next.visibility_at(0, 1) == "revealed"
    assert next_state.visibility_at(0, 1) == "revealed"

    # AND next.visibility_at(0, 0) == "hidden" and every other cell stays hidden
    rows, cols = 3, 3
    for r in range(rows):
        for c in range(cols):
            if (r, c) != (0, 1):
                assert (
                    next_state.visibility_at(r, c) == "hidden"
                ), f"cell ({r},{c}) should be hidden"

    # AND next.hints.at(0, 1) == "1" (the revealed cell's hint)
    assert next_state.hints.at(0, 1) == "1"

    # AND next.status == "playing"
    assert next_state.status == "playing"

    # AND next != state and state.visibility_at(0, 1) == "hidden"
    # (the input state is unchanged — immutable transition)
    assert next_state != state
    assert state.visibility_at(0, 1) == "hidden"


def test_game_be_001_2_s2_given_revealed_cell_when_reveal_again_then_noop():
    # GIVEN state1 = GameEngine.apply(initial, Reveal(0,1)) → cell (0,1) is revealed
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = HintComputer.compute(board)
    initial = GameState.initial(board=board, hints=hints)
    state1 = GameEngine.apply(initial, Reveal(0, 1))
    assert state1.visibility_at(0, 1) == "revealed"

    # WHEN state2 = GameEngine.apply(state1, Reveal(0, 1)) (cell already revealed)
    state2 = GameEngine.apply(state1, Reveal(0, 1))

    # THEN state2 == state1 (equivalent state, no change)
    assert state2 == state1

    # AND no exception was raised (§8.2 idempotent action)
    # (reaching here without an exception verifies this)

    # AND status is still playing
    assert state2.status == "playing"


def test_game_infra_001_2_s2_given_mirror_when_discovered_then_engine_importable():
    # GIVEN tests/game/test_engine.py mirrors minesweeper/game/engine.py (C6)
    # WHEN pytest discovers this file inside the container
    module = importlib.import_module("minesweeper.game.engine")

    # THEN the mirrored module is importable from the collected test
    assert module.__name__ == "minesweeper.game.engine"


def test_game_infra_001_3_s2_given_full_test_run_when_apply_calls_then_no_scores_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # GIVEN the container's file system has no scores file before the test run
    monkeypatch.chdir(tmp_path)

    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = HintComputer.compute(board)
    state = GameState.initial(board=board, hints=hints)

    # WHEN several GameEngine.apply calls are made (simulating a game session)
    state = GameEngine.apply(state, Reveal(0, 1))
    state = GameEngine.apply(state, Reveal(0, 1))  # idempotent second call
    state = GameEngine.apply(state, Reveal(1, 2))
    state = GameEngine.apply(state, Reveal(0, 2))  # zero hint → flood-fill

    # THEN no *.json or scores* file exists in the working directory
    json_files = list(tmp_path.glob("**/*.json"))
    scores_files = list(tmp_path.glob("**/scores*"))
    assert json_files == [], f"Unexpected JSON files: {json_files}"
    assert scores_files == [], f"Unexpected scores files: {scores_files}"

    # AND docker run exits with code 0 (the test passes; no fatal error occurred)
    assert state.status == "playing"


def test_game_infra_001_3_s1_given_initial_state_when_apply_then_no_file_written(
    tmp_path: Path,
) -> None:
    # GIVEN the 3x3 initial GameState with mines at (0,0) and (2,2)
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = HintComputer.compute(board)
    state = GameState.initial(board=board, hints=hints)

    # record file listing before the call
    before = set(tmp_path.iterdir())

    # WHEN GameEngine.apply is called (non-zero hint, no flood-fill)
    next_state = GameEngine.apply(state, Reveal(0, 1))

    # record file listing after the call
    after = set(tmp_path.iterdir())

    # THEN no file was created or written
    assert before == after, "GameEngine.apply must not write any files"

    # AND the returned GameState reflects the reveal in memory
    assert next_state.visibility_at(0, 1) == "revealed"
    assert next_state.status == "playing"

    # AND the original state is unchanged (immutable transition)
    assert state.visibility_at(0, 1) == "hidden"

    # THEN static inspection: no game/ module imports pathlib, json, os,
    # or anything from presentation (constraint C7)
    game_pkg = Path(importlib.util.find_spec("minesweeper.game").origin).parent
    forbidden_modules = {"pathlib", "json", "os"}
    for py_file in game_pkg.glob("*.py"):
        source = py_file.read_text()
        tree = ast.parse(source, filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    assert (
                        top not in forbidden_modules
                    ), f"{py_file.name} imports forbidden module {alias.name!r}"
                    assert not alias.name.startswith(
                        "minesweeper.presentation"
                    ), f"{py_file.name} imports from presentation"
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                top = mod.split(".")[0]
                assert (
                    top not in forbidden_modules
                ), f"{py_file.name} imports forbidden module {mod!r}"
                assert not mod.startswith(
                    "minesweeper.presentation"
                ), f"{py_file.name} imports from presentation"


def test_game_infra_001_4_s2_given_oob_reveal_when_harness_then_warning_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # GIVEN the 3x3 initial GameState with mines at (0,0) and (2,2)
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = HintComputer.compute(board)
    state = GameState.initial(board=board, hints=hints)

    # A minimal GameLoop-like harness: catches CellOutOfBoundsError, logs a
    # WARNING to the CLI logger, and continues (does not re-raise).
    # Fatal/unexpected exceptions are NOT caught here — they escape the harness
    # and would cause pytest to report a failure (and docker run to exit non-zero,
    # satisfying E6: "unexpected exception escapes all handlers → non-zero exit").
    harness_logger = logging.getLogger("minesweeper.cli.game_loop")

    raised = False

    def run_harness(action: Reveal) -> None:
        nonlocal raised

        try:
            GameEngine.apply(state, action)
        except CellOutOfBoundsError as exc:
            raised = True
            harness_logger.warning("Invalid action — %s", exc)
            # loop continues: no re-raise

    # WHEN the harness is called with an out-of-bounds Reveal
    with caplog.at_level(logging.WARNING, logger="minesweeper.cli.game_loop"):
        run_harness(Reveal(5, 5))

    # THEN CellOutOfBoundsError was raised inside apply (the harness caught it)
    assert raised, "CellOutOfBoundsError should have been raised by GameEngine.apply"

    # AND the harness emitted exactly one WARNING record (visible in docker run stderr)
    warning_records = [
        r
        for r in caplog.records
        if r.name == "minesweeper.cli.game_loop" and r.levelno == logging.WARNING
    ]
    assert (
        len(warning_records) == 1
    ), f"Expected 1 WARNING from the CLI harness; got: {warning_records}"
    assert (
        "5" in warning_records[0].message
        or "out of bounds" in warning_records[0].message
    )

    # AND the harness did NOT crash (loop continues without exception)
    # — verified implicitly by reaching this assertion without an unhandled exception


def test_game_be_001_2_s3_given_oob_cell_when_reveal_then_domain_exception_raised():
    # GIVEN the initial 3x3 GameState (mines at (0,0) and (2,2))
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = HintComputer.compute(board)
    state = GameState.initial(board=board, hints=hints)

    # WHEN GameEngine.apply(state, Reveal(5, 5)) is called ((5,5) is out of bounds)
    with pytest.raises(CellOutOfBoundsError):
        GameEngine.apply(state, Reveal(5, 5))

    # THEN no new GameState is returned (the with-block ensures the exception
    # was raised before any return value could be captured)

    # AND the original state is unchanged
    assert state.status == "playing"
    for r in range(3):
        for c in range(3):
            assert (
                state.visibility_at(r, c) == "hidden"
            ), f"state must be unchanged at ({r},{c})"


def test_game_infra_002_1_s1_given_same_seed_when_flood_fill_then_identical_revealed():
    # GIVEN the kata-tests image and a test that builds a 3x3 board twice
    # from random.Random(42), computes hints, constructs GameState.initial,
    # finds a zero-hint safe cell, and applies Reveal to both runs.
    import random

    from minesweeper.board.generator import BoardGenerator

    def one_run() -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
        """Return (revealed_coords, mine_coords) for a single seeded run."""
        board = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=random.Random(42))
        hints = HintComputer.compute(board)
        state = GameState.initial(board=board, hints=hints)
        rows, cols = state.dimensions

        # Find a zero-hint safe cell to trigger flood-fill.
        zero_cell: tuple[int, int] | None = None
        for r in range(rows):
            for c in range(cols):
                if hints.at(r, c) == "0":
                    zero_cell = (r, c)
                    break
            if zero_cell is not None:
                break

        assert zero_cell is not None, "Seed 42 must produce at least one zero-hint cell"

        next_state = GameEngine.apply(state, Reveal(zero_cell[0], zero_cell[1]))

        revealed = {
            (r, c)
            for r in range(rows)
            for c in range(cols)
            if next_state.visibility_at(r, c) == "revealed"
        }
        mine_coords = {
            (r, c) for r in range(rows) for c in range(cols) if board.at(r, c) == "*"
        }
        return revealed, mine_coords

    # WHEN each run uses a fresh random.Random(42) — same seed
    revealed_a, mines_a = one_run()
    revealed_b, mines_b = one_run()

    # THEN the two revealed sets are identical (same seed → same board → same cascade)
    assert (
        revealed_a == revealed_b
    ), f"Flood-fill must be deterministic: run A={revealed_a} != run B={revealed_b}"

    # AND the cascade reveals more than just the clicked cell (flood-fill ran):
    # seed 42 → mines at (0,0),(0,1); bottom row zeros + frontier row 1 revealed
    assert len(revealed_a) > 1, (
        "Revealing a zero-hint cell must cascade to neighbours (flood-fill required); "
        f"only {revealed_a} revealed"
    )

    # AND no mine coordinate appears in either revealed set
    assert revealed_a.isdisjoint(
        mines_a
    ), f"Mines must never be revealed: {revealed_a & mines_a}"
    assert revealed_b.isdisjoint(
        mines_b
    ), f"Mines must never be revealed: {revealed_b & mines_b}"


def test_game_be_002_1_s1_given_zero_region_when_reveal_zero_then_full_cascade():
    # GIVEN state = GameState.initial(board, hints) for a 3x3 board with
    # mines at (0,0) and (0,1) and hints [["*","*","1"],["2","2","1"],["0","0","0"]],
    # all cells hidden, status == "playing".
    # The hint at (2,1) is "0".
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "."], [".", ".", "."], [".", ".", "."]],
    )
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "1"], ["2", "2", "1"], ["0", "0", "0"]],
    )
    state = GameState.initial(board=board, hints=hints)

    # WHEN next = GameEngine.apply(state, Reveal(2, 1))
    next_state = GameEngine.apply(state, Reveal(2, 1))

    # THEN the zero region {(2,0),(2,1),(2,2)} is fully revealed
    assert next_state.visibility_at(2, 0) == "revealed"
    assert next_state.visibility_at(2, 1) == "revealed"
    assert next_state.visibility_at(2, 2) == "revealed"

    # AND the frontier {(1,0),(1,1),(1,2)} is revealed
    assert next_state.visibility_at(1, 0) == "revealed"
    assert next_state.visibility_at(1, 1) == "revealed"
    assert next_state.visibility_at(1, 2) == "revealed"

    # AND the safe cell outside the region and frontier stays hidden
    assert next_state.visibility_at(0, 2) == "hidden"

    # AND status is still playing
    assert next_state.status == "playing"

    # AND the original state is unchanged (immutable transition)
    assert next_state != state
    assert state.visibility_at(2, 1) == "hidden"


def test_game_infra_002_1_s2_given_ci_and_hook_when_checked_then_docker_steps_present():
    # GIVEN the same kata-tests image, the pre-commit docker-test hook, and
    # .github/workflows/ci.yml  (GAME-INFRA-002.1-S2)

    repo_root = Path(__file__).parent.parent.parent

    # WHEN we inspect tests/game/test_engine.py
    engine_test_file = repo_root / "tests" / "game" / "test_engine.py"
    source = engine_test_file.read_text()
    tree = ast.parse(source, filename=str(engine_test_file))
    func_names = [
        node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
    ]

    # THEN the flood-fill determinism test (GAME-INFRA-002.1-S1) is present
    # (confirms the test suite carries the determinism test that CI will run)
    determinism_tests = [n for n in func_names if "infra_002_1" in n]
    assert determinism_tests, (
        "tests/game/test_engine.py must contain at least one test with "
        "'infra_002_1' in its name (the flood-fill determinism test, "
        "GAME-INFRA-002.1-S1); found functions: "
        + str([n for n in func_names if n.startswith("test_")])
    )

    # WHEN we inspect .github/workflows/ci.yml
    ci_yml = repo_root / ".github" / "workflows" / "ci.yml"
    ci_text = ci_yml.read_text()

    # THEN the CI workflow contains a step that runs docker run --rm kata-tests
    # (confirms the flood-fill determinism test will run in GitHub Actions)
    assert "docker run --rm kata-tests" in ci_text, (
        ".github/workflows/ci.yml must contain 'docker run --rm kata-tests' "
        "so the flood-fill determinism test is executed in CI"
    )

    # WHEN we inspect the pre-commit docker-test hook
    hook_script = repo_root / "scripts" / "hooks" / "docker-test.sh"
    hook_text = hook_script.read_text()

    # THEN the hook runs docker build and docker run
    # (confirms the determinism test fires on commits touching engine.py)
    assert "docker build" in hook_text, (
        "scripts/hooks/docker-test.sh must contain 'docker build' "
        "to rebuild the image before running tests"
    )
    assert "docker run --rm kata-tests" in hook_text, (
        "scripts/hooks/docker-test.sh must contain 'docker run --rm kata-tests' "
        "so the flood-fill determinism test fires in the pre-commit hook"
    )


def test_game_be_002_1_s2_given_isolated_zero_when_reveal_then_self_and_frontier_only():
    # GIVEN the 3x3 GameState with mines at (0,0) and (2,2) and
    # hints [["*","1","0"],["1","2","1"],["0","1","*"]], all cells hidden.
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["*", "1", "0"], ["1", "2", "1"], ["0", "1", "*"]],
    )
    state = GameState.initial(board=board, hints=hints)

    # WHEN next = GameEngine.apply(state, Reveal(0, 2))
    # hint of (0,2) is "0"; its safe neighbours are (0,1)="1", (1,1)="2", (1,2)="1"
    next_state = GameEngine.apply(state, Reveal(0, 2))

    # THEN exactly four cells are revealed: (0,2), (0,1), (1,1), (1,2)
    assert next_state.visibility_at(0, 2) == "revealed"
    assert next_state.visibility_at(0, 1) == "revealed"
    assert next_state.visibility_at(1, 1) == "revealed"
    assert next_state.visibility_at(1, 2) == "revealed"

    # AND all other six cells (including (1,0),(2,0),(2,1),(2,2)) remain hidden
    hidden_cells = [(1, 0), (2, 0), (2, 1), (2, 2), (0, 0)]
    for r, c in hidden_cells:
        assert (
            next_state.visibility_at(r, c) == "hidden"
        ), f"cell ({r},{c}) should remain hidden"

    # AND the hints are accessible on the returned state
    assert next_state.hints.at(0, 2) == "0"
    assert next_state.hints.at(1, 1) == "2"

    # AND status is still playing
    assert next_state.status == "playing"


def test_game_be_002_1_s3_given_cascaded_state_when_rereval_then_noop_oob_raises():
    # GIVEN state1 = GameEngine.apply(initial, Reveal(2, 1)) on the SCENARIO 1 board
    # (mines at (0,0) and (0,1)); hints [["*","*","1"],["2","2","1"],["0","0","0"]];
    # 6 cells already revealed by the cascade.
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "."], [".", ".", "."], [".", ".", "."]],
    )
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "1"], ["2", "2", "1"], ["0", "0", "0"]],
    )
    initial = GameState.initial(board=board, hints=hints)
    state1 = GameEngine.apply(initial, Reveal(2, 1))
    # Confirm the cascade ran: 6 cells revealed
    revealed_count = sum(
        1
        for r in range(3)
        for c in range(3)
        if state1.visibility_at(r, c) == "revealed"
    )
    assert revealed_count == 6

    # WHEN state2 = GameEngine.apply(state1, Reveal(2, 1)) (zero cell already revealed)
    state2 = GameEngine.apply(state1, Reveal(2, 1))

    # THEN state2 == state1 (no re-processing; idempotent, no exception raised)
    assert state2 == state1

    # AND the same holds for a frontier cell: re-revealing (1, 1) is also a no-op
    state3 = GameEngine.apply(state1, Reveal(1, 1))
    assert state3 == state1

    # WHEN GameEngine.apply(initial, Reveal(5, 5)) is called (out of bounds)
    with pytest.raises(CellOutOfBoundsError):
        GameEngine.apply(initial, Reveal(5, 5))

    # THEN the original state is unchanged
    assert initial.status == "playing"
    for r in range(3):
        for c in range(3):
            assert initial.visibility_at(r, c) == "hidden"


def test_game_be_002_2_s1_given_zero_region_when_cascade_then_frontier_stops():
    # GIVEN the board with mines at (0,0) and (0,1);
    # hints [["*","*","1"],["2","2","1"],["0","0","0"]], all cells hidden.
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "."], [".", ".", "."], [".", ".", "."]],
    )
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "1"], ["2", "2", "1"], ["0", "0", "0"]],
    )
    state = GameState.initial(board=board, hints=hints)

    # WHEN next = GameEngine.apply(state, Reveal(2, 1))
    next_state = GameEngine.apply(state, Reveal(2, 1))

    # THEN the frontier cell (1,2) (hint "1", neighbour of zero (2,2)) is revealed
    assert next_state.visibility_at(1, 2) == "revealed"

    # AND the cascade stops at the frontier: (0,2), the safe non-frontier
    # neighbour of (1,2), stays hidden
    assert next_state.visibility_at(0, 2) == "hidden"

    # AND the revealed set is exactly {(2,0),(2,1),(2,2),(1,0),(1,1),(1,2)} — 6 cells
    revealed = {
        (r, c)
        for r in range(3)
        for c in range(3)
        if next_state.visibility_at(r, c) == "revealed"
    }
    assert revealed == {(2, 0), (2, 1), (2, 2), (1, 0), (1, 1), (1, 2)}

    # AND status is still playing
    assert next_state.status == "playing"


def test_game_infra_001_4_s1_given_apply_called_when_debug_caplog_then_no_records(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # GIVEN the 3x3 initial GameState with mines at (0,0) and (2,2)
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = HintComputer.compute(board)
    state = GameState.initial(board=board, hints=hints)

    # WHEN GameEngine.apply is called with caplog capturing at DEBUG level
    with caplog.at_level(logging.DEBUG, logger="minesweeper.game.engine"):
        GameEngine.apply(state, Reveal(0, 1))

    # THEN no log records are emitted by the engine (§8.4 — domain is silent)
    engine_records = [
        r for r in caplog.records if r.name.startswith("minesweeper.game.engine")
    ]
    assert (
        len(engine_records) == 0
    ), f"GameEngine must emit no log records; got: {engine_records}"


def test_game_be_002_2_s2_given_mines_adj_frontier_when_cascade_then_mines_hidden():
    # GIVEN the GameState with mines at (0,0) and (0,1);
    # hints [["*","*","1"],["2","2","1"],["0","0","0"]], all cells hidden.
    # The frontier cells (1,0) and (1,1) are direct neighbours of both mines.
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "."], [".", ".", "."], [".", ".", "."]],
    )
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "1"], ["2", "2", "1"], ["0", "0", "0"]],
    )
    state = GameState.initial(board=board, hints=hints)

    # WHEN next = GameEngine.apply(state, Reveal(2, 1))
    next_state = GameEngine.apply(state, Reveal(2, 1))

    # THEN both mine cells stay hidden despite bordering the frontier
    assert next_state.visibility_at(0, 0) == "hidden"
    assert next_state.visibility_at(0, 1) == "hidden"

    # AND status is still playing (no mine was revealed, so no loss)
    assert next_state.status == "playing"

    # AND mine cells keep their "*" hint (not overwritten by flood-fill)
    assert next_state.hints.at(0, 0) == "*"
    assert next_state.hints.at(0, 1) == "*"


def test_game_infra_004_1_s1_given_win_detection_when_last_safe_revealed_then_won():
    # GIVEN the kata-tests image contains minesweeper/game/engine.py with
    # win-detection logic (GAME-INFRA-004.1-S1).
    # We verify this by running the win-detection scenario directly:
    # a 2x2 board with mine at (0,0); safe cells (0,1),(1,0),(1,1);
    # hints [["*","1"],["1","1"]].
    # (0,1) and (1,0) are already revealed; (1,1) is hidden; status == "playing".
    board = Grid(
        rows=2,
        cols=2,
        cells=[["*", "."], [".", "."]],
    )
    hints = Grid(
        rows=2,
        cols=2,
        cells=[["*", "1"], ["1", "1"]],
    )
    state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("revealed", "hidden")),
        status="playing",
    )

    # WHEN GameEngine.apply(state, Reveal(1, 1)) is called — the last hidden safe cell
    next_state = GameEngine.apply(state, Reveal(1, 1))

    # THEN next.visibility_at(1, 1) == "revealed"
    assert next_state.visibility_at(1, 1) == "revealed"

    # AND next.status == "won" (win detection: all safe cells are now revealed)
    assert next_state.status == "won"

    # AND the mine cell is not auto-revealed
    assert next_state.visibility_at(0, 0) == "hidden"

    # AND the original state is unchanged
    assert state.status == "playing"

    # AND the engine module is importable (minesweeper/game/engine.py is present)
    import importlib

    engine_module = importlib.import_module("minesweeper.game.engine")
    assert hasattr(engine_module, "GameEngine")
    assert hasattr(engine_module, "Reveal")


def test_game_be_004_1_s1_given_last_safe_hidden_when_reveal_then_won(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # GIVEN a 2x2 GameState: mine at (0,0), hints [["*","1"],["1","1"]].
    # (0,1) and (1,0) are "revealed"; (1,1) is "hidden"; status == "playing".
    # (Constructed as GameState(board, hints,
    #   (("hidden","revealed"),("revealed","hidden")), "playing").)
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("revealed", "hidden")),
        status="playing",
    )
    monkeypatch.chdir(tmp_path)
    before = set(tmp_path.iterdir())

    # WHEN next = GameEngine.apply(state, Reveal(1, 1)) — the last hidden safe cell
    next_state = GameEngine.apply(state, Reveal(1, 1))

    # THEN next.visibility_at(1, 1) == "revealed"
    assert next_state.visibility_at(1, 1) == "revealed"

    # AND next.status == "won" (all three safe cells are now revealed)
    assert next_state.status == "won"

    # AND next.visibility_at(0, 0) == "hidden" (the mine cell is unchanged)
    assert next_state.visibility_at(0, 0) == "hidden"

    # AND state.status == "playing" (the input state is not mutated)
    assert state.status == "playing"
    assert state.visibility_at(1, 1) == "hidden"

    # AND GameEngine.apply performs no I/O and writes no file
    assert set(tmp_path.iterdir()) == before


def test_game_be_002_2_s3_given_partial_state_when_second_cascade_then_no_reprocess():
    # GIVEN state1 = GameEngine.apply(initial, Reveal(0, 2)) on the GAME-STORY-001
    # board (mines at (0,0) and (2,2);
    # hints [["*","1","0"],["1","2","1"],["0","1","*"]]).
    # Cells (0,2), (0,1), (1,1), (1,2) are revealed; (1,0), (2,0), (2,1) are hidden.
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["*", "1", "0"], ["1", "2", "1"], ["0", "1", "*"]],
    )
    initial = GameState.initial(board=board, hints=hints)
    state1 = GameEngine.apply(initial, Reveal(0, 2))
    assert state1.visibility_at(0, 2) == "revealed"
    assert state1.visibility_at(0, 1) == "revealed"
    assert state1.visibility_at(1, 1) == "revealed"
    assert state1.visibility_at(1, 2) == "revealed"

    # WHEN state2 = GameEngine.apply(state1, Reveal(2, 0))
    # cell (2,0) has hint "0"; its zero region is {(2,0)} and its frontier is
    # {(1,0), (1,1), (2,1)}, of which (1,1) is already revealed.
    state2 = GameEngine.apply(state1, Reveal(2, 0))

    # THEN the new cascade reveals the remaining region and frontier cells
    assert state2.visibility_at(2, 0) == "revealed"
    assert state2.visibility_at(1, 0) == "revealed"
    assert state2.visibility_at(2, 1) == "revealed"

    # AND the already-revealed (1,1) is still revealed (not duplicated or reset)
    assert state2.visibility_at(1, 1) == "revealed"

    # AND the total revealed count is 7 (all safe cells in a 3x3 board with 2 mines)
    total_revealed = sum(
        1
        for r in range(3)
        for c in range(3)
        if state2.visibility_at(r, c) == "revealed"
    )
    assert (
        total_revealed == 7
    ), f"Expected 7 revealed cells (all safe); got {total_revealed}"

    # AND status is "won" — all 7 safe cells are revealed, so win detection
    # (GAME-STORY-004) fires on this transition
    assert state2.status == "won"

    # AND state1 is unchanged (immutable transition; no exception raised)
    assert state1.visibility_at(2, 0) == "hidden"


def test_game_be_004_1_s3_given_zero_cascade_when_reveal_then_all_safe_won():
    # GIVEN a 3x3 GameState with a single mine at (2,2) and hints
    # [["0","0","0"],["0","1","1"],["0","1","*"]]; all cells "hidden",
    # status == "playing".
    board = Grid(
        rows=3,
        cols=3,
        cells=[[".", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["0", "0", "0"], ["0", "1", "1"], ["0", "1", "*"]],
    )
    state = GameState.initial(board=board, hints=hints)

    # WHEN next = GameEngine.apply(state, Reveal(0, 0))
    # (hint "0" -> flood-fill cascades through all 8 safe cells)
    next_state = GameEngine.apply(state, Reveal(0, 0))

    # THEN next.status == "won"
    assert next_state.status == "won"

    # AND every safe cell is revealed
    safe_cells = {
        (0, 0),
        (0, 1),
        (0, 2),
        (1, 0),
        (1, 1),
        (1, 2),
        (2, 0),
        (2, 1),
    }
    for r, c in safe_cells:
        assert (
            next_state.visibility_at(r, c) == "revealed"
        ), f"cell ({r},{c}) should be revealed"

    # AND the mine is not revealed
    assert next_state.visibility_at(2, 2) == "hidden"

    # AND the transition is deterministic: applying again with the same
    # inputs returns a state equal to next
    next_again = GameEngine.apply(state, Reveal(0, 0))
    assert next_again == next_state


def test_game_be_004_1_s2_given_all_hidden_when_reveal_one_safe_then_playing():
    # GIVEN the same 2x2 GameState: mine at (0,0), hints
    # [["*","1"],["1","1"]]; all cells "hidden"; status == "playing".
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "hidden"), ("hidden", "hidden")),
        status="playing",
    )

    # WHEN next = GameEngine.apply(state, Reveal(0, 1))
    # (reveals one of three safe cells)
    next_state = GameEngine.apply(state, Reveal(0, 1))

    # THEN next.visibility_at(0, 1) == "revealed"
    assert next_state.visibility_at(0, 1) == "revealed"

    # AND next.status == "playing" (two safe cells — (1,0) and (1,1) —
    # are still "hidden", so the win condition is not met)
    assert next_state.status == "playing"

    # AND state.status == "playing" (the input state is unchanged)
    assert state.status == "playing"
    assert state.visibility_at(0, 1) == "hidden"


def test_game_be_004_1_s4_given_flagged_safe_when_reveal_then_overrides_flag_wins():
    # GIVEN a 2x2 GameState: mine at (0,0), hints [["*","1"],["1","1"]].
    # (0,1) and (1,0) are "revealed"; (1,1) is "flagged"; status == "playing".
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("revealed", "flagged")),
        status="playing",
    )
    assert state.visibility_at(1, 1) == "flagged"

    # WHEN next = GameEngine.apply(state, Reveal(1, 1)) on the flagged cell
    next_state = GameEngine.apply(state, Reveal(1, 1))

    # THEN next.visibility_at(1, 1) == "revealed" (reveal overrides the flag)
    assert next_state.visibility_at(1, 1) == "revealed"

    # AND next.status == "won" (all three safe cells are now "revealed")
    assert next_state.status == "won"

    # AND the mine stays hidden and the input state is unchanged
    assert next_state.visibility_at(0, 0) == "hidden"
    assert state.visibility_at(1, 1) == "flagged"
    assert state.status == "playing"


def test_game_be_004_1_s5_given_won_state_when_reveal_then_noop_status_kept():
    # GIVEN a 2x2 GameState: mine at (0,0), hints [["*","1"],["1","1"]];
    # all three safe cells are "revealed" and status == "won".
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    won_state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("revealed", "revealed")),
        status="won",
    )

    # WHEN next = GameEngine.apply(won_state, Reveal(0, 1)) on a revealed cell
    next_state = GameEngine.apply(won_state, Reveal(0, 1))

    # THEN next equals won_state (idempotent no-op)
    assert next_state == won_state

    # AND next.status == "won" (the won status is preserved, not reset)
    assert next_state.status == "won"


def test_game_story_004_s1_given_last_safe_hidden_when_reveal_then_won():
    # GIVEN a 2x2 GameState with mine at (0,0) and hint Grid [["*","1"],["1","1"]]
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    # AND cells (0,1) and (1,0) are already "revealed"; (1,1) is "hidden";
    # status == "playing"
    state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("revealed", "hidden")),
        status="playing",
    )

    # WHEN GameEngine.apply(state, Reveal(1, 1)) — the last hidden safe cell
    next_state = GameEngine.apply(state, Reveal(1, 1))

    # THEN next.visibility_at(1, 1) == "revealed"
    assert next_state.visibility_at(1, 1) == "revealed"

    # AND next.status == "won" (all three safe cells are now revealed)
    assert next_state.status == "won"

    # AND the mine is not auto-revealed on win
    assert next_state.visibility_at(0, 0) == "hidden"

    # AND the original state.status == "playing" (input unchanged)
    assert state.status == "playing"
    assert state.visibility_at(1, 1) == "hidden"


def test_game_story_004_s2_given_cascade_when_reveal_zero_then_all_safe_won():
    # GIVEN a 3x3 GameState with a single mine at (2,2) and hint Grid
    # [["0","0","0"],["0","1","1"],["0","1","*"]]; every cell is "hidden"
    # and status == "playing".
    board = Grid(
        rows=3,
        cols=3,
        cells=[[".", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["0", "0", "0"], ["0", "1", "1"], ["0", "1", "*"]],
    )
    state = GameState.initial(board=board, hints=hints)
    assert state.status == "playing"

    # WHEN GameEngine.apply(state, Reveal(0, 0)) — cell (0,0) has hint "0"
    next_state = GameEngine.apply(state, Reveal(0, 0))

    # THEN the flood-fill cascade reveals all 8 safe cells in one transition
    safe_cells = {
        (0, 0),
        (0, 1),
        (0, 2),
        (1, 0),
        (1, 1),
        (1, 2),
        (2, 0),
        (2, 1),
    }
    for r, c in safe_cells:
        assert (
            next_state.visibility_at(r, c) == "revealed"
        ), f"cell ({r},{c}) should be revealed by the cascade"

    # AND next.status == "won" (all safe cells revealed by the cascade)
    assert next_state.status == "won"

    # AND the mine is not revealed
    assert next_state.visibility_at(2, 2) == "hidden"

    # AND the original state.status == "playing" (input unchanged)
    assert state.status == "playing"
    assert state.visibility_at(0, 0) == "hidden"


def test_game_story_004_s3a_given_flagged_safe_when_reveal_revealed_then_no_win():
    # GIVEN the 2x2 GameState with mine at (0,0), hints [["*","1"],["1","1"]];
    # (0,1) and (1,0) are "revealed"; (1,1) is "flagged"; status == "playing".
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("revealed", "flagged")),
        status="playing",
    )
    assert state.visibility_at(1, 1) == "flagged"

    # WHEN GameEngine.apply(state, Reveal(0, 1)) — (0,1) is already "revealed"
    next_state = GameEngine.apply(state, Reveal(0, 1))

    # THEN next.status == "playing" (the flagged (1,1) is not "revealed",
    # so the win condition is not met)
    assert next_state.status == "playing"

    # AND next.visibility_at(1, 1) == "flagged" (unchanged)
    assert next_state.visibility_at(1, 1) == "flagged"


def test_game_story_004_s3b_given_flagged_safe_when_reveal_flag_then_won():
    # GIVEN the same 2x2 GameState (mine at (0,0)); (1,1) is "flagged"
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    state_with_flag = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("revealed", "flagged")),
        status="playing",
    )

    # WHEN GameEngine.apply(state_with_flag, Reveal(1, 1)) on the flagged cell
    next_state = GameEngine.apply(state_with_flag, Reveal(1, 1))

    # THEN next2.visibility_at(1, 1) == "revealed" (reveal overrides the flag)
    assert next_state.visibility_at(1, 1) == "revealed"

    # AND next2.status == "won" (all three safe cells are now "revealed")
    assert next_state.status == "won"

    # AND the input state is unchanged
    assert state_with_flag.visibility_at(1, 1) == "flagged"
    assert state_with_flag.status == "playing"


def test_game_story_005_s1_given_mine_hidden_when_reveal_mine_then_lost():
    # GIVEN a 2x2 GameState: mine at (0,0), hint Grid [["*","1"],["1","1"]];
    # (0,1) is "revealed"; (1,0) and (1,1) are "hidden"; status "playing".
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("hidden", "hidden")),
        status="playing",
    )

    # WHEN next = GameEngine.apply(state, Reveal(0, 0)) — the mine cell
    next_state = GameEngine.apply(state, Reveal(0, 0))

    # THEN next.visibility_at(0, 0) == "revealed"
    assert next_state.visibility_at(0, 0) == "revealed"

    # AND next.status == "lost"
    assert next_state.status == "lost"

    # AND next.visibility_at(1, 0) == "hidden" and (1, 1) == "hidden"
    # (no cascade on loss)
    assert next_state.visibility_at(1, 0) == "hidden"
    assert next_state.visibility_at(1, 1) == "hidden"

    # AND the original state.status == "playing" (input unchanged)
    assert state.status == "playing"
    assert state.visibility_at(0, 0) == "hidden"


def test_game_infra_005_1_s1_given_hidden_mine_when_reveal_mine_then_lost():
    # GIVEN a 2x2 GameState, mine at (0,0), hints [["*","1"],["1","1"]]; (0,1)
    # is "revealed", (1,0) and (1,1) are "hidden", status == "playing"
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("hidden", "hidden")),
        status="playing",
    )

    # WHEN GameEngine.apply(state, Reveal(0, 0)) — the mine cell
    next_state = GameEngine.apply(state, Reveal(0, 0))

    # THEN the mine cell is revealed and the status is "lost"
    assert next_state.visibility_at(0, 0) == "revealed"
    assert next_state.status == "lost"

    # AND the other cells stay hidden (no cascade)
    assert next_state.visibility_at(1, 0) == "hidden"
    assert next_state.visibility_at(1, 1) == "hidden"

    # AND the original state is unchanged
    assert state.visibility_at(0, 0) == "hidden"
    assert state.status == "playing"


def test_game_be_005_1_s1_given_mine_target_when_reveal_then_lost_no_cascade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # GIVEN a 2x2 GameState: mine at (0,0), hints [["*","1"],["1","1"]];
    # (0,1) is "revealed"; (1,0) and (1,1) are "hidden"; status == "playing"
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("hidden", "hidden")),
        status="playing",
    )
    monkeypatch.chdir(tmp_path)
    before = set(tmp_path.iterdir())

    # WHEN next = GameEngine.apply(state, Reveal(0, 0)) — the mine cell
    next_state = GameEngine.apply(state, Reveal(0, 0))

    # THEN next.visibility_at(0, 0) == "revealed" (the mine cell itself)
    assert next_state.visibility_at(0, 0) == "revealed"

    # AND next.status == "lost"
    assert next_state.status == "lost"

    # AND next.visibility_at(1, 0) == "hidden" and (1, 1) == "hidden"
    # (no safe-cell cascade on loss)
    assert next_state.visibility_at(1, 0) == "hidden"
    assert next_state.visibility_at(1, 1) == "hidden"

    # AND the already-revealed (0,1) is unchanged by the loss
    assert next_state.visibility_at(0, 1) == "revealed"

    # AND state.status == "playing" (the input state is not mutated)
    assert state.status == "playing"
    assert state.visibility_at(0, 0) == "hidden"

    # AND GameEngine.apply performs no I/O, writes no file, uses no
    # randomness (the transition is a pure function of state and action)
    assert set(tmp_path.iterdir()) == before


def test_game_be_005_1_s2a_given_lost_state_when_reveal_then_terminal_noop() -> None:
    # GIVEN the GameState from S1 after the mine reveal: 2x2 board, mine at
    # (0,0) revealed, safe cells hidden, status == "lost"
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    lost_state = GameState(
        board=board,
        hints=hints,
        visibility=(("revealed", "hidden"), ("hidden", "hidden")),
        status="lost",
    )

    # WHEN next = GameEngine.apply(lost_state, Reveal(1, 1))
    next_state = GameEngine.apply(lost_state, Reveal(1, 1))

    # THEN next == lost_state (the lost state is terminal) and stays "lost"
    # with the safe cell (1,1) still hidden
    assert next_state == lost_state
    assert next_state.status == "lost"
    assert next_state.visibility_at(1, 1) == "hidden"


def test_game_be_005_1_s2b_given_fresh_state_when_reveal_safe_then_playing() -> None:
    # GIVEN a non-lost 2x2 GameState: mine at (0,0), all cells hidden,
    # status == "playing"
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    fresh_state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "hidden"), ("hidden", "hidden")),
        status="playing",
    )

    # WHEN next2 = GameEngine.apply(fresh_state, Reveal(0, 1)) — (0,1) is safe
    next2 = GameEngine.apply(fresh_state, Reveal(0, 1))

    # THEN next2.status == "playing" (safe reveal does not finish the board
    # and no loss fires)
    assert next2.status == "playing"
    assert next2.visibility_at(0, 1) == "revealed"


def test_game_story_005_s2_given_state_lost_when_reveal_safe_then_noop() -> None:
    # GIVEN the GameState after the SCENARIO 1 mine reveal: 2x2 board, mine
    # at (0,0) revealed, status "lost"
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    lost_state = GameState(
        board=board,
        hints=hints,
        visibility=(("revealed", "hidden"), ("hidden", "hidden")),
        status="lost",
    )

    # WHEN GameEngine.apply(lost_state, Reveal(1, 1)) — any further action
    next_state = GameEngine.apply(lost_state, Reveal(1, 1))

    # THEN the returned state equals lost_state (terminal state, no move)
    assert next_state == lost_state

    # AND next.status == "lost" (status preserved, not reset)
    assert next_state.status == "lost"

    # AND next.visibility_at(1, 1) == "hidden" (safe cell not revealed)
    assert next_state.visibility_at(1, 1) == "hidden"


# ---------------------------------------------------------------------------
# GAME-STORY-003: Flag and unflag suspected mines
# ---------------------------------------------------------------------------


def _flag_board_2x2() -> tuple[Grid, Grid]:
    """2x2 board with the mine at (0,0) and hints [["*","1"],["1","1"]]."""
    board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    return board, hints


def _flag_state_3x3() -> GameState:
    """All-hidden 3x3 state with mines at (0,0) and (2,2)."""
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    return GameState.initial(board=board, hints=HintComputer.compute(board))


def test_game_be_003_1_s1_given_hidden_cell_when_flag_then_flagged_only_that_cell():
    # GIVEN an all-hidden 3x3 state, mines at (0,0) and (2,2), status playing
    state = _flag_state_3x3()

    # WHEN next = GameEngine.apply(state, Flag(1, 1))
    next_state = GameEngine.apply(state, Flag(1, 1))

    # THEN (1,1) is flagged, every other cell is still hidden, status playing
    assert next_state.visibility_at(1, 1) == "flagged"
    for r in range(3):
        for c in range(3):
            if (r, c) != (1, 1):
                assert next_state.visibility_at(r, c) == "hidden"
    assert next_state.status == "playing"

    # AND the input state is not mutated
    assert state.visibility_at(1, 1) == "hidden"


def test_game_be_003_1_s2_given_flagged_cell_when_flag_then_hidden_again():
    # GIVEN the 3x3 state with (1,1) flagged
    initial = _flag_state_3x3()
    flagged_state = GameEngine.apply(initial, Flag(1, 1))

    # WHEN next = GameEngine.apply(flagged_state, Flag(1, 1))
    next_state = GameEngine.apply(flagged_state, Flag(1, 1))

    # THEN (1,1) is hidden again and the state equals the all-hidden initial
    assert next_state.visibility_at(1, 1) == "hidden"
    assert next_state == initial


def test_game_be_003_1_s3_given_revealed_or_finished_when_flag_then_noop_oob_raises():
    # GIVEN the 2x2 board (mine at (0,0)) in a playing, a won and a lost state
    board, hints = _flag_board_2x2()
    playing = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("hidden", "hidden")),
        status="playing",
    )
    won = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("revealed", "revealed")),
        status="won",
    )
    lost = GameState(
        board=board,
        hints=hints,
        visibility=(("revealed", "hidden"), ("hidden", "hidden")),
        status="lost",
    )

    # WHEN / THEN a flag on a revealed cell or a finished game changes nothing
    assert GameEngine.apply(playing, Flag(0, 1)) == playing
    assert GameEngine.apply(won, Flag(0, 0)) == won
    assert GameEngine.apply(lost, Flag(1, 1)) == lost

    # AND an out-of-bounds flag raises the domain error
    with pytest.raises(CellOutOfBoundsError):
        GameEngine.apply(playing, Flag(2, 0))


def test_game_be_003_1_s4_given_all_mines_flagged_when_checked_then_still_playing():
    # GIVEN the all-hidden 3x3 state with mines at (0,0) and (2,2)
    state = _flag_state_3x3()

    # WHEN both mines are flagged
    next_state = GameEngine.apply(GameEngine.apply(state, Flag(0, 0)), Flag(2, 2))

    # THEN both are flagged and the game is not won (F6: only reveals win)
    assert next_state.visibility_at(0, 0) == "flagged"
    assert next_state.visibility_at(2, 2) == "flagged"
    assert next_state.status == "playing"


def test_game_story_003_s1_given_hidden_mine_when_flag_twice_then_toggles_back():
    # GIVEN the all-hidden 2x2 state with the mine at (0,0), status playing
    board, hints = _flag_board_2x2()
    state = GameState.initial(board=board, hints=hints)

    # WHEN the mine cell is flagged, then flagged again
    flagged = GameEngine.apply(state, Flag(0, 0))
    unflagged = GameEngine.apply(flagged, Flag(0, 0))

    # THEN the first flag marks only (0,0) and does not win
    assert flagged.visibility_at(0, 0) == "flagged"
    assert flagged.visibility_at(0, 1) == "hidden"
    assert flagged.visibility_at(1, 0) == "hidden"
    assert flagged.visibility_at(1, 1) == "hidden"
    assert flagged.status == "playing"

    # AND the second flag returns to the original state
    assert unflagged == state

    # AND the input state is unchanged
    assert state.visibility_at(0, 0) == "hidden"


def test_game_story_003_s2_given_revealed_or_lost_when_flag_then_unchanged():
    # GIVEN a playing state with (0,1) revealed and a lost state of the same board
    board, hints = _flag_board_2x2()
    state = GameState(
        board=board,
        hints=hints,
        visibility=(("hidden", "revealed"), ("hidden", "hidden")),
        status="playing",
    )
    lost_state = GameState(
        board=board,
        hints=hints,
        visibility=(("revealed", "hidden"), ("hidden", "hidden")),
        status="lost",
    )

    # WHEN a flag targets the revealed cell, and a flag is applied after the loss
    after_revealed = GameEngine.apply(state, Flag(0, 1))
    after_lost = GameEngine.apply(lost_state, Flag(1, 1))

    # THEN both calls return their input unchanged
    assert after_revealed == state
    assert after_revealed.visibility_at(0, 1) == "revealed"
    assert after_lost == lost_state
    assert after_lost.visibility_at(1, 1) == "hidden"
    assert after_lost.status == "lost"


def test_game_infra_003_1_s1_given_image_when_flag_logic_imported_then_stdlib_only():
    # GIVEN minesweeper/game/engine.py handles Flag actions
    engine_path = (
        Path(__file__).resolve().parents[2] / "minesweeper" / "game" / "engine.py"
    )
    assert engine_path.is_file()

    # WHEN its imports are inspected
    tree = ast.parse(engine_path.read_text())
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])

    # THEN it imports only the standard library and the minesweeper package
    import sys

    assert all(r == "minesweeper" or r in sys.stdlib_module_names for r in roots)

    # AND the flag transition works inside the image
    board, hints = _flag_board_2x2()
    state = GameState.initial(board=board, hints=hints)
    assert GameEngine.apply(state, Flag(1, 1)).visibility_at(1, 1) == "flagged"

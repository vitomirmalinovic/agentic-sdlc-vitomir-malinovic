"""Tests for minesweeper/game/engine.py (GAME-BE-001.2 scenarios follow)."""

import ast
import importlib
import importlib.util
import logging
from pathlib import Path

import pytest

from minesweeper.board.grid import Grid
from minesweeper.board.hints import HintComputer
from minesweeper.game.engine import GameEngine, Reveal
from minesweeper.game.state import GameState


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

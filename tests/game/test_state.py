"""Tests for minesweeper/game/state.py (GAME-BE-001.1 scenarios follow)."""

import importlib

from minesweeper.board.grid import Grid
from minesweeper.game.state import GameState


def test_game_be_001_1_s1_given_board_hints_when_initial_then_dims_status_vis():
    # GIVEN a 3x3 mine-layout Grid with mines at (0,0) and (2,2)
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    # AND the corresponding hint Grid
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["*", "1", "0"], ["1", "2", "1"], ["0", "1", "*"]],
    )

    # WHEN the initial GameState is constructed
    state = GameState.initial(board=board, hints=hints)

    # THEN dimensions and status are correct
    assert state.dimensions == (3, 3)
    assert state.status == "playing"
    # AND all nine cells are hidden
    assert state.visibility_at(0, 0) == "hidden"
    assert state.visibility_at(1, 1) == "hidden"
    # AND board and hints are accessible
    assert state.board.at(0, 0) == "*"
    assert state.hints.at(1, 1) == "2"


def test_game_infra_001_2_s2_given_mirror_when_discovered_then_state_importable():
    # GIVEN tests/game/test_state.py mirrors minesweeper/game/state.py (C6)
    # WHEN pytest discovers this file inside the container
    module = importlib.import_module("minesweeper.game.state")

    # THEN the mirrored module is importable from the collected test
    assert module.__name__ == "minesweeper.game.state"

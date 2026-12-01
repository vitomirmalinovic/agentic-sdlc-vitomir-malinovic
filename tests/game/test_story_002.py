"""Tests for GAME-STORY-002: GameEngine — flood-fill cascade when revealing a zero."""

import pytest

from minesweeper.board.grid import Grid
from minesweeper.game.engine import CellOutOfBoundsError, GameEngine, Reveal
from minesweeper.game.state import GameState


def test_game_story_002_s1_given_zero_region_when_reveal_then_cascade_and_frontier():
    # GIVEN an initial GameState for a 3x3 board with mines at (0,0) and (0,1)
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "."], [".", ".", "."], [".", ".", "."]],
    )
    # AND the hint Grid is [["*","*","1"], ["2","2","1"], ["0","0","0"]]
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "1"], ["2", "2", "1"], ["0", "0", "0"]],
    )
    state = GameState.initial(board=board, hints=hints)

    # AND every cell is hidden and status == "playing"
    for r in range(3):
        for c in range(3):
            assert state.visibility_at(r, c) == "hidden"
    assert state.status == "playing"

    # WHEN GameEngine.apply(state, Reveal(2, 1)) is called
    next_state = GameEngine.apply(state, Reveal(2, 1))

    # THEN the connected zero region is fully revealed
    assert next_state.visibility_at(2, 0) == "revealed"
    assert next_state.visibility_at(2, 1) == "revealed"
    assert next_state.visibility_at(2, 2) == "revealed"

    # AND the frontier cells are revealed
    assert next_state.visibility_at(1, 0) == "revealed"
    assert next_state.visibility_at(1, 1) == "revealed"
    assert next_state.visibility_at(1, 2) == "revealed"

    # AND six cells are revealed in total; hint at (1,1) is available
    revealed_count = sum(
        1
        for r in range(3)
        for c in range(3)
        if next_state.visibility_at(r, c) == "revealed"
    )
    assert revealed_count == 6
    assert next_state.hints.at(1, 1) == "2"

    # AND the safe cell (0,2) is not adjacent to the zero region, stays hidden
    assert next_state.visibility_at(0, 2) == "hidden"

    # AND the mine cells stay hidden
    assert next_state.visibility_at(0, 0) == "hidden"
    assert next_state.visibility_at(0, 1) == "hidden"

    # AND status is still "playing" (win detection is GAME-STORY-004)
    assert next_state.status == "playing"

    # AND the original state is unchanged (immutability)
    assert state.visibility_at(2, 1) == "hidden"


def test_game_story_002_s2_given_isolated_zero_when_reveal_then_self_and_frontier():
    # GIVEN an initial GameState for the 3x3 board with mines at (0,0) and (2,2)
    board = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    # AND the hint Grid is [["*","1","0"], ["1","2","1"], ["0","1","*"]]
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["*", "1", "0"], ["1", "2", "1"], ["0", "1", "*"]],
    )
    state = GameState.initial(board=board, hints=hints)

    # AND every cell is hidden and status == "playing"
    for r in range(3):
        for c in range(3):
            assert state.visibility_at(r, c) == "hidden"
    assert state.status == "playing"

    # WHEN GameEngine.apply(state, Reveal(0, 2)) is called
    # (cell (0,2) has hint "0"; its neighbours (0,1), (1,1), (1,2) have non-zero hints)
    next_state = GameEngine.apply(state, Reveal(0, 2))

    # THEN the zero cell itself is revealed
    assert next_state.visibility_at(0, 2) == "revealed"

    # AND its frontier neighbours are revealed
    assert next_state.visibility_at(0, 1) == "revealed"
    assert next_state.visibility_at(1, 1) == "revealed"
    assert next_state.visibility_at(1, 2) == "revealed"

    # AND exactly four cells are revealed in total
    revealed_count = sum(
        1
        for r in range(3)
        for c in range(3)
        if next_state.visibility_at(r, c) == "revealed"
    )
    assert revealed_count == 4

    # AND every other cell stays hidden (including (1,0), (2,0), (2,1))
    assert next_state.visibility_at(1, 0) == "hidden"
    assert next_state.visibility_at(2, 0) == "hidden"
    assert next_state.visibility_at(2, 1) == "hidden"

    # AND status remains "playing"
    assert next_state.status == "playing"


def test_game_story_002_s3_given_mines_adj_when_cascade_then_mines_hidden_oob_raises():
    # GIVEN an initial GameState for a 3x3 board with mines at (0,0) and (0,1)
    # and the hint Grid [["*","*","1"], ["2","2","1"], ["0","0","0"]]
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

    # WHEN the cascade runs (frontier cells (1,0) and (1,1) are neighbours of mines)
    next_state = GameEngine.apply(state, Reveal(2, 1))

    # THEN mines at (0,0) and (0,1) are never revealed by flood-fill
    assert next_state.visibility_at(0, 0) == "hidden"
    assert next_state.visibility_at(0, 1) == "hidden"

    # AND status is still "playing" (no mine revealed, so no loss)
    assert next_state.status == "playing"

    # WHEN an out-of-bounds reveal (3,3) is requested on the original state
    # THEN CellOutOfBoundsError is raised and no new GameState is returned
    with pytest.raises(CellOutOfBoundsError):
        GameEngine.apply(state, Reveal(3, 3))

    # AND the original state is unchanged
    assert state.visibility_at(2, 1) == "hidden"

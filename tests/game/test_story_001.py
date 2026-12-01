"""Tests for GAME-STORY-001: GameEngine — reveal a safe cell to show its hint."""

import pytest

from minesweeper.board.grid import Grid
from minesweeper.game.engine import CellOutOfBoundsError, GameEngine, Reveal
from minesweeper.game.state import GameState


@pytest.fixture()
def initial_3x3_state() -> GameState:
    """3x3 GameState, mines at (0,0) and (2,2), all cells hidden."""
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
    return GameState.initial(board=board, hints=hints)


def test_game_story_001_s1_given_initial_when_reveal_safe_cell_then_hint_shown(
    initial_3x3_state: GameState,
):
    # GIVEN a 3x3 board with mines at (0,0) and (2,2), all cells hidden
    state = initial_3x3_state

    # WHEN GameEngine.apply is called with Reveal(0, 1) — safe cell, hint "1"
    next_state = GameEngine.apply(state, Reveal(0, 1))

    # THEN the target cell is revealed
    assert next_state.visibility_at(0, 1) == "revealed"

    # AND the hint at (0,1) is accessible and correct
    assert next_state.hints.at(0, 1) == "1"

    # AND all other eight cells remain hidden
    all_coords = [(r, c) for r in range(3) for c in range(3)]
    other_coords = [(r, c) for (r, c) in all_coords if (r, c) != (0, 1)]
    for r, c in other_coords:
        assert next_state.visibility_at(r, c) == "hidden", (
            f"expected cell ({r},{c}) to be hidden, got "
            f"{next_state.visibility_at(r, c)!r}"
        )

    # AND status stays "playing"
    assert next_state.status == "playing"

    # AND the original state is unchanged (immutability)
    assert state.visibility_at(0, 1) == "hidden"


def test_game_story_001_s2_given_revealed_cell_when_reveal_again_then_noop(
    initial_3x3_state: GameState,
):
    # GIVEN a 3x3 GameState in which cell (0,1) is already revealed
    state = GameEngine.apply(initial_3x3_state, Reveal(0, 1))
    assert state.visibility_at(0, 1) == "revealed"

    # WHEN GameEngine.apply is called again with Reveal(0, 1)
    next_state = GameEngine.apply(state, Reveal(0, 1))

    # THEN the returned GameState equals the input state (no-op)
    assert next_state == state

    # AND no exception was raised (idempotent action, §8.2)
    # AND status remains "playing"
    assert next_state.status == "playing"


def test_game_story_001_s3_given_oob_cell_when_reveal_then_domain_exception(
    initial_3x3_state: GameState,
):
    # GIVEN the initial 3x3 GameState (mines at (0,0) and (2,2))
    state = initial_3x3_state

    # WHEN GameEngine.apply is called with Reveal(5, 5) — outside the 3x3 board
    with pytest.raises(CellOutOfBoundsError):
        GameEngine.apply(state, Reveal(5, 5))

    # THEN no new GameState is returned (exception propagates)
    # AND the original state is unchanged
    assert state.visibility_at(0, 0) == "hidden"
    assert state.status == "playing"

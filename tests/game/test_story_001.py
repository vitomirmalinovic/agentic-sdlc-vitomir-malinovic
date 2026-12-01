"""Tests for GAME-STORY-001: GameEngine — reveal a safe cell to show its hint."""

from minesweeper.board.grid import Grid
from minesweeper.game.engine import GameEngine, Reveal
from minesweeper.game.state import GameState


def test_game_story_001_s1_given_initial_when_reveal_safe_cell_then_hint_shown():
    # GIVEN a 3x3 board with mines at (0,0) and (2,2), all cells hidden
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

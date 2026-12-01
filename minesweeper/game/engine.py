"""GameEngine: pure (state, action) -> state reveal transition (GAME-BE-001.2).

Behavior is added test-first by the GAME-BE-001.2 / GAME-BE-002 scenarios.
"""

from minesweeper.game.state import GameState

__all__ = ["CellOutOfBoundsError", "GameEngine", "Reveal"]


class CellOutOfBoundsError(Exception):
    """Raised when an action targets a cell outside the board dimensions."""


class Reveal:
    """Action: reveal the cell at (row, col)."""

    def __init__(self, row: int, col: int) -> None:
        self.row = row
        self.col = col


class GameEngine:
    """Applies actions to a GameState, returning the next GameState.

    All methods are pure: no I/O, no randomness, no mutation of the input.
    """

    @staticmethod
    def apply(state: GameState, action: Reveal) -> GameState:
        """Return the next GameState after applying *action*.

        Raises:
            CellOutOfBounds: If the action targets a cell outside the board.
        """
        rows, cols = state.dimensions
        r, c = action.row, action.col

        if not (0 <= r < rows and 0 <= c < cols):
            raise CellOutOfBoundsError(
                f"cell ({r}, {c}) is out of bounds for a {rows}x{cols} board"
            )

        # Idempotent: already revealed → return the same state unchanged.
        if state.visibility_at(r, c) == "revealed":
            return state

        # Build new visibility with the target cell revealed.
        new_vis: tuple[tuple[str, ...], ...] = tuple(
            tuple(
                "revealed" if (row == r and col == c) else state.visibility_at(row, col)
                for col in range(cols)
            )
            for row in range(rows)
        )

        return state.with_visibility(new_vis)

"""GameEngine: pure (state, action) -> state reveal transition (GAME-BE-001.2).

Behavior is added test-first by the GAME-BE-001.2 / GAME-BE-002 scenarios.
"""

from collections import deque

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

        When the target cell has hint ``"0"``, a BFS flood-fill cascades
        through the connected zero region and also reveals the non-zero,
        non-mine frontier cells.  Mines are never revealed by flood-fill.

        Raises:
            CellOutOfBoundsError: If the action targets a cell outside the board.
        """
        rows, cols = state.dimensions
        r, c = action.row, action.col

        if not (0 <= r < rows and 0 <= c < cols):
            raise CellOutOfBoundsError(
                f"cell ({r}, {c}) is out of bounds for a {rows}x{cols} board"
            )

        # Idempotent: game already over → no transition.
        if state.status in ("won", "lost"):
            return state

        # Idempotent: already revealed → return the same state unchanged.
        if state.visibility_at(r, c) == "revealed":
            return state

        # Build a mutable copy of the visibility grid.
        vis: list[list[str]] = [
            [state.visibility_at(row, col) for col in range(cols)]
            for row in range(rows)
        ]

        hint = state.hints.at(r, c)

        if hint != "0":
            # Simple single-cell reveal (non-zero hint or mine — handled here
            # for completeness; mine reveal is GAME-STORY-005).
            vis[r][c] = "revealed"
        else:
            # BFS flood-fill: reveal the connected zero region and its frontier.
            visited: set[tuple[int, int]] = set()
            queue: deque[tuple[int, int]] = deque()
            queue.append((r, c))
            visited.add((r, c))

            while queue:
                cr, cc = queue.popleft()
                cell_hint = state.hints.at(cr, cc)

                # Never reveal a mine cell.
                if state.board.at(cr, cc) == "*":
                    continue

                vis[cr][cc] = "revealed"

                # Only expand neighbours from zero cells.
                if cell_hint != "0":
                    continue

                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        nr, nc = cr + dr, cc + dc
                        if (
                            0 <= nr < rows
                            and 0 <= nc < cols
                            and (nr, nc) not in visited
                            and vis[nr][nc] != "revealed"
                        ):
                            visited.add((nr, nc))
                            queue.append((nr, nc))

        new_vis: tuple[tuple[str, ...], ...] = tuple(tuple(row) for row in vis)

        # Win detection: if every non-mine cell is now revealed, the game is won.
        all_safe_revealed = all(
            new_vis[row][col] == "revealed"
            for row in range(rows)
            for col in range(cols)
            if state.board.at(row, col) != "*"
        )
        new_status = "won" if all_safe_revealed else state.status

        return state.with_visibility(new_vis, status=new_status)

"""GameEngine: pure (state, action) -> state reveal and flag transitions.

Reveal: GAME-BE-001.2 / GAME-BE-002 / 004 / 005. Flag toggle: GAME-BE-003.1.

Behavior is added test-first by the GAME-BE-001.2 / GAME-BE-002 scenarios.
"""

from collections import deque

from minesweeper.game.state import GameState

__all__ = ["CellOutOfBoundsError", "Flag", "GameEngine", "Reveal"]


class CellOutOfBoundsError(Exception):
    """Raised when an action targets a cell outside the board dimensions."""


class Reveal:
    """Action: reveal the cell at (row, col)."""

    def __init__(self, row: int, col: int) -> None:
        self.row = row
        self.col = col


class Flag:
    """Action: toggle the flag on the cell at (row, col)."""

    def __init__(self, row: int, col: int) -> None:
        self.row = row
        self.col = col


def _copy_visibility(state: GameState, rows: int, cols: int) -> list[list[str]]:
    """Return a fresh mutable copy of the state's visibility grid."""
    return [
        [state.visibility_at(row, col) for col in range(cols)] for row in range(rows)
    ]


def _frozen(vis: list[list[str]]) -> tuple[tuple[str, ...], ...]:
    """Freeze a mutable visibility grid into immutable tuples of tuples."""
    return tuple(tuple(row) for row in vis)


class GameEngine:
    """Applies actions to a GameState, returning the next GameState.

    All methods are pure: no I/O, no randomness, no mutation of the input.
    """

    @staticmethod
    def apply(state: GameState, action: Reveal | Flag) -> GameState:
        """Return the next GameState after applying *action*.

        A ``Flag`` toggles the target cell between ``"hidden"`` and
        ``"flagged"``; it never reveals and never changes the status.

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

        if isinstance(action, Flag):
            return GameEngine._toggle_flag(state, r, c)

        # Idempotent: already revealed → return the same state unchanged.
        if state.visibility_at(r, c) == "revealed":
            return state

        # Mine reveal: the game is lost immediately — no cascade, no win
        # check (GAME-INFRA-005.1-S1, GAME-STORY-005).
        if state.board.at(r, c) == "*":
            vis = _copy_visibility(state, rows, cols)
            vis[r][c] = "revealed"
            new_vis = _frozen(vis)
            return state.with_visibility(new_vis, status="lost")

        # Build a mutable copy of the visibility grid.
        vis = _copy_visibility(state, rows, cols)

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

        new_vis = _frozen(vis)

        # Win detection: if every non-mine cell is now revealed, the game is won.
        all_safe_revealed = all(
            new_vis[row][col] == "revealed"
            for row in range(rows)
            for col in range(cols)
            if state.board.at(row, col) != "*"
        )
        new_status = "won" if all_safe_revealed else state.status

        return state.with_visibility(new_vis, status=new_status)

    @staticmethod
    def _toggle_flag(state: GameState, r: int, c: int) -> GameState:
        """Toggle hidden <-> flagged at (r, c); a revealed cell is unchanged."""
        current = state.visibility_at(r, c)
        if current == "revealed":
            return state
        rows, cols = state.dimensions
        vis = _copy_visibility(state, rows, cols)
        vis[r][c] = "hidden" if current == "flagged" else "flagged"
        return state.with_visibility(_frozen(vis))

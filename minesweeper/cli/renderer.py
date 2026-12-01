"""Renderer: pure GameState -> text rendering (CLI-STORY-002, ADR-007).

Maps each cell to one character — hidden ``.``, flagged ``F``, revealed
safe cell its hint digit, revealed mine ``*`` — and prepends one header
line. ``render`` never prints; ``print_board`` is the printing helper.
"""

import sys

from minesweeper.game.state import GameState

__all__ = ["Renderer"]


class Renderer:
    """Pure renderer of a GameState as plain text (no ANSI, no curses)."""

    @staticmethod
    def render(state: GameState) -> str:
        """Return the header line plus one text row per board row."""
        rows, cols = state.dimensions
        mines = sum(
            1 for r in range(rows) for c in range(cols) if state.board.at(r, c) == "*"
        )
        mine_word = "mine" if mines == 1 else "mines"
        lines = [
            f"Minesweeper {rows}x{cols} · {mines} {mine_word} · status: {state.status}"
        ]
        for r in range(rows):
            row_chars = []
            for c in range(cols):
                visibility = state.visibility_at(r, c)
                if visibility == "hidden":
                    row_chars.append(".")
                elif visibility == "flagged":
                    row_chars.append("F")
                elif state.board.at(r, c) == "*":
                    row_chars.append("*")
                else:
                    row_chars.append(state.hints.at(r, c))
            lines.append("".join(row_chars))
        return "\n".join(lines)

    @staticmethod
    def print_board(state: GameState, out: "object | None" = None) -> None:
        """Write the rendered board (plus a trailing newline) to ``out``.

        ``out`` defaults to the current ``sys.stdout``, resolved at call
        time so that pytest's ``capsys`` substitution is honoured.
        """
        target = sys.stdout if out is None else out
        target.write(Renderer.render(state) + "\n")

"""HintComputer: computes the hint field from a mine layout (BOARD-STORY-002)."""

from typing import Final

from minesweeper.board.errors import InvalidBoardConfig
from minesweeper.board.grid import Grid

type HintField = Grid

__all__: Final[tuple[str, ...]] = ("HintComputer", "HintField")

_VALID_CELLS: Final[frozenset[str]] = frozenset({"*", "."})


class HintComputer:
    """Computes the 8-neighbour hint Grid for a mine-layout Grid.

    Pure and stateless: reads only the input Grid, performs no I/O, and
    uses no random source. Mines stay ``*``; every safe cell becomes the
    count of mines among its eight neighbours, as a string.
    """

    @staticmethod
    def compute(layout: Grid) -> Grid:
        """Return the hint field for ``layout`` (BOARD-STORY-002).

        Raises:
            InvalidBoardConfig: If any cell is neither ``"*"`` nor ``"."``.
        """
        rows, cols = layout.rows, layout.cols
        for r in range(rows):
            for c in range(cols):
                value = layout.at(r, c)
                if value not in _VALID_CELLS:
                    raise InvalidBoardConfig(
                        f"invalid cell value {value!r} at ({r},{c}): "
                        'expected "*" or "."'
                    )
        cells: list[list[str]] = []
        for r in range(rows):
            row: list[str] = []
            for c in range(cols):
                if layout.at(r, c) == "*":
                    row.append("*")
                else:
                    row.append(str(HintComputer._count_neighbours(layout, r, c)))
            cells.append(row)
        return Grid(rows, cols, cells)

    @staticmethod
    def _count_neighbours(layout: Grid, row: int, col: int) -> int:
        """Count mines among the eight neighbours of ``(row, col)``."""
        count = 0
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                r, c = row + dr, col + dc
                if (
                    0 <= r < layout.rows
                    and 0 <= c < layout.cols
                    and layout.at(r, c) == "*"
                ):
                    count += 1
        return count

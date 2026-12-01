"""HintComputer: computes the hint field from a mine layout (BOARD-STORY-002)."""

from typing import Final

from minesweeper.board.grid import Grid

type HintField = Grid

__all__: Final[tuple[str, ...]] = ("HintComputer", "HintField")


class HintComputer:
    """Computes the 8-neighbour hint Grid for a mine-layout Grid.

    The full computation is specified by BOARD-BE-002.1; this module is the
    importable seam verified by BOARD-INFRA-002.1-S1 (image presence) and
    BOARD-INFRA-002.1-S2 (stdlib-only imports).
    """

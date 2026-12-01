"""BoardGenerator: produces a deterministic mine-layout Grid from an injected rng."""

import logging
import random as _random_module

from minesweeper.board.grid import Grid

_log = logging.getLogger("minesweeper")


class InvalidBoardConfig(Exception):  # noqa: N818
    """Raised when the requested board configuration violates a domain invariant."""


class BoardGenerator:
    """Generates a mine-layout :class:`Grid` from an injected ``random.Random``."""

    @staticmethod
    def generate(rows: int, cols: int, mines: int, rng: _random_module.Random) -> Grid:
        """Return a new :class:`Grid` with *mines* mines placed deterministically.

        Args:
            rows:  Number of rows (must be positive).
            cols:  Number of columns (must be positive).
            mines: Number of mines to place (0 ≤ mines ≤ rows*cols).
            rng:   Injected ``random.Random`` instance — the only source of
                   randomness; never reads from the module-level ``random``.

        Returns:
            An immutable :class:`Grid` where mine cells are ``"*"`` and
            empty cells are ``"."``.

        Raises:
            InvalidBoardConfig: If *mines* is negative or exceeds rows*cols.
        """
        if mines < 0 or mines > rows * cols:
            raise InvalidBoardConfig(
                f"invalid mine count {mines} for board {rows}x{cols}"
            )
        _log.debug("generate rows=%d, cols=%d, mines=%d", rows, cols, mines)
        all_positions = [(r, c) for r in range(rows) for c in range(cols)]
        mine_positions = set(rng.sample(all_positions, k=mines))

        cells = [
            ["*" if (r, c) in mine_positions else "." for c in range(cols)]
            for r in range(rows)
        ]
        return Grid(rows=rows, cols=cols, cells=cells)

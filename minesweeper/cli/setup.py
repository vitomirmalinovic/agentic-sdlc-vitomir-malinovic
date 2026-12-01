"""New-game setup: composes the domain core into the initial GameState.

Presentation-layer assembly per §6.2 (steps 1-3): BoardGenerator yields
the mine layout, HintComputer the hint field, GameState.initial the
state with every cell hidden and status "playing".  Pure — no I/O.
"""

import random

from minesweeper.board.generator import BoardGenerator
from minesweeper.board.hints import HintComputer
from minesweeper.game.state import GameState

__all__ = ("new_game",)


def new_game(rows: int, cols: int, mines: int, seed: int) -> GameState:
    """Return the initial GameState for the given configuration.

    Args:
        rows:  Board rows (must be positive).
        cols:  Board columns (must be positive).
        mines: Mine count (0 ≤ mines ≤ rows*cols; else InvalidBoardConfig
               propagates unchanged from BoardGenerator.generate).
        seed:  Seed for the injected random.Random — same seed, same board.

    Returns:
        The initial GameState: all cells "hidden", status "playing".

    Raises:
        ValueError: If *rows* or *cols* is not positive (rejected before
            the domain is touched, §8.3).
    """
    if rows <= 0:
        raise ValueError(f"rows must be positive, got {rows}")
    if cols <= 0:
        raise ValueError(f"cols must be positive, got {cols}")
    # Deterministic game seed (ADR-004); not used for security purposes.
    rng = random.Random(seed)  # nosec B311
    layout = BoardGenerator.generate(rows, cols, mines, rng)
    hints = HintComputer.compute(layout)
    return GameState.initial(board=layout, hints=hints)

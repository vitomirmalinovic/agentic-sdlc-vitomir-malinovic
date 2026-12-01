"""GameState: immutable game state value object (GAME-BE-001.1).

Holds the mine-layout Grid, the hint Grid, per-cell visibility, and the
game status. Behavior is added test-first by the GAME-BE-001.1 scenarios.
"""

from minesweeper.board.grid import Grid

__all__ = ["Grid", "Status", "Visibility"]

type Visibility = str
type Status = str

#: The valid per-cell visibility values (glossary §12.2, GAME-BE-001.1-S3).
VISIBILITY_VALUES: tuple[str, ...] = ("hidden", "revealed", "flagged")
#: The valid game status values (glossary §12.2, GAME-BE-001.1-S3).
STATUS_VALUES: tuple[str, ...] = ("playing", "won", "lost")

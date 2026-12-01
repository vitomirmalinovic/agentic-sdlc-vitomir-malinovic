"""GameState: immutable game state value object (GAME-BE-001.1).

Holds the mine-layout Grid, the hint Grid, per-cell visibility, and the
game status. Behavior is added test-first by the GAME-BE-001.1 scenarios.
"""

from minesweeper.board.grid import Grid

__all__ = ["GameState", "Grid", "Status", "Visibility"]

type Visibility = str
type Status = str

#: The valid per-cell visibility values (glossary §12.2, GAME-BE-001.1-S3).
VISIBILITY_VALUES: tuple[str, ...] = ("hidden", "revealed", "flagged")
#: The valid game status values (glossary §12.2, GAME-BE-001.1-S3).
STATUS_VALUES: tuple[str, ...] = ("playing", "won", "lost")


class GameState:
    """Immutable value object holding the full game state.

    Holds the mine-layout board (Grid), the hint field (Grid), per-cell
    visibility, and the game status.  All fields are frozen at construction;
    transitions return a new GameState rather than mutating this one.
    """

    def __init__(
        self,
        board: Grid,
        hints: Grid,
        visibility: tuple[tuple[str, ...], ...],
        status: str,
    ) -> None:
        if status not in STATUS_VALUES:
            raise ValueError(
                f"invalid status {status!r}; must be one of {STATUS_VALUES}"
            )
        for row in visibility:
            for v in row:
                if v not in VISIBILITY_VALUES:
                    raise ValueError(
                        f"invalid visibility {v!r}; must be one of {VISIBILITY_VALUES}"
                    )
        self._board = board
        self._hints = hints
        self._visibility: tuple[tuple[str, ...], ...] = visibility
        self._status = status

    @classmethod
    def initial(cls, board: Grid, hints: Grid) -> "GameState":
        """Construct the initial GameState: all cells hidden, status playing."""
        rows, cols = board.rows, board.cols
        visibility: tuple[tuple[str, ...], ...] = tuple(
            tuple("hidden" for _ in range(cols)) for _ in range(rows)
        )
        return cls(board=board, hints=hints, visibility=visibility, status="playing")

    # ------------------------------------------------------------------
    # Accessors
    # ------------------------------------------------------------------

    @property
    def board(self) -> Grid:
        """The mine-layout Grid."""
        return self._board

    @property
    def hints(self) -> Grid:
        """The hint-field Grid."""
        return self._hints

    @property
    def status(self) -> str:
        """The game status: 'playing', 'won', or 'lost'."""
        return self._status

    @property
    def dimensions(self) -> tuple[int, int]:
        """Return (rows, cols)."""
        return self._board.dimensions

    def visibility_at(self, row: int, col: int) -> str:
        """Return the visibility of the cell at (row, col)."""
        return self._visibility[row][col]

    # ------------------------------------------------------------------
    # Transition helper (used by GameEngine)
    # ------------------------------------------------------------------

    def with_visibility(
        self,
        visibility: tuple[tuple[str, ...], ...],
        status: str | None = None,
    ) -> "GameState":
        """Return a new GameState with updated visibility (and optionally status)."""
        return GameState(
            board=self._board,
            hints=self._hints,
            visibility=visibility,
            status=status if status is not None else self._status,
        )

    # ------------------------------------------------------------------
    # Value-object protocol
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, GameState):
            return NotImplemented
        return (
            self._board == other._board
            and self._hints == other._hints
            and self._visibility == other._visibility
            and self._status == other._status
        )

    def __hash__(self) -> int:
        return hash((self._board, self._hints, self._visibility, self._status))

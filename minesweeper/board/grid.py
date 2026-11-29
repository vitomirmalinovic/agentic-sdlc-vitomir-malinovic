"""Grid: the 2D value object used for the mine layout and the hint field."""


class Grid:
    """An immutable rows x cols grid of single-character cells.

    Cells are stored as a tuple of tuples, making the value object safe to
    share across bounded contexts without aliasing or mutation risk.
    """

    def __init__(
        self,
        rows: int,
        cols: int,
        cells: list[list[str]],
    ) -> None:
        if len(cells) != rows or any(len(r) != cols for r in cells):
            raise ValueError(
                f"Shape mismatch: expected {rows}x{cols}, "
                f"got {len(cells)} rows with lengths {[len(r) for r in cells]}"
            )
        self.rows = rows
        self.cols = cols
        # Freeze the mutable input into an immutable tuple-of-tuples.
        self.cells: tuple[tuple[str, ...], ...] = tuple(tuple(row) for row in cells)

    @property
    def dimensions(self) -> tuple[int, int]:
        """Return ``(rows, cols)``."""
        return (self.rows, self.cols)

    def at(self, row: int, col: int) -> str:
        """Return the cell value at ``(row, col)``."""
        return self.cells[row][col]

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Grid):
            return NotImplemented
        return (
            self.rows == other.rows
            and self.cols == other.cols
            and self.cells == other.cells
        )

    def __hash__(self) -> int:
        return hash((self.rows, self.cols, self.cells))

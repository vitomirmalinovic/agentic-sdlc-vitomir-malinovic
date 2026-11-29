"""Grid: the 2D value object used for the mine layout and the hint field."""


class Grid:
    """A rows x cols grid of single-character cells."""

    def __init__(self, rows: int, cols: int, cells: list[list[str]]) -> None:
        self.rows = rows
        self.cols = cols
        self.cells = cells

    @property
    def dimensions(self) -> tuple[int, int]:
        return (self.rows, self.cols)

    def at(self, row: int, col: int) -> str:
        return self.cells[row][col]

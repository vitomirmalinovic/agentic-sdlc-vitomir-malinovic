"""Tests for BOARD-BE-001.1: Grid, an immutable 2D value object."""

from minesweeper.board.grid import Grid


def test_board_be_001_1_s1_given_3x3_layout_when_grid_constructed_then_cells_readable():
    # GIVEN a 3x3 layout with mines at (0,0) and (2,2)
    cells = [["*", ".", "."], [".", ".", "."], [".", ".", "*"]]

    # WHEN the Grid is constructed
    grid = Grid(rows=3, cols=3, cells=cells)

    # THEN dimensions and cells can be read
    assert grid.rows == 3
    assert grid.cols == 3
    assert grid.dimensions == (3, 3)
    assert grid.at(0, 0) == "*"
    assert grid.at(2, 2) == "*"
    assert grid.at(1, 1) == "."

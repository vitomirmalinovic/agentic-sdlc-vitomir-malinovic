"""Tests for BOARD-BE-001.1: Grid, an immutable 2D value object."""

import pytest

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


def test_board_be_001_1_s2a_given_two_equal_grids_when_compared_then_value_equal():
    # GIVEN two Grid instances built from equal data
    cells = [["*", ".", "."], [".", ".", "."], [".", ".", "*"]]
    grid_a = Grid(3, 3, cells)
    grid_b = Grid(3, 3, cells)

    # WHEN grid_a and grid_b are compared
    # THEN they are equal by value and share the same hash
    assert grid_a == grid_b
    assert hash(grid_a) == hash(grid_b)


def test_board_be_001_1_s2b_given_grid_when_mutate_cells_then_raises_type_error():
    # GIVEN a Grid with mines at (0,0) and (2,2)
    cells = [["*", ".", "."], [".", ".", "."], [".", ".", "*"]]
    grid_a = Grid(3, 3, cells)

    # WHEN an attempt is made to mutate a cell via grid_a.cells[0][0]
    with pytest.raises(TypeError):
        grid_a.cells[0][0] = "."  # type: ignore[index]

    # THEN the original value is unchanged
    assert grid_a.at(0, 0) == "*"


def test_board_be_001_1_s3a_shape_mismatch_raises_value_error():
    # GIVEN cells where the second row has only 2 columns instead of 3
    cells = [["*", ".", "."], [".", "."]]

    # WHEN Grid(rows=3, cols=3, cells=...) is called with the mismatched data
    with pytest.raises(ValueError):
        Grid(rows=3, cols=3, cells=cells)


def test_board_be_001_1_s3b_out_of_bounds_at_raises_index_error():
    # GIVEN a valid 3x3 Grid
    cells = [["*", ".", "."], [".", ".", "."], [".", ".", "*"]]
    grid = Grid(rows=3, cols=3, cells=cells)

    # WHEN at(5, 5) is called — both row and col exceed the grid bounds
    with pytest.raises(IndexError):
        grid.at(5, 5)

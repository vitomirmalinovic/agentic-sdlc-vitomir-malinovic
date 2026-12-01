"""Tests for BOARD-BE-002.1: HintComputer — pure 8-neighbour hint computation."""

from minesweeper.board.grid import Grid
from minesweeper.board.hints import HintComputer


def test_board_be_002_1_s1_given_3x3_layout_when_computed_then_exact_hints():
    # GIVEN a 3x3 mine-layout Grid with mines at (0,0) and (2,2)
    layout = Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )

    # WHEN the hint field is computed
    hint = HintComputer.compute(layout)

    # THEN the hint Grid equals the exact expected field, cell by cell
    expected = Grid(
        rows=3,
        cols=3,
        cells=[["*", "1", "0"], ["1", "2", "1"], ["0", "1", "*"]],
    )
    assert hint == expected
    assert hint.dimensions == (3, 3)
    assert hint.at(1, 1) == "2"  # the centre counts two diagonal mines
    assert hint.at(0, 0) == "*"  # mines stay "*"
    assert hint.at(2, 2) == "*"
    assert hint.at(0, 1) == "1"
    assert hint.at(0, 2) == "0"
    assert hint.at(1, 0) == "1"
    assert hint.at(1, 2) == "1"
    assert hint.at(2, 0) == "0"
    assert hint.at(2, 1) == "1"

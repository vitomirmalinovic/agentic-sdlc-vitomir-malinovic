"""Tests for BOARD-BE-002.1: HintComputer — pure 8-neighbour hint computation."""

import ast
import builtins
import random
from pathlib import Path

import pytest

from minesweeper.board import hints
from minesweeper.board.errors import InvalidBoardConfig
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


def _make_3x3_layout() -> Grid:
    return Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )


def test_board_be_002_1_s2a_given_same_layout_when_computed_twice_then_equal_hints():
    # GIVEN the same mine-layout Grid supplied to two compute calls
    layout = _make_3x3_layout()

    # WHEN compute is called twice on the same layout
    h1 = HintComputer.compute(layout)
    h2 = HintComputer.compute(layout)

    # THEN both calls return equal hint Grids
    assert h1 == h2
    assert h1 is not h2  # a fresh value object each call, no caching side effects


def test_board_be_002_1_s2b_given_layout_when_computed_then_input_grid_unchanged():
    # GIVEN a 3x3 mine-layout Grid with mines at (0,0) and (2,2)
    layout = _make_3x3_layout()
    original = [["*", ".", "."], [".", ".", "."], [".", ".", "*"]]

    # WHEN the hint field is computed
    HintComputer.compute(layout)

    # THEN every cell of the input Grid still returns its original value
    for r in range(3):
        for c in range(3):
            assert layout.at(r, c) == original[r][c]


def test_board_be_002_1_s3a_given_eight_surrounding_mines_when_computed_then_count_8():
    # GIVEN a 3x3 layout with mines at all eight non-centre cells
    layout = Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "*"], ["*", ".", "*"], ["*", "*", "*"]],
    )

    # WHEN the hint field is computed
    hint = HintComputer.compute(layout)

    # THEN the centre counts all eight mine neighbours and mines stay "*"
    assert hint.at(1, 1) == "8"
    assert hint == Grid(
        rows=3,
        cols=3,
        cells=[["*", "*", "*"], ["*", "8", "*"], ["*", "*", "*"]],
    )


def test_board_be_002_1_s3b_given_invalid_cell_value_when_computed_then_raises():
    # GIVEN a 3x3 layout Grid containing a cell value "X"
    layout = Grid(
        rows=3,
        cols=3,
        cells=[["X", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )

    # WHEN the hint field is computed
    # THEN InvalidBoardConfig is raised and no hint Grid is returned
    with pytest.raises(InvalidBoardConfig):
        HintComputer.compute(layout)


def test_board_be_002_1_s3c_given_2x4_rectangle_when_computed_then_exact_hints():
    # GIVEN a non-square 2x4 layout (probe for row/col indexing bugs)
    layout = Grid(
        rows=2,
        cols=4,
        cells=[[".", "*", ".", "."], [".", ".", ".", "."]],
    )

    # WHEN the hint field is computed
    hint = HintComputer.compute(layout)

    # THEN the rectangular hint field is exact, every cell accounted for
    assert hint.dimensions == (2, 4)
    assert hint == Grid(
        rows=2,
        cols=4,
        cells=[["1", "*", "1", "0"], ["1", "1", "1", "0"]],
    )


def test_board_be_002_1_s2c_given_hints_module_when_scanned_then_no_bad_imports():
    # GIVEN the source of minesweeper/board/hints.py
    source = Path(hints.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)

    # WHEN its imports are scanned
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])

    # THEN no random source and no file/network I/O module is imported
    forbidden = {"random", "pathlib", "os", "json", "io", "socket", "urllib"}
    assert imported.isdisjoint(forbidden), imported & forbidden
    # and no built-in open()/file access appears in the source
    assert "open(" not in source


def test_board_be_002_1_s2d_given_runtime_when_computing_then_no_io_or_random_used(
    monkeypatch: pytest.MonkeyPatch,
):
    # GIVEN random and open are sabotaged so any use would explode
    layout = _make_3x3_layout()

    def _forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("HintComputer.compute must not use random or I/O")

    monkeypatch.setattr(random, "Random", _forbidden)
    monkeypatch.setattr(random, "randint", _forbidden)
    monkeypatch.setattr(random, "random", _forbidden)
    monkeypatch.setattr(builtins, "open", _forbidden)

    # WHEN the hint field is computed under the sabotage
    hint = HintComputer.compute(layout)

    # THEN it succeeds purely from the input Grid, with the exact hints
    assert hint.at(1, 1) == "2"
    assert hint.at(0, 0) == "*"

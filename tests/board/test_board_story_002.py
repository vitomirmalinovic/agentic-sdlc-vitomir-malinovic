"""Acceptance (e2e) tests for BOARD-STORY-002: hint field."""

import random

import pytest

from minesweeper.board.errors import InvalidBoardConfig
from minesweeper.board.generator import BoardGenerator
from minesweeper.board.grid import Grid
from minesweeper.board.hints import HintComputer


def test_board_story_002_s1_known_layout_flows_to_exact_hint_field():
    # GIVEN a 3x3 board with 2 mines generated from an injected seed
    # that places the mines at (0,0) and (2,2), matching the story layout
    # [["*",".","."], [".",".","."], [".",".","*"]]
    layout_from_generator = BoardGenerator.generate(
        rows=3, cols=3, mines=2, rng=random.Random(56)
    )
    assert layout_from_generator.at(0, 0) == "*"
    assert layout_from_generator.at(2, 2) == "*"
    assert layout_from_generator.at(1, 1) == "."

    layout = Grid(
        3,
        3,
        [["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )

    # WHEN HintComputer.compute is called on the mine layout
    hint = HintComputer.compute(layout)
    hint_from_generator = HintComputer.compute(layout_from_generator)

    # THEN the returned hint Grid has dimensions (3, 3)
    assert hint.dimensions == (3, 3)

    # THEN mines stay "*" and every safe cell shows its 8-neighbour count
    assert hint.at(0, 0) == "*"
    assert hint.at(0, 1) == "1"
    assert hint.at(0, 2) == "0"
    assert hint.at(1, 0) == "1"
    assert hint.at(1, 1) == "2"
    assert hint.at(1, 2) == "1"
    assert hint.at(2, 0) == "0"
    assert hint.at(2, 1) == "1"
    assert hint.at(2, 2) == "*"

    # THEN the full hint Grid equals the expected field
    expected = Grid(
        3,
        3,
        [["*", "1", "0"], ["1", "2", "1"], ["0", "1", "*"]],
    )
    assert hint == expected

    # THEN the pipeline is consistent: the generated layout yields the
    # same hint field as the story's hand-built layout
    assert hint_from_generator == expected


def test_board_story_002_s2a_max_count_layout_gives_eight():
    # GIVEN a 3x3 board with 8 mines generated from an injected seed that
    # places mines at all eight non-centre cells
    # [["*","*","*"], ["*",".","*"], ["*","*","*"]] (seed 8)
    layout = BoardGenerator.generate(rows=3, cols=3, mines=8, rng=random.Random(8))
    assert layout.at(1, 1) == "."
    assert sum(cell == "*" for row in layout.cells for cell in row) == 8

    # WHEN HintComputer.compute is called on the mine layout
    hint = HintComputer.compute(layout)

    # THEN the centre safe cell counts all eight mine neighbours
    assert hint.at(1, 1) == "8"
    # THEN all eight surrounding cells stay mines
    for r, c in [(0, 0), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1), (2, 2)]:
        assert hint.at(r, c) == "*"


def test_board_story_002_s2b_single_mine_cell_stays_star():
    # GIVEN a 1x1 board generated with the single cell as a mine [["*"]]
    layout = BoardGenerator.generate(rows=1, cols=1, mines=1, rng=random.Random(7))
    assert layout.dimensions == (1, 1)
    assert layout.at(0, 0) == "*"

    # WHEN HintComputer.compute is called on the mine layout
    hint = HintComputer.compute(layout)

    # THEN the hint Grid equals [["*"]]
    assert hint.dimensions == (1, 1)
    assert hint == Grid(1, 1, [["*"]])


def test_board_story_002_s2c_single_safe_cell_counts_zero():
    # GIVEN a 1x1 board generated with the single cell safe [["."]]
    # (generation with mines=0 expresses the all-safe shape directly)
    layout = BoardGenerator.generate(rows=1, cols=1, mines=0, rng=random.Random(7))
    assert layout.dimensions == (1, 1)
    assert layout.at(0, 0) == "."

    # WHEN HintComputer.compute is called on the mine layout
    hint = HintComputer.compute(layout)

    # THEN the hint Grid equals [["0"]] (no neighbours exist to count)
    assert hint.dimensions == (1, 1)
    assert hint == Grid(1, 1, [["0"]])


def test_board_story_002_s2d_all_safe_2x2_counts_zero():
    # GIVEN a 2x2 board generated with no mines
    # [[".","."], [".","."]] (mines=0)
    layout = BoardGenerator.generate(rows=2, cols=2, mines=0, rng=random.Random(7))
    assert layout.dimensions == (2, 2)
    assert all(cell == "." for row in layout.cells for cell in row)

    # WHEN HintComputer.compute is called on the mine layout
    hint = HintComputer.compute(layout)

    # THEN every safe cell counts zero neighbouring mines
    assert hint.dimensions == (2, 2)
    assert hint == Grid(2, 2, [["0", "0"], ["0", "0"]])


def test_board_story_002_s3_non_conforming_layout_raises_domain_error():
    # GIVEN a 3x3 Grid built through the public constructor whose cells
    # contain a value other than "*" or "."
    # [["X",".","."], [".",".","."], [".",".","*"]]
    layout = Grid(
        3,
        3,
        [["X", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )

    # WHEN HintComputer.compute is called on the non-conforming layout
    # THEN InvalidBoardConfig is raised and no hint Grid is returned
    with pytest.raises(InvalidBoardConfig) as excinfo:
        HintComputer.compute(layout)

    # THEN the message names the offending value and its position
    message = str(excinfo.value)
    assert "'X'" in message
    assert "(0,0)" in message

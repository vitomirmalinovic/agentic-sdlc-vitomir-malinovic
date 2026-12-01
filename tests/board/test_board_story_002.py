"""Acceptance (e2e) tests for BOARD-STORY-002: hint field."""

import random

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

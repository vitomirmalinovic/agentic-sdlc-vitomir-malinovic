"""Acceptance tests for BOARD-STORY-001: Generate a deterministic board."""

import random

from minesweeper.board.generator import BoardGenerator


def test_board_story_001_s1_same_seed_yields_correct_dimensions_and_mine_count():
    # GIVEN the BoardGenerator component and a random.Random(42) instance
    rng_a = random.Random(42)
    rng_b = random.Random(42)

    # WHEN generate is called twice with identical seeds and 3x3 / 2 mines
    grid_a = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=rng_a)
    grid_b = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=rng_b)

    # THEN both grids have dimensions (3, 3)
    assert grid_a.dimensions == (3, 3)
    assert grid_b.dimensions == (3, 3)

    # THEN each contains exactly 2 mines and 7 safe cells
    for grid in (grid_a, grid_b):
        cells = [grid.at(r, c) for r in range(3) for c in range(3)]
        assert cells.count("*") == 2
        assert cells.count(".") == 7

    # THEN the two grids are equal (same seed → same layout)
    assert grid_a == grid_b

    # THEN reseeding the module-level random between calls does not change the result
    random.seed(99999)
    grid_c = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=random.Random(42))
    assert grid_a == grid_c


def test_board_story_001_s2_boundary_mine_counts_are_valid():
    # GIVEN the BoardGenerator component and a random.Random instance

    # WHEN generate is called with mines=0 on a 1x1 board
    grid_zero = BoardGenerator.generate(rows=1, cols=1, mines=0, rng=random.Random(7))

    # THEN the grid has dimensions (1,1), 0 mines, and 1 safe cell
    assert grid_zero.dimensions == (1, 1)
    assert grid_zero.at(0, 0) == "."

    # WHEN generate is called with mines == rows*cols (9) on a 3x3 board
    grid_full = BoardGenerator.generate(rows=3, cols=3, mines=9, rng=random.Random(1))

    # THEN the grid has dimensions (3,3) and exactly 9 mines, 0 safe cells
    assert grid_full.dimensions == (3, 3)
    cells = [grid_full.at(r, c) for r in range(3) for c in range(3)]
    assert cells.count("*") == 9
    assert cells.count(".") == 0


def test_board_story_001_s3_invalid_configuration_raises_domain_exception():
    import pytest

    from minesweeper.board.generator import InvalidBoardConfig

    # GIVEN the BoardGenerator component and a random.Random instance
    # WHEN generate is called with mines > rows*cols (10 > 9)
    with pytest.raises(InvalidBoardConfig):
        BoardGenerator.generate(rows=3, cols=3, mines=10, rng=random.Random(1))

    # THEN InvalidBoardConfig is raised and no Grid is returned

    # WHEN generate is called with rows=0 (zero rows)
    with pytest.raises(InvalidBoardConfig):
        BoardGenerator.generate(rows=0, cols=3, mines=2, rng=random.Random(1))

    # THEN InvalidBoardConfig is raised

    # WHEN generate is called with mines=-1 (negative mine count)
    with pytest.raises(InvalidBoardConfig):
        BoardGenerator.generate(rows=3, cols=3, mines=-1, rng=random.Random(1))

    # THEN InvalidBoardConfig is raised

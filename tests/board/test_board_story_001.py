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

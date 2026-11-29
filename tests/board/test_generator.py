"""Tests for BOARD-BE-001.2: BoardGenerator.generate()."""

import random

from minesweeper.board.generator import BoardGenerator


def test_board_be_001_2_s1a_same_seed_returns_equal_grids():
    # GIVEN two generators seeded identically with random.Random(42)
    rng_a = random.Random(42)
    rng_b = random.Random(42)

    # WHEN generate is called with identical arguments on each
    g1 = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=rng_a)
    g2 = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=rng_b)

    # THEN both grids are equal by value
    assert g1 == g2


def test_board_be_001_2_s1b_generated_grid_has_correct_shape_and_mine_count():
    # GIVEN a seeded generator
    rng = random.Random(42)

    # WHEN a 3x3 grid with 2 mines is generated
    g = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=rng)

    # THEN dimensions are correct and exactly 2 mines and 7 empty cells exist
    assert g.dimensions == (3, 3)
    all_cells = [g.at(r, c) for r in range(3) for c in range(3)]
    assert all_cells.count("*") == 2
    assert all_cells.count(".") == 7


def test_board_be_001_2_s1c_module_level_random_reseed_does_not_affect_result():
    # GIVEN a grid generated from an injected rng
    rng = random.Random(42)
    g1 = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=rng)

    # WHEN the module-level random is reseeded between calls
    random.seed(99999)

    # THEN a second identical injected rng still produces the same grid
    rng2 = random.Random(42)
    g2 = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=rng2)
    assert g1 == g2

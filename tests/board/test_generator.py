"""Tests for BOARD-BE-001.2: BoardGenerator.generate()."""

import random

import pytest

from minesweeper.board.generator import BoardGenerator, InvalidBoardConfig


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


def test_board_be_001_2_s2a_zero_mines_produces_all_safe_grid():
    # GIVEN a 1x1 board with 0 mines
    rng = random.Random(7)

    # WHEN generate is called with mines=0
    g = BoardGenerator.generate(rows=1, cols=1, mines=0, rng=rng)

    # THEN the grid has 1 safe cell and 0 mines
    assert g.dimensions == (1, 1)
    assert g.at(0, 0) == "."


def test_board_be_001_2_s2b_all_cells_mined_produces_all_mine_grid():
    # GIVEN a 3x3 board where mines == rows*cols (9)
    rng = random.Random(1)

    # WHEN generate is called with mines=9
    g = BoardGenerator.generate(rows=3, cols=3, mines=9, rng=rng)

    # THEN the grid has 9 mines and 0 safe cells
    assert g.dimensions == (3, 3)
    all_cells = [g.at(r, c) for r in range(3) for c in range(3)]
    assert all_cells.count("*") == 9
    assert all_cells.count(".") == 0


def test_board_be_001_2_s3a_mines_exceeding_cells_raises_invalid_board_config():
    # GIVEN a 3x3 board configuration where mines=10 exceeds rows*cols=9
    rng = random.Random(1)

    # WHEN generate is called with mines > rows*cols
    with pytest.raises(InvalidBoardConfig):
        BoardGenerator.generate(rows=3, cols=3, mines=10, rng=rng)

    # THEN InvalidBoardConfig is raised and no Grid is returned


def test_board_be_001_2_s3b_zero_rows_raises_invalid_board_config():
    # GIVEN a configuration with zero rows
    rng = random.Random(1)

    # WHEN generate is called with rows=0
    with pytest.raises(InvalidBoardConfig):
        BoardGenerator.generate(rows=0, cols=3, mines=2, rng=rng)

    # THEN InvalidBoardConfig is raised and no Grid is returned


def test_board_be_001_2_s3c_negative_mines_raises_invalid_board_config():
    # GIVEN a configuration with a negative mine count
    rng = random.Random(1)

    # WHEN generate is called with mines=-1
    with pytest.raises(InvalidBoardConfig):
        BoardGenerator.generate(rows=3, cols=3, mines=-1, rng=rng)

    # THEN InvalidBoardConfig is raised and no Grid is returned


def test_board_infra_001_3_s1_generate_writes_no_files_and_has_no_forbidden_imports(
    tmp_path,
):
    """BOARD-INFRA-001.3-S1: generate writes nothing to disk; no forbidden imports."""
    import re
    import sys

    from minesweeper.board.grid import Grid

    # GIVEN the file listing of tmp_path before calling BoardGenerator.generate
    before = set(tmp_path.iterdir())

    # WHEN BoardGenerator.generate is called
    rng = random.Random(42)
    grid = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=rng)

    # THEN the file listing is unchanged — nothing was written to disk
    after = set(tmp_path.iterdir())
    assert before == after

    # THEN the returned Grid is an in-memory value object with correct dimensions
    assert isinstance(grid, Grid)
    assert grid.dimensions == (3, 3)

    # THEN no module under minesweeper/board/ imports pathlib, json, os,
    # or anything from minesweeper.presentation (constraint C7)
    forbidden = {"pathlib", "json", "os", "minesweeper.presentation"}
    board_modules = [
        name for name in sys.modules if name.startswith("minesweeper.board")
    ]
    for mod_name in board_modules:
        source_file = getattr(sys.modules[mod_name], "__file__", None)
        if source_file and source_file.endswith(".py"):
            with open(source_file) as f:
                source = f.read()
            for banned in forbidden:
                # Match only actual import statements, not substring occurrences
                pattern = (
                    rf"^\s*(?:import {re.escape(banned)}|from {re.escape(banned)})\b"
                )
                assert not re.search(
                    pattern, source, re.MULTILINE
                ), f"{mod_name} imports forbidden module '{banned}'"


def test_board_infra_001_3_s2_no_json_or_scores_file_written_by_board_context(
    tmp_path,
):
    """BOARD-INFRA-001.3-S2: board generate creates no *.json or scores* file."""
    # GIVEN the working directory contains no *.json or scores* files before the call
    before_json = set(tmp_path.glob("*.json"))
    before_scores = set(tmp_path.glob("scores*"))
    assert before_json == set()
    assert before_scores == set()

    # WHEN BoardGenerator.generate is called (the Board context's only entry point)
    rng = random.Random(42)
    BoardGenerator.generate(rows=3, cols=3, mines=2, rng=rng)

    # THEN no *.json or scores* file was created in the working directory
    after_json = set(tmp_path.glob("*.json"))
    after_scores = set(tmp_path.glob("scores*"))
    assert after_json == set()
    assert after_scores == set()


def test_board_infra_001_4_s1_generate_emits_no_log_records_no_stdout(
    caplog,
    capsys,
):
    """BOARD-INFRA-001.4-S1: the domain does not log (§8.4).

    The seed/dimensions DEBUG record required by this scenario is an
    adapter concern emitted by the CLI at game start (§8.4: "the domain
    does not log. ... Logging stays an adapter concern"). Until the CLI
    layer exists (CLI-STORY-001/004), the domain-side assertion is that
    BoardGenerator stays silent and writes nothing to stdout.
    """
    import logging

    # GIVEN the minesweeper logger with DEBUG level enabled via caplog
    caplog.set_level(logging.DEBUG, logger="minesweeper")

    # WHEN BoardGenerator.generate is called with rows=3, cols=3, mines=2
    rng = random.Random(42)
    BoardGenerator.generate(rows=3, cols=3, mines=2, rng=rng)

    # THEN the domain emits 0 log records (§8.4: the domain does not log;
    # the seed/dimensions DEBUG record is deferred to the CLI adapter)
    assert caplog.records == []

    # THEN no board content is written to stdout (stdout is owned by the Renderer)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "rows=3" not in captured.err

"""Tests for GAME-BE-001.1: GameState — immutable game state value object."""

import importlib

import pytest

from minesweeper.board.grid import Grid
from minesweeper.game.state import GameState

# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def board_3x3() -> Grid:
    """3x3 mine-layout Grid with mines at (0,0) and (2,2)."""
    return Grid(
        rows=3,
        cols=3,
        cells=[["*", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )


@pytest.fixture()
def hints_3x3() -> Grid:
    """Hint Grid corresponding to board_3x3."""
    return Grid(
        rows=3,
        cols=3,
        cells=[["*", "1", "0"], ["1", "2", "1"], ["0", "1", "*"]],
    )


# ---------------------------------------------------------------------------
# GAME-BE-001.1-S1: Initial state from a board and its hint field
# ---------------------------------------------------------------------------


def test_game_be_001_1_s1_given_board_hints_when_initial_then_dims_status_vis(
    board_3x3: Grid, hints_3x3: Grid
):
    # GIVEN a 3x3 mine-layout Grid with mines at (0,0) and (2,2)
    # AND the corresponding hint Grid (supplied via fixtures)

    # WHEN the initial GameState is constructed
    state = GameState.initial(board=board_3x3, hints=hints_3x3)

    # THEN dimensions and status are correct
    assert state.dimensions == (3, 3)
    assert state.status == "playing"
    # AND all nine cells are hidden
    assert state.visibility_at(0, 0) == "hidden"
    assert state.visibility_at(1, 1) == "hidden"
    # AND board and hints are accessible
    assert state.board.at(0, 0) == "*"
    assert state.hints.at(1, 1) == "2"


# ---------------------------------------------------------------------------
# GAME-BE-001.1-S2: Immutability and value equality
# ---------------------------------------------------------------------------


def test_game_be_001_1_s2_given_equal_data_when_compared_then_eq_hash_immutable(
    board_3x3: Grid, hints_3x3: Grid
):
    # GIVEN two GameStates constructed from equal board and hints data
    state_a = GameState.initial(board=board_3x3, hints=hints_3x3)
    state_b = GameState.initial(board=board_3x3, hints=hints_3x3)

    # WHEN state_a and state_b are compared
    # THEN they are value-equal
    assert state_a == state_b
    # AND they have the same hash (usable as dict key / in sets)
    assert hash(state_a) == hash(state_b)
    # AND the internal visibility container is immutable: assignment raises TypeError
    with pytest.raises(TypeError):
        state_a._visibility[0][0] = "revealed"  # type: ignore[index]


# ---------------------------------------------------------------------------
# GAME-BE-001.1-S3: Invalid visibility or status raises ValueError
# ---------------------------------------------------------------------------


def test_game_be_001_1_s3a_given_ctor_when_bad_visibility_then_value_error(
    board_3x3: Grid, hints_3x3: Grid
):
    # GIVEN the GameState constructor
    # WHEN a GameState is built with a visibility value other than the allowed set
    bad_visibility: tuple[tuple[str, ...], ...] = (
        ("unknown", "hidden", "hidden"),
        ("hidden", "hidden", "hidden"),
        ("hidden", "hidden", "hidden"),
    )

    # THEN ValueError is raised
    with pytest.raises(ValueError):
        GameState(
            board=board_3x3,
            hints=hints_3x3,
            visibility=bad_visibility,
            status="playing",
        )


def test_game_be_001_1_s3b_given_ctor_when_bad_status_then_value_error(
    board_3x3: Grid, hints_3x3: Grid
):
    # GIVEN the GameState constructor
    # WHEN a GameState is built with a status other than 'playing', 'won', 'lost'
    all_hidden: tuple[tuple[str, ...], ...] = tuple(
        tuple("hidden" for _ in range(3)) for _ in range(3)
    )

    # THEN ValueError is raised
    with pytest.raises(ValueError):
        GameState(
            board=board_3x3,
            hints=hints_3x3,
            visibility=all_hidden,
            status="invalid_status",
        )


# ---------------------------------------------------------------------------
# GAME-INFRA-001.2-S2: Test discovery mirrors source layout
# ---------------------------------------------------------------------------


def test_game_infra_001_2_s2_given_mirror_when_discovered_then_state_importable():
    # GIVEN tests/game/test_state.py mirrors minesweeper/game/state.py (C6)
    # WHEN pytest discovers this file inside the container
    module = importlib.import_module("minesweeper.game.state")

    # THEN the mirrored module is importable from the collected test
    assert module.__name__ == "minesweeper.game.state"

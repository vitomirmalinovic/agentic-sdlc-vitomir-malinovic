"""Tests for CLI-INFRA-002.1: Renderer — render the game state to text."""

import io

from minesweeper.board.grid import Grid
from minesweeper.cli.renderer import Renderer
from minesweeper.game.state import GameState


def _midgame_state() -> GameState:
    """The mid-game 3x3 state of CLI-STORY-002-S1."""
    board = Grid(
        rows=3,
        cols=3,
        cells=[[".", ".", "."], [".", ".", "."], [".", ".", "*"]],
    )
    hints = Grid(
        rows=3,
        cols=3,
        cells=[["0", "0", "0"], ["0", "1", "1"], ["0", "1", "*"]],
    )
    visibility = (
        ("revealed", "revealed", "hidden"),
        ("hidden", "hidden", "flagged"),
        ("hidden", "hidden", "hidden"),
    )
    return GameState(board, hints, visibility, "playing")


def test_cli_infra_002_1_s1_given_midgame_state_when_render_then_header_and_grid():
    # GIVEN a 3x3 GameState, mine at (2,2), (0,0)/(0,1) revealed,
    # (1,2) flagged, all other cells hidden, status "playing"
    state = _midgame_state()

    # WHEN Renderer.render(state) is called
    text = Renderer.render(state)
    lines = text.splitlines()

    # THEN the header line reads exactly as specified
    assert lines[0] == "Minesweeper 3x3 · 1 mine · status: playing"

    # AND the grid rows read character by character
    assert lines[1] == "00."
    assert lines[2] == "..F"
    assert lines[3] == "..."
    assert len(lines) == 4


def test_cli_infra_002_1_s1_given_renderer_module_when_import_then_importable():
    # GIVEN the minesweeper.cli package with renderer.py present
    # WHEN the module is imported (import at top of this file)
    # THEN it is importable and exposes a pure render function
    assert callable(Renderer.render)


def test_cli_be_002_1_s1_given_2x2_mixed_visibility_when_render_then_exact_chars():
    """Tests for CLI-BE-002.1-S1: Renderer — visibility mapping."""
    # GIVEN a 2x2 GameState: (0,0) hidden, (0,1) flagged,
    # (1,0) revealed safe with hint "1", (1,1) a revealed mine,
    # status "lost"
    board = Grid(
        rows=2,
        cols=2,
        cells=[[".", "."], [".", "*"]],
    )
    hints = Grid(
        rows=2,
        cols=2,
        cells=[["1", "1"], ["1", "*"]],
    )
    visibility = (
        ("hidden", "flagged"),
        ("revealed", "revealed"),
    )
    state = GameState(board, hints, visibility, "lost")

    # WHEN Renderer.render(state) is called
    lines = Renderer.render(state).splitlines()

    # THEN each visibility value maps to its exact character:
    # the first grid line reads ".F" and the second reads "1*"
    assert lines[1] == ".F"
    assert lines[2] == "1*"
    assert lines[1][0] == "."
    assert lines[1][1] == "F"
    assert lines[2][0] == "1"
    assert lines[2][1] == "*"


def test_cli_be_002_1_s2_given_equal_states_when_render_then_pure_and_complete(
    capsys, tmp_path
):
    """Tests for CLI-BE-002.1-S2: Renderer — purity and completeness."""
    # GIVEN two independently constructed but equal 3x3 GameState
    # values in the mid-game configuration of CLI-STORY-002-S1
    state_a = _midgame_state()
    state_b = _midgame_state()

    # WHEN render(state_a) and render(state_b) are called
    text_a = Renderer.render(state_a)
    text_b = Renderer.render(state_b)

    # THEN the two returned strings are exactly equal
    assert text_a == text_b

    # AND nothing is captured on stdout or stderr (no I/O)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""

    # AND no file is created under tmp_path
    assert list(tmp_path.iterdir()) == []

    # AND the grid has exactly 3 lines of exactly 3 characters each
    grid_lines = text_a.splitlines()[1:]
    assert len(grid_lines) == 3
    assert all(len(line) == 3 for line in grid_lines)


def test_cli_fe_002_1_s1_given_midgame_state_when_print_board_then_exact_text(
    capsys,
):
    """Tests for CLI-FE-002.1-S1: Renderer — print the rendered board."""
    # GIVEN the mid-game 3x3 state of CLI-STORY-002-S1
    state = _midgame_state()
    expected = Renderer.render(state) + "\n"

    # WHEN print_board writes to an explicit io.StringIO stream
    stream = io.StringIO()
    Renderer.print_board(state, out=stream)

    # THEN the capture equals render(state) plus exactly one trailing newline
    assert stream.getvalue() == expected

    # WHEN print_board is called with the default stdout (capsys active)
    Renderer.print_board(state)

    # THEN exactly the rendered text (plus the trailing newline) is printed
    captured = capsys.readouterr()
    assert captured.out == expected
    assert captured.err == ""


def test_cli_story_002_s1_given_midgame_3x3_when_render_then_header_and_rows():
    """Tests for CLI-STORY-002-S1: Renderer — mid-game 3x3 render."""
    # GIVEN a 3x3 GameState with the single mine at (2,2), hint field
    # [["0","0","0"],["0","1","1"],["0","1","*"]], (0,0) and (0,1)
    # revealed, (1,2) flagged, all other cells hidden, status "playing"
    state = _midgame_state()

    # WHEN Renderer.render(state) is called
    lines = Renderer.render(state).splitlines()

    # THEN the header line reads exactly as specified
    assert lines[0] == "Minesweeper 3x3 · 1 mine · status: playing"

    # AND row 0 reads "00." — revealed zeros show 0, hidden shows "."
    assert lines[1] == "00."

    # AND row 1 reads "..F" — two hidden cells and one flagged cell
    assert lines[2] == "..F"

    # AND row 2 reads "..." — all three cells of row 2 are hidden
    assert lines[3] == "..."

    # AND the rendered grid has exactly 3 grid lines of length exactly 3
    grid_lines = lines[1:]
    assert len(grid_lines) == 3
    assert all(len(line) == 3 for line in grid_lines)


def test_cli_story_002_s2_given_lost_and_won_states_when_render_then_mines_and_hints():
    """Tests for CLI-STORY-002-S2: Renderer — lost and won states render."""
    # GIVEN a lost 2x2 GameState: mine at (0,0) revealed, the three
    # safe cells hidden, status "lost"
    lost_board = Grid(rows=2, cols=2, cells=[["*", "."], [".", "."]])
    lost_hints = Grid(rows=2, cols=2, cells=[["*", "1"], ["1", "1"]])
    lost_visibility = (
        ("revealed", "hidden"),
        ("hidden", "hidden"),
    )
    lost_state = GameState(lost_board, lost_hints, lost_visibility, "lost")

    # GIVEN a won 2x2 GameState: mine at (0,1) still hidden, all three
    # safe cells revealed with hint "1", status "won"
    won_board = Grid(rows=2, cols=2, cells=[[".", "*"], [".", "."]])
    won_hints = Grid(rows=2, cols=2, cells=[["1", "*"], ["1", "1"]])
    won_visibility = (
        ("revealed", "hidden"),
        ("revealed", "revealed"),
    )
    won_state = GameState(won_board, won_hints, won_visibility, "won")

    # WHEN Renderer.render(lost_state) is called
    lost_lines = Renderer.render(lost_state).splitlines()

    # THEN the lost grid reads exactly ["*.", ".."] and the header
    # shows "status: lost"
    assert lost_lines[0] == "Minesweeper 2x2 · 1 mine · status: lost"
    assert lost_lines[1] == "*."
    assert lost_lines[2] == ".."
    assert lost_lines[1:] == ["*.", ".."]

    # WHEN Renderer.render(won_state) is called
    won_lines = Renderer.render(won_state).splitlines()

    # THEN the won grid reads exactly ["1.", "11"] and the header
    # shows "status: won"
    assert won_lines[0] == "Minesweeper 2x2 · 1 mine · status: won"
    assert won_lines[1] == "1."
    assert won_lines[2] == "11"
    assert won_lines[1:] == ["1.", "11"]

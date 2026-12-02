# CLI-STORY-003: Parse player commands into game actions

**Priority**: SUPPORTING
**Architecture References**:
- [01 §1.2 Requirements Overview — F3, F5](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [01 §1.3 Quality Goals — Q5 Robustness (bad input never crashes)](../../architecture/01-introduction-and-goals.md#13-quality-goals-top-priorities)
- [05 §5.4 Presentation context](../../architecture/05-building-block-view.md#presentation-context)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [06 §6.3 Scenario 2 — the player types a reveal command, CommandParser turns the text into Reveal(row, col)](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [06 §6.6 Other Runtime Flows — flag command → CommandParser → Flag(row, col)](../../architecture/06-runtime-view.md#66-other-runtime-flows-text-only)
- [08 §8.2 Error Handling — CLI translates bad input, never crashes](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [08 §8.3 Input Validation — defense in depth (parser validates shape, domain validates bounds)](../../architecture/08-cross-cutting-concepts.md#83-input-validation)
- [09 ADR-002 Hexagonal Architecture (CommandParser is the driving adapter's translator)](../../architecture/09-architecture-decisions.md#adr-002-hexagonal-architecture-ports-and-adapters)
- [10 §10.2 Q5 — Robustness (Q5.1 bad input never crashes)](../../architecture/10-quality-requirements.md#q5--robustness)
- [12 §12.1 Domain Terms — Reveal, Flag, Action](../../architecture/12-glossary.md#121-domain-terms-the-game)
- [12 §12.2 Code/Model Terms — CommandParser, Action](../../architecture/12-glossary.md#122-codemodel-terms)

## Original Story

AS A Player
I WANT to type simple commands (reveal/flag with row and column)
SO THAT my intent becomes a game action the engine can apply

`CommandParser` (new module `minesweeper/cli/parser.py`) is a pure text → Action translator:
it reads one stdin line and returns either an `Action` value or a `CommandParseError` (a value
carrying a message, not a raised exception). It knows nothing about boards, bounds, or game
state — bounds checking is the domain's job (§8.3, defense in depth). `Reveal(row, col)` lives
in `minesweeper/game/engine.py`; the `Flag(row, col)` action record is added alongside it, per
the ubiquitous language (Action = `Reveal` | `Flag`, §12.2). Invalid input never crashes the
loop (Q5.1): unknown verbs, non-integer, or wrong-arity input yield a `CommandParseError` with
a clear message.

### SCENARIO 1: A reveal command becomes a Reveal action

**Scenario ID**: CLI-STORY-003-S1

**GIVEN**
* `CommandParser.parse` is available with no board, no `GameState`, and no RNG

**WHEN**
* `CommandParser.parse("reveal 1 1")` is called, then `CommandParser.parse("r 1 1")` (alias), then `CommandParser.parse("reveal 0 0")`

**THEN**
* `"reveal 1 1"` returns exactly `Reveal(1, 1)` (row and column are zero-based)
* `"r 1 1"` returns exactly `Reveal(1, 1)` (same action as the full verb)
* `"reveal 0 0"` returns exactly `Reveal(0, 0)`
* No exception is raised and no state is read or written

### SCENARIO 2: A flag command becomes a Flag action; malformed input yields CommandParseError

**Scenario ID**: CLI-STORY-003-S2

**GIVEN**
* `CommandParser.parse` is available and `Flag(row, col)` is defined in `minesweeper/game/engine.py` alongside `Reveal`

**WHEN**
* `CommandParser.parse("flag 2 3")` is called, then `CommandParser.parse("f 2 3")` (alias)

**THEN**
* `"flag 2 3"` returns exactly `Flag(2, 3)`
* `"f 2 3"` returns exactly `Flag(2, 3)`

**WHEN**
* `CommandParser.parse("move 1 1")` (unknown verb), `CommandParser.parse("reveal a b")` (non-integer arguments), and `CommandParser.parse("reveal 1")` (wrong arity) are called

**THEN**
* Each call returns a `CommandParseError` value — no exception escapes `parse` (Q5.1, §8.2)
* The error for `"move 1 1"` carries the message `unknown command: 'move'`
* The error for `"reveal a b"` carries a message naming the offending token `a`
* The error for `"reveal 1"` carries a message stating the expected arity (two integer arguments)

---

## CLI-BE-003.1: CommandParser.parse — command grammar

**Parent**: CLI-STORY-003
**Component**: CommandParser (`cli/parser.py`)
**Architecture References**:
- [01 §1.2 Requirements Overview — F3, F5](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.4 Presentation context](../../architecture/05-building-block-view.md#presentation-context)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [06 §6.3 Scenario 2 — text into Reveal(row, col)](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [08 §8.3 Input Validation — parser validates shape, domain validates bounds](../../architecture/08-cross-cutting-concepts.md#83-input-validation)
- [09 ADR-002 Hexagonal Architecture (adapters depend on the core, never the reverse)](../../architecture/09-architecture-decisions.md#adr-002-hexagonal-architecture-ports-and-adapters)
- [10 §10.2 Q5 — Robustness (Q5.1 bad input never crashes)](../../architecture/10-quality-requirements.md#q5--robustness)
- [12 §12.2 Code/Model Terms — CommandParser, Action](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT `CommandParser.parse(line)` to accept the exact grammar `verb row col` (verb `reveal|r|flag|f`, two integers) tolerantly, and to reject every other shape with a `CommandParseError`
SO THAT the parser is a pure, deterministic, table-driven function that never raises on player input

### SCENARIO 1: Full reveal grammar — whitespace-tolerant, case-insensitive verb

**Scenario ID**: CLI-BE-003.1-S1

**GIVEN**
* `CommandParser.parse` is imported from `minesweeper.cli.parser` (it imports only `minesweeper.game.engine` and the standard library — no board, no state, no I/O)

**WHEN**
* `CommandParser.parse("REVEAL 1 2")`, `CommandParser.parse("  r   0   0  ")`, and `CommandParser.parse("reveal  3  4")` are called

**THEN**
* `"REVEAL 1 2"` returns exactly `Reveal(1, 2)` (the verb is case-insensitive)
* `"  r   0   0  "` returns exactly `Reveal(0, 0)` (leading/trailing whitespace is stripped and extra spaces between tokens are tolerated)
* `"reveal  3  4"` returns exactly `Reveal(3, 4)`
* All three calls return in constant time with no exception raised

### SCENARIO 2: Flag grammar and rejections — negative, non-integer, empty, and arity errors

**Scenario ID**: CLI-BE-003.1-S2

**GIVEN**
* `Flag(row, col)` is defined in `minesweeper/game/engine.py` alongside `Reveal`

**WHEN**
* `CommandParser.parse("flag 2 3")` and `CommandParser.parse("f 2 3")` are called

**THEN**
* `"flag 2 3"` returns exactly `Flag(2, 3)` and `"f 2 3"` returns exactly `Flag(2, 3)` (same action for alias)

**WHEN**
* `CommandParser.parse("reveal -1 2")`, `CommandParser.parse("reveal a 2")`, `CommandParser.parse("")`, and `CommandParser.parse("   ")` are called

**THEN**
* `"reveal -1 2"` is REJECTED (chosen for safety): the parser only accepts non-negative integers, returning a `CommandParseError` whose message names the offending token `-1`
* `"reveal a 2"` returns a `CommandParseError` whose message names the offending token `a`
* `""` and `"   "` (empty/blank line) each return a `CommandParseError` (message: `empty command`)
* No call raises an exception; every rejection is a returned `CommandParseError` value (bounds remain the domain's job, §8.3)

---

## CLI-FE-003.1: Front-end — feed stdin lines to the parser

**Parent**: CLI-STORY-003
**Component**: GameLoop (stdin feed), CommandParser
**Architecture References**:
- [05 §5.4 Presentation context — GameLoop, CommandParser](../../architecture/05-building-block-view.md#presentation-context)
- [06 §6.3 Scenario 2 — the player types a reveal command](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [06 §6.6 Other Runtime Flows — flag command](../../architecture/06-runtime-view.md#66-other-runtime-flows-text-only)
- [08 §8.2 Error Handling — bad input never crashes the loop](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [10 §10.2 Q5 — Robustness (Q5.1)](../../architecture/10-quality-requirements.md#q5--robustness)

AS A Player
I WANT every line I type on stdin to be fed through `CommandParser.parse` one by one, with a bad line reported instead of crashing
SO THAT I can keep playing after a typo and the loop ends cleanly at EOF

### SCENARIO 1: Three stdin lines — valid reveal, valid flag, junk — parsed in order, EOF stops the loop

**Scenario ID**: CLI-FE-003.1-S1

**GIVEN**
* A fake stdin (`io.StringIO`) containing exactly the three lines `"r 0 0"`, `"flag 1 1"`, `"junk"` followed by EOF
* A parse loop that reads one line at a time and calls `CommandParser.parse(line.strip())` until `readline()` returns `""` (EOF)

**WHEN**
* The loop drains the fake stdin

**THEN**
* The results, in order, are exactly `[Reveal(0, 0), Flag(1, 1), CommandParseError(...)]` — the first two are `Action` values, the third is a `CommandParseError` carrying the message `unknown command: 'junk'`
* No exception propagates out of the loop (the junk line is reported, not fatal)
* The loop terminates after the third line because `readline()` returns `""` (EOF), not because of an error
* Nothing is written to stdout by the parser itself

---

## CLI-INFRA-003.1: Docker build — parser module and its tests are present in the image

**Parent**: CLI-STORY-003
**Architecture References**:
- [02 §2.1 Technical Constraints — T1 Python 3.12, T2 stdlib only, T3 pytest test-only](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-001 Technology Stack](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)

AS A Developer
I WANT `docker build -t kata-tests .` to succeed with the new CLI package `minesweeper/cli/` (including `parser.py`) and its mirrored test file present in the image
SO THAT the Docker image is a reproducible, self-contained test environment for the parser

### SCENARIO 1: Docker build succeeds and parser files are present in the image

**Scenario ID**: CLI-INFRA-003.1-S1

**GIVEN**
* The repo root contains a `Dockerfile` based on `python:3.12-slim`
* `requirements.txt` lists exactly one package: `pytest` (pinned, test-time only)
* `minesweeper/cli/__init__.py` and `minesweeper/cli/parser.py` exist (the CommandParser)
* `minesweeper/game/engine.py` contains `Flag` alongside `Reveal`
* `tests/cli/test_parser.py` exists and mirrors `minesweeper/cli/parser.py` (convention C6)

**WHEN**
* `docker build -t kata-tests .` is run from the repo root

**THEN**
* The build exits with code `0`
* `minesweeper/cli/parser.py` is present inside the image at the expected path
* `tests/cli/test_parser.py` is present inside the image (convention C6)
* No third-party runtime package beyond `pytest` is installed (the parser uses only `minesweeper.game.engine` and the standard library)

---

## CLI-INFRA-003.2–003.4: N/A — covered by GAME-STORY-001 INFRA stories (same Docker image, no new files beyond parser.py, no new logging)

**Parent**: CLI-STORY-003
**Architecture References**:
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)

These scenarios are covered by the already-implemented GAME-STORY-001 INFRA scenarios (GAME-INFRA-001.2, GAME-INFRA-001.3, GAME-INFRA-001.4): the `kata-tests` Docker image and its test wiring (`docker build -t kata-tests .`, `docker run --rm kata-tests` running `python -m pytest tests/`, the pre-commit `docker-test` hook and the GitHub Actions workflow) already exist, and the parser's new tests are discovered automatically by the existing `tests/` collection. CLI-STORY-003 adds only one new source file (`minesweeper/cli/parser.py`) and one mirrored test file (`tests/cli/test_parser.py`), both already covered by CLI-INFRA-003.1 above. The parser holds no data store (it is a pure text → Action function with in-memory values only, and the GameLoop command cycle itself belongs to CLI-STORY-004) and no logging (the domain stays silent per chapter 8.4; parse errors are returned as `CommandParseError` values and reported by the GameLoop of CLI-STORY-004, not logged by the parser), so no new INFRA work beyond CLI-INFRA-003.1 is required for CLI-STORY-003.

---

# CLI-STORY-002: Render the game state to the terminal

**Priority**: SUPPORTING
**Architecture References**:
- [01 §1.2 Requirements Overview — F1–F7 terminal surface](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.4 Presentation context](../../architecture/05-building-block-view.md#presentation-context)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [06 §6.3 Scenario 2 — the updated state is rendered after a reveal](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [06 §6.4 Scenario 3 — the mine is shown when the game is lost](../../architecture/06-runtime-view.md#64-scenario-3--reveal-a-mine--lose)
- [06 §6.5 Scenario 4 — the full board is shown when the game is won](../../architecture/06-runtime-view.md#65-scenario-4--win-and-persist-best-time)
- [09 ADR-007 Plain-Text Terminal Rendering (No curses)](../../architecture/09-architecture-decisions.md#adr-007-plain-text-terminal-rendering-no-curses)
- [12 §12.2 Code/Model Terms — Renderer, GameState](../../architecture/12-glossary.md#122-codemodel-terms)

## Original Story

AS A Player
I WANT to see the current board and status as text in my terminal
SO THAT I can decide my next move

`Renderer` (new module `minesweeper/cli/renderer.py`) is a pure `GameState` → text function:
`render(state)` returns a string (or list of lines) and never prints. It reads only the
`GameState` — board, hints, per-cell visibility, status — and maps each cell to one
character: hidden `.`, flagged `F`, revealed safe cell its hint digit, revealed mine `*`.
It may prepend one header line in the style `Minesweeper 3x3 · 2 mines · status: playing`
(dimensions, mine count, status). No curses, no ANSI escapes (ADR-007).

### SCENARIO 1: Mid-game 3x3 state renders as three text rows plus a header

**Scenario ID**: CLI-STORY-002-S1

**GIVEN**
* A 3x3 `GameState` with the single mine at `(2, 2)`, hint field `[["0","0","0"],["0","1","1"],["0","1","*"]]`, 1 mine in total
* Visibility: `(0, 0)` and `(0, 1)` revealed (via cascade), `(1, 2)` flagged, every other cell hidden
* Status `"playing"`

**WHEN**
* `Renderer.render(state)` is called

**THEN**
* The output contains a header line reading exactly `Minesweeper 3x3 · 1 mine · status: playing`
* The grid rows read, character by character:
  * Row 0: `"00."` — `(0, 0)` and `(0, 1)` are revealed zero-hint cells and show the digit `0`; `(0, 2)` is hidden and shows `.`
  * Row 1: `"..F"` — `(1, 0)` and `(1, 1)` are hidden and show `.`; `(1, 2)` is flagged and shows `F`
  * Row 2: `"..."` — all three cells of row 2 are hidden and show `.`
* The rendered grid has exactly 3 grid lines, each of length exactly 3

### SCENARIO 2: Lost and won states render the mine and the full hint digits

**Scenario ID**: CLI-STORY-002-S2

**GIVEN**
* A lost 2x2 `GameState`: mine at `(0, 0)` (revealed), hint `1` on each of the three safe cells, the safe cells hidden, status `"lost"`
* A won 2x2 `GameState`: mine at `(0, 1)` (still hidden), all three safe cells revealed with hint `1`, status `"won"`

**WHEN**
* `Renderer.render(lost_state)` and then `Renderer.render(won_state)` are called

**THEN**
* `render(lost_state)` grid reads exactly `["*.", ".."]` — the revealed mine at `(0, 0)` shows `*`, all hidden safe cells show `.`
* `render(lost_state)` header shows `status: lost`
* `render(won_state)` grid reads exactly `["1.", "11"]` — every revealed safe cell shows its hint digit `1`, the hidden mine shows `.`
* `render(won_state)` header shows `status: won`

---

## CLI-BE-002.1: Renderer.render — visibility mapping

**Parent**: CLI-STORY-002
**Component**: Renderer (`cli/renderer.py`)
**Architecture References**:
- [05 §5.4 Presentation context — Renderer](../../architecture/05-building-block-view.md#presentation-context)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [06 §6.3 Scenario 2 — render after a reveal](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [09 ADR-007 Plain-Text Terminal Rendering (No curses)](../../architecture/09-architecture-decisions.md#adr-007-plain-text-terminal-rendering-no-curses)
- [12 §12.2 Code/Model Terms — Renderer, GameState, Visibility](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT `Renderer.render(state)` to map each visibility value to exactly one character (`hidden → "."`, `flagged → "F"`, revealed safe → hint digit, revealed mine → `"*"`) as a pure function
SO THAT rendering is deterministic, side-effect free, and unit-testable in isolation

### SCENARIO 1: Each visibility value maps to its exact character

**Scenario ID**: CLI-BE-002.1-S1

**GIVEN**
* `render` is imported from `minesweeper.cli.renderer` (it reads only `GameState` and the standard library)

**WHEN**
* A 2x2 `GameState` is built with: cell `(0, 0)` hidden, `(0, 1)` flagged, `(1, 0)` revealed safe with hint `1`, `(1, 1)` a revealed mine, status `"lost"`

**THEN**
* `render(state)` produces a grid whose characters are exactly `(0, 0) = "."`, `(0, 1) = "F"`, `(1, 0) = "1"`, `(1, 1) = "*"`
* The first grid line reads `".F"` and the second reads `"1*"` (2 characters per line)

### SCENARIO 2: Purity and completeness — same state, same string; no I/O; every cell exactly once

**Scenario ID**: CLI-BE-002.1-S2

**GIVEN**
* Two independently constructed but equal 3x3 `GameState` values (same board, hints, visibility, status) in the mid-game configuration of CLI-STORY-002-S1

**WHEN**
* `render(state_a)` and `render(state_b)` are called, with `capsys` (stdout/stderr) and `tmp_path` (filesystem) under pytest

**THEN**
* The two returned strings are exactly equal (`render(state_a) == render(state_b)`)
* Nothing is captured on stdout or stderr (`capsys.readouterr().out == ""` and `.err == ""`)
* No file is created under `tmp_path` (`list(tmp_path.iterdir()) == []`)
* The grid part has exactly 3 lines (one per row) and each line has exactly 3 characters (one per column) — every cell appears exactly once

---

## CLI-FE-002.1: Front-end — print the rendered board

**Parent**: CLI-STORY-002
**Component**: Renderer (printing helper)
**Architecture References**:
- [05 §5.4 Presentation context — Renderer, GameLoop](../../architecture/05-building-block-view.md#presentation-context)
- [06 §6.3 Scenario 2 — the board is shown to the player after each move](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [09 ADR-007 Plain-Text Terminal Rendering (No curses)](../../architecture/09-architecture-decisions.md#adr-007-plain-text-terminal-rendering-no-curses)

AS A Player
I WANT the rendered board to be printed to my terminal by a front-end helper
SO THAT I see the game on stdout while `render` itself stays pure and testable

### SCENARIO 1: print_board writes exactly the rendered text to the given stream

**Scenario ID**: CLI-FE-002.1-S1

**GIVEN**
* A helper `print_board(state, out=sys.stdout)` in `minesweeper/cli/renderer.py` that calls `render(state)` and writes the result to `out` (followed by a newline if `render` does not end with one)

**WHEN**
* `print_board(state, out=io.StringIO())` is called with the mid-game 3x3 state of CLI-STORY-002-S1, and separately `print_board(state)` is called with pytest's `capsys` active

**THEN**
* The `io.StringIO` capture equals `render(state)` exactly (same characters, same order)
* With the default stream, `capsys.readouterr().out` equals `render(state)` (plus the trailing newline, if any)
* Nothing else is printed — no extra blank lines, prompts, or status text beyond the header and grid

---

## CLI-INFRA-002.1: Docker build — renderer module and its tests are present in the image

**Parent**: CLI-STORY-002
**Architecture References**:
- [02 §2.1 Technical Constraints — T1 Python 3.12, T2 stdlib only, T3 pytest test-only](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-001 Technology Stack](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)

AS A Developer
I WANT `docker build -t kata-tests .` to succeed with the new renderer module and its mirrored test file present in the image
SO THAT the Docker image is a reproducible, self-contained test environment for the renderer

### SCENARIO 1: Docker build succeeds and renderer files are present in the image

**Scenario ID**: CLI-INFRA-002.1-S1

**GIVEN**
* The repo root contains a `Dockerfile` based on `python:3.12-slim`
* `requirements.txt` lists exactly one package: `pytest` (pinned, test-time only)
* `minesweeper/cli/renderer.py` exists (the Renderer)
* `tests/cli/test_renderer.py` exists and mirrors `minesweeper/cli/renderer.py` (convention C6)

**WHEN**
* `docker build -t kata-tests .` is run from the repo root

**THEN**
* The build exits with code `0`
* `minesweeper/cli/renderer.py` is present inside the image at the expected path
* `tests/cli/test_renderer.py` is present inside the image (convention C6)
* No third-party runtime package beyond `pytest` is installed (the renderer uses only `minesweeper.game.state` and the standard library)

---

## CLI-INFRA-002.2–002.4: N/A — covered by GAME-STORY-001 INFRA stories (same Docker image, no new files beyond renderer.py, no new logging)

**Parent**: CLI-STORY-002
**Architecture References**:
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)

These scenarios are covered by the already-implemented GAME-STORY-001 INFRA scenarios (GAME-INFRA-001.2, GAME-INFRA-001.3, GAME-INFRA-001.4): the `kata-tests` Docker image and its test wiring (`docker build -t kata-tests .`, `docker run --rm kata-tests` running `python -m pytest tests/`, the pre-commit `docker-test` hook and the GitHub Actions workflow) already exist, and the renderer's new tests in `tests/cli/test_renderer.py` are discovered automatically by the existing `tests/` collection. CLI-STORY-002 adds only one new source file (`minesweeper/cli/renderer.py`) and one mirrored test file (`tests/cli/test_renderer.py`), both already covered by CLI-INFRA-002.1 above. The renderer holds no data store (it is a pure `GameState` → text function that keeps all state in memory as immutable values; the GameLoop render-and-read cycle itself belongs to CLI-STORY-004) and no logging (it writes text to stdout only and stays silent on stderr per chapter 8.4, so the existing GAME-STORY-001 observability scenarios already hold), so no new INFRA work beyond CLI-INFRA-002.1 is required for CLI-STORY-002.

---

# CLI-STORY-001: Start a new game with chosen size, mines, and seed

**Priority**: SUPPORTING
**Architecture References**:
- [01 §1.2 Requirements Overview — F2](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [01 §1.3 Quality Goals — Q1/Q2 determinism and testability](../../architecture/01-introduction-and-goals.md#13-quality-goals-top-priorities)
- [05 §5.4 Presentation context](../../architecture/05-building-block-view.md#presentation-context)
- [05 §5.5 Module / Package Layout — `cli/setup.py`, `__main__.py` entry point](../../architecture/05-building-block-view.md#55-module--package-layout)
- [06 §6.2 Scenario 1 — Start a New Game (assembly lives in Presentation)](../../architecture/06-runtime-view.md#62-scenario-1--start-a-new-game)
- [07 §7.3 How the Software Is Run — `python -m minesweeper`](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [07 §7.4 Configuration — dimensions, mine count, seed](../../architecture/07-deployment-view.md#74-configuration)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [12 §12.1 Domain Terms — Seed, Difficulty](../../architecture/12-glossary.md#121-domain-terms-the-game)
- [12 §12.2 Code/Model Terms — GameState, BoardGenerator, HintComputer](../../architecture/12-glossary.md#122-codemodel-terms)

## Original Story

AS A Player
I WANT to start a new game by choosing the board size, mine count and seed
SO THAT every game is reproducible and fair

A `new_game(rows, cols, mines, seed)` factory (new module `minesweeper/cli/setup.py`)
composes the existing Domain Core exactly in the order of [§6.2](../../architecture/06-runtime-view.md#62-scenario-1--start-a-new-game):
`BoardGenerator.generate(rows, cols, mines, random.Random(seed))` returns the mine-layout
`Grid`; `HintComputer.compute(layout)` returns the hints `Grid`; the initial
`GameState` is assembled with `GameState.initial(board=layout, hints=hints)` —
visibility all `"hidden"`, status `"playing"`. Per §6.2 (step 3), assembly lives in
Presentation, not in a domain factory, keeping the domain components single-purpose.
The CLI entry `python -m minesweeper` (new `minesweeper/__main__.py`) parses
`--rows/--cols/--mines/--seed`, builds the state via `new_game`, and renders the initial
board with `Renderer.print_board`. The interactive loop is NOT part of this story
(CLI-STORY-004); running the command prints the initial board and exits.

### SCENARIO 1: new_game(3, 3, 1, 42) returns a reproducible initial GameState

**Scenario ID**: CLI-STORY-001-S1

**GIVEN**
* `new_game` is imported from `minesweeper.cli.setup`

**WHEN**
* `new_game(3, 3, 1, 42)` is called

**THEN**
* The returned `GameState` has board dimensions `(3, 3)` (rows 3, cols 3)
* The board `Grid` contains exactly one `"*"` cell (1 mine)
* The hints `Grid` is consistent: the mine cell holds `"*"`, and every safe cell holds a single digit `"0"`–`"8"`; each safe cell's digit equals the number of `"*"` cells among its up to eight neighbours
* All 9 cells have visibility `"hidden"`
* The status is `"playing"`

**WHEN**
* `new_game(3, 3, 1, 42)` is called a second time, then `new_game(3, 3, 1, 7)` is called

**THEN**
* The second `new_game(3, 3, 1, 42)` call returns a `GameState` equal to the first (same seed → same board, determinism per ADR-004, constraint T6)
* `new_game(3, 3, 1, 7)` returns a `GameState` whose mine position differs from the seed-42 board (different seed → different board)

### SCENARIO 2: `python -m minesweeper --rows 3 --cols 3 --mines 1 --seed 42` prints the initial board

**Scenario ID**: CLI-STORY-001-S2

**GIVEN**
* `minesweeper/__main__.py` exists and wires `new_game` and `Renderer.print_board`
* The process is started as a subprocess of `python -m minesweeper --rows 3 --cols 3 --mines 1 --seed 42`

**WHEN**
* The subprocess runs to completion

**THEN**
* The process exits with code `0`
* stdout contains the header line exactly: `Minesweeper 3x3 · 1 mine · status: playing`
* stdout contains exactly 3 grid lines, each of length 3, each exactly `"..."`
* stdout contains no other output lines (header + 3 grid lines only)

---

## CLI-BE-001.1: new_game factory — compose the core into the initial GameState

**Parent**: CLI-STORY-001
**Component**: GameLoop-adjacent setup (the factory lives in `cli/setup.py`; components used: `BoardGenerator`, `HintComputer`, `GameState`)
**Architecture References**:
- [01 §1.2 Requirements Overview — F2](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.4 Presentation context](../../architecture/05-building-block-view.md#presentation-context)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [06 §6.2 Scenario 1 — Start a New Game (steps 1–3)](../../architecture/06-runtime-view.md#62-scenario-1--start-a-new-game)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [12 §12.2 Code/Model Terms — GameState, BoardGenerator, HintComputer, Seed](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT `new_game(rows, cols, mines, seed)` in `minesweeper/cli/setup.py` to compose `BoardGenerator`, `HintComputer` and `GameState.initial` into the initial `GameState` deterministically, and to reject impossible configurations before the domain is touched
SO THAT starting a game is a pure, reproducible function and bad arguments fail loudly at the boundary (§8.3)

### SCENARIO 1: Determinism and shape — same seed, equal state; all hidden; playing

**Scenario ID**: CLI-BE-001.1-S1

**GIVEN**
* `new_game` is imported from `minesweeper.cli.setup` (it imports `minesweeper.board.generator`, `minesweeper.board.hints`, `minesweeper.game.state`, and `random` — no I/O)

**WHEN**
* `state = new_game(3, 3, 1, 42)` is called, then `state2 = new_game(3, 3, 1, 42)`

**THEN**
* `state == state2` (same seed → equal `GameState`, ADR-004)
* The board `Grid` contains exactly 1 `"*"` cell (`mines == 1`)
* All 9 cells have visibility `"hidden"`; the status is `"playing"`
* The hints `Grid` matches `HintComputer.compute(state.board)` exactly

### SCENARIO 2: Configuration errors — impossible mine count, non-positive dimensions

**Scenario ID**: CLI-BE-001.1-S2

**GIVEN**
* `new_game` is imported from `minesweeper.cli.setup`, and `BoardGenerator.generate` raises `InvalidBoardConfig` when `mines > rows*cols`

**WHEN**
* `new_game(2, 2, 5, 42)` is called (5 mines on 4 cells)

**THEN**
* `InvalidBoardConfig` is raised, propagating unchanged from `BoardGenerator.generate` through `new_game`

**WHEN**
* `new_game(0, 3, 1, 42)` (rows = 0) and `new_game(3, -1, 1, 42)` (cols = -1) are called

**THEN**
* Each call raises a `ValueError` whose message names the offending dimension (`rows` for `0`, `cols` for `-1`) — non-positive dimensions are rejected before `BoardGenerator` is called (§8.3, validate at the boundary)

---

## CLI-FE-001.1: Argument parsing — `python -m minesweeper` CLI options

**Parent**: CLI-STORY-001
**Component**: GameLoop (entry point wiring), CommandParser is NOT used here (argparse only)
**Architecture References**:
- [02 §2.4 Operating Environment — E2 runtime invocation `python -m minesweeper`](../../architecture/02-constraints.md#24-operating-environment)
- [05 §5.4 Presentation context](../../architecture/05-building-block-view.md#presentation-context)
- [05 §5.5 Module / Package Layout — `__main__.py` entry point](../../architecture/05-building-block-view.md#55-module--package-layout)
- [06 §6.2 Scenario 1 — Start a New Game](../../architecture/06-runtime-view.md#62-scenario-1--start-a-new-game)
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [07 §7.4 Configuration](../../architecture/07-deployment-view.md#74-configuration)
- [08 §8.3 Input Validation — validate at the boundary](../../architecture/08-cross-cutting-concepts.md#83-input-validation)

AS A Player
I WANT `python -m minesweeper` to accept `--rows`, `--cols`, `--mines` and `--seed` with sensible defaults (9x9, 10 mines, seed 42)
SO THAT I can start a game with one command and choose a reproducible configuration when I want one

### SCENARIO 1: Explicit options, defaults, invalid input, and --help

**Scenario ID**: CLI-FE-001.1-S1

**GIVEN**
* `minesweeper/__main__.py` uses `argparse` with four options `--rows`, `--cols`, `--mines`, `--seed` (all integers), defaults `rows=9, cols=9, mines=10, seed=42`

**WHEN**
* `python -m minesweeper --rows 3 --cols 3 --mines 1 --seed 42` runs as a subprocess

**THEN**
* The process exits with code `0` and prints the header `Minesweeper 3x3 · 1 mine · status: playing` followed by exactly 3 grid lines, each `"..."`
* Running `python -m minesweeper` with no options exits with code `0` and prints `Minesweeper 9x9 · 10 mines · status: playing` (defaults: 9x9, 10 mines, seed 42)

**WHEN**
* `python -m minesweeper --rows x` runs (non-integer argument)

**THEN**
* The process exits with a non-zero exit code and prints an argparse error message naming the invalid `--rows` value

**WHEN**
* `python -m minesweeper --help` runs

**THEN**
* The process exits with code `0` and the usage text lists all four options: `--rows`, `--cols`, `--mines`, `--seed`

---

## CLI-INFRA-001.1: Docker build — setup and entry-point modules and their tests are present in the image

**Parent**: CLI-STORY-001
**Architecture References**:
- [02 §2.1 Technical Constraints — T1 Python 3.12, T2 stdlib only, T3 pytest test-only](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-001 Technology Stack](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)

AS A Developer
I WANT `docker build -t kata-tests .` to succeed with the new modules `minesweeper/__main__.py` and `minesweeper/cli/setup.py` and their mirrored test file present in the image
SO THAT the Docker image stays a reproducible, self-contained environment in which the entry point can also be smoke-checked

### SCENARIO 1: Docker build succeeds, new files are present, and the entry point runs in the image

**Scenario ID**: CLI-INFRA-001.1-S1

**GIVEN**
* The repo root contains a `Dockerfile` based on `python:3.12-slim`
* `requirements.txt` lists exactly one package: `pytest` (pinned, test-time only)
* `minesweeper/__main__.py` and `minesweeper/cli/setup.py` exist
* `tests/cli/test_setup.py` exists and mirrors `minesweeper/cli/setup.py` (convention C6)

**WHEN**
* `docker build -t kata-tests .` is run from the repo root

**THEN**
* The build exits with code `0`
* `minesweeper/__main__.py` and `minesweeper/cli/setup.py` are present inside the image at the expected paths
* `tests/cli/test_setup.py` is present inside the image (convention C6)
* No third-party runtime package beyond `pytest` is installed (setup and `__main__` use only the standard library and the domain core)

**WHEN**
* `docker run --rm kata-tests python -m minesweeper --help` is run

**THEN**
* The container exits with code `0` and the usage text lists `--rows`, `--cols`, `--mines`, `--seed`

---

## CLI-INFRA-001.2–001.4: N/A — covered by GAME-STORY-001 INFRA stories (same Docker image, no new files beyond setup.py and __main__.py, no new logging)

**Parent**: CLI-STORY-001
**Architecture References**:
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)

These scenarios are covered by the already-implemented GAME-STORY-001 INFRA scenarios (GAME-INFRA-001.2, GAME-INFRA-001.3, GAME-INFRA-001.4): the `kata-tests` Docker image and its test wiring (`docker build -t kata-tests .`, `docker run --rm kata-tests` running `python -m pytest tests/`, the pre-commit `docker-test` hook and the GitHub Actions workflow) already exist, and the setup story's new tests in `tests/cli/test_setup.py` are discovered automatically by the existing `tests/` collection. CLI-STORY-001 adds only two new source files (`minesweeper/cli/setup.py`, `minesweeper/__main__.py`) and one mirrored test file (`tests/cli/test_setup.py`), all covered by CLI-INFRA-001.1 above. The factory holds no data store (the `GameState`, board `Grid`, and hints `Grid` are immutable in-memory values; a pytest test in the GAME-STORY-001 INFRA scenarios already proves nothing is written to disk, and there is no GameLoop command cycle yet — that is CLI-STORY-004) and no logging (`setup` and `__main__` write the rendered board to stdout only and stay silent on stderr per chapter 8.4; a fatal `InvalidBoardConfig` or `ValueError` from `new_game` must exit with a non-zero code and a clear message on stderr, §8.2, which `__main__` implements as a plain `raise`/`SystemExit` with no logger). Note: the separate playable `minesweeper` Docker image (`docker run -it --rm minesweeper` starting the interactive game) belongs to CLI-STORY-004's INFRA, not this story — CLI-STORY-001 ships only the entry point and the setup factory inside the existing `kata-tests` image — so no new INFRA work beyond CLI-INFRA-001.1 is required for CLI-STORY-001.

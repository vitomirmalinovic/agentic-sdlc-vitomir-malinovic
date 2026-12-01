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

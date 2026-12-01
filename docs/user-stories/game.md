# GAME-STORY-001: Reveal a safe cell to show its hint

**Priority**: CORE (Pareto 20%)
**Architecture References**:
- [01 §1.2 Requirements Overview — F3](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [01 §1.3 Quality Goals — Testability/Determinism, Correctness](../../architecture/01-introduction-and-goals.md#13-quality-goals-top-priorities)
- [05 §5.3 Game context](../../architecture/05-building-block-view.md#game-context)
- [06 §6.3 Scenario 2 — Reveal a Safe Cell with Flood-Fill](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [08 §8.1 Domain Modeling — Stateless transitions, value objects at seams](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [08 §8.2 Error Handling — idempotent action, domain invariant raises](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [08 §8.3 Input Validation — defense in depth (bounds)](../../architecture/08-cross-cutting-concepts.md#83-input-validation)
- [09 ADR-002 Hexagonal Architecture](../../architecture/09-architecture-decisions.md#adr-002-hexagonal-architecture-ports-and-adapters)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q1 — Testability/Determinism (Q1.3 BDD-ready transition)](../../architecture/10-quality-requirements.md#q1--testability--determinism-priority-1)
- [12 §12.1 Domain Terms — Reveal, Safe cell, Cell, Visibility](../../architecture/12-glossary.md#121-domain-terms-the-game)
- [12 §12.2 Code/Model Terms — GameState, GameEngine, Action](../../architecture/12-glossary.md#122-codemodel-terms)

## Original Story

AS A Player
I WANT to reveal a hidden safe cell so that its hint number appears on the board
SO THAT I can uncover the board and work toward winning

### SCENARIO 1: Revealing a hidden safe cell with a non-zero hint shows its number

**Scenario ID**: GAME-STORY-001-S1

**GIVEN**
* An initial `GameState` for a 3x3 board with mines at `(0,0)` and `(2,2)`
* The hint `Grid` for that board is `[["*","1","0"], ["1","2","1"], ["0","1","*"]]`
* Every cell is `hidden` and `status == "playing"`

**WHEN**
* `GameEngine.apply(state, Reveal(0, 1))` is called (cell `(0,1)` is safe with hint `1`, so no flood-fill)

**THEN**
* The returned `GameState` has `visibility_at(0, 1) == "revealed"`
* The hint at `(0,1)` is available as `next.hints.at(0, 1) == "1"`
* All other eight cells remain `hidden` (`visibility_at(r, c) == "hidden"` for every other cell)
* `next.status == "playing"`
* The original `state` is unchanged: `state.visibility_at(0, 1) == "hidden"`

### SCENARIO 2: Revealing an already-revealed cell is a no-op (idempotent)

**Scenario ID**: GAME-STORY-001-S2

**GIVEN**
* A `GameState` in which cell `(0,1)` is already `revealed`

**WHEN**
* `GameEngine.apply(state, Reveal(0, 1))` is called again

**THEN**
* The returned `GameState` equals the input state (`next == state`)
* No exception is raised (§8.2 idempotent action)
* `next.status == "playing"`

### SCENARIO 3: An out-of-bounds reveal reaching the core raises a domain exception

**Scenario ID**: GAME-STORY-001-S3

**GIVEN**
* The initial 3x3 `GameState`

**WHEN**
* `GameEngine.apply(state, Reveal(5, 5))` is called (`(5,5)` is outside the 3x3 board)

**THEN**
* A domain exception (`CellOutOfBounds`) is raised
* No new `GameState` is returned
* The original `state` is unchanged

---

## FE: N/A — the reveal transition is a pure domain concern

**Parent**: GAME-STORY-001

The reveal transition `(state, Reveal(r,c)) → state` is pure domain logic in `GameEngine`. The player's reveal command is parsed by CLI-STORY-003, driven by the GameLoop in CLI-STORY-004, and the revealed hint number is drawn to the terminal by CLI-STORY-002. The Presentation layer adds no distinct behavior to the transition itself, so no FE sub-story exists for this story.

---

## GAME-BE-001.1: GameState — immutable game state value object

**Parent**: GAME-STORY-001
**Component**: GameState (`game/state.py`)
**Architecture References**:
- [05 §5.3 Game context — GameState](../../architecture/05-building-block-view.md#game-context)
- [08 §8.1 Domain Modeling — Immutability, value objects at seams](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [12 §12.2 Code/Model Terms — GameState, Visibility, Status](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT an immutable `GameState` holding the board, the hints, per-cell visibility, and the status
SO THAT game transitions are pure, deterministic, and unit-testable without I/O

### SCENARIO 1: Initial state from a board and its hint field

**Scenario ID**: GAME-BE-001.1-S1

**GIVEN**
* A 3x3 mine-layout `Grid` `board` with mines at `(0,0)` and `(2,2)`
* The hint `Grid` `hints == [["*","1","0"], ["1","2","1"], ["0","1","*"]]`

**WHEN**
* `state = GameState.initial(board=board, hints=hints)` is constructed

**THEN**
* `state.dimensions == (3, 3)`
* `state.status == "playing"`
* `state.visibility_at(0, 0) == "hidden"` and `state.visibility_at(1, 1) == "hidden"` (all nine cells are `hidden`)
* `state.board.at(0, 0) == "*"` and `state.hints.at(1, 1) == "2"`

### SCENARIO 2: Immutability and value equality

**Scenario ID**: GAME-BE-001.1-S2

**GIVEN**
* `state_a = GameState.initial(board, hints)` and `state_b = GameState.initial(board, hints)` from equal data

**WHEN**
* `state_a` and `state_b` are compared

**THEN**
* `state_a == state_b` (value equality by contents)
* `hash(state_a) == hash(state_b)` (usable as a dict key / in sets)
* `GameState` exposes no mutating setter; an attempt to assign `state_a.cells[0][0] = "x"` raises `TypeError` (visibility/board/hints are immutable containers)

### SCENARIO 3: Invalid visibility or status raises

**Scenario ID**: GAME-BE-001.1-S3

**GIVEN**
* The `GameState` constructor

**WHEN**
* A `GameState` is built with a visibility value other than `"hidden"`, `"revealed"`, or `"flagged"` (e.g. `"unknown"`)

**THEN**
* `ValueError` is raised

**WHEN**
* A `GameState` is built with a `status` other than `"playing"`, `"won"`, or `"lost"`

**THEN**
* `ValueError` is raised

---

## GAME-BE-001.2: GameEngine.apply — pure reveal transition

**Parent**: GAME-STORY-001
**Component**: GameEngine (`game/engine.py`)
**Architecture References**:
- [01 §1.2 Requirements Overview — F3](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.3 Game context — GameEngine](../../architecture/05-building-block-view.md#game-context)
- [06 §6.3 Scenario 2 — Reveal a Safe Cell with Flood-Fill](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [08 §8.1 Domain Modeling — Stateless transitions](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [08 §8.2 Error Handling — idempotent action](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [08 §8.3 Input Validation — defense in depth (bounds)](../../architecture/08-cross-cutting-concepts.md#83-input-validation)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q1 — Q1.3 BDD-ready transition](../../architecture/10-quality-requirements.md#q1--testability--determinism-priority-1)
- [12 §12.2 Code/Model Terms — GameEngine, Action, Reveal](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT `GameEngine.apply(state, Reveal(r, c))` to return the next `GameState` with that safe cell revealed
SO THAT reveal is a pure, deterministic, BDD-ready `(state, action) → state` transition

### SCENARIO 1: Revealing a hidden safe cell with a non-zero hint

**Scenario ID**: GAME-BE-001.2-S1

**GIVEN**
* `state = GameState.initial(board, hints)` for the 3x3 board (mines at `(0,0)` and `(2,2)`), all cells `hidden`, `status == "playing"`
* The hint at `(0,1)` is `"1"` (non-zero, so no flood-fill)

**WHEN**
* `next = GameEngine.apply(state, Reveal(0, 1))`

**THEN**
* `next.visibility_at(0, 1) == "revealed"`
* `next.visibility_at(0, 0) == "hidden"` and every other cell stays `hidden`
* `next.hints.at(0, 1) == "1"` (the revealed cell's hint)
* `next.status == "playing"`
* `next != state` and `state.visibility_at(0, 1) == "hidden"` (the input state is unchanged)
* `GameEngine.apply` performs no I/O and uses no random source

### SCENARIO 2: Revealing an already-revealed cell is a no-op

**Scenario ID**: GAME-BE-001.2-S2

**GIVEN**
* `state1 = GameEngine.apply(initial, Reveal(0, 1))` (cell `(0,1)` is `revealed`)

**WHEN**
* `state2 = GameEngine.apply(state1, Reveal(0, 1))`

**THEN**
* `state2 == state1` (equivalent state, no change)
* No exception is raised (§8.2 idempotent action)

### SCENARIO 3: An out-of-bounds reveal raises a domain exception

**Scenario ID**: GAME-BE-001.2-S3

**GIVEN**
* The initial 3x3 `GameState`

**WHEN**
* `GameEngine.apply(state, Reveal(5, 5))` is called (`(5,5)` is out of bounds)

**THEN**
* `CellOutOfBounds` is raised and no `GameState` is returned
* The original `state` is unchanged

---

## GAME-INFRA-001.1: Docker build — game modules are copied into the image; only pytest in requirements.txt

**Parent**: GAME-STORY-001
**Architecture References**:
- [02 §2.1 Technical Constraints — T1 Python 3.12, T2 stdlib only, T3 pytest test-only](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C2 type hints, C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-001 Technology Stack](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)

AS A Developer
I WANT `docker build -t kata-tests .` to succeed with `game/state.py` and `game/engine.py` present in the image and only pytest as a dependency
SO THAT the Docker image is a reproducible, self-contained test environment with no third-party runtime dependencies

### SCENARIO 1: Docker build succeeds with python:3.12-slim and game modules present

**Scenario ID**: GAME-INFRA-001.1-S1

**GIVEN**
* The repo root contains a `Dockerfile` based on `python:3.12-slim`
* `requirements.txt` lists exactly one package: `pytest` (pinned, test-time only)
* `minesweeper/game/state.py`, `minesweeper/game/engine.py`, `tests/game/test_state.py`, and `tests/game/test_engine.py` are present in the repo

**WHEN**
* `docker build -t kata-tests .` is run from the repo root

**THEN**
* The build exits with code `0`
* The image layer that runs `pip install -r requirements.txt` installs `pytest` and nothing else (no third-party runtime package)
* `minesweeper/game/state.py` and `minesweeper/game/engine.py` are present inside the image at the expected paths
* `tests/game/test_state.py` and `tests/game/test_engine.py` are present inside the image (convention C6)

### SCENARIO 2: Game modules import only the standard library inside the image

**Scenario ID**: GAME-INFRA-001.1-S2

**GIVEN**
* The `kata-tests` image built in GAME-INFRA-001.1-S1

**WHEN**
* `docker run --rm kata-tests python -c "import minesweeper.game.state; import minesweeper.game.engine"` is run

**THEN**
* The command exits with code `0` (both modules are importable)
* Neither module triggers an `ImportError` for a missing third-party package (they import only `typing` and from `minesweeper.board`)

---

## GAME-INFRA-001.2: Test execution in Docker — pytest discovers and passes game tests; exits 0

**Parent**: GAME-STORY-001
**Architecture References**:
- [02 §2.1 Technical Constraints — T1, T2, T3](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [04 §4.4 Key Strategic Choices — value objects, optional removable storage](../../architecture/04-solution-strategy.md#44-key-strategic-choices)
- [08 §8.1 Domain Modeling — Pure core, dependency direction](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-002 Hexagonal Architecture](../../architecture/09-architecture-decisions.md#adr-002-hexagonal-architecture-ports-and-adapters)

AS A Developer
I WANT `docker run --rm kata-tests` to run all game tests inside the container and exit with code `0`
SO THAT the same image verifies `GameState` and `GameEngine` in the pre-commit hook and in GitHub Actions

### SCENARIO 1: docker run executes pytest and exits 0

**Scenario ID**: GAME-INFRA-001.2-S1

**GIVEN**
* The `kata-tests` image built in GAME-INFRA-001.1-S1
* The `Dockerfile` sets the default command to `python -m pytest tests/`

**WHEN**
* `docker run --rm kata-tests` is run

**THEN**
* The container runs `python -m pytest tests/` and exits with code `0`
* pytest output (visible in the `docker run` terminal output) reports all game tests collected and passed, with `0` failures and `0` errors
* The container is removed after exit (`--rm` flag)

### SCENARIO 2: Test discovery mirrors source layout; same image runs in pre-commit and CI

**Scenario ID**: GAME-INFRA-001.2-S2

**GIVEN**
* The `kata-tests` image and the repo's `.github/workflows/ci.yml` and pre-commit `docker-test` hook

**WHEN**
* pytest discovers tests inside the container

**THEN**
* `tests/game/test_state.py` is discovered and mirrors `minesweeper/game/state.py` (convention C6)
* `tests/game/test_engine.py` is discovered and mirrors `minesweeper/game/engine.py` (convention C6)
* No test file under `tests/game/` imports from `minesweeper.presentation` or from any third-party package other than `pytest`

**WHEN**
* The pre-commit `docker-test` hook fires on a commit touching `minesweeper/game/` or `tests/game/`

**THEN**
* The hook runs `docker build -t kata-tests . && docker run --rm kata-tests` and both commands exit with code `0`

**WHEN**
* The GitHub Actions workflow (`.github/workflows/ci.yml`) runs the `docker-test` job on Linux

**THEN**
* Both `docker build` and `docker run` steps exit with code `0` and the workflow job is marked green

---

## GAME-INFRA-001.3: Data store — game state is in-memory only; proven by a test inside the container

**Parent**: GAME-STORY-001
**Architecture References**:
- [02 §2.1 Technical Constraints — T4 no database, persistence is scores-only](../../architecture/02-constraints.md#21-technical-constraints)
- [04 §4.4 Key Strategic Choices — value objects, optional removable storage](../../architecture/04-solution-strategy.md#44-key-strategic-choices)
- [08 §8.1 Domain Modeling — Pure core, dependency direction](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-002 Hexagonal Architecture](../../architecture/09-architecture-decisions.md#adr-002-hexagonal-architecture-ports-and-adapters)

AS A Developer
I WANT a pytest test (running inside the Docker container) to prove that applying a reveal action writes nothing to disk
SO THAT the Game context's in-memory-only guarantee is enforced automatically on every `docker run`

### SCENARIO 1: pytest test inside the container verifies no file is written

**Scenario ID**: GAME-INFRA-001.3-S1

**GIVEN**
* The `kata-tests` image and a pytest test in `tests/game/test_engine.py` that:
  1. records the file listing of a temporary directory (`tmp_path`) before calling `GameEngine.apply`
  2. calls `GameEngine.apply(state, Reveal(0, 1))` on the 3x3 initial `GameState` (mines at `(0,0)` and `(2,2)`)
  3. records the file listing after the call

**WHEN**
* `docker run --rm kata-tests` runs the full test suite inside the container

**THEN**
* The test passes: the before and after file listings are identical (no file created or written)
* The returned `GameState` is an in-memory immutable value object (the test asserts `next.visibility_at(0, 1) == "revealed"` and `next.status == "playing"`)
* A static-import assertion in the same test confirms no module under `game/` imports `pathlib`, `json`, `os`, or anything from `presentation` (constraint C7)

### SCENARIO 2: No scores file is written by the Game context during the full test run

**Scenario ID**: GAME-INFRA-001.3-S2

**GIVEN**
* The container's file system before the test suite runs (no scores file present)

**WHEN**
* `docker run --rm kata-tests` completes the full test suite

**THEN**
* No file matching `*.json` or `scores*` is created anywhere in the container's working directory by the Game context
* `docker run` exits with code `0`

---

## GAME-INFRA-001.4: Monitoring in Docker — domain stays silent; invariant violations visible in docker run stderr

**Parent**: GAME-STORY-001
**Architecture References**:
- [02 §2.4 Operating Environment — E6 exit codes](../../architecture/02-constraints.md#24-operating-environment)
- [08 §8.2 Error Handling — domain invariant raises, CLI translates](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [08 §8.4 Logging and Diagnostics — domain does not log](../../architecture/08-cross-cutting-concepts.md#84-logging-and-diagnostics)
- [10 §10.2 Q5 — Robustness (Q5.1 bad input never crashes)](../../architecture/10-quality-requirements.md#q5--robustness)

AS A Developer
I WANT `GameEngine` to emit no log records during normal operation and to surface invariant violations as caught exceptions logged to stderr (visible in `docker run` output)
SO THAT the `docker run` log stays noise-free and a bad action never crashes the containerised run

### SCENARIO 1: GameEngine emits no log records; verified inside the container

**Scenario ID**: GAME-INFRA-001.4-S1

**GIVEN**
* The `kata-tests` image and a pytest test in `tests/game/test_engine.py` that attaches a `caplog` fixture at `DEBUG` level and calls `GameEngine.apply(state, Reveal(0, 1))` on the 3x3 initial `GameState`

**WHEN**
* `docker run --rm kata-tests` runs the test suite

**THEN**
* The test passes: `caplog.records` contains `0` entries emitted by `GameEngine` (the domain does not log, §8.4)
* The `docker run` terminal output shows no log line originating from `minesweeper.game.engine`
* No board content is written to stdout by the Game context inside the container

### SCENARIO 2: Invariant violation logged to stderr by the CLI layer; fatal errors produce non-zero docker run exit code

**Scenario ID**: GAME-INFRA-001.4-S2

**GIVEN**
* The `kata-tests` image and a pytest test that calls `GameEngine.apply(state, Reveal(5, 5))` on a 3x3 `GameState` inside a `GameLoop`-like harness

**WHEN**
* `docker run --rm kata-tests` runs the test suite

**THEN**
* The test asserts that `CellOutOfBounds` is raised by `GameEngine.apply`
* The `GameLoop` harness catches it, emits a `WARNING` log record to stderr (visible in the `docker run` terminal output), and the loop continues without crashing
* The container exits with code `0` (the test passed; no fatal error occurred)

**WHEN**
* An unexpected exception escapes all handlers inside the container

**THEN**
* `docker run --rm kata-tests` exits with a non-zero code (E6) and the exception traceback is visible in the `docker run` terminal output on stderr

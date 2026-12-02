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

---

# GAME-STORY-002: Flood-fill cascade when revealing a zero

**Priority**: SUPPORTING
**Architecture References**:
- [01 §1.2 Requirements Overview — F4](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [01 §1.3 Quality Goals — Testability/Determinism, Correctness](../../architecture/01-introduction-and-goals.md#13-quality-goals-top-priorities)
- [05 §5.3 Game context](../../architecture/05-building-block-view.md#game-context)
- [06 §6.3 Scenario 2 — Reveal a Safe Cell with Flood-Fill](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [08 §8.1 Domain Modeling — Stateless transitions, value objects at seams](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [08 §8.2 Error Handling — idempotent action, domain invariant raises](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [08 §8.3 Input Validation — defense in depth (bounds)](../../architecture/08-cross-cutting-concepts.md#83-input-validation)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q1 — Testability/Determinism (Q1.3 BDD-ready transition)](../../architecture/10-quality-requirements.md#q1--testability--determinism-priority-1)
- [12 §12.1 Domain Terms — Flood-fill, Frontier, Hint, Reveal, Neighbour](../../architecture/12-glossary.md#121-domain-terms-the-game)
- [12 §12.2 Code/Model Terms — GameState, GameEngine, Action, Reveal](../../architecture/12-glossary.md#122-codemodel-terms)

## Original Story

AS A Player
I WANT revealing a hidden safe cell whose hint is 0 to automatically reveal its neighbours, cascading through the connected zero region and stopping at the frontier of non-zero hint cells
SO THAT I do not have to click every cell of an empty area by hand and the board opens in one move

The cascade is defined by the glossary: flood-fill reveals the zero cell, then recurses into its 8-neighbours, revealing every `0` cell and stopping at non-zero hint cells (the frontier); it never reveals a mine. Win detection is not part of this story (GAME-STORY-004); the status stays `playing` unless a mine is revealed (GAME-STORY-005).

### SCENARIO 1: Revealing a zero cascades through the connected zero region and its frontier

**Scenario ID**: GAME-STORY-002-S1

**GIVEN**
* An initial `GameState` for a 3x3 board with mines at `(0,0)` and `(0,1)`
* The hint `Grid` for that board is `[["*","*","1"], ["2","2","1"], ["0","0","0"]]` (the bottom row is all zeros)
* Every cell is `hidden` and `status == "playing"`

**WHEN**
* `GameEngine.apply(state, Reveal(2, 1))` is called (cell `(2,1)` is safe with hint `0`)

**THEN**
* The returned `GameState` has the connected zero region revealed: `visibility_at(2, 0) == "revealed"`, `visibility_at(2, 1) == "revealed"`, `visibility_at(2, 2) == "revealed"`
* The frontier cells are revealed: `visibility_at(1, 0) == "revealed"`, `visibility_at(1, 1) == "revealed"`, `visibility_at(1, 2) == "revealed"`
* Six cells are revealed in total; `next.hints.at(1, 1) == "2"` is available for display
* `next.visibility_at(0, 2) == "hidden"` (the safe cell `(0,2)` is not adjacent to the zero region, so it stays hidden)
* `next.status == "playing"` (win detection is GAME-STORY-004)
* The original `state` is unchanged: `state.visibility_at(2, 1) == "hidden"`

### SCENARIO 2: A single zero reveals only itself and its frontier

**Scenario ID**: GAME-STORY-002-S2

**GIVEN**
* An initial `GameState` for the 3x3 board with mines at `(0,0)` and `(2,2)` and hint `Grid` `[["*","1","0"], ["1","2","1"], ["0","1","*"]]`
* Every cell is `hidden` and `status == "playing"`

**WHEN**
* `GameEngine.apply(state, Reveal(0, 2))` is called (cell `(0,2)` is safe with hint `0`; its neighbours `(0,1)`, `(1,1)`, `(1,2)` all have non-zero hints)

**THEN**
* The zero cell is revealed: `visibility_at(0, 2) == "revealed"`
* Its frontier neighbours are revealed: `visibility_at(0, 1) == "revealed"`, `visibility_at(1, 1) == "revealed"`, `visibility_at(1, 2) == "revealed"`
* Exactly four cells are revealed; every other cell (including `(1,0)`, `(2,0)`, `(2,1)`) stays `hidden`
* `next.status == "playing"`

### SCENARIO 3: Mines are never revealed by the cascade; an out-of-bounds reveal still raises

**Scenario ID**: GAME-STORY-002-S3

**GIVEN**
* The initial `GameState` of SCENARIO 1 (mines at `(0,0)` and `(0,1)`, bottom row all zeros)

**WHEN**
* `GameEngine.apply(state, Reveal(2, 1))` runs the cascade, and the mine cells `(0,0)` and `(0,1)` are direct neighbours of the revealed frontier cells `(1,0)` and `(1,1)`

**THEN**
* `next.visibility_at(0, 0) == "hidden"` and `next.visibility_at(0, 1) == "hidden"` (mines are never revealed by flood-fill, glossary §12.1)
* `next.status == "playing"` (no mine revealed, so no loss)

**WHEN**
* `GameEngine.apply(state, Reveal(3, 3))` is called (`(3,3)` is outside the 3x3 board)

**THEN**
* A domain exception (`CellOutOfBounds`) is raised, no new `GameState` is returned, and the original `state` is unchanged

---

## FE: N/A — the flood-fill cascade is a pure domain concern

**Parent**: GAME-STORY-002

The flood-fill transition `(state, Reveal(r,c)) → state` is pure domain logic in `GameEngine`: the cascade reads only the `GameState` (hints, visibility) and computes the next `GameState`. The Presentation layer has no distinct behavior for a cascade — the reveal command is parsed by CLI-STORY-003, applied by the GameLoop of CLI-STORY-004, and the enlarged revealed region is drawn cell by cell by the Renderer of CLI-STORY-002, exactly as for a single-cell reveal. No FE sub-story exists for this story.

---

## GAME-BE-002.1: GameEngine.apply — flood-fill cascade from zero-hint cells

**Parent**: GAME-STORY-002
**Component**: GameEngine (`game/engine.py`)
**Architecture References**:
- [01 §1.2 Requirements Overview — F4](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.3 Game context — GameEngine](../../architecture/05-building-block-view.md#game-context)
- [06 §6.3 Scenario 2 — Reveal a Safe Cell with Flood-Fill](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [08 §8.1 Domain Modeling — Stateless transitions](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [08 §8.2 Error Handling — idempotent action](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [08 §8.3 Input Validation — bounds](../../architecture/08-cross-cutting-concepts.md#83-input-validation)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q1 — Q1.3 BDD-ready transition](../../architecture/10-quality-requirements.md#q1--testability--determinism-priority-1)
- [12 §12.1 Domain Terms — Flood-fill, Frontier](../../architecture/12-glossary.md#121-domain-terms-the-game)
- [12 §12.2 Code/Model Terms — GameEngine, Action, Reveal](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT `GameEngine.apply(state, Reveal(r, c))` to run a flood-fill when the revealed safe cell has hint `0`, cascading through the connected zero region
SO THAT the cascade is a pure, deterministic, BDD-ready part of the `(state, action) → state` transition (goal F4)

### SCENARIO 1: A multi-cell zero region is revealed in one transition

**Scenario ID**: GAME-BE-002.1-S1

**GIVEN**
* `state = GameState.initial(board, hints)` for a 3x3 board with mines at `(0,0)` and `(0,1)` and hints `[["*","*","1"], ["2","2","1"], ["0","0","0"]]`, all cells `hidden`, `status == "playing"`
* The hint at `(2,1)` is `"0"`

**WHEN**
* `next = GameEngine.apply(state, Reveal(2, 1))`

**THEN**
* The zero region `{(2,0), (2,1), (2,2)}` is fully revealed: `next.visibility_at(2, 0) == "revealed"`, `next.visibility_at(2, 1) == "revealed"`, `next.visibility_at(2, 2) == "revealed"`
* The frontier `{(1,0), (1,1), (1,2)}` is revealed: `next.visibility_at(1, 0) == "revealed"`, `next.visibility_at(1, 1) == "revealed"`, `next.visibility_at(1, 2) == "revealed"`
* `next.visibility_at(0, 2) == "hidden"` (safe cell outside the region and the frontier)
* `next.status == "playing"`
* `next != state` and `state.visibility_at(2, 1) == "hidden"` (input unchanged)
* `GameEngine.apply` performs no I/O and uses no random source (the cascade is deterministic: same state and action, same revealed set)

### SCENARIO 2: A zero with no zero neighbours reveals itself plus its frontier only

**Scenario ID**: GAME-BE-002.1-S2

**GIVEN**
* The 3x3 `GameState` with mines at `(0,0)` and `(2,2)` and hints `[["*","1","0"], ["1","2","1"], ["0","1","*"]]`, all cells `hidden`

**WHEN**
* `next = GameEngine.apply(state, Reveal(0, 2))` (hint of `(0,2)` is `"0"`; neighbours `(0,1)="1"`, `(1,1)="2"`, `(1,2)="1"`)

**THEN**
* Exactly four cells are revealed: `(0,2)`, `(0,1)`, `(1,1)`, `(1,2)`; all other six cells (including `(1,0)`, `(2,0)`, `(2,1)`, `(2,2)`) remain `hidden`
* `next.hints.at(0, 2) == "0"`, `next.hints.at(1, 1) == "2"`
* `next.status == "playing"`

### SCENARIO 3: Re-revealing an already-cascaded cell is a no-op; out-of-bounds raises

**Scenario ID**: GAME-BE-002.1-S3

**GIVEN**
* `state1 = GameEngine.apply(initial, Reveal(2, 1))` on the SCENARIO 1 board (six cells already revealed)

**WHEN**
* `state2 = GameEngine.apply(state1, Reveal(2, 1))` is called again (the zero cell is already `revealed`)

**THEN**
* `state2 == state1` (no re-processing of revealed cells; §8.2 idempotent action, no exception raised)
* The same holds for a frontier cell: `GameEngine.apply(state1, Reveal(1, 1))` returns a state equal to `state1`

**WHEN**
* `GameEngine.apply(initial, Reveal(5, 5))` is called on the 3x3 board

**THEN**
* `CellOutOfBounds` is raised and no `GameState` is returned; the input state is unchanged

---

## GAME-BE-002.2: Frontier stops the cascade; mines are never revealed

**Parent**: GAME-STORY-002
**Component**: GameEngine (`game/engine.py`)
**Architecture References**:
- [01 §1.2 Requirements Overview — F4](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.3 Game context — GameEngine](../../architecture/05-building-block-view.md#game-context)
- [06 §6.3 Scenario 2 — flood-fill stops at non-zero counts](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [08 §8.1 Domain Modeling — domain invariants inside the core](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [08 §8.3 Input Validation — bounds](../../architecture/08-cross-cutting-concepts.md#83-input-validation)
- [09 ADR-004 Deterministic Domain](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q2 — Correctness (cascade boundary)](../../architecture/10-quality-requirements.md#q2--correctness-priority-2)
- [12 §12.1 Domain Terms — Frontier, Mine, Neighbour](../../architecture/12-glossary.md#121-domain-terms-the-game)

AS A Developer
I WANT the cascade to stop at frontier cells (revealed, non-zero hint, no further recursion) and to leave every mine hidden
SO THAT flood-fill never terminates the game by revealing a mine and the revealed set is exactly the zero region plus its frontier

### SCENARIO 1: The frontier is revealed but does not cascade further

**Scenario ID**: GAME-BE-002.2-S1

**GIVEN**
* The SCENARIO 1 board (mines at `(0,0)`, `(0,1)`; hints `[["*","*","1"], ["2","2","1"], ["0","0","0"]]`) with all cells `hidden`

**WHEN**
* `next = GameEngine.apply(state, Reveal(2, 1))`

**THEN**
* The frontier cell `(1,2)` (hint `"1"`, neighbour of zero `(2,2)`) is `revealed`
* The cascade stops there: `(0,2)`, the safe non-frontier neighbour of `(1,2)`, stays `hidden` (`next.visibility_at(0, 2) == "hidden"`)
* The revealed set is exactly `{(2,0), (2,1), (2,2), (1,0), (1,1), (1,2)}` — six cells, no more
* `next.status == "playing"`

### SCENARIO 2: Mines adjacent to the frontier stay hidden

**Scenario ID**: GAME-BE-002.2-S2

**GIVEN**
* The same `GameState` (mines at `(0,0)` and `(0,1)`; the frontier cells `(1,0)` and `(1,1)` are direct neighbours of both mines)

**WHEN**
* `next = GameEngine.apply(state, Reveal(2, 1))`

**THEN**
* `next.visibility_at(0, 0) == "hidden"` and `next.visibility_at(0, 1) == "hidden"` (both mines hidden despite bordering the frontier)
* `next.status == "playing"` (no mine revealed, no loss)
* `next.hints.at(0, 0) == "*"` and `next.hints.at(0, 1) == "*"` (mine cells keep their `*` hint)

### SCENARIO 3: Already-revealed cells are not re-processed during a later cascade

**Scenario ID**: GAME-BE-002.2-S3

**GIVEN**
* `state1 = GameEngine.apply(initial, Reveal(0, 2))` on the GAME-STORY-001 board (mines `(0,0)`, `(2,2)`; hints `[["*","1","0"], ["1","2","1"], ["0","1","*"]]`), so `(0,2)`, `(0,1)`, `(1,1)`, `(1,2)` are `revealed`

**WHEN**
* `state2 = GameEngine.apply(state1, Reveal(2, 0))` is called (cell `(2,0)` has hint `"0"`; its zero region is `{(2,0)}` and its frontier is `{(1,0), (1,1), (2,1)}`, of which `(1,1)` is already `revealed`)

**THEN**
* `state2.visibility_at(2, 0) == "revealed"`, `state2.visibility_at(1, 0) == "revealed"`, `state2.visibility_at(2, 1) == "revealed"` (the new cascade reveals the remaining region and frontier)
* The already-revealed `(1,1)` is revealed exactly once — its visibility is still `"revealed"` and the total revealed count is `7` (all safe cells; win detection remains GAME-STORY-004, so `state2.status == "playing"` at this story's scope)
* `state1` is unchanged (`state1.visibility_at(2, 0) == "hidden"`) and no exception is raised

---

## GAME-INFRA-002.1: Docker — a container test proves flood-fill determinism from a fixed seed

**Parent**: GAME-STORY-002
**Architecture References**:
- [02 §2.1 Technical Constraints — T2 stdlib only, T3 pytest](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [06 §6.3 Scenario 2 — flood-fill unit-testable on the returned state alone](../../architecture/06-runtime-view.md#63-scenario-2--reveal-a-safe-cell-with-flood-fill)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q1 — Testability/Determinism](../../architecture/10-quality-requirements.md#q1--testability--determinism-priority-1)

AS A Developer
I WANT a pytest test inside the `kata-tests` container to build a board from a fixed seed, compute its hints, run a flood-fill reveal, and assert the exact revealed set — twice
SO THAT `docker run --rm kata-tests` proves the whole Board → Game pipeline is deterministic end to end (ADR-004), not only the isolated transition

### SCENARIO 1: The same seed and action yield the identical revealed set inside the container

**Scenario ID**: GAME-INFRA-002.1-S1

**GIVEN**
* The `kata-tests` image built as in GAME-INFRA-001.1 (python:3.12-slim, pytest only)
* A pytest test in `tests/game/test_engine.py` (convention C6, mirrors `minesweeper/game/engine.py`) that:
  1. builds a 3x3, 2-mine board with `BoardGenerator.generate(rows=3, cols=3, mines=2, rng=random.Random(42))`
  2. computes the hint field with `HintComputer`
  3. constructs `GameState.initial(board, hints)`
  4. finds a zero-hint safe cell `(r, c)` and calls `next = GameEngine.apply(state, Reveal(r, c))`
  5. repeats steps 1–4 with a fresh `random.Random(42)` and collects the revealed coordinates of both runs

**WHEN**
* `docker run --rm kata-tests` runs the test suite inside the container

**THEN**
* The test passes: the two revealed coordinate sets are equal (same seed → same board → same cascade, ADR-004)
* No mine coordinate appears in either revealed set
* The container exits with code `0`

### SCENARIO 2: The deterministic flood-fill test runs in the pre-commit hook and CI

**Scenario ID**: GAME-INFRA-002.1-S2

**GIVEN**
* The same image and the repo's pre-commit `docker-test` hook and `.github/workflows/ci.yml`

**WHEN**
* The pre-commit `docker-test` hook fires on a commit touching `minesweeper/game/engine.py` or `tests/game/test_engine.py`

**THEN**
* The hook runs `docker build -t kata-tests . && docker run --rm kata-tests` and both commands exit with code `0`, the flood-fill determinism test included

**WHEN**
* The GitHub Actions workflow runs the `docker-test` job

**THEN**
* The `docker run` step exits with code `0` and the flood-fill determinism test is reported as passed in the workflow log

---

## GAME-INFRA-002.2–002.4: N/A — covered by the GAME-STORY-001 INFRA stories

**Parent**: GAME-STORY-002
**Architecture References**:
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)

* **INFRA .2 (test execution in Docker)**: N/A — no new container, command, or test-discovery surface. The flood-fill tests live in the already-mirrored `tests/game/test_engine.py` and run under the existing `docker run --rm kata-tests` command defined by GAME-INFRA-001.2.
* **INFRA .3 (data store / event handling)**: N/A — flood-fill changes only the in-memory `GameState`; it opens no file and no event channel. The no-disk guarantee of GAME-INFRA-001.3 (S1) already asserts that `GameEngine.apply` writes nothing, and the cascade is part of that same `apply` call. The GameLoop command cycle is CLI-STORY-004.
* **INFRA .4 (monitoring / observability)**: N/A — the cascade adds no logging, error message, or exit-code behavior. `GameEngine` stays silent (§8.4, GAME-INFRA-001.4 S1); the only new failure mode, an out-of-bounds reveal, is already specified by GAME-STORY-001 S3 and GAME-INFRA-001.4 S2.

---

# GAME-STORY-004: Detect win when all safe cells are revealed

**Priority**: SUPPORTING
**Architecture References**:
- [01 §1.2 Requirements Overview — F6](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [01 §1.3 Quality Goals — Correctness](../../architecture/01-introduction-and-goals.md#13-quality-goals-top-priorities)
- [05 §5.3 Component Level — Domain Core](../../architecture/05-building-block-view.md#53-component-level--domain-core)
- [06 §6.5 Scenario 4 — Win and Persist Best Time](../../architecture/06-runtime-view.md#65-scenario-4--win-and-persist-best-time)
- [08 §8.1 Domain Modeling — Stateless transitions, immutability](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q2 — Correctness (Q2.3 exact win/lose)](../../architecture/10-quality-requirements.md#q2--correctness-priority-2)
- [12 §12.1 Domain Terms — Win, Safe cell, Reveal, Status, Flag](../../architecture/12-glossary.md#121-domain-terms-the-game)
- [12 §12.2 Code/Model Terms — GameState, GameEngine, Action](../../architecture/12-glossary.md#122-codemodel-terms)

## Original Story

AS A Player
I WANT the game to detect that I have won as soon as I reveal the last safe cell
SO THAT the game ends with status `won` immediately after the winning move, without requiring a separate check

Win is defined as: every non-mine cell (`board.at(r, c) != "*"`) has visibility `"revealed"`.
Flagged safe cells do not satisfy the win condition; they must still be explicitly revealed.
Win detection runs inside `GameEngine.apply` after updating visibility — it is part of the same
pure `(state, action) → state` transition.

### SCENARIO 1: Revealing the last safe cell on a small board sets status to `won`

**Scenario ID**: GAME-STORY-004-S1

**GIVEN**
* A 2×2 `GameState` with mine at `(0,0)` and hint `Grid` `[["*","1"],["1","1"]]`
* Safe cells are `(0,1)`, `(1,0)`, `(1,1)` — three cells, all with hint `"1"`
* `(0,1)` and `(1,0)` are already `"revealed"`; `(1,1)` is `"hidden"`; `status == "playing"`

**WHEN**
* `GameEngine.apply(state, Reveal(1, 1))` is called (the last hidden safe cell)

**THEN**
* `next.visibility_at(1, 1) == "revealed"`
* `next.status == "won"` (all three safe cells are now revealed)
* `next.visibility_at(0, 0) == "hidden"` (the mine is not auto-revealed on win)
* The original `state.status == "playing"` (input unchanged)

### SCENARIO 2: Flood-fill that reveals all safe cells in one move sets status to `won`

**Scenario ID**: GAME-STORY-004-S2

**GIVEN**
* A 3×3 `GameState` with a single mine at `(2,2)` and hint `Grid` `[["0","0","0"],["0","1","1"],["0","1","*"]]`
* Every cell is `"hidden"` and `status == "playing"`
* The 8 safe cells are: `(0,0)`, `(0,1)`, `(0,2)`, `(1,0)`, `(1,1)`, `(1,2)`, `(2,0)`, `(2,1)`

**WHEN**
* `GameEngine.apply(state, Reveal(0, 0))` is called (cell `(0,0)` has hint `"0"`)

**THEN**
* The flood-fill cascade reveals all 8 safe cells in one transition:
  `visibility_at(r, c) == "revealed"` for every `(r, c)` in `{(0,0),(0,1),(0,2),(1,0),(1,1),(1,2),(2,0),(2,1)}`
* `next.status == "won"` (all safe cells revealed by the cascade)
* `next.visibility_at(2, 2) == "hidden"` (the mine is not revealed)
* The original `state.status == "playing"` (input unchanged)

### SCENARIO 3: A flagged safe cell prevents win detection; revealing it then wins

**Scenario ID**: GAME-STORY-004-S3

**GIVEN**
* The 2×2 `GameState` from SCENARIO 1 (mine at `(0,0)`, hints `[["*","1"],["1","1"]]`)
* `(0,1)` and `(1,0)` are `"revealed"`; `(1,1)` is `"flagged"`; `status == "playing"`

**WHEN**
* `GameEngine.apply(state, Reveal(0, 1))` is called — `(0,1)` is already `"revealed"` (no-op)

**THEN**
* `next.status == "playing"` (the flagged cell `(1,1)` is not `"revealed"`, so the win condition is not met)
* `next.visibility_at(1, 1) == "flagged"` (unchanged)

**WHEN**
* `GameEngine.apply(state_with_flag, Reveal(1, 1))` is called on the state where `(1,1)` is `"flagged"`

**THEN**
* `next2.visibility_at(1, 1) == "revealed"` (reveal overrides the flag)
* `next2.status == "won"` (all three safe cells are now revealed)

---

## FE: N/A — win detection is a pure domain concern

**Parent**: GAME-STORY-004

Win detection is computed inside `GameEngine.apply` as part of the pure `(state, action) → state`
transition: after updating visibility, the engine checks whether every non-mine cell is revealed
and sets `status = "won"` if so. The Presentation layer reads the returned `status` field and
reacts (render the board, show a win message, stop the loop, offer restart — CLI-STORY-004), but
adds no win-detection logic of its own. No FE sub-story exists for this story.

---

## GAME-BE-004.1: GameEngine.apply — win detection after reveal

**Parent**: GAME-STORY-004
**Component**: GameEngine (`game/engine.py`)
**Architecture References**:
- [01 §1.2 Requirements Overview — F6](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.3 Component Level — Domain Core](../../architecture/05-building-block-view.md#53-component-level--domain-core)
- [06 §6.5 Scenario 4 — Win and Persist Best Time](../../architecture/06-runtime-view.md#65-scenario-4--win-and-persist-best-time)
- [08 §8.1 Domain Modeling — Stateless transitions](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q2 — Q2.3 exact win/lose](../../architecture/10-quality-requirements.md#q2--correctness-priority-2)
- [10 §10.2 Q1 — Q1.3 BDD-ready transition](../../architecture/10-quality-requirements.md#q1--testability--determinism-priority-1)
- [12 §12.1 Domain Terms — Win, Safe cell, Flag](../../architecture/12-glossary.md#121-domain-terms-the-game)
- [12 §12.2 Code/Model Terms — GameEngine, GameState](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT `GameEngine.apply` to set `status = "won"` when every non-mine cell has visibility `"revealed"` after a reveal transition
SO THAT win detection is an atomic, BDD-ready part of the pure `(state, action) → state` function (goals F6, Q2.3)

### SCENARIO 1: Last safe cell revealed — status transitions from `playing` to `won`

**Scenario ID**: GAME-BE-004.1-S1

**GIVEN**
* A 2×2 `GameState`: mine at `(0,0)`, hints `[["*","1"],["1","1"]]`
* `(0,1)` and `(1,0)` are `"revealed"`; `(1,1)` is `"hidden"`; `status == "playing"`
* (Constructed as `state = GameState(board, hints, (("hidden","revealed"),("revealed","hidden")), "playing")`)

**WHEN**
* `next = GameEngine.apply(state, Reveal(1, 1))`

**THEN**
* `next.visibility_at(1, 1) == "revealed"`
* `next.status == "won"`
* `next.visibility_at(0, 0) == "hidden"` (mine cell unchanged)
* `state.status == "playing"` (the input state is not mutated)
* `GameEngine.apply` performs no I/O, writes no file, and uses no randomness

### SCENARIO 2: Revealing a non-last safe cell leaves status as `playing`

**Scenario ID**: GAME-BE-004.1-S2

**GIVEN**
* The same 2×2 `GameState`: all cells `"hidden"`, `status == "playing"`

**WHEN**
* `next = GameEngine.apply(state, Reveal(0, 1))` (reveals one of three safe cells)

**THEN**
* `next.visibility_at(0, 1) == "revealed"`
* `next.status == "playing"` (two safe cells — `(1,0)` and `(1,1)` — are still `"hidden"`)
* `state.status == "playing"` (input unchanged)

### SCENARIO 3: Flood-fill that covers all safe cells wins in one transition

**Scenario ID**: GAME-BE-004.1-S3

**GIVEN**
* A 3×3 `GameState` with a single mine at `(2,2)` and hints `[["0","0","0"],["0","1","1"],["0","1","*"]]`
* All cells `"hidden"`, `status == "playing"`

**WHEN**
* `next = GameEngine.apply(state, Reveal(0, 0))` (hint `"0"` → flood-fill cascades through all 8 safe cells)

**THEN**
* `next.status == "won"`
* `next.visibility_at(r, c) == "revealed"` for every safe cell in `{(0,0),(0,1),(0,2),(1,0),(1,1),(1,2),(2,0),(2,1)}`
* `next.visibility_at(2, 2) == "hidden"` (mine not revealed)
* The transition is deterministic: calling `GameEngine.apply` again with the same inputs returns a state equal to `next`

### SCENARIO 4: A flagged safe cell blocks win; revealing it then transitions to `won`

**Scenario ID**: GAME-BE-004.1-S4

**GIVEN**
* The 2×2 `GameState`: `(0,1)` and `(1,0)` are `"revealed"`; `(1,1)` is `"flagged"`; `status == "playing"`

**WHEN**
* `next = GameEngine.apply(state_flagged, Reveal(1, 1))`

**THEN**
* `next.visibility_at(1, 1) == "revealed"` (reveal overrides the `"flagged"` state)
* `next.status == "won"` (all three safe cells are now `"revealed"`)

### SCENARIO 5: Win detection does not fire when the game is already `won`

**Scenario ID**: GAME-BE-004.1-S5

**GIVEN**
* A `GameState` with `status == "won"` (all three safe cells already `"revealed"` on the 2×2 board)

**WHEN**
* `GameEngine.apply(won_state, Reveal(0, 1))` is called (the cell is already `"revealed"`)

**THEN**
* The returned state equals `won_state` (no-op: idempotent reveal on an already-revealed cell, §8.2)
* `next.status == "won"` (the `won` status is preserved, not reset)

---

## GAME-INFRA-004.1: Docker build — win-detection module present in the image

**Parent**: GAME-STORY-004
**Architecture References**:
- [02 §2.1 Technical Constraints — T1 Python 3.12, T2 stdlib only, T3 pytest test-only](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-001 Technology Stack](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)

AS A Developer
I WANT `docker build -t kata-tests .` to succeed with the win-detection logic inside `game/engine.py` present in the image and only pytest as a dependency
SO THAT the Docker image is a reproducible, self-contained test environment for the win-detection path

### SCENARIO 1: Docker build succeeds and win-detection test files are present in the image

**Scenario ID**: GAME-INFRA-004.1-S1

**GIVEN**
* The repo root contains a `Dockerfile` based on `python:3.12-slim`
* `requirements.txt` lists exactly one package: `pytest` (pinned, test-time only)
* `minesweeper/game/engine.py` contains the win-detection logic (status set to `"won"` after all safe cells are revealed)
* `tests/game/test_engine.py` contains the win-detection scenarios (convention C6, mirrors `game/engine.py`)

**WHEN**
* `docker build -t kata-tests .` is run from the repo root

**THEN**
* The build exits with code `0`
* `minesweeper/game/engine.py` is present inside the image at the expected path
* `tests/game/test_engine.py` is present inside the image (convention C6)
* No third-party runtime package beyond `pytest` is installed (the win-detection logic uses only `minesweeper.game.state` and the standard library)

---

## GAME-INFRA-004.2–004.4: N/A — covered by GAME-STORY-001 INFRA stories (same Docker image, no new files, no new logging)

**Parent**: GAME-STORY-004

These scenarios are covered by the already-implemented GAME-STORY-001 INFRA scenarios (GAME-INFRA-001.2, GAME-INFRA-001.3, GAME-INFRA-001.4): the `kata-tests` Docker image and its test wiring (`docker build -t kata-tests .`, `docker run --rm kata-tests` running `python -m pytest tests/`, the pre-commit `docker-test` hook and the GitHub Actions workflow) already exist and run the win-detection tests, because win detection adds no new modules under `minesweeper/` or `tests/` — the transition lives inside the existing `GameEngine.apply` and is exercised by the existing `tests/game/test_engine.py`. Win detection introduces no data store (the win is an in-memory `GameState` transition only, already proven in-memory by GAME-INFRA-001.3) and no logging (the domain stays silent per chapter 8.4, already proven by GAME-INFRA-001.4), so no new INFRA work is required for GAME-STORY-004.

---

# GAME-STORY-005: Detect loss when a mine is revealed

**Priority**: SUPPORTING
**Architecture References**:
- [01 §1.2 Requirements Overview — F7](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [01 §1.3 Quality Goals — Correctness](../../architecture/01-introduction-and-goals.md#13-quality-goals-top-priorities)
- [05 §5.3 Component Level — Domain Core](../../architecture/05-building-block-view.md#53-component-level--domain-core)
- [06 §6.4 Scenario 3 — Reveal a Mine — Lose](../../architecture/06-runtime-view.md#64-scenario-3--reveal-a-mine--lose)
- [08 §8.1 Domain Modeling — Stateless transitions, immutability](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q2 — Correctness (Q2.3 exact win/lose)](../../architecture/10-quality-requirements.md#q2--correctness-priority-2)
- [12 §12.1 Domain Terms — Mine, Reveal, Status, Lose](../../architecture/12-glossary.md#121-domain-terms-the-game)
- [12 §12.2 Code/Model Terms — GameState, GameEngine, Action](../../architecture/12-glossary.md#122-codemodel-terms)

## Original Story

AS A Player
I WANT the game to detect that I have revealed a mine immediately
SO THAT the game ends with status `lost` without further moves

Loss is defined as: a `Reveal` action targets a cell where `board.at(r, c) == "*"`.
Loss detection runs inside `GameEngine.apply` as part of the same pure
`(state, action) → state` transition; once the status is `lost`, the state is terminal.

### SCENARIO 1: Revealing a mine sets status to `lost` and cascades nothing

**Scenario ID**: GAME-STORY-005-S1

**GIVEN**
* A 2×2 `GameState` with mine at `(0,0)` and hint `Grid` `[["*","1"],["1","1"]]`
* `(0,1)` is already `"revealed"`; `(1,0)` and `(1,1)` are `"hidden"`; `status == "playing"`

**WHEN**
* `GameEngine.apply(state, Reveal(0, 0))` is called (the mine cell)

**THEN**
* `next.visibility_at(0, 0) == "revealed"`
* `next.status == "lost"`
* `next.visibility_at(1, 0) == "hidden"` and `next.visibility_at(1, 1) == "hidden"` (no cascade on loss)
* The original `state.status == "playing"` (input unchanged)

### SCENARIO 2: Applying an action to an already-lost state is an idempotent no-op

**Scenario ID**: GAME-STORY-005-S2

**GIVEN**
* A `GameState` from SCENARIO 1 after the mine reveal: `status == "lost"`, `(0,0)` `"revealed"`

**WHEN**
* `GameEngine.apply(lost_state, Reveal(1, 1))` is called (any further action)

**THEN**
* The returned state equals `lost_state` (terminal state, no further moves)
* `next.status == "lost"` (status preserved, not reset)
* `next.visibility_at(1, 1) == "hidden"` (the safe cell is not revealed)

---

## FE: N/A — loss detection is a pure domain concern

**Parent**: GAME-STORY-005

Loss detection is computed inside `GameEngine.apply` as part of the pure `(state, action) → state`
transition: when a `Reveal` action targets a mine cell, the engine sets `status = "lost"` and returns
the terminal state. The Presentation layer reads the returned `status` field and reacts (render the
board, show a loss message, stop the loop, offer restart — CLI-STORY-004), but adds no
loss-detection logic of its own. No FE sub-story exists for this story.

---

## GAME-BE-005.1: GameEngine.apply — loss detection on mine reveal

**Parent**: GAME-STORY-005
**Component**: GameEngine (`game/engine.py`)
**Architecture References**:
- [01 §1.2 Requirements Overview — F7](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.3 Component Level — Domain Core](../../architecture/05-building-block-view.md#53-component-level--domain-core)
- [06 §6.4 Scenario 3 — Reveal a Mine — Lose](../../architecture/06-runtime-view.md#64-scenario-3--reveal-a-mine--lose)
- [08 §8.1 Domain Modeling — Stateless transitions](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q2 — Q2.3 exact win/lose](../../architecture/10-quality-requirements.md#q2--correctness-priority-2)
- [10 §10.2 Q1 — Q1.3 BDD-ready transition](../../architecture/10-quality-requirements.md#q1--testability--determinism-priority-1)
- [12 §12.1 Domain Terms — Mine, Reveal, Status, Lose](../../architecture/12-glossary.md#121-domain-terms-the-game)
- [12 §12.2 Code/Model Terms — GameEngine, GameState](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT `GameEngine.apply` to set `status = "lost"` when a `Reveal` action targets a mine cell, and to treat a lost state as terminal
SO THAT loss detection is an atomic, BDD-ready part of the pure `(state, action) → state` function (goals F7, Q2.3)

### SCENARIO 1: Mine reveal — status transitions from `playing` to `lost`, no safe-cell cascade

**Scenario ID**: GAME-BE-005.1-S1

**GIVEN**
* A 2×2 `GameState`: mine at `(0,0)`, hints `[["*","1"],["1","1"]]`
* `(0,1)` is `"revealed"`; `(1,0)` and `(1,1)` are `"hidden"`; `status == "playing"`

**WHEN**
* `next = GameEngine.apply(state, Reveal(0, 0))`

**THEN**
* `next.visibility_at(0, 0) == "revealed"` (the mine cell itself)
* `next.status == "lost"`
* `next.visibility_at(1, 0) == "hidden"` and `next.visibility_at(1, 1) == "hidden"` (no cascade on loss)
* No mine is auto-revealed anywhere else: `next.visibility_at` of any other cell is unchanged (on this board the mine at `(0,0)` is the only one, and it was the target)
* `state.status == "playing"` (the input state is not mutated)
* `GameEngine.apply` performs no I/O, writes no file, and uses no randomness

### SCENARIO 2: Lost-state guard — apply on `status == "lost"` returns the same state

**Scenario ID**: GAME-BE-005.1-S2

**GIVEN**
* The `GameState` from SCENARIO 1 after the mine reveal: `status == "lost"`, `(0,0)` `"revealed"`, safe cells `"hidden"`

**WHEN**
* `next = GameEngine.apply(lost_state, Reveal(1, 1))`

**THEN**
* `next == lost_state` (the returned state is equal to the input; the lost state is terminal)
* `next.status == "lost"`
* `next.visibility_at(1, 1) == "hidden"` (the safe cell is not revealed)

**WHEN**
* `next2 = GameEngine.apply(fresh_state, Reveal(0, 1))` on a non-lost 2×2 state (mine at `(0,0)`, all cells `"hidden"`, `status == "playing"`)

**THEN**
* `next2.status == "playing"` (revealing a safe cell that does not finish the board keeps the game running; loss does not fire on safe reveals)

---

## GAME-INFRA-005.1: Docker build — loss-detection module present in the image

**Parent**: GAME-STORY-005
**Architecture References**:
- [02 §2.1 Technical Constraints — T1 Python 3.12, T2 stdlib only, T3 pytest test-only](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-001 Technology Stack](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)

AS A Developer
I WANT `docker build -t kata-tests .` to succeed with the loss-detection logic inside `game/engine.py` present in the image and only pytest as a dependency
SO THAT the Docker image is a reproducible, self-contained test environment for the loss-detection path

### SCENARIO 1: Docker build succeeds and loss-detection test files are present in the image

**Scenario ID**: GAME-INFRA-005.1-S1

**GIVEN**
* The repo root contains a `Dockerfile` based on `python:3.12-slim`
* `requirements.txt` lists exactly one package: `pytest` (pinned, test-time only)
* `minesweeper/game/engine.py` contains the loss-detection logic (status set to `"lost"` when a reveal targets a mine)
* `tests/game/test_engine.py` contains the loss-detection scenarios (convention C6, mirrors `game/engine.py`)

**WHEN**
* `docker build -t kata-tests .` is run from the repo root

**THEN**
* The build exits with code `0`
* `minesweeper/game/engine.py` is present inside the image at the expected path
* `tests/game/test_engine.py` is present inside the image (convention C6)
* No third-party runtime package beyond `pytest` is installed (the loss-detection logic uses only `minesweeper.game.state` and the standard library)

---

## GAME-INFRA-005.2–005.4: N/A — covered by GAME-STORY-001 INFRA stories (same Docker image, no new files, no new logging)

**Parent**: GAME-STORY-005

These scenarios are covered by the already-implemented GAME-STORY-001 INFRA scenarios (GAME-INFRA-001.2, GAME-INFRA-001.3, GAME-INFRA-001.4): the `kata-tests` Docker image and its test wiring (`docker build -t kata-tests .`, `docker run --rm kata-tests` running `python -m pytest tests/`, the pre-commit `docker-test` hook and the GitHub Actions workflow) already exist and run the loss-detection tests, because loss detection adds no new modules under `minesweeper/` or `tests/` — the transition lives inside the existing `GameEngine.apply` and is exercised by the existing `tests/game/test_engine.py`. Loss detection introduces no data store (the lost status is an in-memory `GameState` transition only, already proven in-memory by GAME-INFRA-001.3) and no logging (the domain stays silent per chapter 8.4, already proven by GAME-INFRA-001.4), so no new INFRA work is required for GAME-STORY-005.

---

# GAME-STORY-003: Flag and unflag suspected mines

**Priority**: SUPPORTING
**Architecture References**:
- [01 §1.2 Requirements Overview — F5, F6](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [01 §1.3 Quality Goals — Correctness](../../architecture/01-introduction-and-goals.md#13-quality-goals-top-priorities)
- [05 §5.3 Component Level — Domain Core](../../architecture/05-building-block-view.md#53-component-level--domain-core)
- [06 §6.6 Other Runtime Flows — Flag / unflag](../../architecture/06-runtime-view.md#66-other-runtime-flows-text-only)
- [08 §8.1 Domain Modeling — Stateless transitions, immutability](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [08 §8.2 Error Handling — out-of-bounds is a domain error](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [12 §12.1 Domain Terms — Flag, Status](../../architecture/12-glossary.md#121-domain-terms-the-game)
- [12 §12.2 Code/Model Terms — GameState, GameEngine, Action](../../architecture/12-glossary.md#122-codemodel-terms)

## Original Story

AS A Player
I WANT to flag a hidden cell I suspect is a mine, and remove the flag again
SO THAT I can mark my deductions without revealing anything

A `Flag(row, col)` action is a toggle handled by the same pure `GameEngine.apply`
`(state, action) → state` transition as `Reveal`
([§6.6](../../architecture/06-runtime-view.md#66-other-runtime-flows-text-only)): a `"hidden"` cell
becomes `"flagged"`, a `"flagged"` cell becomes `"hidden"`, and a `"revealed"` cell is unchanged.
Flags never reveal and never affect win/lose (F5, F6): flagging every mine does not win, and the
status is never changed by a `Flag`. A `Flag` on a `won` or `lost` state is an idempotent no-op, and
an out-of-bounds `Flag` raises `CellOutOfBoundsError` exactly like an out-of-bounds `Reveal`. The
already-implemented rule that a `Reveal` on a flagged cell reveals it (GAME-BE-004.1-S4) is kept.
In the CLI, `flag r c` / `f r c` now toggles the `F` marker that the Renderer already draws
(CLI-STORY-002) instead of being applied as a reveal.

### SCENARIO 1: Flagging a hidden cell marks it, flagging it again removes the mark

**Scenario ID**: GAME-STORY-003-S1

**GIVEN**
* A 2×2 `GameState` with mine at `(0,0)` and hint `Grid` `[["*","1"],["1","1"]]`
* All cells are `"hidden"`; `status == "playing"`

**WHEN**
* `flagged = GameEngine.apply(state, Flag(0, 0))`
* `unflagged = GameEngine.apply(flagged, Flag(0, 0))`

**THEN**
* `flagged.visibility_at(0, 0) == "flagged"` and every other cell is still `"hidden"`
* `flagged.status == "playing"` (flagging the only mine does not win)
* `unflagged == state` (the toggle returns to the original state)
* The original `state.visibility_at(0, 0) == "hidden"` (input unchanged)

### SCENARIO 2: A flag on a revealed cell or on a finished game changes nothing

**Scenario ID**: GAME-STORY-003-S2

**GIVEN**
* The same 2×2 board; `(0,1)` is `"revealed"`, the rest `"hidden"`, `status == "playing"`
* A `lost_state` of the same board with `(0,0)` `"revealed"` and `status == "lost"`

**WHEN**
* `GameEngine.apply(state, Flag(0, 1))` and `GameEngine.apply(lost_state, Flag(1, 1))` are called

**THEN**
* The first call returns a state equal to `state` (`(0,1)` stays `"revealed"`)
* The second call returns a state equal to `lost_state` (`(1,1)` stays `"hidden"`, status `"lost"`)

---

## GAME-BE-003.1: GameEngine.apply — flag toggle transition

**Parent**: GAME-STORY-003
**Component**: GameEngine (`game/engine.py`)
**Architecture References**:
- [01 §1.2 Requirements Overview — F5, F6](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.3 Component Level — Domain Core](../../architecture/05-building-block-view.md#53-component-level--domain-core)
- [06 §6.6 Other Runtime Flows — Flag / unflag](../../architecture/06-runtime-view.md#66-other-runtime-flows-text-only)
- [08 §8.1 Domain Modeling — Stateless transitions](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-004 Deterministic Domain via Injected Seed and Immutable Transitions](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [12 §12.2 Code/Model Terms — GameEngine, GameState](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT `GameEngine.apply` to accept a `Flag` action and toggle the target cell between `"hidden"` and `"flagged"`
SO THAT flagging is part of the same pure, BDD-ready `(state, action) → state` function as revealing (goal F5)

### SCENARIO 1: A hidden cell becomes flagged; nothing else changes

**Scenario ID**: GAME-BE-003.1-S1

**GIVEN**
* A 3×3 `GameState`: mines at `(0,0)` and `(2,2)`, all cells `"hidden"`, `status == "playing"`

**WHEN**
* `next = GameEngine.apply(state, Flag(1, 1))`

**THEN**
* `next.visibility_at(1, 1) == "flagged"`
* Every other cell is still `"hidden"` and `next.status == "playing"`
* `state.visibility_at(1, 1) == "hidden"` (the input state is not mutated)
* `GameEngine.apply` performs no I/O, writes no file, and uses no randomness

### SCENARIO 2: A flagged cell becomes hidden again

**Scenario ID**: GAME-BE-003.1-S2

**GIVEN**
* The 3×3 `GameState` of SCENARIO 1 with `(1,1)` `"flagged"`

**WHEN**
* `next = GameEngine.apply(flagged_state, Flag(1, 1))`

**THEN**
* `next.visibility_at(1, 1) == "hidden"`
* `next` equals the all-hidden initial state

### SCENARIO 3: Revealed cells, finished games and out-of-bounds targets

**Scenario ID**: GAME-BE-003.1-S3

**GIVEN**
* The 2×2 board with mine at `(0,0)`: one `playing` state with `(0,1)` `"revealed"`, one `won` state and one `lost` state

**WHEN**
* `Flag(0, 1)` is applied to the `playing` state, `Flag(0, 0)` to the `won` state and `Flag(1, 1)` to the `lost` state
* `Flag(2, 0)` is applied to the `playing` state

**THEN**
* Each of the first three calls returns a state equal to its input
* `Flag(2, 0)` raises `CellOutOfBoundsError`

### SCENARIO 4: Flagging every mine does not win the game

**Scenario ID**: GAME-BE-003.1-S4

**GIVEN**
* The 3×3 `GameState` of SCENARIO 1 (mines at `(0,0)` and `(2,2)`, all `"hidden"`)

**WHEN**
* `Flag(0, 0)` and then `Flag(2, 2)` are applied

**THEN**
* Both mine cells are `"flagged"` and `next.status == "playing"` (only revealing every safe cell wins, F6)

---

## GAME-FE-003.1: CLI — the flag command toggles the `F` marker

**Parent**: GAME-STORY-003
**Component**: GameLoop (`cli/loop.py`), Renderer (`cli/renderer.py`)
**Architecture References**:
- [05 §5.4 Presentation context — GameLoop, Renderer](../../architecture/05-building-block-view.md#presentation-context)
- [06 §6.6 Other Runtime Flows — Flag / unflag](../../architecture/06-runtime-view.md#66-other-runtime-flows-text-only)
- [08 §8.4 Logging and Diagnostics — board on stdout](../../architecture/08-cross-cutting-concepts.md#84-logging-and-diagnostics)

AS A Player
I WANT `f r c` typed in the game loop to show `F` on that cell and a second `f r c` to remove it
SO THAT I can see my flags on the board and correct them

### SCENARIO 1: `f 0 0` twice in a seeded session shows then removes the `F`

**Scenario ID**: GAME-FE-003.1-S1

**GIVEN**
* A `GameSession(rows=3, cols=3, mines=1, seed=42)` (mine at `(0,1)`) driven by `GameLoop.run`
* `stdin` supplies the lines `f 0 1`, `f 0 1`, `quit`

**WHEN**
* `GameLoop.run(session, stdin, stdout)` runs to completion

**THEN**
* It returns `0`
* The second rendered board has `F` at row 0, column 1 and every other cell `.`
* The third rendered board is identical to the opening board (all `.`)
* No cell was revealed and the status line stays `status: playing`

---

## GAME-INFRA-003.1: Docker build — flag logic present in the image

**Parent**: GAME-STORY-003
**Architecture References**:
- [02 §2.1 Technical Constraints — T1 Python 3.12, T2 stdlib only, T3 pytest test-only](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)

AS A Developer
I WANT `docker build -t kata-tests .` to succeed with the flag logic inside `game/engine.py`
SO THAT the flag tests run in the same reproducible container as every other domain test

### SCENARIO 1: The image contains the flag logic and its tests

**Scenario ID**: GAME-INFRA-003.1-S1

**GIVEN**
* `minesweeper/game/engine.py` handles `Flag` actions and imports only `minesweeper.game.state` and the standard library
* `tests/game/test_engine.py` contains the flag scenarios (convention C6)

**WHEN**
* `docker build -t kata-tests .` and `docker run --rm kata-tests` are run

**THEN**
* The build exits `0` and the flag tests are collected and pass inside the image
* No third-party runtime package beyond `pytest` is installed

---

## GAME-INFRA-003.2–003.4: N/A — covered by GAME-STORY-001 INFRA stories (same Docker image, no new files, no new logging)

**Parent**: GAME-STORY-003

These scenarios are covered by the already-implemented GAME-STORY-001 INFRA scenarios (GAME-INFRA-001.2, GAME-INFRA-001.3, GAME-INFRA-001.4): the `kata-tests` image, the pre-commit `docker-test` hook and the GitHub Actions workflow already run `tests/game/test_engine.py`. The flag toggle adds no new module, no data store (it is an in-memory `GameState` transition) and no logging (the domain stays silent per chapter 8.4), so no new INFRA work is required for GAME-STORY-003.

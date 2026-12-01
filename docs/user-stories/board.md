# BOARD-STORY-001: Generate a deterministic board from an injected seed

**Priority**: CORE (Pareto 20%)
**Architecture References**:
- [01 §1.2 Requirements Overview — F2](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [01 §1.3 Quality Goals — Testability/Determinism](../../architecture/01-introduction-and-goals.md#13-quality-goals-top-priorities)
- [05 §5.3 Board context](../../architecture/05-building-block-view.md#board-context)
- [06 §6.2 Scenario 1 — Start a New Game](../../architecture/06-runtime-view.md#62-scenario-1--start-a-new-game)
- [09 ADR-004 Deterministic Domain via Injected Seed](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q1 — Testability/Determinism (Q1.2 reproducible board)](../../architecture/10-quality-requirements.md#q1--testability--determinism-priority-1)

## Original Story

AS A Player
I WANT a board of my chosen rows, columns, and mine count generated from a seed I can reuse
SO THAT I get a reproducible game whose layout I can replay, share, and test deterministically

### SCENARIO 1: Same seed yields a board with the requested dimensions and mine count

**Scenario ID**: BOARD-STORY-001-S1

**GIVEN**
* The `BoardGenerator` component and a `random.Random(42)` instance

**WHEN**
* `BoardGenerator.generate(rows=3, cols=3, mines=2, rng=random.Random(42))` is called once, and called a second time with an identical `random.Random(42)`

**THEN**
* Both calls return a `Grid` whose `dimensions` equal `(3, 3)`
* Each returned `Grid` contains exactly `2` cells equal to `"*"` (mines) and `7` cells equal to `"."` (safe)
* The two returned `Grid` values are equal (`grid_a == grid_b`)
* `BoardGenerator.generate` reads randomness only from the injected `rng`: reseeding the module-level `random` between the two calls does not change the returned `Grid`

### SCENARIO 2: Boundary mine counts (0 mines and mines == cells) are valid

**Scenario ID**: BOARD-STORY-001-S2

**GIVEN**
* The `BoardGenerator` component and a `random.Random` instance

**WHEN**
* `BoardGenerator.generate(rows=1, cols=1, mines=0, rng=random.Random(7))` is called

**THEN**
* The returned `Grid` has `dimensions == (1, 1)`, `0` cells equal to `"*"`, and `1` cell equal to `"."`

**WHEN**
* `BoardGenerator.generate(rows=3, cols=3, mines=9, rng=random.Random(1))` is called (`mines == rows*cols`, the maximum allowed by the invariant)

**THEN**
* The returned `Grid` has `dimensions == (3, 3)`, exactly `9` cells equal to `"*"`, and `0` cells equal to `"."`

### SCENARIO 3: Invalid configuration raises a domain exception

**Scenario ID**: BOARD-STORY-001-S3

**GIVEN**
* The `BoardGenerator` component and a `random.Random` instance

**WHEN**
* `BoardGenerator.generate(rows=3, cols=3, mines=10, rng=random.Random(1))` is called (`mines > rows*cols`)

**THEN**
* A domain exception (`InvalidBoardConfig`) is raised
* No `Grid` is returned

**WHEN**
* `BoardGenerator.generate(rows=0, cols=3, mines=2, rng=random.Random(1))` is called (zero rows)

**THEN**
* `InvalidBoardConfig` is raised

**WHEN**
* `BoardGenerator.generate(rows=3, cols=3, mines=-1, rng=random.Random(1))` is called (negative mine count)

**THEN**
* `InvalidBoardConfig` is raised

---

## FE: N/A — board generation is a pure domain concern

**Parent**: BOARD-STORY-001

The mine-layout `Grid` is an internal domain value object; the Presentation layer never renders or parses it directly. The player's size/mines/seed input and the call to `BoardGenerator.generate(...)` are owned by CLI-STORY-001 (start a new game) and the loop orchestration in CLI-STORY-004. The `Grid` reaches the terminal only indirectly, as part of a `GameState` rendered by CLI-STORY-002. No distinct FE sub-story exists for this story.

---

## BOARD-BE-001.1: Grid — immutable 2D value object

**Parent**: BOARD-STORY-001
**Component**: Grid (`board/grid.py`)
**Architecture References**:
- [05 §5.3 Board context — Grid](../../architecture/05-building-block-view.md#board-context)
- [08 §8.1 Domain Modeling — Immutability, value objects at seams](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [12 §12.2 Code/Model Terms — Grid](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT an immutable `Grid` value object that holds dimensions and per-cell values
SO THAT the mine layout and the later hint field can be passed between contexts safely without aliasing or mutation

### SCENARIO 1: Construction and cell access

**Scenario ID**: BOARD-BE-001.1-S1

**GIVEN**
* A 3x3 layout with mines at `(0,0)` and `(2,2)`, supplied as rows `[["*",".","."], [".",".","."], [".",".","*"]]`

**WHEN**
* `grid = Grid(rows=3, cols=3, cells=[["*",".","."], [".",".","."], [".",".","*"]])` is constructed

**THEN**
* `grid.rows == 3` and `grid.cols == 3`
* `grid.dimensions == (3, 3)`
* `grid.at(0, 0) == "*"`
* `grid.at(2, 2) == "*"`
* `grid.at(1, 1) == "."`

### SCENARIO 2: Immutability and value equality

**Scenario ID**: BOARD-BE-001.1-S2

**GIVEN**
* `grid_a = Grid(3, 3, [["*",".","."], [".",".","."], [".",".","*"]])`
* `grid_b = Grid(3, 3, [["*",".","."], [".",".","."], [".",".","*"]])`

**WHEN**
* `grid_a` and `grid_b` are compared

**THEN**
* `grid_a == grid_b` (value equality by contents)
* `hash(grid_a) == hash(grid_b)` (usable as a dict key / in sets)

**WHEN**
* An attempt is made to mutate a cell via `grid_a.cells[0][0] = "."`

**THEN**
* `TypeError` is raised (the `cells` container is immutable, e.g. a tuple of tuples)
* After the attempt, `grid_a.at(0, 0) == "*"` still holds (the value object is unchanged)

### SCENARIO 3: Shape mismatch and out-of-bounds access raise

**Scenario ID**: BOARD-BE-001.1-S3

**GIVEN**
* The `Grid` constructor

**WHEN**
* `Grid(rows=3, cols=3, cells=[["*",".","."], [".","."]])` is constructed (9 cells expected, only 5 supplied)

**THEN**
* `ValueError` is raised

**WHEN**
* `grid.at(5, 5)` is called on a 3x3 `Grid`

**THEN**
* `IndexError` is raised

---

## BOARD-BE-001.2: BoardGenerator — deterministic mine layout from an injected RNG

**Parent**: BOARD-STORY-001
**Component**: BoardGenerator (`board/generator.py`)
**Architecture References**:
- [01 §1.2 Requirements Overview — F2](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [02 §2.1 Technical Constraints — T6 injected random.Random, no module-level random.*](../../architecture/02-constraints.md#21-technical-constraints)
- [05 §5.3 Board context — BoardGenerator](../../architecture/05-building-block-view.md#board-context)
- [06 §6.2 Scenario 1 — Start a New Game](../../architecture/06-runtime-view.md#62-scenario-1--start-a-new-game)
- [08 §8.1 Domain Modeling — Injected randomness](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-004 Deterministic Domain via Injected Seed](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q1 — Q1.2 reproducible board](../../architecture/10-quality-requirements.md#q1--testability--determinism-priority-1)
- [12 §12.2 Code/Model Terms — BoardGenerator, Seed](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT `BoardGenerator.generate(rows, cols, mines, rng)` to return a mine-layout `Grid` using only the injected `random.Random`
SO THAT the board is reproducible for a given seed and the domain stays free of hidden randomness

### SCENARIO 1: Deterministic layout with exact mine count

**Scenario ID**: BOARD-BE-001.2-S1

**GIVEN**
* `rng = random.Random(42)`

**WHEN**
* `g1 = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=rng)`
* `g2 = BoardGenerator.generate(rows=3, cols=3, mines=2, rng=random.Random(42))`

**THEN**
* `g1.dimensions == (3, 3)`
* `g1` has exactly `2` cells equal to `"*"` and `7` cells equal to `"."`
* `g1 == g2` (identical seed ⇒ identical layout)

**WHEN**
* The module-level `random` is reseeded to two different values between two otherwise identical calls of `BoardGenerator.generate(3, 3, 2, random.Random(42))`

**THEN**
* Both returned `Grid` values are equal (the generator does not read the module-level `random`)

### SCENARIO 2: Boundary mine counts are generated correctly

**Scenario ID**: BOARD-BE-001.2-S2

**GIVEN**
* The `BoardGenerator` component

**WHEN**
* `BoardGenerator.generate(rows=1, cols=1, mines=0, rng=random.Random(7))` is called

**THEN**
* The returned `Grid` has `dimensions == (1, 1)`, `0` cells equal to `"*"`, and `1` cell equal to `"."`

**WHEN**
* `BoardGenerator.generate(rows=3, cols=3, mines=9, rng=random.Random(1))` is called (`mines == rows*cols`)

**THEN**
* The returned `Grid` has exactly `9` cells equal to `"*"` and `0` cells equal to `"."`

### SCENARIO 3: Invalid configuration raises a domain exception

**Scenario ID**: BOARD-BE-001.2-S3

**GIVEN**
* The `BoardGenerator` component

**WHEN**
* `BoardGenerator.generate(rows=3, cols=3, mines=10, rng=random.Random(1))` is called (`mines > rows*cols`)

**THEN**
* `InvalidBoardConfig` is raised and no `Grid` is returned

**WHEN**
* `BoardGenerator.generate(rows=0, cols=3, mines=2, rng=random.Random(1))` is called (non-positive dimension)

**THEN**
* `InvalidBoardConfig` is raised

**WHEN**
* `BoardGenerator.generate(rows=3, cols=3, mines=-1, rng=random.Random(1))` is called (negative mine count)

**THEN**
* `InvalidBoardConfig` is raised

---

## BOARD-INFRA-001.1: Docker build — board modules are copied into the image; only pytest in requirements.txt

**Parent**: BOARD-STORY-001
**Architecture References**:
- [02 §2.1 Technical Constraints — T1 Python 3.12, T2 stdlib only, T3 pytest test-only](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C2 type hints, C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-001 Technology Stack](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)

AS A Developer
I WANT `docker build -t kata-tests .` to succeed from the repo root with the board modules present in the image
SO THAT the Docker image is a reproducible, self-contained test environment with no third-party runtime dependencies

### SCENARIO 1: Docker build succeeds with python:3.12-slim and only pytest as a dependency

**Scenario ID**: BOARD-INFRA-001.1-S1

**GIVEN**
* The repo root contains a `Dockerfile` based on `python:3.12-slim`
* `requirements.txt` lists exactly one package: `pytest` (pinned, test-time only)
* `minesweeper/board/` (including `grid.py` and `generator.py`) and `tests/board/` are present in the repo

**WHEN**
* `docker build -t kata-tests .` is run from the repo root

**THEN**
* The build exits with code `0`
* The image layer that runs `pip install -r requirements.txt` installs `pytest` and nothing else (no third-party runtime package)
* `minesweeper/board/grid.py` and `minesweeper/board/generator.py` are present inside the image at the expected paths
* `tests/board/test_grid.py` and `tests/board/test_generator.py` are present inside the image (convention C6)

### SCENARIO 2: Board modules import only the standard library inside the image

**Scenario ID**: BOARD-INFRA-001.1-S2

**GIVEN**
* The `kata-tests` image built in BOARD-INFRA-001.1-S1

**WHEN**
* `docker run --rm kata-tests python -c "import minesweeper.board.grid; import minesweeper.board.generator"` is run

**THEN**
* The command exits with code `0` (both modules are importable)
* Neither module triggers an `ImportError` for a missing third-party package (they import only `random` and `typing`)

---

## BOARD-INFRA-001.2: Test execution in Docker — pytest discovers and passes board tests; exits 0

**Parent**: BOARD-STORY-001
**Architecture References**:
- [02 §2.1 Technical Constraints — T1, T2, T3](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [04 §4.4 Key Strategic Choices — value objects, optional removable storage](../../architecture/04-solution-strategy.md#44-key-strategic-choices)
- [08 §8.1 Domain Modeling — Pure core, dependency direction](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-002 Hexagonal Architecture](../../architecture/09-architecture-decisions.md#adr-002-hexagonal-architecture-ports-and-adapters)

AS A Developer
I WANT `docker run --rm kata-tests` to run all board tests inside the container and exit with code `0`
SO THAT the same image verifies the board implementation in the pre-commit hook and in GitHub Actions

### SCENARIO 1: docker run executes pytest and exits 0

**Scenario ID**: BOARD-INFRA-001.2-S1

**GIVEN**
* The `kata-tests` image built in BOARD-INFRA-001.1-S1
* The `Dockerfile` sets the default command to `python -m pytest tests/`

**WHEN**
* `docker run --rm kata-tests` is run

**THEN**
* The container runs `python -m pytest tests/` and exits with code `0`
* pytest output (visible in the `docker run` terminal output) reports all board tests collected and passed, with `0` failures and `0` errors
* The container is removed after exit (`--rm` flag)

### SCENARIO 2: Test discovery mirrors source layout; same image runs in pre-commit and CI

**Scenario ID**: BOARD-INFRA-001.2-S2

**GIVEN**
* The `kata-tests` image and the repo's `.github/workflows/ci.yml` and pre-commit `docker-test` hook

**WHEN**
* pytest discovers tests inside the container

**THEN**
* `tests/board/test_grid.py` is discovered and mirrors `minesweeper/board/grid.py` (convention C6)
* `tests/board/test_generator.py` is discovered and mirrors `minesweeper/board/generator.py` (convention C6)
* No test file under `tests/board/` imports from `minesweeper.presentation` or from any third-party package other than `pytest`

**WHEN**
* The pre-commit `docker-test` hook fires on a commit touching `minesweeper/board/` or `tests/board/`

**THEN**
* The hook runs `docker build -t kata-tests . && docker run --rm kata-tests` and both commands exit with code `0`

**WHEN**
* The GitHub Actions workflow (`.github/workflows/ci.yml`) runs the `docker-test` job on Linux

**THEN**
* Both `docker build` and `docker run` steps exit with code `0` and the workflow job is marked green

---

## BOARD-INFRA-001.3: Data store — board state is in-memory only; proven by a test inside the container

**Parent**: BOARD-STORY-001
**Architecture References**:
- [02 §2.1 Technical Constraints — T4 no database, all persistence local file I/O (scores only)](../../architecture/02-constraints.md#21-technical-constraints)
- [04 §4.4 Key Strategic Choices — value objects, optional removable storage](../../architecture/04-solution-strategy.md#44-key-strategic-choices)
- [08 §8.1 Domain Modeling — Pure core, dependency direction](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-002 Hexagonal Architecture](../../architecture/09-architecture-decisions.md#adr-002-hexagonal-architecture-ports-and-adapters)

AS A Developer
I WANT a pytest test (running inside the Docker container) to prove that board generation writes nothing to disk
SO THAT the Board context's in-memory-only guarantee is enforced automatically on every `docker run`

### SCENARIO 1: pytest test inside the container verifies no file is written

**Scenario ID**: BOARD-INFRA-001.3-S1

**GIVEN**
* The `kata-tests` image and a pytest test in `tests/board/test_generator.py` that:
  1. records the file listing of a temporary directory (`tmp_path`) before calling `BoardGenerator.generate`
  2. calls `BoardGenerator.generate(rows=3, cols=3, mines=2, rng=random.Random(42))` with that directory as the working directory
  3. records the file listing after the call

**WHEN**
* `docker run --rm kata-tests` runs the full test suite inside the container

**THEN**
* The test passes: the before and after file listings are identical (no file created or written)
* The returned `Grid` is an in-memory immutable value object (the test asserts `grid.dimensions == (3, 3)` and that `grid` is an instance of `Grid`)
* The Board context never imports a storage adapter (a static-import assertion in the same test confirms no module under `board/` imports `pathlib`, `json`, `os`, or anything from `presentation`)

### SCENARIO 2: No scores file is written by the Board context

**Scenario ID**: BOARD-INFRA-001.3-S2

**GIVEN**
* The container's file system before the test suite runs (no scores file present)

**WHEN**
* `docker run --rm kata-tests` completes the full test suite

**THEN**
* No file matching `*.json` or `scores*` is created anywhere in the container's working directory by the Board context
* `docker run` exits with code `0`

---

## BOARD-INFRA-001.4: Monitoring in Docker — domain stays silent (§8.4); non-zero exit on fatal error

**Parent**: BOARD-STORY-001
**Architecture References**:
- [02 §2.4 Operating Environment — E6 exit codes](../../architecture/02-constraints.md#24-operating-environment)
- [08 §8.2 Error Handling — domain invariant raises, CLI translates](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [08 §8.4 Logging and Diagnostics — stderr logging, DEBUG seed/dimensions](../../architecture/08-cross-cutting-concepts.md#84-logging-and-diagnostics)
- [10 §10.2 Q5 — Robustness (Q5.1 bad input never crashes)](../../architecture/10-quality-requirements.md#q5--robustness)

AS A Developer
I WANT board generation to stay completely silent — no log records at any level and nothing on stdout (the seed/dimensions DEBUG record is emitted by the CLI adapter, covered in CLI-STORY-001 / CLI-STORY-004) — and invalid configurations to surface cleanly
SO THAT a containerised run is reproducible from the CLI adapter's logs (CLI-STORY-001/004) and a bad configuration never crashes the game

### SCENARIO 1: Domain stays silent — no log records, nothing on stdout (§8.4)

> Note: per architecture §8.4 the domain does not log; the seed/dimensions DEBUG record moves to the CLI adapter and is covered by CLI-STORY-001 / CLI-STORY-004 (see `test_board_infra_001_4_s1` in `tests/board/test_generator.py`).

**Scenario ID**: BOARD-INFRA-001.4-S1

**GIVEN**
* The `kata-tests` image
* A pytest test in `tests/board/test_generator.py` that captures log records at `DEBUG` level on the `minesweeper` logger using `pytest`'s `caplog` fixture, and captures stdout/stderr using `capsys`

**WHEN**
* `docker run --rm kata-tests` runs the test suite and the test calls `BoardGenerator.generate(rows=3, cols=3, mines=2, rng=random.Random(42))` with the logger level set to `DEBUG`

**THEN**
* The domain emits 0 log records: `caplog.records == []` (§8.4 — the domain is silent; logging happens in adapters)
* No board content is written to stdout: `capsys.readouterr().out == ""` (stdout is reserved for the rendered board, owned by CLI-STORY-002)
* The container's stderr does not contain `rows=3`
* The test passes and `docker run --rm kata-tests` exits with code `0`

### SCENARIO 2: Domain exception logged to stderr; fatal errors produce non-zero docker run exit code

**Scenario ID**: BOARD-INFRA-001.4-S2

**GIVEN**
* The `kata-tests` image
* A pytest test that calls `BoardGenerator.generate(rows=3, cols=3, mines=10, rng=random.Random(1))` (`mines > rows*cols`) inside a `GameLoop`-like harness

**WHEN**
* `docker run --rm kata-tests` runs the test suite

**THEN**
* The test asserts that `InvalidBoardConfig` is raised
* The `GameLoop` harness catches it, logs a `WARNING` record to stderr (visible in the `docker run` output), and the game loop continues without crashing
* The container exits with code `0` (the test passed; no fatal error occurred)

**WHEN**
* An unexpected exception escapes all handlers inside the container

**THEN**
* `docker run --rm kata-tests` exits with a non-zero code (E6) and the exception traceback is visible in the `docker run` terminal output on stderr

# BOARD-STORY-002: Compute the hint field with 8-neighbour counts

**Priority**: CORE (Pareto 20%)
**Architecture References**:
- [01 §1.2 Requirements Overview — F1](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [01 §1.3 Quality Goals — Correctness](../../architecture/01-introduction-and-goals.md#13-quality-goals-top-priorities)
- [05 §5.3 Board context](../../architecture/05-building-block-view.md#board-context)
- [06 §6.2 Scenario 1 — Start a New Game](../../architecture/06-runtime-view.md#62-scenario-1--start-a-new-game)
- [08 §8.1 Domain Modeling — Pure core, stateless transitions](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-003 Bounded Contexts](../../architecture/09-architecture-decisions.md#adr-003-bounded-contexts-board-game-presentation)
- [09 ADR-004 Deterministic Domain via Injected Seed](../../architecture/09-architecture-decisions.md#adr-004-deterministic-domain-via-injected-seed-and-immutable-transitions)
- [10 §10.2 Q2 — Correctness (Q2.1 exact hint field)](../../architecture/10-quality-requirements.md#q2--correctness-priority-2)
- [12 §12.1 Domain Terms — Hint, Hint field](../../architecture/12-glossary.md#121-domain-terms-the-game)
- [12 §12.2 Code/Model Terms — HintComputer](../../architecture/12-glossary.md#122-codemodel-terms)

## Original Story

AS A Player
I WANT each safe cell to show the exact count of mines in its eight neighbours
SO THAT the board gives correct Minesweeper hints and the game rules (flood-fill, win/lose) rest on trustworthy numbers

### SCENARIO 1: Exact hint field for a known layout (happy path)

**Scenario ID**: BOARD-STORY-002-S1

**GIVEN**
* A mine-layout `Grid` of 3x3 with mines at `(0,0)` and `(2,2)`:
  `cells = [["*",".","."], [".",".","."], [".",".","*"]]`

**WHEN**
* `HintComputer.compute(layout)` is called

**THEN**
* The returned hint `Grid` has `dimensions == (3, 3)`
* Cell `(0,0) == "*"` (a mine stays `"*"`, not a count)
* Cells `(0,1) == "1"` and `(0,2) == "0"`
* Cells `(1,0) == "1"`, `(1,1) == "2"`, `(1,2) == "1"`
* Cells `(2,0) == "0"`, `(2,1) == "1"`, `(2,2) == "*"`
* The full hint `Grid` equals `[["*","1","0"], ["1","2","1"], ["0","1","*"]]`

### SCENARIO 2: Boundary layouts — max count 8, no mines, all mines

**Scenario ID**: BOARD-STORY-002-S2

**GIVEN**
* A 3x3 mine-layout `Grid` with mines at all eight non-centre cells:
  `cells = [["*","*","*"], ["*",".","*"], ["*","*","*"]]`

**WHEN**
* `HintComputer.compute(layout)` is called

**THEN**
* Cell `(1,1) == "8"` (eight mine neighbours)
* All eight surrounding cells equal `"*"`

**WHEN**
* A 1x1 mine-layout `Grid` `[["*"]]` is given

**THEN**
* The hint `Grid` equals `[["*"]]`

**WHEN**
* A 1x1 mine-layout `Grid` `[["."]]` is given

**THEN**
* The hint `Grid` equals `[["0"]]`

**WHEN**
* A 2x2 mine-layout `Grid` `[[".","."], [".","."]]` (no mines) is given

**THEN**
* The hint `Grid` equals `[["0","0"], ["0","0"]]`

### SCENARIO 3: Non-conforming layout raises a domain exception (edge/error)

**Scenario ID**: BOARD-STORY-002-S3

**GIVEN**
* A `Grid` whose cells contain a value other than `"*"` or `"."`, e.g. `cells = [["X",".","."], [".",".","."], [".",".","*"]]`

**WHEN**
* `HintComputer.compute(layout)` is called

**THEN**
* `InvalidBoardConfig` is raised (defense in depth, §8.3) and no hint `Grid` is returned

---

## FE: N/A — the hint Grid is an internal domain value

**Parent**: BOARD-STORY-002

The hint `Grid` is consumed by `GameEngine` (GAME-STORY-001 / GAME-STORY-002) and reaches the player only through revealed cells rendered by CLI-STORY-002. The Presentation layer never parses or directly renders the raw hint `Grid`, so no distinct FE sub-story exists for this story.

---

## BOARD-BE-002.1: HintComputer — pure 8-neighbour hint computation

**Parent**: BOARD-STORY-002
**Component**: HintComputer (`board/hints.py`)
**Architecture References**:
- [01 §1.2 Requirements Overview — F1](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.3 Board context — HintComputer](../../architecture/05-building-block-view.md#board-context)
- [08 §8.1 Domain Modeling — Pure core, value objects at seams](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-003 Bounded Contexts](../../architecture/09-architecture-decisions.md#adr-003-bounded-contexts-board-game-presentation)
- [10 §10.2 Q2 — Q2.1 exact hint field](../../architecture/10-quality-requirements.md#q2--correctness-priority-2)
- [12 §12.2 Code/Model Terms — HintComputer, Grid](../../architecture/12-glossary.md#122-codemodel-terms)

AS A Developer
I WANT `HintComputer.compute(mine_layout)` to return the hint `Grid` as a pure function
SO THAT hint counts are exact, deterministic, and unit-testable without any I/O

### SCENARIO 1: Exact 8-neighbour counts for a 3x3 layout

**Scenario ID**: BOARD-BE-002.1-S1

**GIVEN**
* A mine-layout `Grid` of 3x3 with mines at `(0,0)` and `(2,2)`:
  `cells = [["*",".","."], [".",".","."], [".",".","*"]]`

**WHEN**
* `HintComputer.compute(layout)` is called

**THEN**
* The returned hint `Grid` equals `[["*","1","0"], ["1","2","1"], ["0","1","*"]]`
* `hint.dimensions == (3, 3)`
* `hint.at(1,1) == "2"` (the centre counts two diagonal mines)
* `hint.at(0,0) == "*"` and `hint.at(2,2) == "*"` (mines stay `"*"`)

### SCENARIO 2: Purity and statelessness

**Scenario ID**: BOARD-BE-002.1-S2

**GIVEN**
* `HintComputer` and the same mine-layout `Grid` supplied twice

**WHEN**
* `HintComputer.compute(layout)` is called twice

**THEN**
* Both calls return equal hint `Grid`s (`h1 == h2`)
* `HintComputer.compute` performs no I/O and uses no random source (it reads only the input `Grid`)
* After the call, every cell of the input `Grid` is unchanged (`layout.at(r,c)` returns its original value for all `r,c`) — the input is not mutated

### SCENARIO 3: Boundary and invalid layout

**Scenario ID**: BOARD-BE-002.1-S3

**GIVEN**
* `HintComputer`

**WHEN**
* A 3x3 layout with mines at all eight non-centre cells `[["*","*","*"], ["*",".","*"], ["*","*","*"]]` is computed

**THEN**
* The hint `Grid` has `at(1,1) == "8"` and all other cells equal `"*"`

**WHEN**
* A layout `Grid` containing a cell value other than `"*"` or `"."` is given

**THEN**
* `InvalidBoardConfig` is raised and no hint `Grid` is returned

---

## BOARD-INFRA-002.1: Docker build — hints module is copied into the image; only pytest in requirements.txt

**Parent**: BOARD-STORY-002
**Architecture References**:
- [02 §2.1 Technical Constraints — T1 Python 3.12, T2 stdlib only, T3 pytest test-only](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C2 type hints, C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [05 §5.5 Module / Package Layout](../../architecture/05-building-block-view.md#55-module--package-layout)
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-001 Technology Stack](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)

AS A Developer
I WANT `docker build -t kata-tests .` to succeed with `board/hints.py` present in the image and only pytest as a dependency
SO THAT the Docker image is a reproducible, self-contained test environment with no third-party runtime dependencies

### SCENARIO 1: Docker build succeeds with python:3.12-slim and hints module present

**Scenario ID**: BOARD-INFRA-002.1-S1

**GIVEN**
* The repo root contains a `Dockerfile` based on `python:3.12-slim`
* `requirements.txt` lists exactly one package: `pytest` (pinned, test-time only)
* `minesweeper/board/hints.py` and `tests/board/test_hints.py` are present in the repo

**WHEN**
* `docker build -t kata-tests .` is run from the repo root

**THEN**
* The build exits with code `0`
* The image layer that runs `pip install -r requirements.txt` installs `pytest` and nothing else (no third-party runtime package)
* `minesweeper/board/hints.py` is present inside the image at the expected path
* `tests/board/test_hints.py` is present inside the image (convention C6)

### SCENARIO 2: hints.py imports only the standard library inside the image

**Scenario ID**: BOARD-INFRA-002.1-S2

**GIVEN**
* The `kata-tests` image built in BOARD-INFRA-002.1-S1

**WHEN**
* `docker run --rm kata-tests python -c "import minesweeper.board.hints"` is run

**THEN**
* The command exits with code `0` (the module is importable)
* No `ImportError` for a missing third-party package is raised (`hints.py` imports only `typing` and from `minesweeper.board.grid`)

---

## BOARD-INFRA-002.2: Test execution in Docker — pytest discovers and passes hints tests; exits 0

**Parent**: BOARD-STORY-002
**Architecture References**:
- [02 §2.1 Technical Constraints — T1, T2, T3](../../architecture/02-constraints.md#21-technical-constraints)
- [02 §2.3 Conventions — C6 test layout mirrors source](../../architecture/02-constraints.md#23-conventions-and-coding-standards)
- [04 §4.4 Key Strategic Choices — value objects, optional removable storage](../../architecture/04-solution-strategy.md#44-key-strategic-choices)
- [08 §8.1 Domain Modeling — Pure core, dependency direction](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [08 §8.5 Testing Strategy](../../architecture/08-cross-cutting-concepts.md#85-testing-strategy)
- [09 ADR-002 Hexagonal Architecture](../../architecture/09-architecture-decisions.md#adr-002-hexagonal-architecture-ports-and-adapters)

AS A Developer
I WANT `docker run --rm kata-tests` to run all hints tests inside the container and exit with code `0`
SO THAT the same image verifies `HintComputer` in the pre-commit hook and in GitHub Actions

### SCENARIO 1: docker run executes pytest and exits 0

**Scenario ID**: BOARD-INFRA-002.2-S1

**GIVEN**
* The `kata-tests` image built in BOARD-INFRA-002.1-S1
* The `Dockerfile` sets the default command to `python -m pytest tests/`

**WHEN**
* `docker run --rm kata-tests` is run

**THEN**
* The container runs `python -m pytest tests/` and exits with code `0`
* pytest output (visible in the `docker run` terminal output) reports all hints tests collected and passed, with `0` failures and `0` errors
* The container is removed after exit (`--rm` flag)

### SCENARIO 2: Test discovery mirrors source layout; same image runs in pre-commit and CI

**Scenario ID**: BOARD-INFRA-002.2-S2

**GIVEN**
* The `kata-tests` image and the repo's `.github/workflows/ci.yml` and pre-commit `docker-test` hook

**WHEN**
* pytest discovers tests inside the container

**THEN**
* `tests/board/test_hints.py` is discovered and mirrors `minesweeper/board/hints.py` (convention C6)
* No test file under `tests/board/` imports from `minesweeper.presentation` or from any third-party package other than `pytest`

**WHEN**
* The pre-commit `docker-test` hook fires on a commit touching `minesweeper/board/hints.py` or `tests/board/test_hints.py`

**THEN**
* The hook runs `docker build -t kata-tests . && docker run --rm kata-tests` and both commands exit with code `0`

**WHEN**
* The GitHub Actions workflow (`.github/workflows/ci.yml`) runs the `docker-test` job on Linux

**THEN**
* Both `docker build` and `docker run` steps exit with code `0` and the workflow job is marked green

---

## BOARD-INFRA-002.3: Data store — hints are in-memory only; proven by a test inside the container

**Parent**: BOARD-STORY-002
**Architecture References**:
- [02 §2.1 Technical Constraints — T4 no database, persistence is scores-only](../../architecture/02-constraints.md#21-technical-constraints)
- [08 §8.1 Domain Modeling — Pure core, dependency direction](../../architecture/08-cross-cutting-concepts.md#81-domain-modeling)
- [09 ADR-002 Hexagonal Architecture](../../architecture/09-architecture-decisions.md#adr-002-hexagonal-architecture-ports-and-adapters)

AS A Developer
I WANT a pytest test (running inside the Docker container) to prove that hint computation writes nothing to disk
SO THAT the Board context's in-memory-only guarantee is enforced automatically on every `docker run`

### SCENARIO 1: pytest test inside the container verifies no file is written

**Scenario ID**: BOARD-INFRA-002.3-S1

**GIVEN**
* The `kata-tests` image and a pytest test in `tests/board/test_hints.py` that:
  1. records the file listing of a temporary directory (`tmp_path`) before calling `HintComputer.compute`
  2. calls `HintComputer.compute(layout)` with a 3x3 mine-layout `Grid` (mines at `(0,0)` and `(2,2)`)
  3. records the file listing after the call

**WHEN**
* `docker run --rm kata-tests` runs the full test suite inside the container

**THEN**
* The test passes: the before and after file listings are identical (no file created or written)
* The returned hint `Grid` is an in-memory immutable value object (the test asserts `hint.dimensions == (3, 3)` and `hint.at(1,1) == "2"`)
* A static-import assertion in the same test confirms no module under `board/` imports `pathlib`, `json`, `os`, or anything from `presentation` (constraint C7)

### SCENARIO 2: No scores file is written by the Board context during the full test run

**Scenario ID**: BOARD-INFRA-002.3-S2

**GIVEN**
* The container's file system before the test suite runs (no scores file present)

**WHEN**
* `docker run --rm kata-tests` completes the full test suite

**THEN**
* No file matching `*.json` or `scores*` is created anywhere in the container's working directory by the Board context
* `docker run` exits with code `0`

---

## BOARD-INFRA-002.4: Monitoring in Docker — domain stays silent; invariant violations visible in docker run stderr

**Parent**: BOARD-STORY-002
**Architecture References**:
- [02 §2.4 Operating Environment — E6 exit codes](../../architecture/02-constraints.md#24-operating-environment)
- [08 §8.2 Error Handling — domain invariant raises, CLI translates](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [08 §8.4 Logging and Diagnostics — domain does not log](../../architecture/08-cross-cutting-concepts.md#84-logging-and-diagnostics)
- [10 §10.2 Q5 — Robustness](../../architecture/10-quality-requirements.md#q5--robustness)

AS A Developer
I WANT `HintComputer` to emit no log records during normal operation and to surface invariant violations as caught exceptions logged to stderr (visible in `docker run` output)
SO THAT the `docker run` log stays noise-free and a bad layout never crashes the containerised run

### SCENARIO 1: HintComputer emits no log records; verified inside the container

**Scenario ID**: BOARD-INFRA-002.4-S1

**GIVEN**
* The `kata-tests` image and a pytest test in `tests/board/test_hints.py` that attaches a `caplog` fixture at `DEBUG` level and calls `HintComputer.compute(layout)` with a valid 3x3 mine-layout `Grid`

**WHEN**
* `docker run --rm kata-tests` runs the test suite

**THEN**
* The test passes: `caplog.records` contains `0` entries emitted by `HintComputer` (the domain does not log, §8.4)
* The `docker run` terminal output shows no log line originating from `minesweeper.board.hints`
* No board content is written to stdout by the Board context inside the container

### SCENARIO 2: Invariant violation logged to stderr by the CLI layer; fatal errors produce non-zero docker run exit code

**Scenario ID**: BOARD-INFRA-002.4-S2

**GIVEN**
* The `kata-tests` image and a pytest test that passes a non-conforming layout (cell value `"X"` instead of `"*"` or `"."`) to `HintComputer.compute` inside a `GameLoop`-like harness

**WHEN**
* `docker run --rm kata-tests` runs the test suite

**THEN**
* The test asserts that `InvalidBoardConfig` is raised by `HintComputer.compute`
* The `GameLoop` harness catches it, emits a `WARNING` log record to stderr (visible in the `docker run` terminal output), and the loop continues without crashing
* The container exits with code `0` (the test passed; no fatal error occurred)

**WHEN**
* An unexpected exception escapes all handlers inside the container

**THEN**
* `docker run --rm kata-tests` exits with a non-zero code (E6) and the exception traceback is visible in the `docker run` terminal output on stderr

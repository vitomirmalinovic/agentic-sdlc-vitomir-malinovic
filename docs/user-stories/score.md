# SCORE-STORY-002: Degrade gracefully on a missing or malformed score file

**Priority**: SUPPORTING
**Architecture References**:
- [01 §1.2 Requirements Overview — F8](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.4 Presentation context — ScoreAdapter](../../architecture/05-building-block-view.md#54-presentation-context)
- [07 Deployment View — local JSON file](../../architecture/07-deployment-view.md)
- [08 §8.2 Error Handling — score-file degradation (I3)](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [08 §8.3 Input Validation — score-file boundary (I3)](../../architecture/08-cross-cutting-concepts.md#83-input-validation)
- [08 §8.4 Logging and Diagnostics — score-file degradation logged to stderr](../../architecture/08-cross-cutting-concepts.md#84-logging-and-diagnostics)
- [09 ADR-006 Optional Local JSON Score Persistence with Graceful Degradation](../../architecture/09-architecture-decisions.md#adr-006-optional-local-json-score-persistence-with-graceful-degradation)
- [10 §10.1 Quality Tree — Robustness / Graceful degradation on bad/missing score file](../../architecture/10-quality-requirements.md#101-quality-tree)
- [11 §11.1 R3 — JSON score schema drift / silent data loss](../../architecture/11-risks-and-technical-debts.md#111-risks)

## Original Story

AS A Player
I WANT the game to start and finish normally even when the score file is absent or unreadable
SO THAT a corrupt or missing file never prevents me from playing

### SCENARIO 1: Game starts normally when the score file does not exist

**Scenario ID**: SCORE-STORY-002-S1

**GIVEN**
* No file exists at the score path (`scores.json` is absent)

**WHEN**
* `ScoreAdapter.load(path)` is called with that path

**THEN**
* The return value is `{}` (an empty dict)
* No exception is raised
* Nothing is written to disk

### SCENARIO 2: Game starts normally when the score file contains invalid JSON

**Scenario ID**: SCORE-STORY-002-S2

**GIVEN**
* A file exists at the score path with content `"not valid JSON {{{"` (not decodable)

**WHEN**
* `ScoreAdapter.load(path)` is called with that path

**THEN**
* The return value is `{}` (an empty dict)
* No exception is raised
* A `WARNING`-level log message is emitted to stderr mentioning the file path

### SCENARIO 3: Game starts normally when the score file contains a non-dict JSON value

**Scenario ID**: SCORE-STORY-002-S3

**GIVEN**
* A file exists at the score path with content `[1, 2, 3]` (valid JSON but not a dict)

**WHEN**
* `ScoreAdapter.load(path)` is called with that path

**THEN**
* The return value is `{}` (an empty dict)
* No exception is raised
* A `WARNING`-level log message is emitted to stderr mentioning the file path

### SCENARIO 4: Score file is loaded correctly when it contains a valid dict

**Scenario ID**: SCORE-STORY-002-S4

**GIVEN**
* A file exists at the score path with content `{"beginner": 42.5}` (valid JSON dict)

**WHEN**
* `ScoreAdapter.load(path)` is called with that path

**THEN**
* The return value equals `{"beginner": 42.5}`
* No exception is raised

### SCENARIO 5: OSError on save is swallowed silently

**Scenario ID**: SCORE-STORY-002-S5

**GIVEN**
* `ScoreAdapter.save(path, data)` is called with a path that raises `OSError` on write
  (e.g. a read-only directory)

**WHEN**
* The write attempt triggers an `OSError`

**THEN**
* No exception propagates out of `save`
* A `WARNING`-level log message is emitted to stderr mentioning the failure
* The game process does not crash

### SCENARIO 6: CLI does not crash on startup when the score file is missing

**Scenario ID**: SCORE-STORY-002-S6

**GIVEN**
* No score file exists at the configured path
* The game is started via `python -m minesweeper`

**WHEN**
* `GameLoop` (or `__main__`) initialises and calls `ScoreAdapter.load`

**THEN**
* The game reaches the first interactive prompt without raising an exception
* The process exit code is `0` (or the game is still running, not terminated by an error)

### SCENARIO 7: CLI does not crash on win when the score save raises OSError

**Scenario ID**: SCORE-STORY-002-S7

**GIVEN**
* The player has just won a game (all safe cells revealed)
* `ScoreAdapter.save` raises `OSError` when called

**WHEN**
* `GameLoop` calls `ScoreAdapter.save` to record the best time

**THEN**
* No exception propagates to the player
* The win message is printed to stdout normally
* The process continues to the restart/quit prompt

---

## SCORE-INFRA-002.1: Add `minesweeper/score/` package and test skeleton

**Parent**: SCORE-STORY-002
**Architecture References**:
- [05 §5.4 Presentation context — ScoreAdapter](../../architecture/05-building-block-view.md#54-presentation-context)
- [09 ADR-001 Technology Stack — stdlib only, pytest test-time only](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)
- [09 ADR-006 Optional Local JSON Score Persistence with Graceful Degradation](../../architecture/09-architecture-decisions.md#adr-006-optional-local-json-score-persistence-with-graceful-degradation)

AS A Developer
I WANT a `minesweeper/score/` package with an `adapter.py` stub and a matching `tests/score/` package
SO THAT the Docker image builds, the import works, and pytest can discover score tests

### SCENARIO 1: The score package can be imported inside the Docker container

**Scenario ID**: SCORE-INFRA-002.1-S1

**GIVEN**
* `minesweeper/score/__init__.py` exists (may be empty)
* `minesweeper/score/adapter.py` exists and defines `class ScoreAdapter` (may be a stub with `pass`)
* `tests/score/__init__.py` exists (may be empty)
* `tests/score/test_adapter.py` exists and contains at least one passing test

**WHEN**
* `docker build -t kata-tests .` is run from the repo root
* Followed by `docker run --rm kata-tests`

**THEN**
* The build exits with code `0`
* `python -m pytest tests/` inside the container exits with code `0`
* `from minesweeper.score.adapter import ScoreAdapter` does not raise `ImportError`

---

## SCORE-BE-002.1: Implement `ScoreAdapter.load` with graceful degradation

**Parent**: SCORE-STORY-002
**Component**: ScoreAdapter
**Architecture References**:
- [08 §8.2 Error Handling — score-file degradation (I3)](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [08 §8.3 Input Validation — score-file boundary (I3)](../../architecture/08-cross-cutting-concepts.md#83-input-validation)
- [08 §8.4 Logging and Diagnostics — score-file degradation logged to stderr](../../architecture/08-cross-cutting-concepts.md#84-logging-and-diagnostics)
- [09 ADR-006 Optional Local JSON Score Persistence with Graceful Degradation](../../architecture/09-architecture-decisions.md#adr-006-optional-local-json-score-persistence-with-graceful-degradation)
- [11 §11.1 R3 — JSON score schema drift / silent data loss](../../architecture/11-risks-and-technical-debts.md#111-risks)

AS A Developer
I WANT `ScoreAdapter.load(path)` to return `{}` on any read or parse failure
SO THAT a missing or corrupt file never raises an exception in the game

### SCENARIO 1: Returns empty dict when file does not exist

**Scenario ID**: SCORE-BE-002.1-S1

**GIVEN**
* `path` points to a file that does not exist on disk

**WHEN**
* `ScoreAdapter.load(path)` is called

**THEN**
* The return value is `{}`
* No exception is raised
* No log message is emitted (a missing file is a normal first-run condition)

### SCENARIO 2: Returns empty dict and logs a warning when file contains invalid JSON

**Scenario ID**: SCORE-BE-002.1-S2

**GIVEN**
* A temporary file at `path` contains the bytes `b"not valid JSON {{{"`

**WHEN**
* `ScoreAdapter.load(path)` is called

**THEN**
* The return value is `{}`
* No exception is raised
* Exactly one log record is emitted at level `WARNING` by the `minesweeper` logger; its message
  includes the string representation of `path`

### SCENARIO 3: Returns empty dict and logs a warning when JSON is not a dict

**Scenario ID**: SCORE-BE-002.1-S3

**GIVEN**
* A temporary file at `path` contains the bytes `b"[1, 2, 3]"`

**WHEN**
* `ScoreAdapter.load(path)` is called

**THEN**
* The return value is `{}`
* No exception is raised
* Exactly one log record is emitted at level `WARNING` by the `minesweeper` logger; its message
  includes the string representation of `path`

### SCENARIO 4: Returns the dict as-is when file contains a valid JSON object

**Scenario ID**: SCORE-BE-002.1-S4

**GIVEN**
* A temporary file at `path` contains the bytes `b'{"beginner": 42.5}'`

**WHEN**
* `ScoreAdapter.load(path)` is called

**THEN**
* The return value equals `{"beginner": 42.5}`
* No exception is raised
* No log message is emitted

---

## SCORE-BE-002.2: Implement `ScoreAdapter.save` with OSError swallowing

**Parent**: SCORE-STORY-002
**Component**: ScoreAdapter
**Architecture References**:
- [08 §8.2 Error Handling — score-file degradation (I3)](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [08 §8.4 Logging and Diagnostics — score-file degradation logged to stderr](../../architecture/08-cross-cutting-concepts.md#84-logging-and-diagnostics)
- [09 ADR-001 Technology Stack — stdlib `pathlib`, `json`](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)
- [09 ADR-006 Optional Local JSON Score Persistence with Graceful Degradation](../../architecture/09-architecture-decisions.md#adr-006-optional-local-json-score-persistence-with-graceful-degradation)

AS A Developer
I WANT `ScoreAdapter.save(path, data)` to write JSON atomically and swallow `OSError` silently
SO THAT a permission failure never crashes the game

### SCENARIO 1: Writes valid JSON to a new file, creating parent directories

**Scenario ID**: SCORE-BE-002.2-S1

**GIVEN**
* `path` is a `pathlib.Path` inside a temporary directory that does not yet exist
  (e.g. `tmp_path / "subdir" / "scores.json"`)
* `data` is `{"beginner": 37.1}`

**WHEN**
* `ScoreAdapter.save(path, data)` is called

**THEN**
* The file at `path` exists after the call
* `json.loads(path.read_text())` equals `{"beginner": 37.1}`
* No exception is raised

### SCENARIO 2: Swallows OSError and logs a warning when the write fails

**Scenario ID**: SCORE-BE-002.2-S2

**GIVEN**
* `ScoreAdapter.save(path, data)` is monkeypatched so that the underlying write raises
  `OSError("Permission denied")`
* `data` is `{"beginner": 37.1}`

**WHEN**
* `ScoreAdapter.save(path, data)` is called

**THEN**
* No exception propagates out of `save`
* Exactly one log record is emitted at level `WARNING` by the `minesweeper` logger; its message
  includes `"Permission denied"` or the string representation of `path`

---

## SCORE-FE-002.1: Wire ScoreAdapter into the CLI so errors never reach the player

**Parent**: SCORE-STORY-002
**Component**: GameLoop
**Architecture References**:
- [05 §5.4 Presentation context — GameLoop, ScoreAdapter](../../architecture/05-building-block-view.md#54-presentation-context)
- [08 §8.2 Error Handling — score-file degradation not propagated](../../architecture/08-cross-cutting-concepts.md#82-error-handling)
- [09 ADR-002 Hexagonal Architecture — adapters catch their own errors](../../architecture/09-architecture-decisions.md#adr-002-hexagonal-architecture-ports-and-adapters)
- [09 ADR-006 Optional Local JSON Score Persistence with Graceful Degradation](../../architecture/09-architecture-decisions.md#adr-006-optional-local-json-score-persistence-with-graceful-degradation)

AS A Player
I WANT the CLI to start and finish normally regardless of score-file availability
SO THAT a missing file or write error never interrupts my game

### SCENARIO 1: Missing score file does not crash the game on startup

**Scenario ID**: SCORE-FE-002.1-S1

**GIVEN**
* No score file exists at the path the `GameLoop` / `__main__` passes to `ScoreAdapter.load`
* `python -m minesweeper` is invoked (or `GameLoop` is constructed and started in a test)

**WHEN**
* Startup completes and the first board is displayed

**THEN**
* The process has not exited with a non-zero code
* The first line printed to stdout matches the board header pattern (e.g. starts with a digit or
  the word `Minesweeper`)
* No traceback appears on stderr

### SCENARIO 2: OSError on save does not crash the game on win

**Scenario ID**: SCORE-FE-002.1-S2

**GIVEN**
* A `GameLoop` instance is wired with a `ScoreAdapter` whose `save` raises `OSError`
* The game reaches a won state (all safe cells revealed)

**WHEN**
* `GameLoop` calls `ScoreAdapter.save` after the win is detected

**THEN**
* No exception propagates to the player
* The string `"You won"` (case-insensitive) is printed to stdout
* The restart/quit prompt is displayed
* The process has not terminated with a non-zero exit code

---

# SCORE-STORY-001: Persist best clear times per difficulty to local JSON

**Priority**: SUPPORTING
**Architecture References**:
- [01 §1.2 Requirements Overview — F8](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [03 §3.3 External Interfaces — I3 best-time records](../../architecture/03-context-and-scope.md#33-external-interfaces)
- [05 §5.4 Component Level — Storage adapter](../../architecture/05-building-block-view.md#54-component-level--minesweeper-cli)
- [07 §7.4 Configuration — score file path](../../architecture/07-deployment-view.md#74-configuration)
- [09 ADR-006 Optional Local JSON Score Persistence with Graceful Degradation](../../architecture/09-architecture-decisions.md#adr-006-optional-local-json-score-persistence-with-graceful-degradation)

## Original Story

AS A Player
I WANT my fastest clear time for each difficulty to be saved to a local file after a win
SO THAT I can track personal bests across sessions and see my current record when a new game starts

### SCENARIO 1: New best time is saved when no prior record exists for the difficulty

**Scenario ID**: SCORE-STORY-001-S1

**GIVEN**
* The scores dict is `{}` (no prior records)
* The player wins a `'beginner'` game with an elapsed time of `42.5` seconds

**WHEN**
* `ScoreAdapter.update_best_time({}, 'beginner', 42.5)` is called
* The returned dict is passed to `ScoreAdapter.save`

**THEN**
* The returned dict equals `{'beginner': 42.5}`
* The file at the score path contains the JSON `{"beginner": 42.5}`

### SCENARIO 2: Best time is updated when the new time improves the existing record

**Scenario ID**: SCORE-STORY-001-S2

**GIVEN**
* The scores dict is `{'beginner': 60.0}` (existing record of 60 seconds)
* The player wins a `'beginner'` game with an elapsed time of `42.5` seconds (improvement)

**WHEN**
* `ScoreAdapter.update_best_time({'beginner': 60.0}, 'beginner', 42.5)` is called

**THEN**
* The returned dict equals `{'beginner': 42.5}`
* The original dict is unchanged (pure function — no mutation)

### SCENARIO 3: Best time is not updated when the new time is not an improvement

**Scenario ID**: SCORE-STORY-001-S3

**GIVEN**
* The scores dict is `{'beginner': 42.5}` (existing record of 42.5 seconds)
* The player wins a `'beginner'` game with an elapsed time of `75.0` seconds (worse)

**WHEN**
* `ScoreAdapter.update_best_time({'beginner': 42.5}, 'beginner', 75.0)` is called

**THEN**
* The returned dict equals `{'beginner': 42.5}` (record unchanged)
* The original dict is unchanged

### SCENARIO 4: Best times are displayed alphabetically on startup when records exist

**Scenario ID**: SCORE-STORY-001-S4

**GIVEN**
* The score file contains `{"beginner": 42.5, "expert": 120.3}`
* The player starts a `'beginner'` game via `python -m minesweeper`

**WHEN**
* The game loop initialises and loads scores

**THEN**
* The startup output includes the text `'beginner: 42.5s'`
* Difficulties are listed in alphabetical order (`beginner` before `expert`)

---

## SCORE-BE-001.1: Implement `ScoreAdapter.update_best_time` as a pure function

**Parent**: SCORE-STORY-001
**Component**: ScoreAdapter
**Architecture References**:
- [01 §1.2 Requirements Overview — F8](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.4 Component Level — Storage adapter](../../architecture/05-building-block-view.md#54-component-level--minesweeper-cli)
- [09 ADR-006 Optional Local JSON Score Persistence with Graceful Degradation](../../architecture/09-architecture-decisions.md#adr-006-optional-local-json-score-persistence-with-graceful-degradation)

AS A Developer
I WANT a pure `ScoreAdapter.update_best_time(scores, difficulty, elapsed_seconds)` function that returns a new dict
SO THAT the caller can decide when to persist and the function is trivially unit-testable with no I/O

### SCENARIO 1: Returns a new dict with the difficulty added when no prior record exists

**Scenario ID**: SCORE-BE-001.1-S1

**GIVEN**
* `scores` is `{}`
* `difficulty` is `'beginner'`
* `elapsed_seconds` is `42.5`

**WHEN**
* `result = ScoreAdapter.update_best_time({}, 'beginner', 42.5)` is called

**THEN**
* `result` equals `{'beginner': 42.5}`
* The original `scores` dict is still `{}` (input not mutated)
* No I/O is performed

### SCENARIO 2: Returns a new dict with the record lowered when the new time is better

**Scenario ID**: SCORE-BE-001.1-S2

**GIVEN**
* `scores` is `{'beginner': 60.0}`
* `difficulty` is `'beginner'`
* `elapsed_seconds` is `42.5`

**WHEN**
* `result = ScoreAdapter.update_best_time({'beginner': 60.0}, 'beginner', 42.5)` is called

**THEN**
* `result` equals `{'beginner': 42.5}`
* The original `scores` dict is still `{'beginner': 60.0}` (input not mutated)

### SCENARIO 3: Returns the original dict unchanged when the new time is not better

**Scenario ID**: SCORE-BE-001.1-S3

**GIVEN**
* `scores` is `{'beginner': 42.5}`
* `difficulty` is `'beginner'`
* `elapsed_seconds` is `75.0`

**WHEN**
* `result = ScoreAdapter.update_best_time({'beginner': 42.5}, 'beginner', 75.0)` is called

**THEN**
* `result` equals `{'beginner': 42.5}` (best time unchanged at 42.5)
* The original `scores` dict is still `{'beginner': 42.5}` (input not mutated)

---

## SCORE-BE-001.2: Implement `ScoreAdapter.format_best_times` for human-readable display

**Parent**: SCORE-STORY-001
**Component**: ScoreAdapter
**Architecture References**:
- [01 §1.2 Requirements Overview — F8](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [05 §5.4 Component Level — Storage adapter](../../architecture/05-building-block-view.md#54-component-level--minesweeper-cli)
- [09 ADR-007 Plain-Text Terminal Rendering (No curses)](../../architecture/09-architecture-decisions.md#adr-007-plain-text-terminal-rendering-no-curses)

AS A Developer
I WANT a pure `ScoreAdapter.format_best_times(scores)` function that returns a human-readable string
SO THAT the Renderer or GameLoop can display records without formatting logic scattered across components

### SCENARIO 1: Returns 'No records yet.' when the scores dict is empty

**Scenario ID**: SCORE-BE-001.2-S1

**GIVEN**
* `scores` is `{}`

**WHEN**
* `result = ScoreAdapter.format_best_times({})` is called

**THEN**
* `result` equals the string `'No records yet.'`

### SCENARIO 2: Returns alphabetically sorted difficulty lines when records exist

**Scenario ID**: SCORE-BE-001.2-S2

**GIVEN**
* `scores` is `{'expert': 120.3, 'beginner': 42.5}`

**WHEN**
* `result = ScoreAdapter.format_best_times({'expert': 120.3, 'beginner': 42.5})` is called

**THEN**
* `result` equals `'Best times:\n  beginner: 42.5s\n  expert: 120.3s'`
* Difficulties appear in ascending alphabetical order (`beginner` before `expert`)

---

## SCORE-FE-001.1: Wire time tracking and score persistence into the game session

**Parent**: SCORE-STORY-001
**Component**: GameLoop
**Architecture References**:
- [01 §1.2 Requirements Overview — F8](../../architecture/01-introduction-and-goals.md#12-requirements-overview)
- [03 §3.3 External Interfaces — I3 best-time records](../../architecture/03-context-and-scope.md#33-external-interfaces)
- [05 §5.4 Component Level — Storage adapter](../../architecture/05-building-block-view.md#54-component-level--minesweeper-cli)
- [09 ADR-006 Optional Local JSON Score Persistence with Graceful Degradation](../../architecture/09-architecture-decisions.md#adr-006-optional-local-json-score-persistence-with-graceful-degradation)

AS A Player
I WANT the game to record my clear time when I win and show my current best at the start of each game
SO THAT I get immediate feedback on a new personal best and can see my standing before playing

### SCENARIO 1: New best time is saved and announced after a win

**Scenario ID**: SCORE-FE-001.1-S1

**GIVEN**
* A `GameLoop` is constructed with `difficulty='beginner'`, a `ScoreAdapter`, `score_path`, and
  an initial `scores` dict of `{}`
* The game start time is recorded (e.g. via `time.monotonic()`) when the first board is displayed
* The player wins (all safe cells revealed); elapsed time is `42.5` seconds

**WHEN**
* `GameLoop` detects the `'won'` status and calls
  `ScoreAdapter.update_best_time(scores, 'beginner', 42.5)` then `ScoreAdapter.save`

**THEN**
* The file at `score_path` contains the JSON `{"beginner": 42.5}`
* The win output printed to stdout includes `'New best: 42.5s'` or equivalent phrasing
  (case-insensitive match on `'new best'`)

### SCENARIO 2: Existing record is not overwritten when the new time is worse

**Scenario ID**: SCORE-FE-001.1-S2

**GIVEN**
* A `GameLoop` is constructed with `difficulty='beginner'` and `scores={'beginner': 30.0}`
* The player wins with an elapsed time of `75.0` seconds (worse than the existing record)

**WHEN**
* `GameLoop` calls `ScoreAdapter.update_best_time({'beginner': 30.0}, 'beginner', 75.0)`
  and then `ScoreAdapter.save`

**THEN**
* The file at `score_path` contains the JSON `{"beginner": 30.0}` (old record preserved)
* The win output does not contain the text `'new best'` (case-insensitive)

### SCENARIO 3: Startup output shows the best time for the current difficulty when a record exists

**Scenario ID**: SCORE-FE-001.1-S3

**GIVEN**
* The score file at `score_path` contains `{"beginner": 42.5}`
* `ScoreAdapter.load(score_path)` returns `{'beginner': 42.5}`
* A `GameLoop` is constructed with `difficulty='beginner'`

**WHEN**
* The first board render is triggered (startup)

**THEN**
* The startup output printed to stdout contains the text `'42.5s'`
* The output appears before the first interactive prompt

---

## SCORE-INFRA-001.1: Docker build includes the score package and test skeleton

**Parent**: SCORE-STORY-001
**Architecture References**:
- [05 §5.4 Component Level — Storage adapter](../../architecture/05-building-block-view.md#54-component-level--minesweeper-cli)
- [09 ADR-001 Technology Stack — stdlib only, pytest test-time only](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)
- [07 §7.3 How the Software Is Run](../../architecture/07-deployment-view.md#73-how-the-software-is-run)

AS A Developer
I WANT `docker build -t kata-tests .` to succeed with the score package and its tests present
SO THAT the SCORE-STORY-001 test suite is discoverable inside the container

### SCENARIO 1: Image builds and pytest discovers score tests

**Scenario ID**: SCORE-INFRA-001.1-S1

**GIVEN**
* `minesweeper/score/adapter.py` defines `ScoreAdapter` with `update_best_time` and
  `format_best_times` as static/class methods
* `tests/score/test_best_time.py` contains tests for both methods
* `requirements.txt` lists only `pytest` (no third-party runtime dependencies)

**WHEN**
* `docker build -t kata-tests .` is run from the repo root
* `docker run --rm kata-tests` is run

**THEN**
* Both commands exit with code `0`
* `python -m pytest tests/score/test_best_time.py` inside the container exits with code `0`
* `from minesweeper.score.adapter import ScoreAdapter` does not raise `ImportError`

---

## SCORE-INFRA-001.2: pytest test execution covers update_best_time and format_best_times

**Parent**: SCORE-STORY-001
**Architecture References**:
- [05 §5.4 Component Level — Storage adapter](../../architecture/05-building-block-view.md#54-component-level--minesweeper-cli)
- [09 ADR-001 Technology Stack — stdlib only, pytest test-time only](../../architecture/09-architecture-decisions.md#adr-001-technology-stack)

AS A Developer
I WANT `docker run --rm kata-tests` to run all three `update_best_time` scenarios and both
`format_best_times` scenarios and exit with code `0`
SO THAT the SCORE-STORY-001 acceptance criteria are verified inside the container on every CI run

### SCENARIO 1: All SCORE-BE-001 scenarios pass inside the container

**Scenario ID**: SCORE-INFRA-001.2-S1

**GIVEN**
* `tests/score/test_best_time.py` contains five test functions mapping to
  SCORE-BE-001.1-S1, S2, S3 and SCORE-BE-001.2-S1, S2

**WHEN**
* `docker run --rm kata-tests python -m pytest tests/score/test_best_time.py -v` is executed

**THEN**
* All five tests are collected and pass
* Exit code is `0`
* No test is marked `xfail` or `skip`

---

## SCORE-INFRA-001.3: State remains in memory; score file is written to disk only on win

**Parent**: SCORE-STORY-001
**Architecture References**:
- [05 §5.4 Component Level — Storage adapter](../../architecture/05-building-block-view.md#54-component-level--minesweeper-cli)
- [09 ADR-006 Optional Local JSON Score Persistence with Graceful Degradation](../../architecture/09-architecture-decisions.md#adr-006-optional-local-json-score-persistence-with-graceful-degradation)
- [07 §7.6 Failure and Recovery](../../architecture/07-deployment-view.md#76-failure-and-recovery)

AS A Developer
I WANT a pytest test to confirm that `update_best_time` does not write to disk
AND that `ScoreAdapter.save` writes to the given path only when explicitly called
SO THAT the domain layer stays free of I/O side-effects

### SCENARIO 1: update_best_time performs no disk I/O

**Scenario ID**: SCORE-INFRA-001.3-S1

**GIVEN**
* `tmp_path` is a pytest-provided temporary directory
* `scores` is `{'beginner': 60.0}`

**WHEN**
* `ScoreAdapter.update_best_time(scores, 'beginner', 42.5)` is called

**THEN**
* No files are created or modified under `tmp_path` (confirmed by `list(tmp_path.iterdir()) == []`)
* The return value equals `{'beginner': 42.5}`

### SCENARIO 2: ScoreAdapter.save writes only to the explicitly provided path

**Scenario ID**: SCORE-INFRA-001.3-S2

**GIVEN**
* `path` is `tmp_path / 'scores.json'`
* `data` is `{'beginner': 42.5}`

**WHEN**
* `ScoreAdapter.save(path, data)` is called

**THEN**
* Exactly one file exists under `tmp_path`: `scores.json`
* `json.loads(path.read_text())` equals `{'beginner': 42.5}`

---

## SCORE-INFRA-001.4: Logging and observability for score persistence

**Parent**: SCORE-STORY-001
**Architecture References**:
- [08 §8.4 Logging and Diagnostics — logging to stderr](../../architecture/08-cross-cutting-concepts.md#84-logging-and-diagnostics)
- [09 ADR-006 Optional Local JSON Score Persistence with Graceful Degradation](../../architecture/09-architecture-decisions.md#adr-006-optional-local-json-score-persistence-with-graceful-degradation)
- [07 §7.6 Failure and Recovery](../../architecture/07-deployment-view.md#76-failure-and-recovery)

AS A Developer
I WANT save errors to be logged to stderr at WARNING level and score I/O to never appear on stdout
SO THAT `docker run` output allows me to diagnose persistence failures without polluting the game display

### SCENARIO 1: Save failure emits a WARNING to stderr and nothing to stdout

**Scenario ID**: SCORE-INFRA-001.4-S1

**GIVEN**
* `ScoreAdapter.save` is called with a path that raises `OSError("Permission denied")`
  (monkeypatched in the test)

**WHEN**
* `docker run --rm kata-tests python -m pytest tests/score/test_adapter.py::test_save_oserror_logs_warning -v`
  is executed

**THEN**
* The test passes and exit code is `0`
* The WARNING log record message includes `"Permission denied"` or the path string
* No WARNING or ERROR text appears on the container's stdout stream (only pytest output)

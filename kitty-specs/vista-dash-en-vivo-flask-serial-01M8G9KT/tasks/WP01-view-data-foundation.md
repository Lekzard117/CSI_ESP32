---
work_package_id: WP01
title: View Data Foundation
dependencies: []
requirement_refs:
- C-003
- FR-001
- FR-005
- FR-006
- FR-009
- NFR-004
planning_base_branch: feat/vista-dash-en-vivo-flask-serial
merge_target_branch: feat/vista-dash-en-vivo-flask-serial
branch_strategy: Planning artifacts for this mission were generated on feat/vista-dash-en-vivo-flask-serial. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feat/vista-dash-en-vivo-flask-serial unless the human explicitly redirects the landing branch.
base_branch: kitty/mission-vista-dash-en-vivo-flask-serial-01M8G9KT
base_commit: 0033dcbf55c803c101b9d698f3381ba3f9143f94
created_at: '2026-11-28T06:54:27.073538+00:00'
subtasks:
- T001
- T002
- T003
- T004
- T005
phase: Phase 1 - View Data Foundation
agent: opencode
history:
- timestamp: '2026-11-28T06:15:57Z'
  agent: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: src/flask_serial/views/
create_intent:
- src/flask_serial/views/__init__.py
- src/flask_serial/views/models.py
- src/flask_serial/views/source.py
- tests/views/__init__.py
- tests/views/test_source.py
execution_mode: code_change
model: ''
owned_files:
- src/flask_serial/views/__init__.py
- src/flask_serial/views/models.py
- src/flask_serial/views/source.py
- tests/views/__init__.py
- tests/views/test_source.py
role: implementer
tags: []
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP01 – View Data Foundation

## ⚡ Do This First: Load Agent Profile

Use the `/ad-hoc-profile-load` skill to load the agent profile specified in the frontmatter (or any user-defined profile), and behave according to its guidance before parsing the rest of this prompt.

- **Profile**: `python-pedro`
- **Role**: `implementer`
- **Agent/tool**: `opencode`

Selected from the built-in `agent_profiles` pack because this WP is Python implementation over `src/flask_serial/views/` with pytest tests.

If no profile is specified, run `spec-kitty agent profile list` and select the best match for this work package's `task_type` and `authoritative_surface`.

---

## ⚠️ IMPORTANT: Review Feedback

**Read this first if you are implementing this task!**

- **Has review feedback?**: Check the `review_ref` field in the event log (via `spec-kitty agent tasks status` or the Activity Log below).
- **You must address all feedback** before your work is complete. Feedback items are your implementation TODO list.
- **Report progress**: As you address each feedback item, update the Activity Log explaining what you changed.

---

## Review Feedback

*[If this WP was returned from review, the reviewer feedback reference appears in the Activity Log below or in the status event log.]*

---

## Markdown Formatting

Wrap HTML/XML tags in backticks: `` `<div>` ``, `` `<script>` ``. Use language identifiers in code blocks: `python`, `bash`.

---

## Objectives & Success Criteria

- Create the differentiated directory `src/flask_serial/views/` requested by the user.
- Produce an immutable `ViewSnapshot` DTO whose `to_dict()` matches `contracts/view-snapshot.schema.json` exactly.
- Produce a `ViewSource` abstraction and a `CsiWindowViewSource` implementation that reads the existing in-memory `CsiWindowSnapshot` without HTTP and without modifying acquisition.
- Derive `iq.real`, `iq.imag` and raw `amplitudes` from the same parsed complex vector; never from the processing pipeline.
- Classify `no_data`, `warming_up`, `ok` and `stale` deterministically and attach local warnings.
- Cover the provider with pytest using stubs only; no `pyserial` hardware required.

**Acceptance gates**: `pytest tests/views/test_source.py -q` passes; `/api/latest` is untouched; no AGC/Hampel/SSNR import or call exists under `src/flask_serial/views/`.

---

## Context & Constraints

Authoritative documents (read them before coding):

- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/spec.md` — FR-001, FR-005, FR-006, FR-009, C-003, NFR-004.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/plan.md` — IC-01 and the `src/flask_serial/views/` structure.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/data-model.md` — DTO fields, enum states and invariants.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/contracts/view-snapshot.schema.json` — exact JSON shape.
- `.kittify/charter/charter.md` — academic project, no new CI gate.

Existing code facts:

- `CsiWindowSnapshot.subcarriers` is a NumPy `complex64` matrix `(n_frames, n_subcarriers)`.
- `CsiWindowSnapshot` also has `amplitudes`, but those amplitude values may have been produced upstream; this WP must derive the displayed amplitude from `subcarriers` as published with `np.abs()` to satisfy FR-009/NFR-004, without applying any calibration of its own.
- `AppState.get_window(port)` may return `None`; `window.snapshot()` may return an object with zero frames. Both must degrade to `no_data`.
- The source consumes `subcarriers` as published, regardless of whether `compensate_agc` is `False` or `True`. `create_app()` currently defaults to `False`; do not change that setting and do not compensate here.

Architectural decision already locked: the future raw-serial source must implement the same `ViewSource` protocol and return the same DTO, so the Dash layer never changes (C-003). Do not implement that future source now; only leave the seam clean.

**Do not**: edit `src/flask_serial/routes/`, `src/flask_serial/processing.py`, `src/flask_serial/__init__.py`, `pyproject.toml`, or any file owned by WP02–WP05.

---

## Branch Strategy

- **Strategy**: Planning artifacts were generated on `feat/vista-dash-en-vivo-flask-serial`. During `/spec-kitty.implement` this WP may branch from a dependency-specific base, but completed changes must merge back into `feat/vista-dash-en-vivo-flask-serial` unless the human explicitly redirects the landing branch.
- **Planning base branch**: `feat/vista-dash-en-vivo-flask-serial`
- **Merge target branch**: `feat/vista-dash-en-vivo-flask-serial`

> These fields are populated automatically by `spec-kitty agent mission tasks`. Do NOT change them manually unless the branch topology changed. Execution worktrees are allocated later from `lanes.json`; this prompt does not create one.

---

## Subtasks & Detailed Guidance

### Subtask T001 – Create `src/flask_serial/views/` package and `ViewSnapshot` DTO

- **Purpose**: Establish the differentiated view package and the immutable data contract that every later layer consumes.
- **Files**:
  - `src/flask_serial/views/__init__.py` (new)
  - `src/flask_serial/views/models.py` (new)
- **Parallel?**: Yes with WP02's dependency edit; sequential with the rest of this WP.
- **Steps**:
  1. Create `src/flask_serial/views/` with an `__init__.py` that re-exports `FreshnessStatus`, `ViewSnapshot`, `IqMatrix` and `ViewSource` without importing Dash or Flask routes.
  2. In `models.py`, define `FreshnessStatus(str, Enum)` with exactly `no_data`, `warming_up`, `ok`, `stale`.
  3. Define `@dataclass(frozen=True) class IqMatrix` with `real: tuple[tuple[float, ...], ...]` and `imag: tuple[tuple[float, ...], ...]`; provide `to_dict()` returning `{"real": [...], "imag": [...]}` with plain lists of floats.
  4. Define `@dataclass(frozen=True) class ViewSnapshot` with fields:
     - `port: str`
     - `status: FreshnessStatus`
     - `shape: tuple[int, int]`
     - `timestamps: tuple[float, ...]`
     - `iq: IqMatrix`
     - `amplitudes: tuple[tuple[float, ...], ...]`
     - `generated_at: datetime`
     - `age_seconds: float`
     - `warnings: tuple[str, ...]`
  5. Implement `ViewSnapshot.to_dict()` so the resulting keys are exactly `port`, `status`, `shape`, `timestamps`, `iq`, `amplitudes`, `generated_at`, `age_seconds`, `warnings`; `status` must be the enum value string; `generated_at` must be ISO-8601 UTC ending in `Z`.
  6. Add `__post_init__` validation: `port` non-empty; `age_seconds >= 0`; `len(shape) == 2`; when data exists, `len(timestamps) == shape[0]`, `len(iq.real) == len(iq.imag) == len(amplitudes) == shape[0]`, and each row length equals `shape[1]`.
  7. When `status == no_data`, allow empty matrices with `shape == (0, 0)` and force `age_seconds == 0`; do not raise.
  8. Include concise docstrings that use canonical terms: “vector I/Q parseado”, “amplitud cruda derivada”, “estado desactualizado”.
- **Notes**: Use tuples internally to make the DTO immutable; convert to lists only at `to_dict()`. Avoid `numpy` types in the public DTO so JSON serialization is trivial and deterministic.

---

### Subtask T002 – Implement `ViewSource` protocol and `CsiWindowViewSource` mapping

- **Purpose**: Turn the existing snapshot into the DTO behind a replaceable interface, so a future raw-serial source can be added without touching the renderer.
- **Files**: `src/flask_serial/views/source.py` (new)
- **Parallel?**: No — depends on T001.
- **Steps**:
  1. Define `class ViewSource(Protocol)` with `get_snapshot(self, port: str) -> ViewSnapshot`.
  2. Implement `CsiWindowViewSource` with an optional `state` argument defaulting to the module-level `flask_serial.state.app_state`; this permits injection in tests.
  3. `get_snapshot(port)` must:
     - normalize `port` with `str(port).strip()` and use `/dev/ttyUSB0` when empty after normalization;
     - obtain `window = state.get_window(port)` inside a `try/except` that logs and returns `no_data` if state is not initialized;
     - call `window.snapshot()` inside a `try/except` that returns `no_data` with a warning if the snapshot cannot be produced;
     - treat an empty frame list or missing `subcarriers` as `no_data`.
  4. For a valid snapshot:
     - `csi = np.asarray(snapshot.subcarriers)`;
     - `real = np.real(csi).tolist()`, `imag = np.imag(csi).tolist()`;
     - `amplitudes = np.abs(csi).tolist()`;
     - `timestamps = [float(t) for t in snapshot.timestamps]`;
     - `shape = tuple(int(v) for v in csi.shape)`.
  5. Build the DTO with `generated_at = datetime.now(timezone.utc)` and `age_seconds` computed from the newest timestamp as described in T003.
  6. Never call `parse_line`, `CsiFrame.from_csi_data`, `pipeline.process` or anything under `routes/processing.py`.
  7. Add a class docstring stating that `RawSerialViewSource` is a future implementation of the same protocol and is intentionally absent.
- **Notes**: If `timestamps` are in seconds, `age_seconds = max(0.0, now_epoch - newest)`. If the newest timestamp is in the future relative to the server clock, clamp to `0.0` and add a warning `timestamp_in_future` rather than producing a negative age.

---

### Subtask T003 – Implement freshness classification and local warnings

- **Purpose**: Make freshness explicit and deterministic so the client can preserve the last valid value without inventing data.
- **Files**: `src/flask_serial/views/source.py`
- **Parallel?**: No — depends on T002.
- **Steps**:
  1. Add a module constant `STALE_AFTER_SECONDS = 2.0` matching NFR-001.
  2. Implement `_classify_status(snapshot_like, age_seconds) -> FreshnessStatus`:
     - `no_data` when there is no snapshot or no valid complex matrix;
     - `warming_up` when frames exist but the window is not ready (`window.is_ready()` is false, or frame count < configured size);
     - `stale` when `age_seconds > 2.0`;
     - `ok` otherwise.
  3. Implement `_warnings(snapshot_like, csi, timestamps) -> tuple[str, ...]` that appends stable codes:
     - `no_window` when `get_window` returned `None`;
     - `empty_snapshot` when frame count is zero;
     - `lag_mismatch` when `len(timestamps) != csi.shape[0]`;
     - `non_monotonic_timestamps` when any timestamp is less than its predecessor;
     - `timestamp_in_future` when the newest timestamp exceeds `now_epoch`;
     - `stale_snapshot` when status is `stale`.
  4. For malformed dimensions, return `no_data` with warning `lag_mismatch` and `shape == (0, 0)`. `stale` is reserved exclusively for `age_seconds > 2.0` from step 2; it must not imply that this stateless provider retained prior data. Retention of the last valid snapshot belongs to the Dash client's `LastValidCache` (see T013). Never fill missing values with synthetic zeros.
  5. Log warnings at `logging.WARNING` but do not raise for data anomalies; the endpoint must stay available.
- **Notes**: The `warming_up` state is not an error. Keep the distinction between “not enough frames yet” and “frames stopped arriving” because the client treats them differently in the status label. Keep the provider stateless: it classifies only the payload it is given and never serves a remembered matrix.

---

### Subtask T004 – Test provider happy path, `no_data` and `warming_up`

- **Purpose**: Lock the DTO shape and the two non-error early states before adding edge cases.
- **Files**: `tests/views/__init__.py` (new, may be empty), `tests/views/test_source.py` (new)
- **Parallel?**: Yes with T005 provided both authors coordinate on one file; prefer sequential writes to avoid conflicts.
- **Steps**:
  1. Build a lightweight stub window class exposing `snapshot()` and `is_ready()`; return a simple namespace with `subcarriers`, `timestamps`, `amplitudes`, `macs`, etc.
  2. Build a stub state object exposing `get_window(port)`.
  3. Test `ok`: a `(4, 3)` complex matrix with timestamps slightly behind `time.time()`, ready window → `status == ok`, `shape == (4, 3)`, `real/imag/amplitudes` have matching dimensions, `amplitudes == pytest.approx(abs(csi))`, and `to_dict()` keys equal the schema's required keys.
  4. Test `no_data`: stub state returns `None` → `status == no_data`, `shape == (0, 0)`, `age_seconds == 0`, warning `no_window`, `to_dict()` is JSON-serializable.
  5. Test `warming_up`: two frames while `is_ready()` is false → `status == warming_up`, data still present, no synthetic padding to the target size.
  6. Assert `generated_at` parses with `datetime.fromisoformat(value.replace("Z", "+00:00"))`.
- **Notes**: Use `pytest` and pure Python stubs. Do not import `pyserial`, Flask or Dash in this file.

---

### Subtask T005 – Test malformed dimensions, `stale` and future-source seam

- **Purpose**: Prove anomalies are signalled without breaking the DTO and prove the protocol seam is ready for C-003.
- **Files**: `tests/views/test_source.py`
- **Parallel?**: Yes with T004 at design time; implement sequentially in one file.
- **Steps**:
  1. Test `stale`: newest timestamp older than `STALE_AFTER_SECONDS` → `status == stale`, `age_seconds > 2`, warning `stale_snapshot`, amplitudes still present.
  2. Test `lag_mismatch`: timestamps length differs from frame count → warning `lag_mismatch`, `status == no_data`, `shape == (0, 0)`; DTO remains valid and JSON-serializable. Assert no prior matrix is returned or fabricated by the stateless provider.
  3. Test `non_monotonic_timestamps` and `timestamp_in_future` warnings.
  4. Test that `CsiWindowViewSource` accepts an injected `state` object and does not import `flask_serial.state.app_state` at module import time in a way that makes tests fail when state is absent.
  5. Test the extension seam: define a local class with `get_snapshot()` returning a `ViewSnapshot` and assert it satisfies `isinstance(source, ViewSource)` via `runtime_checkable`, proving a future `RawSerialViewSource` can be dropped in.
  6. Add a static guard test that `source.py` source text contains no `AGC`, `hampel`, `SSNR` or `pipeline` calls (case-insensitive), protecting FR-006/FR-009.
- **Notes**: Keep assertions tolerant of float rounding; use `pytest.approx` for `age_seconds`.

---

## Test Strategy (required)

- Command: `pytest tests/views/test_source.py -q`
- Required cases: `ok`, `no_data`, `warming_up`, `stale`, `lag_mismatch`, `non_monotonic_timestamps`, `timestamp_in_future`, protocol seam, no-processing guard.
- Fixtures: local stubs only; no serial port, no Flask app, no Dash app.
- Validation: every case calls `to_dict()` and `json.dumps()` to prove the JSON contract is satisfied.

---

## Risks & Mitigations

- **Risk**: NumPy scalar types leak into the DTO and break `jsonify`. Mitigation: convert with `.tolist()`/`float()` in T002.
- **Risk**: `app_state` import side effects. Mitigation: default the state argument lazily inside `get_snapshot()`, not at module import.
- **Risk**: Upstream `CsiWindowSnapshot.amplitudes` is reused accidentally. Mitigation: compute `np.abs(subcarriers)` in T002 and add the static guard in T005.
- **Risk**: Ambiguous timestamp units. Mitigation: document seconds assumption in T002; clamp future timestamps and warn.

---

## Review Guidance

- Verify the directory is exactly `src/flask_serial/views/` and no files were added under `routes/`.
- Verify `ViewSnapshot.to_dict()` matches `contracts/view-snapshot.schema.json` key-for-key.
- Verify `amplitudes` equals `abs(subcarriers)` and is not read from any processed field.
- Verify `warming_up` does not pad frames and `no_data` does not fabricate vectors.
- Verify tests pass without hardware: `pytest tests/views/test_source.py -q`.

---

## Activity Log

> **CRITICAL**: Activity log entries MUST be in chronological order (oldest first, newest last).

### How to Add Activity Log Entries

1. Scroll to the bottom and APPEND the new entry; never prepend or insert in the middle.
2. Format: `- YYYY-MM-DDTHH:MM:SSZ – <agent_id> – <brief action>`
3. Use current UTC time from `date -u "+%Y-%m-%dT%H:%M:%SZ"`.
4. The acceptance system reads the LAST entry as current state.

**Initial entry**:

- 2026-11-28T06:15:57Z – system – Prompt created.

### Updating Status

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task WP01 --to <lane>` to change WP status. Subtask completion uses `spec-kitty agent tasks mark-status T001 T002 --status done`.

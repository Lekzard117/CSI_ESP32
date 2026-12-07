---
work_package_id: WP03
title: Independent Dash View
dependencies:
- WP02
requirement_refs:
- FR-001
- FR-002
- FR-003
- FR-004
- FR-005
- FR-009
- NFR-001
- NFR-002
planning_base_branch: feat/vista-dash-en-vivo-flask-serial
merge_target_branch: feat/vista-dash-en-vivo-flask-serial
branch_strategy: Planning artifacts for this mission were generated on feat/vista-dash-en-vivo-flask-serial. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feat/vista-dash-en-vivo-flask-serial unless the human explicitly redirects the landing branch.
base_branch: kitty/mission-vista-dash-en-vivo-flask-serial-01M8G9KT
base_commit: 0033dcbf55c803c101b9d698f3381ba3f9143f94
created_at: '2026-11-30T22:44:28.251711+00:00'
subtasks:
- T011
- T012
- T013
- T014
- T015
- T016
phase: Phase 3 - Independent Dash View
agent: opencode
history:
- timestamp: '2026-11-28T06:15:57Z'
  agent: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: src/flask_serial/views/
create_intent:
- src/flask_serial/views/validation.py
- src/flask_serial/views/dash_app.py
- src/flask_serial/views/runner.py
- tests/views/test_dash_layout.py
execution_mode: code_change
model: ''
owned_files:
- src/flask_serial/views/validation.py
- src/flask_serial/views/dash_app.py
- src/flask_serial/views/runner.py
- tests/views/test_dash_layout.py
role: implementer
tags: []
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP03 – Independent Dash View

## ⚡ Do This First: Load Agent Profile

Use the `/ad-hoc-profile-load` skill to load the agent profile specified in the frontmatter (or any user-defined profile), and behave according to its guidance before parsing the rest of this prompt.

- **Profile**: `python-pedro`
- **Role**: `implementer`
- **Agent/tool**: `opencode`

Selected from the built-in `agent_profiles` pack because the Dash UI is authored in Python and this WP remains a Python implementation plus pytest task.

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

- Build a Dash application that runs in its **own process** and polls `GET /views/latest` from WP02.
- Render a heatmap of raw amplitudes `|I+jQ|` and a per-subcarrier I/Q figure for a selected recent frame.
- Preserve the last valid snapshot on `warming_up`, `no_data`, `stale` and network errors; show its age explicitly.
- Expose **no** controls that start, stop, reset or reconfigure acquisition or the serial port.
- Use only standard-library HTTP client code; no new `requests` dependency.

**Acceptance gates**: `pytest tests/views/test_dash_layout.py -q` passes; layout contains no acquisition controls; no AGC/Hampel/SSNR/filter call exists in the view package; `python -m flask_serial.views.runner` starts a Dash server on `CSI_VIEW_PORT` without importing acquisition code.

---

## Context & Constraints

Authoritative documents:

- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/spec.md` — FR-001, FR-002, FR-003, FR-004, FR-005, FR-007, FR-009, NFR-001, NFR-002, NFR-003.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/plan.md` — IC-03 and the Dash-independent-process decision.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/data-model.md` — `LastValidCache` fields and reasons.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/contracts/dash-polling.md` — polling period, status labels, CORS assumptions.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/contracts/view-snapshot.schema.json` — payload shape.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/research.md` — Decision Moment `01M8GBXSD3YJKFZKNBTCXRZ1T2`.

Locked decisions:

- Dash is **not** mounted inside `create_app()`; it is a separate process on the same machine.
- Flask CORS is already configured by WP02 for `http://localhost:<CSI_VIEW_PORT>` and `http://127.0.0.1:<CSI_VIEW_PORT>`; `CSI_VIEW_PORT` is the **Dash listen port**, not the serial port.
- The observed serial port is `CSI_SERIAL_PORT` (default `/dev/ttyUSB0`) and is a fixed read-only value for the session. Do not add a port-change control.
- Frame selection is allowed because it only chooses which already-received frame to inspect; it must not start/stop/reconfigure anything.

**Do not**: import `SerialReader`, `AcquisitionWorker`, `send_settime`, `send_reset`, `parse_line` or `pipeline` into the Dash files. Do not modify WP01/WP02 files or any contract document.

---

## Branch Strategy

- **Strategy**: Planning artifacts were generated on `feat/vista-dash-en-vivo-flask-serial`. During `/spec-kitty.implement` this WP may branch from a dependency-specific base, but completed changes must merge back into `feat/vista-dash-en-vivo-flask-serial` unless the human explicitly redirects the landing branch.
- **Planning base branch**: `feat/vista-dash-en-vivo-flask-serial`
- **Merge target branch**: `feat/vista-dash-en-vivo-flask-serial`

> These fields are populated automatically by `spec-kitty agent mission tasks`. Do NOT change them manually unless the branch topology changed. Execution worktrees are allocated later from `lanes.json`; this prompt does not create one.

---

## Subtasks & Detailed Guidance

### Subtask T011 – Implement minimal `ViewSnapshot` payload validation

- **Purpose**: Reject malformed API responses before they can corrupt the last-valid cache or the figures.
- **Files**: `src/flask_serial/views/validation.py` (new)
- **Parallel?**: Yes with T014 and T016; no dependency on layout code.
- **Steps**:
  1. Define `REQUIRED_KEYS = ("port", "status", "shape", "timestamps", "iq", "amplitudes", "generated_at", "age_seconds", "warnings")`.
  2. Define `ALLOWED_STATUSES = {"no_data", "warming_up", "ok", "stale"}`.
  3. Implement `validate_payload(payload: Any) -> tuple[bool, str]`:
     - return `(False, "not_object")` if not a dict;
     - return `(False, "missing_keys")` if any required key is missing;
     - return `(False, "bad_status")` if status is not in the allowed set;
     - return `(False, "bad_shape")` if shape is not a 2-item list of non-negative ints;
     - return `(False, "bad_age")` if `age_seconds` is not a finite number ≥ 0;
     - return `(False, "bad_iq")` if `iq` is not a dict with `real`/`imag` lists of equal outer length;
     - return `(False, "bad_matrix")` if `timestamps`, `iq.real`, `iq.imag` and `amplitudes` do not all have `shape[0]` rows or if row lengths differ from `shape[1]`;
     - return `(True, "")` otherwise.
  4. Implement `normalise_payload(payload: dict) -> dict` that returns a shallow copy with `warnings` coerced to a list of strings and `timestamps` coerced to floats.
  5. Do not add a `jsonschema` dependency; this lightweight validator is sufficient and testable.
  6. Include a docstring stating that the validator mirrors `contracts/view-snapshot.schema.json` and intentionally ignores extra keys.
- **Notes**: `no_data` payloads with `shape == [0, 0]` must pass validation; do not treat empty matrices as malformed.

---

### Subtask T012 – Implement Dash layout: interval, heatmap, I/Q figure, status indicator

- **Purpose**: Create the visual surface the administrator opens while the stream is active.
- **Files**: `src/flask_serial/views/dash_app.py` (new)
- **Parallel?**: No — T013 attaches callbacks to these component ids.
- **Steps**:
  1. Import `Dash`, `html`, `dcc` from Dash and `go` from Plotly.
  2. Define `create_dash_app(api_url: str | None = None, poll_ms: int | None = None, fetcher: Callable[[str, str], dict] | None = None) -> Dash`.
  3. Resolve config:
     - `api_url = api_url or os.getenv("CSI_VIEW_API_URL", "http://localhost:5000")`;
     - `poll_ms = poll_ms or int(os.getenv("CSI_VIEW_POLL_MS", "500"))`, clamped to `100..5000`;
     - `serial_port = os.getenv("CSI_SERIAL_PORT", "/dev/ttyUSB0")`.
  4. Create `app = Dash(__name__, title="CSI I/Q en vivo")` and set `app.server.config["CSI_VIEW_API_URL"]`, `["CSI_VIEW_POLL_MS"]`, `["CSI_SERIAL_PORT"]` for introspection.
  5. Build layout with exactly these ids:
     - `dcc.Store(id="view-cache", data=None)`;
     - `dcc.Interval(id="view-interval", interval=poll_ms, n_intervals=0)`;
     - `html.Div(id="view-status")`;
     - `dcc.Dropdown(id="frame-selector", clearable=False)`;
     - `dcc.Graph(id="amplitude-heatmap")`;
     - `dcc.Graph(id="iq-figure")`.
  6. Use a simple readable style: title `h3`, status text with `id="view-status"`, two graph cards stacked vertically. No external CSS or JS.
  7. The frame dropdown is read-only observation: options are timestamps of the cached snapshot; it has no `disabled == False` acquisition meaning. Add a `title`/tooltip text “Solo observación”.
  8. Do not include `dcc.Input`, buttons, checklist, radio items or upload controls.
- **Notes**: Keep component ids stable; T013 and the tests depend on them.

---

### Subtask T013 – Implement polling callback with `LastValidCache` retention

- **Purpose**: Satisfy FR-003/FR-004/NFR-001/NFR-002 without inventing data or flooding the UI.
- **Files**: `src/flask_serial/views/dash_app.py`
- **Parallel?**: No — depends on T012 and T011.
- **Steps**:
  1. Implement `fetch_snapshot(api_url: str, serial_port: str) -> dict` using `urllib.request.urlopen(f"{api_url.rstrip('/')}/views/latest?port={quote(serial_port)}", timeout=1.0)`, `json.load`, and `normalise_payload` from T011. Raise on invalid payload.
  2. Define `@dataclass class LastValidCache` with `snapshot: dict | None`, `received_at: str | None`, `reason: str`.
  3. Implement `_cache_from_store(cache_data: dict | None) -> LastValidCache` that rebuilds the cache from `dcc.Store` data, tolerating `None`.
  4. Implement `_status_label(cache: LastValidCache, now: datetime) -> str`:
     - no cache and no snapshot → `sin datos aún`;
     - `status == warming_up` → `calentando`;
     - `status == ok` → `en vivo`;
     - `status == stale`, `network_error` or `port_change` → `desactualizado (N s)` where N is `int(cache.snapshot["age_seconds"])` or elapsed seconds since `received_at`.
  5. Implement `_heatmap_figure(snapshot: dict | None) -> go.Figure` using `go.Heatmap(z=snapshot["amplitudes"], x=range(shape[1]), y=range(shape[0]), colorscale="Viridis")`; title must contain `Amplitud cruda |I+jQ|`. Return an empty figure with a “sin datos aún” annotation when no snapshot.
  6. Implement `_iq_figure(snapshot: dict | None, frame_index: int | None) -> go.Figure` with `go.Scatter` for `iq.real` and `iq.imag` versus subcarrier index for the chosen frame (default last). Title must not mention processing, gain or filtering.
  7. Implement `_frame_options(snapshot: dict | None) -> list[dict]` from `timestamps` using labels like `frame 0 (t=...)`.
  8. Register `@app.callback` with:
     - Inputs: `Input("view-interval", "n_intervals")`, `Input("frame-selector", "value")`;
     - States: `State("view-cache", "data")`;
     - Outputs: `view-status.children`, `amplitude-heatmap.figure`, `iq-figure.figure`, `frame-selector.options`, `frame-selector.value`, `view-cache.data`.
  9. Callback behavior:
     - fetch a fresh payload; on success validate it;
     - if `status == ok` or `warming_up`, replace `cache.snapshot` (warming_up still has real frames); set `reason = ""`;
     - if `status in {"no_data", "stale"}` or validation/network error, keep the existing `cache.snapshot`, set `reason` to `no_data`, `stale` or `network_error`;
     - detect `port_change` when a valid payload's `port` differs from the cached snapshot's `port`; keep the old snapshot and set `reason = "port_change"`;
     - never replace retained data with zeros or synthesized matrices.
  10. Assign the inner callback function to `app.view_update` as a test seam (e.g. `app.view_update = update_view`) so tests can invoke it directly without a browser.
- **Notes**: The default 500 ms interval with a 1 s HTTP timeout satisfies the ≤2 s freshness goal. `CSI_VIEW_POLL_MS` may be set to 100 ms (10 updates/s, the NFR-002 upper bound); T018 verifies that case stays readable and never fabricates data. Do not add animation or transitions that flicker.

---

### Subtask T014 – Implement `runner.py` independent-process entrypoint

- **Purpose**: Provide the second process command documented in `quickstart.md` without coupling it to `create_app()`.
- **Files**: `src/flask_serial/views/runner.py` (new)
- **Parallel?**: Yes with T011/T016.
- **Steps**:
  1. Implement `main()` that reads `CSI_VIEW_API_URL`, `CSI_VIEW_PORT` (Dash listen port, default 8050), `CSI_VIEW_POLL_MS` and `CSI_SERIAL_PORT`.
  2. Validate `CSI_VIEW_PORT` is an integer in `1..65535`; exit with a clear message if invalid.
  3. Call `create_dash_app(...)` from T012 and run with `host="127.0.0.1"`, `port=dash_port`, `debug=False`, `use_reloader=False`.
  4. Add `if __name__ == "__main__": main()`.
  5. Do not import `flask_serial.create_app`, `state`, `reader`, `acquisition` or `commands`.
  6. Add a module docstring explaining that this process only observes the already-running Flask API.
- **Notes**: Binding to `127.0.0.1` keeps the view local per the CORS contract. Do not expose `--host=0.0.0.0`.

---

### Subtask T015 – Smoke-test Dash layout and callback with fake HTTP responses

- **Purpose**: Verify rendering and retention logic without a browser or a running server.
- **Files**: `tests/views/test_dash_layout.py` (new)
- **Parallel?**: Yes with T016 at design time; keep both in this one file.
- **Steps**:
  1. Create `valid_payload(status="ok", age=0.2)` helper returning a schema-valid dict with a `(2, 3)` complex-equivalent `iq` and matching `amplitudes`.
  2. Build the app with `create_dash_app(api_url="http://localhost:5000", poll_ms=500, fetcher=lambda url, port: payload)`.
  3. Assert layout component ids include all six ids from T012 and no acquisition-control component ids.
  4. Invoke `app.view_update(0, None, None)` and assert:
     - status children contains `en vivo`;
     - `view-cache.data["snapshot"]["status"] == "ok"`;
     - heatmap figure data exists and its `z` equals the payload amplitudes;
     - I/Q figure has two scatter traces named `I` and `Q`.
  5. Change fetcher to return `stale` payload and invoke callback with previous cache; assert status contains `desactualizado` and cached snapshot is unchanged.
  6. Change fetcher to raise `URLError`; assert status contains `desactualizado` and cache survives.
  7. Change fetcher to return `no_data` with no cache; assert `sin datos aún` and no figure data.
  8. Assert invalid payload (`status="bad"`) is treated as a network-style error and does not corrupt cache.
- **Notes**: Use `pytest` and `monkeypatch`; do not start a Dash server in tests.

---

### Subtask T016 – Assert no acquisition controls and no processing in the layout

- **Purpose**: Enforce FR-007/FR-006 with objective static checks.
- **Files**: `tests/views/test_dash_layout.py`
- **Parallel?**: Yes with T015.
- **Steps**:
  1. Read `src/flask_serial/views/dash_app.py` and `src/flask_serial/views/runner.py` source text.
  2. Assert neither contains `Serial(`, `send_settime`, `send_reset`, `reader`, `acquisition`, `compensate_agc`, `hampel`, `SSNR`, `AGC`, `savitzky`, `butter` or `pipeline` (case-insensitive).
  3. Assert the layout source contains no `dcc.Input`, `html.Button`, `html.Checklist`, `html.RadioItems` or `dcc.Upload` components.
  4. Assert the only numeric transformation in `dash_app.py` is `abs`/`np.abs` equivalently already supplied by the API; the Dash layer must not recompute amplitudes from any other source.
  5. Assert `runner.py` binds to `127.0.0.1` and never `0.0.0.0`.
- **Notes**: If a future refactor needs a read-only selector, add it to the allowed component list explicitly rather than weakening this test.

---

## Test Strategy (required)

- Command: `pytest tests/views/test_dash_layout.py -q`
- Required cases: layout ids, `ok` render, `stale` retention, `network_error` retention, initial `no_data`, invalid payload rejection, static no-control/no-processing guards, local bind.
- Fixtures: fake `fetcher` callable injected into `create_dash_app`; no live HTTP server, no browser, no serial hardware.

---

## Risks & Mitigations

- **Risk**: Dash callback signature mismatch with multiple Inputs/States/Outputs. Mitigation: keep the exact id list in T012/T013 and invoke `app.view_update` directly in tests.
- **Risk**: Cached payload contains NumPy types after JSON round-trip. Mitigation: validator coerces to plain floats; `dcc.Store` data is JSON-only.
- **Risk**: Port naming confusion violates the CORS contract. Mitigation: `CSI_VIEW_PORT` is Dash port everywhere; `CSI_SERIAL_PORT` is the observed stream. WP05 will document it.
- **Risk**: UI flicker at 10 updates/s. Mitigation: 500 ms interval, no animation, stable component ids, cache retained on non-ok states.

---

## Review Guidance

- Confirm Dash runs as a separate process and `create_app()` does not import it.
- Confirm the heatmap uses API-provided `amplitudes` derived from raw I/Q, not any processed field.
- Confirm last-valid retention works for `stale`, `no_data`, `port_change` and network errors.
- Confirm no acquisition control component or function exists.
- Confirm `python -m flask_serial.views.runner` is the documented second-process command.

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

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task WP03 --to <lane>` to change WP status. Subtask completion uses `spec-kitty agent tasks mark-status T011 T012 --status done`.

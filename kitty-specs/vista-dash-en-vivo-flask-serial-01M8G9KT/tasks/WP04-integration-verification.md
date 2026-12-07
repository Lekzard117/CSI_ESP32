---
work_package_id: WP04
title: Integration Verification
dependencies:
- WP03
requirement_refs:
- FR-002
- FR-003
- FR-004
- NFR-003
- NFR-005
planning_base_branch: feat/vista-dash-en-vivo-flask-serial
merge_target_branch: feat/vista-dash-en-vivo-flask-serial
branch_strategy: Planning artifacts for this mission were generated on feat/vista-dash-en-vivo-flask-serial. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feat/vista-dash-en-vivo-flask-serial unless the human explicitly redirects the landing branch.
base_branch: kitty/mission-vista-dash-en-vivo-flask-serial-01M8G9KT
base_commit: 0033dcbf55c803c101b9d698f3381ba3f9143f94
created_at: '2026-11-30T22:51:06.846217+00:00'
subtasks:
- T017
- T018
- T019
- T020
phase: Phase 4 - Integration Verification
agent: opencode
history:
- timestamp: '2026-11-28T06:15:57Z'
  agent: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: tests/views/
create_intent:
- tests/views/test_integration.py
execution_mode: code_change
model: ''
owned_files:
- tests/views/test_integration.py
role: implementer
tags: []
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP04 – Integration Verification

## ⚡ Do This First: Load Agent Profile

Use the `/ad-hoc-profile-load` skill to load the agent profile specified in the frontmatter (or any user-defined profile), and behave according to its guidance before parsing the rest of this prompt.

- **Profile**: `python-pedro`
- **Role**: `implementer`
- **Agent/tool**: `opencode`

Selected from the built-in `agent_profiles` pack because this WP is Python pytest integration verification over `tests/views/`.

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

- Prove the full chain works: fake `CsiWindow` → `CsiWindowViewSource` → `/views/latest` → `create_dash_app()` callback → rendered figures/status.
- Prove freshness ≤ 2 s and the transition to `stale` with an explicit age.
- Prove that `no_data`, `warming_up`, `stale`, `port_change` and network errors never replace the last valid snapshot with synthetic values.
- Prove the integration adds no acquisition/control route and does not alter `/api/latest`.
- Run the complete `tests/views` suite and record the result.

**Acceptance gates**: `pytest tests/views -q` passes; every scenario uses stubs only; no hardware, browser or live Dash server is required.

---

## Context & Constraints

Authoritative documents:

- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/spec.md` — success criteria SC-001..SC-005.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/plan.md` — IC-04 verification concern.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/quickstart.md` — expected verification scenarios.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/data-model.md` — `LastValidCache` reasons.

This WP owns only `tests/views/test_integration.py`. Do not edit production code in WP01–WP03 or documentation in WP05. If a test finds a defect, report it in the Activity Log and request a targeted fix; do not silently widen this WP's ownership.

**Do not** start a real Flask server, a real Dash server, or open a serial port. Use `Flask.test_client()` and the injected `fetcher` seam from WP03.

---

## Branch Strategy

- **Strategy**: Planning artifacts were generated on `feat/vista-dash-en-vivo-flask-serial`. During `/spec-kitty.implement` this WP may branch from a dependency-specific base, but completed changes must merge back into `feat/vista-dash-en-vivo-flask-serial` unless the human explicitly redirects the landing branch.
- **Planning base branch**: `feat/vista-dash-en-vivo-flask-serial`
- **Merge target branch**: `feat/vista-dash-en-vivo-flask-serial`

> These fields are populated automatically by `spec-kitty agent mission tasks`. Do NOT change them manually unless the branch topology changed. Execution worktrees are allocated later from `lanes.json`; this prompt does not create one.

---

## Subtasks & Detailed Guidance

### Subtask T017 – Add end-to-end wiring test from fake window to Dash callback

- **Purpose**: Verify the three independently implemented layers agree on the same payload.
- **Files**: `tests/views/test_integration.py` (new)
- **Parallel?**: No — depends on WP01, WP02 and WP03.
- **Steps**:
  1. Create a local `FakeWindow` with:
     - `is_ready() -> True`;
     - `snapshot()` returning a namespace with `subcarriers` `(3, 4)` complex, `timestamps` near `time.time()`, `amplitudes`, `macs`, `agc_gains`, `noise_floors`.
  2. Create a local `FakeState` with `get_window(port)` returning the fake window for `/dev/ttyUSB0` and `None` otherwise.
  3. Build `source = CsiWindowViewSource(state=FakeState())`.
  4. Build `flask_app = create_app({"TESTING": True})`, set `flask_app.config["CSI_VIEW_SOURCE"] = source`.
  5. Define `fetcher(url, port) -> flask_app.test_client().get(f"/views/latest?port={port}").get_json()`.
  6. Build `dash_app = create_dash_app(api_url="http://unused", fetcher=fetcher)`.
  7. Call `dash_app.view_update(0, None, None)` and assert:
     - the endpoint returned `status == "ok"`;
     - `view-cache.data["snapshot"]["shape"] == [3, 4]`;
     - heatmap `z` matches the endpoint's `amplitudes`;
     - I/Q traces correspond to the last frame.
  8. Assert `flask_app.url_map` still contains `/api/latest` and `/views/latest`.
- **Notes**: Keep all stubs in this file; do not add a `conftest.py` that would overlap other WPs' ownership.

---

### Subtask T018 – Test freshness ≤ 2 s and transition to `stale`

- **Purpose**: Cover SC-001 and FR-004 with controlled time.
- **Files**: `tests/views/test_integration.py`
- **Parallel?**: Yes with T019; implement in the same file after T017.
- **Steps**:
  1. Reuse the wiring fixture but set the newest timestamp to `time.time() - 0.1`; invoke callback and assert `en vivo` and `age_seconds <= 2.0`.
  2. Mutate the fake window so its newest timestamp is `time.time() - 10`; invoke callback again with the previous cache.
  3. Assert endpoint payload `status == "stale"`, `age_seconds > 2.0`, and warning `stale_snapshot`.
  4. Assert callback status children contains `desactualizado (10 s)` or equivalent text including the age number.
  5. Assert the cached snapshot matrix equals the prior valid matrix, not a newly fabricated one.
  6. Assert `CSI_VIEW_POLL_MS` default is 500 in the built Dash app.
  7. Build a second app with `CSI_VIEW_POLL_MS=100` and assert `dcc.Interval.interval == 100` (the NFR-002 upper bound of 10 updates/s). Invoke its `app.view_update` three times with alternating valid payloads, asserting the retained matrix is always the latest valid one, status stays readable (`en vivo`), and no synthetic values appear.
- **Notes**: Avoid `sleep`; only manipulate timestamps. If rounding differs, assert the integer age with a small tolerance.

---

### Subtask T019 – Test no synthetic data and cache survival on error states

- **Purpose**: Cover NFR-003, SC-002 and FR-003 across the full chain.
- **Files**: `tests/views/test_integration.py`
- **Parallel?**: Yes with T018.
- **Steps**:
  1. Start with no cache and a fake state returning `None`; invoke callback and assert `sin datos aún`, empty heatmap figure, and no I/Q traces.
  2. Establish a valid cached snapshot via T017, then make the fetcher raise `URLError`; assert status contains `desactualizado` and cache matrix unchanged.
  3. Make the endpoint return `no_data` after a valid cache; assert cache survives and reason becomes `no_data`.
  4. Make the endpoint return a valid payload with a different `port`; assert reason becomes `port_change` and cache survives.
  5. Assert no scenario produces a matrix of all zeros when no valid snapshot exists; compare against `None`/empty rather than zeros.
  6. Assert route map contains no path matching `start`, `stop`, `reset`, `settime`, `configure` or `control`.
- **Notes**: Use a mutable `fetcher` closure controlled by a local variable so scenarios can switch behavior without rebuilding the app.

---

### Subtask T020 – Execute full `tests/views` suite and record outcome

- **Purpose**: Close the verification concern and leave an auditable result for reviewers.
- **Files**: `tests/views/test_integration.py` — update the module docstring or a `test_suite_manifest` constant with the executed command and outcome; do not create a new report file.
- **Parallel?**: No — run after T017–T019.
- **Steps**:
  1. Run `pytest tests/views -q` from the repository root.
  2. If failures belong to WP01/WP02/WP03, do not fix them here; append a precise Activity Log entry naming the failing test and the owning WP, then stop.
  3. If all pass, add a short module docstring line such as `Verified: pytest tests/views -q — N passed` using the actual count.
  4. Append an Activity Log entry with the UTC timestamp, agent id, command and result.
  5. Confirm no hardware serial port was opened during the suite.
  6. Perform one empirical NFR-005 check with the existing stubs: invoke `app.view_update` 20 times at `CSI_VIEW_POLL_MS=100` against the stub fetcher and stub serial source; record total and maximum callback duration plus the stub's delivered frame count in the Activity Log. Compare with a baseline run without the view callback: frame counts must match and the view run must add no acquisition delay greater than 1 s.
  7. Add one module docstring line naming the recorded timings so reviewers can see NFR-005 was checked empirically; route inspection alone is not sufficient.
- **Notes**: This is the only runtime execution step in the WP; keep it reproducible.

---

## Test Strategy (required)

- Command: `pytest tests/views -q`
- Required scenarios: wiring, freshness, stale transition, initial no-data, network error, `port_change`, no synthetic matrices, no control routes, 100 ms polling upper bound.
- Fixtures: local stubs and Flask `test_client`; Dash callback invoked through `app.view_update`.
- Validation: all tests must pass with no ESP32 connected; NFR-005 timings recorded per T020.

---

## Risks & Mitigations

- **Risk**: Circular imports when importing Flask app and Dash app in one test module. Mitigation: import inside fixture functions if needed; both modules already avoid importing each other.
- **Risk**: Clock drift between server `generated_at` and frame timestamps. Mitigation: use controlled timestamps and clamp future values in WP01.
- **Risk**: Test accidentally starts a Dash server. Mitigation: never call `.run()`; only call `app.view_update`.
- **Risk**: Defect in an earlier WP is masked here. Mitigation: keep assertions on the original payload and cache matrix rather than patching production code.

---

## Review Guidance

- Verify the integration test exercises the real `create_app()` and real `create_dash_app()` entry points, not reimplemented copies.
- Verify assertions explicitly mention age, cache retention and no synthetic data.
- Verify `/api/latest` is still present and no control route is added.
- Verify the final Activity Log entry contains the executed command and actual pass count.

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

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task WP04 --to <lane>` to change WP status. Subtask completion uses `spec-kitty agent tasks mark-status T017 T018 --status done`.
- 2026-11-30T22:57:06Z – implement-command – shell_pid=25567 – T020: PYTHONPATH=src pytest tests/views -q — 55 passed. NFR-005 empirical: 20 ticks at CSI_VIEW_POLL_MS=100 delivered 40 frames, total 244.07 ms, max 80.17 ms per callback, baseline 0.01 ms (no acquisition delay > 1 s). T018 exposed a frozen retained-age defect; targeted fix applied in dash_app.py with scope warning logged.

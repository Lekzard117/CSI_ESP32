---
work_package_id: WP02
title: View HTTP Contract
dependencies:
- WP01
requirement_refs:
- FR-003
- FR-004
- FR-006
- FR-007
- FR-008
- NFR-003
planning_base_branch: feat/vista-dash-en-vivo-flask-serial
merge_target_branch: feat/vista-dash-en-vivo-flask-serial
branch_strategy: Planning artifacts for this mission were generated on feat/vista-dash-en-vivo-flask-serial. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feat/vista-dash-en-vivo-flask-serial unless the human explicitly redirects the landing branch.
base_branch: kitty/mission-vista-dash-en-vivo-flask-serial-01M8G9KT
base_commit: 0033dcbf55c803c101b9d698f3381ba3f9143f94
created_at: '2026-11-30T22:41:16.301986+00:00'
subtasks:
- T006
- T007
- T008
- T009
- T010
phase: Phase 2 - View HTTP Contract
agent: opencode
history:
- timestamp: '2026-11-28T06:15:57Z'
  agent: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: src/flask_serial/views/
create_intent:
- src/flask_serial/views/routes.py
- tests/views/test_routes.py
execution_mode: code_change
model: ''
owned_files:
- src/flask_serial/views/routes.py
- src/flask_serial/__init__.py
- pyproject.toml
- tests/views/test_routes.py
role: implementer
tags: []
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP02 – View HTTP Contract

## ⚡ Do This First: Load Agent Profile

Use the `/ad-hoc-profile-load` skill to load the agent profile specified in the frontmatter (or any user-defined profile), and behave according to its guidance before parsing the rest of this prompt.

- **Profile**: `python-pedro`
- **Role**: `implementer`
- **Agent/tool**: `opencode`

Selected from the built-in `agent_profiles` pack because this WP is Python/Flask implementation with pytest route tests.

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

- Add exactly one new HTTP route: `GET /views/latest`.
- Return the DTO from WP01 as JSON with the shape defined in `contracts/views-latest.openapi.yaml` and `contracts/view-snapshot.schema.json`.
- Keep `/api/latest` and every other `/api/*` route unchanged.
- Restrict CORS to the local Dash origin derived from `CSI_VIEW_PORT`; no `*`, no credentials.
- Make the source injectable through Flask config so the route can be tested without hardware.

**Acceptance gates**: `pytest tests/views/test_routes.py -q` passes; `GET /views/latest` returns 200 with structured payload for all four statuses; no acquisition/control route exists; CORS rejects foreign origins.

---

## Context & Constraints

Authoritative documents:

- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/spec.md` — FR-003, FR-004, FR-006, FR-007, FR-008, NFR-003.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/plan.md` — IC-02 and the explicit “no changes to `/api/latest`” decision.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/research.md` — Decision Moment `01M8GBTG2RA8K8YQ1Q1WNT67JY` rejected extending `/api/latest`.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/contracts/views-latest.openapi.yaml` — response schema.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/contracts/view-snapshot.schema.json` — JSON Schema.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/contracts/dash-polling.md` — CORS and polling rules.

Existing code facts:

- `src/flask_serial/routes/processing.py` already serves `/api/latest` with amplitudes/metadata but **not** `subcarriers`; it must remain byte-for-byte untouched.
- `create_app()` in `src/flask_serial/__init__.py` registers blueprints from `flask_serial.routes`. Add `views.bp` there, but do not modify the existing registrations.
- `CsiWindowViewSource` from WP01 already handles missing windows and returns `no_data`; the route should trust it and only handle invalid request input itself.

Architectural decision already locked: the Dash app runs in a separate process and polls this endpoint. The Flask process must not import Dash or start Dash.

**Do not**: modify `src/flask_serial/views/models.py`, `src/flask_serial/views/source.py`, `tests/views/test_source.py`, `src/flask_serial/views/dash_app.py`, `src/flask_serial/views/runner.py`, or any contract document. Those belong to other WPs.

---

## Branch Strategy

- **Strategy**: Planning artifacts were generated on `feat/vista-dash-en-vivo-flask-serial`. During `/spec-kitty.implement` this WP may branch from a dependency-specific base, but completed changes must merge back into `feat/vista-dash-en-vivo-flask-serial` unless the human explicitly redirects the landing branch.
- **Planning base branch**: `feat/vista-dash-en-vivo-flask-serial`
- **Merge target branch**: `feat/vista-dash-en-vivo-flask-serial`

> These fields are populated automatically by `spec-kitty agent mission tasks`. Do NOT change them manually unless the branch topology changed. Execution worktrees are allocated later from `lanes.json`; this prompt does not create one.

---

## Subtasks & Detailed Guidance

### Subtask T006 – Implement `GET /views/latest` blueprint with injectable source

- **Purpose**: Expose the WP01 DTO over HTTP without coupling the route to the concrete source or to the acquisition state.
- **Files**: `src/flask_serial/views/routes.py` (new)
- **Parallel?**: No — depends on WP01.
- **Steps**:
  1. Import `Blueprint`, `current_app`, `jsonify`, `request` from Flask and `CsiWindowViewSource`, `ViewSnapshot` from the view package.
  2. Define `bp = Blueprint("views", __name__, url_prefix="/views")`.
  3. Define module constant `DEFAULT_SERIAL_PORT = "/dev/ttyUSB0"`.
  4. Implement `_get_source() -> ViewSource`:
     - return `current_app.config["CSI_VIEW_SOURCE"]` when present;
     - otherwise construct and cache `CsiWindowViewSource()` on the app object (e.g. `app.extensions["csi_view_source"]`) so repeated requests reuse one instance.
  5. Implement `@bp.get("/latest")`:
     - `port = (request.args.get("port", DEFAULT_SERIAL_PORT) or "").strip()`;
     - if `port` is empty, return `jsonify({"error": "empty port"}), 404`;
     - `snapshot: ViewSnapshot = _get_source().get_snapshot(port)`;
     - `return jsonify(snapshot.to_dict()), 200`.
  6. Never return a 202, 503 or 500 for data states; `no_data`, `warming_up` and `stale` are normal payloads, not failures. 404 is reserved for invalid request input.
  7. Do not include RSSI, AGC gains, noise floors or MACs in the response; the OpenAPI contract does not define them.
  8. Add a docstring stating that this endpoint is read-only and does not start, stop or reconfigure acquisition.
- **Notes**: `jsonify` handles tuples/lists from `to_dict()`; do not call `json.dumps()` yourself. The route must be importable even when `flask_serial.state.app_state` is not initialized.

---

### Subtask T007 – Register blueprint and configure local-only CORS in `create_app()`

- **Purpose**: Make the new route reachable in the real Flask process while keeping CORS scoped to the local Dash process.
- **Files**: `src/flask_serial/__init__.py`
- **Parallel?**: No — depends on T006.
- **Steps**:
  1. In `create_app()`, after the existing blueprint registrations, add `from flask_serial.views.routes import bp as views_bp` and `app.register_blueprint(views_bp)`.
  2. Import `CORS` from `flask_cors`.
  3. Compute `dash_port = int(os.getenv("CSI_VIEW_PORT", "8050"))`; validate it is in `1..65535` and fall back to 8050 with a warning if invalid.
  4. Build `origins = [f"http://localhost:{dash_port}", f"http://127.0.0.1:{dash_port}"]`.
  5. Apply `CORS(app, resources={r"/views/*": {"origins": origins}}, supports_credentials=False)` only to the `/views/*` resource; do not apply a global wildcard.
  6. Do not register any Dash route or start any Dash server inside `create_app()`.
  7. Leave `SECRET_KEY`, `SERIAL_PORTS`, `SERIAL_BAUD` and `compensate_agc` behavior unchanged.
- **Notes**: The `resources` regex must not match `/api/*`. If `flask-cors` is not yet installed in the working environment, install the pinned dependency from T008 in the venv before running route tests.

---

### Subtask T008 – Add `dash`, `plotly` and `flask-cors` to `pyproject.toml`

- **Purpose**: Declare the three runtime dependencies introduced by the approved architecture in one place.
- **Files**: `pyproject.toml`
- **Parallel?**: Yes — no other WP edits this file.
- **Steps**:
  1. Add to `[project].dependencies`: `"dash>=2.14"`, `"plotly>=5.18"`, `"flask-cors>=4.0"`.
  2. Keep existing `pyserial`, `numpy`, `scipy`, `csiread` and `CSIKit` entries unchanged.
  3. Do not add `requests`; WP03 uses `urllib.request` from the standard library.
  4. Do not add a lockfile or CI gate; the charter has no automated quality gate.
  5. After editing, run `python3 -m pip install -e '.[dev]'` in the venv if needed so imports resolve.
- **Notes**: Version ranges are minimums per `research.md`; implementers should record exact installed versions in their activity log entry but not widen the spec.

---

### Subtask T009 – Test `/views/latest` JSON contract and status payloads

- **Purpose**: Prove the endpoint matches the OpenAPI/JSON Schema contract for every state without hardware.
- **Files**: `tests/views/test_routes.py` (new)
- **Parallel?**: Yes with T010 as long as both use self-contained fixtures.
- **Steps**:
  1. Create a `FakeViewSource` with a `ViewSnapshot` queue and a `get_snapshot(port)` method that records the requested port.
  2. Build the app with `create_app({"TESTING": True})` and set `app.config["CSI_VIEW_SOURCE"] = fake`.
  3. Test default port: `client.get("/views/latest")` returns 200, `fake.port == "/dev/ttyUSB0"`, and the response keys equal the nine required keys from the schema.
  4. Test explicit port: `client.get("/views/latest?port=/dev/ttyUSB9")` forwards the exact string.
  5. Test all four statuses by queueing `no_data`, `warming_up`, `ok`, `stale` snapshots; assert 200 and `json["status"]` in each case.
  6. Test complex serialization: assert `json["iq"]["real"]` and `json["iq"]["imag"]` are numeric lists and no complex object remains.
  7. Test empty port: `client.get("/views/latest?port=%20")` returns 404 with `{"error": "empty port"}`.
  8. Test CORS: request with `Origin: http://localhost:8050` → `Access-Control-Allow-Origin` present; with `Origin: http://evil.example` → header absent; assert no `Access-Control-Allow-Credentials: true`.
  9. Validate the response against `contracts/view-snapshot.schema.json` using a minimal local validator (do not add `jsonschema` just for the test).
- **Notes**: Keep the fake source independent of WP01's stub classes so this file remains reviewable in isolation.

---

### Subtask T010 – Regression test: `/api/latest` unchanged and no acquisition endpoints

- **Purpose**: Enforce FR-007 and the locked decision not to modify `/api/latest`.
- **Files**: `tests/views/test_routes.py`
- **Parallel?**: Yes with T009.
- **Steps**:
  1. Using the same `create_app({"TESTING": True})`, inspect `app.url_map`.
  2. Assert a rule for `/api/latest` still exists and its endpoint is `processing.latest`.
  3. Assert a rule for `/views/latest` exists and its endpoint is `views.latest`.
  4. Assert no rule path contains `start`, `stop`, `reset`, `settime`, `configure` or `control` (case-insensitive).
  5. Assert `src/flask_serial/routes/processing.py` source still defines `def latest()` and returns the original metadata keys (`shape`, `timestamps`, `rssi`, `macs`, `amplitudes`, `agc_gains`, `noise_floors`) and does not reference `subcarriers`.
  6. Assert `src/flask_serial/views/routes.py` source contains no `serial`, `reader`, `commands`, `send_settime` or `send_reset` references.
- **Notes**: Source-text assertions are intentional here: they are the cheapest way to detect accidental coupling to acquisition in this academic repo without adding static-analysis tooling.

---

## Test Strategy (required)

- Command: `pytest tests/views/test_routes.py -q`
- Required cases: default port, explicit port, all four statuses, complex-to-JSON mapping, empty port 404, CORS allow/deny, schema key match, `/api/latest` regression, no control routes.
- Fixtures: Flask `test_client`, `FakeViewSource`, no serial hardware, no Dash process.
- Validation: every success response must be a valid JSON object with the nine schema keys.

---

## Risks & Mitigations

- **Risk**: una configuración incorrecta de `CORS(app, resources=...)` afecta a `/api/*`. Mitigation: restrict `resources` to `r"/views/*"` and add the T010 route guard.
- **Risk**: Unknown port triggers a 500 through `app_state`. Mitigation: WP01's source already degrades to `no_data`; T009 exercises that path via the fake source and T010 checks no new exceptions leak.
- **Risk**: `jsonify` rejects NumPy scalars. Mitigation: WP01 `to_dict()` converts to Python floats; T009 asserts numeric JSON.
- **Risk**: Dependency install changes global environment. Mitigation: use the project venv only; no `curl | pip`, no setup scripts.

---

## Review Guidance

- Confirm `routes/processing.py` was not touched.
- Confirm `/views/latest` is the only new HTTP rule.
- Confirm CORS origins are built from `CSI_VIEW_PORT` and never include `*`.
- Confirm all data states return 200 with the structured schema, including `no_data`.
- Confirm no acquisition control function is imported or called from the view package.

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

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task WP02 --to <lane>` to change WP status. Subtask completion uses `spec-kitty agent tasks mark-status T006 T007 --status done`.

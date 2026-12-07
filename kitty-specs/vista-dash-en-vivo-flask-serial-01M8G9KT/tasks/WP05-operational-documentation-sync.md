---
work_package_id: WP05
title: Operational Documentation Sync
dependencies:
- WP04
requirement_refs:
- C-003
- NFR-004
planning_base_branch: feat/vista-dash-en-vivo-flask-serial
merge_target_branch: feat/vista-dash-en-vivo-flask-serial
branch_strategy: Planning artifacts for this mission were generated on feat/vista-dash-en-vivo-flask-serial. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feat/vista-dash-en-vivo-flask-serial unless the human explicitly redirects the landing branch.
subtasks:
- T021
- T022
- T023
phase: Phase 5 - Operational Documentation Sync
history:
- timestamp: '2026-11-28T06:15:57Z'
  agent: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: scribe-sally
authoritative_surface: kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/
create_intent: []
execution_mode: planning_artifact
model: ''
agent: "opencode"
owned_files:
- kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/quickstart.md
- kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/contracts/dash-polling.md
- kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/data-model.md
role: documentarian
tags: []
task_type: planning_artifact
tracker_refs: []
---

# Work Package Prompt: WP05 – Operational Documentation Sync

## ⚡ Do This First: Load Agent Profile

Use the `/ad-hoc-profile-load` skill to load the agent profile specified in the frontmatter (or any user-defined profile), and behave according to its guidance before parsing the rest of this prompt.

- **Profile**: `scribe-sally`
- **Role**: `documentarian`
- **Agent/tool**: `opencode`

Selected from the built-in `agent_profiles` pack because this WP only maintains traceable operational documentation under `kitty-specs/`.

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

- Make `quickstart.md` reproduce the implemented two-process workflow exactly.
- Eliminate ambiguity between the Dash listen port (`CSI_VIEW_PORT`) and the observed serial port (`CSI_SERIAL_PORT`).
- State explicitly that the view is observation-only and that raw amplitude is not filtered/compensated.
- Preserve the future-source seam description for C-003 without claiming it is implemented.

**Acceptance gates**: A reader who has not seen the code can start Flask and Dash, verify `/views/latest`, and run `pytest tests/views -q` using only this mission's documentation. No document mentions acquisition controls as available in the view.

---

## Context & Constraints

Authoritative sources to read first:

- Implemented code from WP01–WP04 (read-only for this WP): `src/flask_serial/views/`, `src/flask_serial/__init__.py`, `pyproject.toml`.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/spec.md` — canonical terminology.
- `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/research.md` — dependency and CORS rationale.
- `.kittify/charter/charter.md` — DIR-002 documentation sync expectation.

This WP owns only three documentation files. Do not edit `spec.md`, `plan.md`, `tasks.md`, WP prompt files, contracts other than `dash-polling.md`, or any source/test file. If implementation differs from the plan, document the implemented truth and note the deviation in the Activity Log; do not change requirements.

**Do not** reintroduce Butterworth, Savitzky-Golay, Hampel, AGC, SSNR, variance/mean or offline heatmap text from older missions. `objectives.md` and the current spec exclude them.

---

## Branch Strategy

- **Strategy**: Planning artifacts were generated on `feat/vista-dash-en-vivo-flask-serial`. During `/spec-kitty.implement` this WP may branch from a dependency-specific base, but completed changes must merge back into `feat/vista-dash-en-vivo-flask-serial` unless the human explicitly redirects the landing branch.
- **Planning base branch**: `feat/vista-dash-en-vivo-flask-serial`
- **Merge target branch**: `feat/vista-dash-en-vivo-flask-serial`

> These fields are populated automatically by `spec-kitty agent mission tasks`. Do NOT change them manually unless the branch topology changed. Execution worktrees are allocated later from `lanes.json`; this prompt does not create one.

---

## Subtasks & Detailed Guidance

### Subtask T021 – Update `quickstart.md` with exact env vars and two-process commands

- **Purpose**: Turn the quickstart into a reliable operational runbook for the final implementation.
- **Files**: `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/quickstart.md`
- **Parallel?**: Yes — no other WP edits this file.
- **Steps**:
  1. Keep the venv install section but add a note that exact installed versions of `dash`, `plotly` and `flask-cors` must be recorded in the implementation activity log per `research.md`.
  2. In the Flask process section, add `export CSI_VIEW_PORT=8050` with a comment: “puerto donde escuchará Dash; Flask configura CORS para este origen”.
  3. In the Dash process section, use:
     ```bash
     export CSI_VIEW_API_URL=http://localhost:5000
     export CSI_VIEW_PORT=8050
     export CSI_SERIAL_PORT=/dev/ttyUSB0
     export CSI_VIEW_POLL_MS=500
     python -m flask_serial.views.runner
     ```
  4. State that Dash binds to `127.0.0.1` only and that stopping it does not stop acquisition.
  5. Update the verification section to include the exact command `pytest tests/views -q` and the four expected checks from the existing document, adding `port_change` and `network_error` to the cache-retention check.
  6. Add a short “Solo observación” note: no start/stop/reset/port commands are exposed by the view.
  7. Keep (do not duplicate) the two manual verification sections already present in the draft quickstart: “Verificación empírica de no interferencia (NFR-005)” and “Checklist de sesión de calibración (SC-003)”. They must retain the 30 s with/without-Dash comparison and the 9-of-10 visual-confirmation record.
  8. Keep all commands copy-pasteable from the repository root.
- **Notes**: Do not change the spec's scope; this is documentation of behavior already implemented.

---

### Subtask T022 – Update `contracts/dash-polling.md` with env names and no-control guarantee

- **Purpose**: Make the polling contract self-contained and consistent with WP02/WP03.
- **Files**: `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/contracts/dash-polling.md`
- **Parallel?**: Yes.
- **Steps**:
  1. In “Endpoints y procesos”, replace the loose `CSI_VIEW_API_URL` mention with a table:
     - `CSI_VIEW_API_URL` — base URL de Flask;
     - `CSI_VIEW_PORT` — puerto HTTP de Dash (default 8050) y origen permitido por CORS;
     - `CSI_SERIAL_PORT` — puerto serie observado, default `/dev/ttyUSB0`;
     - `CSI_VIEW_POLL_MS` — periodo de polling, default 500, rango 100..5000.
  2. Clarify that the serial port is fixed for the session and is not a Dash control.
  3. Keep the five polling rules, changing rule 3 to include `warming_up` as a state that replaces the cache with real (though incomplete) frames.
  4. Add a “Garantía de solo observación” subsection listing prohibited actions: iniciar, detener, resetear, enviar SETTIME, cambiar el puerto serie o reconfigurar ganancia/filtros.
  5. Keep the CORS rule restricted to `localhost`/`127.0.0.1` on `CSI_VIEW_PORT`; explicitly forbid `*` and credentials.
  6. Keep the extensibility paragraph unchanged in meaning: a future raw-serial source must produce the same DTO.
- **Notes**: Do not add new HTTP endpoints to this contract.

---

### Subtask T023 – Clarify serial-port vs Dash-port naming in `data-model.md`

- **Purpose**: Prevent future implementers from confusing the two port concepts encoded in config and DTO.
- **Files**: `kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/data-model.md`
- **Parallel?**: Yes.
- **Steps**:
  1. In the `ViewSnapshot` table, change the `port` row description to: “puerto serie observado (`CSI_SERIAL_PORT`), no el puerto HTTP de Dash (`CSI_VIEW_PORT`)”.
  2. In `LastValidCache`, change `reason` allowed values to `no_data`, `warming_up`, `stale`, `network_error`, `port_change`; add one line explaining that `port_change` means a valid payload arrived with a different `port` and the old cache is retained.
  3. In the `RawSerialViewSource` section, add one sentence reiterating that it would still populate the same `port` field with the observed serial port.
  4. Do not alter the DTO field list, enum states or Mermaid diagram beyond these clarifications.
- **Notes**: This is a naming clarification only; no new field is introduced.

---

## Test Strategy (not required)

No automated tests are owned by this WP. Validation is documentary: compare each edited file against the implemented code from WP01–WP04 and confirm commands are copy-pasteable.

---

## Risks & Mitigations

- **Risk**: Documenting the wrong port variable. Mitigation: read `runner.py` and `create_app()` before editing; use the exact names from code.
- **Risk**: Stale text from older missions reappears. Mitigation: search the three owned files for `AGC`, `Hampel`, `SSNR`, `Butterworth`, `Savitzky`, `varianza`, `media` and remove any claim that the view performs them.
- **Risk**: Over-documenting the future raw-serial source as implemented. Mitigation: keep the “futura, no implementada” qualifier in every mention.

---

## Review Guidance

- Verify the two-process commands match the actual module paths: `python -m wsgi` and `python -m flask_serial.views.runner`.
- Verify `CSI_VIEW_PORT` is consistently the Dash port and `CSI_SERIAL_PORT` the observed serial port in all three files.
- Verify no acquisition control is described as available.
- Verify the quickstart includes `pytest tests/views -q` and the cache-retention scenarios.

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

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task WP05 --to <lane>` to change WP status. Subtask completion uses `spec-kitty agent tasks mark-status T021 T022 --status done`.
- 2026-11-30T23:06:22Z – opencode – shell_pid=29368 – T021–T023 complete: quickstart now documents the two-process runbook with CSI_VIEW_PORT vs CSI_SERIAL_PORT, pytest tests/views -q, cache retention for no_data/stale/port_change/network_error and warming_up replacement; dash-polling contract has the env-var table, observation-only guarantee and five polling rules; data-model clarifies port naming, LastValidCache reason values, retained-age semantics and the future raw-serial source.

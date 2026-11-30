---
affected_files: []
cycle_number: 1
mission_slug: vista-dash-en-vivo-flask-serial-01M8G9KT
reproduction_command: spec-kitty agent tasks move-task WP03 --to approved --mission vista-dash-en-vivo-flask-serial-01M8G9KT
reviewed_at: '2026-11-30T22:50:07Z'
reviewer_agent: opencode
wp_id: WP03
---

Approved by opencode: Review passed: independent Dash process (runner.py binds 127.0.0.1:CSI_VIEW_PORT, no create_app/acquisition imports), heatmap and I/Q figures use API-provided raw amplitudes, last-valid retention verified for stale/no_data/network/port_change, no acquisition controls or processing functions, schema validator mirrors contract without new deps, 19 dash tests + 44 views tests pass, runner serves HTTP 200 locally

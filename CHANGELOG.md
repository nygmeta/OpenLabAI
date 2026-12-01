# Changelog

## Unreleased

### Corrected
- README hardware status. OT-2: the status now follows the committed logs of
  November 20, 2026 (`get_run_status`, `create_protocol`, `upload_protocol` and
  `home_robot` passed; `read_deck` failed; `start_run`, `pause_run`, `resume_run`
  and `stop_run` are not covered by a committed log). Biomek: the server has not
  been connected to an instrument and its generated files have not been validated
  in Biomek Software; it moves from "Implemented" to "Partial".

### Added
- `web/`: two browser pages, published at <https://nygmeta.github.io/OpenLabAI/>. A
  planner for one procedure (a serial dilution on the OT-2) and a deck simulator for
  plate moves on a model of a Hamilton STARlet deck. Neither controls a robot. Test:
  `web/test_deck_sim.js` (221 checks).
- `simulator/`: the deck simulator in Python (`deck_sim.py`), an example deck built
  from PyLabRobot definitions, 29 test cases and `test_deck_sim.py` (219 checks). It
  is a model: the gripper dimensions are assumed and its answers have not been
  compared with an instrument.
- GitHub Actions workflow that runs every test suite on each push and pull request.
- `mcp_servers/fake_ot2.py`, a fake Opentrons HTTP API for tests, and
  `mcp_servers/test_ot2_server.py` (72 checks), which covers the OT-2 execution
  path and the approval gate against it. Previously only the refusal paths were
  tested.
- `scripts/verify_ot2_hardware.py` and `docs/HARDWARE_VERIFICATION.md`: run
  OpenLabAI's own OT-2 server against a physical robot and record a log in
  `hardware_logs/`. Test: `scripts/test_verify_ot2_hardware.py` (25 checks).
- `mcp_servers/plr_server.py` and `plr_connector.py`: OpenLabAI's own connector built on
  PyLabRobot, with a recording backend of our own (`TraceBackend`), plans simulated
  under PyLabRobot's tip and volume tracking, carry-over warnings, and an approval
  token that covers the exact commands a plan generates. Simulation only; the live
  OT-2 path is untested on hardware and refuses to start without a committed hardware
  log or `--accept-unverified`. See `docs/PYLABROBOT_CONNECTOR.md`.
  Test: `mcp_servers/test_plr_connector.py` (59 checks).
- `mcp_servers/remote_usb.py` and `usb_relay.py`: a PyLabRobot transport that reaches a
  USB instrument through an authenticated TCP relay running on a Mac or Linux machine,
  so the Windows PC that runs Venus does not need Hamilton's driver replaced with Zadig.
  Authenticated (HMAC challenge), one controller at a time, local by default, audited.
  Tested against a fake instrument, including PyLabRobot's real Hamilton `send_command`
  (`mcp_servers/test_remote_usb.py`, 36 checks); never run against a Hamilton.
  See `docs/USB_RELAY.md`.
- `--port` option on the OT-2 server.
- CONTRIBUTING.md, SECURITY.md, and issue templates.

### Changed: OT-2 guardrails now fail closed
- `home_robot` and `resume_run` require `confirm=true`, like `start_run`. Both move
  the robot, and neither was gated. `home_robot` also refuses while a run is active
  and is now written to the audit log. **This changes how the two tools are called.**
- `start_run` refuses while another run is active on the robot.
- `create_protocol` validates the request before it writes a file: protocol name,
  well references, step labels, step types, volumes, mix cycles, and deck entries.
  Before, a well reference or a step label was written into the generated Python
  unchecked, so a crafted value could add code to the protocol. Volumes are checked
  against the pipette's capacity.
- `upload_protocol` reports the SHA-256 of the file it sent, and every audit record
  for that run carries it. It only uploads `.py` files of at most 1 MiB.
- `get_run_status` takes an optional `run_id`, reports the robot's errors for the
  run, and lists the safe next actions for its state. A failed run is never offered
  an automatic retry.

### Fixed
- An analysis that timed out, was still pending, or produced no commands used to
  count as a pass, because it reported no errors. `upload_protocol` now says
  `can_start: false` and `start_run` refuses.
- If the eval framework could not be imported, the deck constraint check was
  silently skipped. `start_run` now refuses.
- The deck constraint check compared every volume with the largest OT-2 tip
  (1000 uL), so 50 uL through a 20 uL pipette passed. It now uses the capacity of
  the pipette each command names.
- `start_run` now refuses a run that was not uploaded through `upload_protocol` in
  the current session. Before, such a run skipped the analysis-error and deck-constraint
  checks, because those checks read what `upload_protocol` had recorded.
- `audit_logged` in `start_run`, `pause_run`, `resume_run` and `stop_run` responses
  now says whether the audit record was actually written. It used to report whether
  the logging module had loaded. A logging failure still never blocks a robot
  action.

### Not changed
- The README's hardware status. No hardware log has been committed yet, so the status
  is as it was.

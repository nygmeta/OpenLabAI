# OpenLabAI

**Natural language agents for lab robot control, with a person approving every run.**

OpenLabAI lets a scientist describe a liquid handling protocol in plain English
and get a reviewable protocol back. The agent never gets raw access to a robot,
and nothing physical moves until a named person approves that specific run.

> **This is a public overview.** The full source code is developed privately.
> For access, a demo or collaboration, contact me on
> [LinkedIn](https://linkedin.com/in/nygmetainur).

## Try the demo

**[Deck simulator](https://nygmeta.github.io/OpenLabAI/)**, in the browser, no
installation. It checks a planned plate move on a model of a Hamilton STARlet
deck and refuses one that would collide, break a rule, or ask for something the
gripper cannot do. It does not control a robot. Deck and labware sizes come from
PyLabRobot; the gripper dimensions are assumed, and its answers have not been
compared with an instrument.

## The problem

In the labs I have worked in, one automation engineer supports somewhere between
twenty and thirty scientists. Every new liquid handling method goes through that
one person, and scientists wait days or weeks. This ratio is my own observation
from several years at Guardant Health, Personalis and Hexagon Bio, not a
published industry figure.

Open-source tools such as PyLabRobot replaced vendor software with Python, which
removes the vendor lock-in. The scientist still has to know Python. OpenLabAI
adds a conversational layer on top, so the scientist describes the experiment
and reviews a generated protocol instead of writing one.

## How it works

```
Scientist (plain English)
        ↓
AI agent (protocol planning)
        ↓
Structured instrument tools (a small, fixed set per instrument)
        ↓
Simulation and deck constraint checks
        ↓
Human approval  →  physical robot
        ↓
Audit record
```

Four barriers sit between the agent and a moving robot:

1. **Structured tools, not raw hardware access.** The agent can only call a
   short, fixed list of tools for each instrument.
2. **Validation before execution.** A generated protocol is checked against the
   instrument's deck constraints and the acceptance criteria for that protocol
   type.
3. **Human approval.** A protocol that fails validation cannot be approved, and
   the approver's identity is recorded. Stopping a run is never gated.
4. **A record of every run.** Operator, instrument, protocol, step timestamps,
   status and errors.

## Instruments

| Instrument | Status |
|---|---|
| Opentrons OT-2 | Implemented, partly verified on a physical OT-2 (November 2026). No liquid has been moved through it. |
| Hamilton STAR / STARlet | Partial, simulation only |
| Beckman Biomek FXP | Partial, not verified on an instrument |
| HighRes Cellario workcells | Partial, mock mode only |
| Tecan Freedom EVO | Planned |

Connectors for a LIMS, Slack approvals, benchtop devices and humanoid
teleoperation also exist and have been exercised in mock mode or simulation.

## Related work

- [PyLabRobot](https://github.com/PyLabRobot/pylabrobot): Wierenga, Golas, Ho,
  Coley and Esvelt, 2023. [doi:10.1101/2023.07.10.547733](https://doi.org/10.1101/2023.07.10.547733)
- [SLAS 2026 case study](examples/slas_boston_case_study.md): humanoid
  teleoperation for laboratory work, Boston, February 2026

## About

Built by **Ainur Nygmet** at ZenoVistaAI Inc.

Several years as a lab automation engineer at Guardant Health, Personalis and
Hexagon Bio: 50+ Hamilton methods developed, 40+ scientists trained on lab
automation, certified Cellario operator.

This project exists because I was the bottleneck.

[LinkedIn](https://linkedin.com/in/nygmetainur) · [GitHub](https://github.com/nygmeta)

## License

Copyright (c) 2025-2026 Ainur Nygmet / ZenoVistaAI Inc. All rights reserved.
See [LICENSE](LICENSE).

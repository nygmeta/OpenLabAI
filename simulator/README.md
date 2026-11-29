# Deck simulator

Checks a planned plate move on a model of a liquid-handler deck before any robot is
involved. A move that would collide, break a rule or ask for something the gripper
cannot do is refused, with the reason.

**What this is not.** It is not Hamilton software. It is not connected to an
instrument. None of its answers has been compared with a physical instrument. It is
not yet a required step in OpenLabAI's Hamilton connector. A move that passes here
is a move that passed a model.

## Try it

In a browser: open `web/simulator.html`.

On the command line:

```
python simulator/deck_sim.py moves.json
```

`moves.json` is a list of moves:

```json
[
  {"plate": "dilution_plate", "to": "tray_1", "arm": "iswap",
   "pickup_direction": "left", "drop_direction": "left", "traverse_height": 280}
]
```

The exit code is 0 if every move passes and 1 if one is refused. A script stops at
the first refusal.

## What is checked

Each move goes through nine checks, in this order. The first one that fails stops it.

| Check | Kind of refusal |
|---|---|
| The plate, the site and the gripper exist | invalid move |
| The gripper can make the move (the CO-RE gripper cannot turn a plate) | not possible |
| The travel height is one the instrument accepts (above 0, below 285 mm) | not possible |
| The destination is free | rule |
| The plate arrives the right way round for the site | rule |
| The gripper reaches the plate without touching anything else | collision |
| Nothing is in the way at the travel height, with at least 5 mm to spare | collision, or rule if closer than 5 mm |
| The plate fits where it is set down | collision |
| The gripper lets go without touching anything else | collision |

## Where the numbers come from

| Part of the model | Source |
|---|---|
| Deck, carriers, carrier sites, tip racks, plates: every size and position | PyLabRobot resource definitions (`build_example_deck.py` reads them) |
| Default travel height 280 mm, limit below 285 mm | PyLabRobot STAR backend |
| Which sides the fingers close on; how a plate is turned between pickup and set-down; gripper opens 3 mm wider than the plate; grip 5 mm below the plate top | PyLabRobot |
| Finger size (5 mm thick, 20 mm wide, 8 mm below the grip) and the bar above | assumed for this model |
| Reader tray with two side walls | illustrative example device, not a product |
| Carrier as one block, as wide as its sites and as tall as its site surface | simplification |
| Route: any direct route inside the rectangle between the two sites | simplification |
| At least 5 mm between a carried plate and anything under it | OpenLabAI rule |

Not in the model: the arm above the hand, the pipetting channels, lids, stacked
plates, speed, a plate slipping in the gripper, and the true shape of the carriers.

## Tests

```
python simulator/test_deck_sim.py     # Python engine, needs pylabrobot
node web/test_deck_sim.js             # JavaScript engine used by the browser page
```

- Both engines run the same cases in `cases.json` and must give the same answers.
- The stored deck is rebuilt from PyLabRobot and compared with the stored file.
- Where a move passes, the final position and rotation of the plate are compared with
  what PyLabRobot's own LiquidHandler records for the same move on its chatterbox
  backend.

PyLabRobot does not check for collisions, so the last test says nothing about whether
the collision answers are right. Those rest on this model alone.

## Files

| File | What it is |
|---|---|
| `deck_sim.py` | The checking engine and the command line |
| `build_example_deck.py` | Builds the example deck from PyLabRobot |
| `example_starlet_deck.json` | The example deck (a copy for the browser is in `web/example_starlet_deck.js`) |
| `cases.json` | Test cases shared by both engines |
| `test_deck_sim.py` | Tests |
| `../web/simulator.html`, `../web/deck_sim.js` | The browser page and its engine |

## Next steps

1. Make the simulator a required step in the Hamilton connector, so a plan with a
   plate move cannot be approved until every move passes.
2. Add the pipetting channels and lids to the model.
3. Compare its answers with a physical instrument when one is available.

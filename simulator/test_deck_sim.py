"""
Tests for the deck simulator (simulator/deck_sim.py).

Run:  python simulator/test_deck_sim.py
Exits non-zero on failure.

Three things are checked:

1. The shared cases in simulator/cases.json give the expected answer in the Python
   engine. web/test_deck_sim.js runs the same file through the JavaScript engine.

2. The stored example deck still matches PyLabRobot. The deck is rebuilt from
   PyLabRobot's resource definitions and compared with the stored file, and the
   travel-height limit is checked against PyLabRobot's STAR backend.

3. Where a move passes, the plate ends where PyLabRobot's own bookkeeping puts it.
   The same moves are run through PyLabRobot's LiquidHandler on its chatterbox
   backend, and the final position and rotation of the plate are compared.

Parts 2 and 3 need pylabrobot. Nothing here touches hardware. PyLabRobot does not
check for collisions, so part 3 says nothing about whether the collision answers
are right. No answer of this simulator has been compared with an instrument.
"""

import asyncio
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "simulator"))

import deck_sim as sim              # noqa: E402

CHECKS = 0
FAILURES = []


def check(condition, message):
    global CHECKS
    CHECKS += 1
    if not condition:
        FAILURES.append(message)
        print(f"FAIL: {message}")


def run_case(deck, case):
    state = sim.new_state(deck)
    for move in case.get("setup", []):
        result = sim.check_move(deck, state, move)
        if not result["ok"]:
            return None, f"setup move refused: {result['message']}"
        state = sim.apply_move(state, move, result)
    return sim.check_move(deck, state, case["move"]), None


def test_cases(deck):
    doc = json.loads((ROOT / "simulator" / "cases.json").read_text())
    seen = set()
    for case in doc["cases"]:
        result, problem = run_case(deck, case)
        name, expect = case["name"], case["expect"]
        if problem:
            check(False, f"{name}: {problem}")
            continue
        seen.add(result["code"])
        check(result["code"] == expect["code"], f"{name}: code {result['code']}, expected {expect['code']}")
        check(result["category"] == expect["category"], f"{name}: category {result['category']}")
        check(result["ok"] == (expect["code"] == "OK"), f"{name}: ok flag does not match the code")
        check(result["hit"] == expect["hit"], f"{name}: hit {result['hit']}, expected {expect['hit']}")
        if "clearance" in expect:
            got = result["numbers"].get("clearance")
            check(got is not None and abs(got - expect["clearance"]) < 0.05,
                  f"{name}: clearance {got}, expected {expect['clearance']}")
        if "after" in expect:
            check(result["after"] == expect["after"], f"{name}: after {result['after']}, expected {expect['after']}")
        # every result lists all nine checks, and at most one of them failed
        failed = [c for c in result["checks"] if c["status"] == "fail"]
        check(len(result["checks"]) == len(sim.CHECKS) and len(failed) == (0 if result["ok"] else 1),
              f"{name}: check list is malformed")
        check(bool(result["message"]), f"{name}: no message")
    every = {"OK", "E_INPUT", "E_ARM_CANNOT_ROTATE", "E_TRAVERSE_LIMIT", "E_SAME_SITE", "E_DEST_OCCUPIED",
             "E_ORIENTATION", "E_GRIP_COLLISION_PICKUP", "E_PATH_COLLISION", "E_CLEARANCE",
             "E_GRIP_COLLISION_DROP"}
    check(every <= seen, f"cases.json does not exercise: {sorted(every - seen)}")


def test_engine_basics(deck):
    state = sim.new_state(deck)
    before = json.dumps(state, sort_keys=True)
    refused = sim.check_move(deck, state, {"plate": "dilution_plate", "to": "tray_1"})
    check(json.dumps(state, sort_keys=True) == before, "check_move does not change the state it is given")
    check(sim.apply_move(state, {"plate": "dilution_plate", "to": "tray_1"}, refused) == state,
          "a refused move leaves the deck as it was")

    # a script stops at the first refusal and applies only the moves before it
    script = [
        {"plate": "dilution_plate", "to": "plates_3"},
        {"plate": "assay_plate", "to": "plates_3"},
        {"plate": "stock_plate", "to": "plates_5"},
    ]
    outcome = sim.check_script(deck, script)
    check(not outcome["ok"] and len(outcome["results"]) == 2, "a script stops at the first refused move")
    check(outcome["results"][1]["code"] == "E_DEST_OCCUPIED", "the second move finds the site taken by the first")
    check(outcome["state"]["plates"]["dilution_plate"]["site"] == "plates_3"
          and outcome["state"]["plates"]["stock_plate"]["site"] == "plates_2",
          "moves before the refusal are applied, moves after it are not")

    # something standing in a nest is found when the plate is set down there
    blocked = json.loads(json.dumps(deck))
    blocked["solids"].append({"id": "clip", "label": "a clip left in the tray", "kind": "device",
                              "box": [700.0, 300.0, 190.0, 710.0, 310.0, 196.0]})
    result = sim.check_move(blocked, sim.new_state(blocked),
                            {"plate": "dilution_plate", "to": "tray_1", "pickup_direction": "left"})
    check(result["code"] == "E_PLACE_COLLISION" and result["hit"] == "clip",
          f"a plate set down on an object left in the nest is a collision, got {result['code']}")

    # no two objects on the example deck overlap at the start
    boxes = [(s["id"], s["box"]) for s in deck["solids"]]
    boxes += [(p["id"], sim.plate_box(deck, state, p["id"])) for p in deck["plates"]]
    clashes = [(a, b) for i, (a, box_a) in enumerate(boxes) for b, box_b in boxes[i + 1:] if sim.overlap(box_a, box_b)]
    check(not clashes, f"objects overlap on the example deck before any move: {clashes}")

    # the command line: exit code 0 for a passing script, 1 for a refused one
    with tempfile.TemporaryDirectory() as work:
        good, bad = Path(work) / "good.json", Path(work) / "bad.json"
        good.write_text(json.dumps([{"plate": "dilution_plate", "to": "tray_1", "pickup_direction": "left"}]))
        bad.write_text(json.dumps([{"plate": "dilution_plate", "to": "tray_1"}]))
        cli = [sys.executable, str(ROOT / "simulator" / "deck_sim.py")]
        ok = subprocess.run(cli + [str(good)], capture_output=True, text=True, timeout=60)
        no = subprocess.run(cli + [str(bad)], capture_output=True, text=True, timeout=60)
        check(ok.returncode == 0 and "PASS" in ok.stdout, "command line exits 0 when every move passes")
        check(no.returncode == 1 and "REFUSED" in no.stdout and "E_GRIP_COLLISION_DROP" in no.stdout,
              "command line exits 1 and names the reason when a move is refused")
        check("not connected to an instrument" in ok.stdout, "command line says what the result is not")


def test_against_pylabrobot(deck):
    warnings.filterwarnings("ignore")
    try:
        import pylabrobot.resources as R
        from pylabrobot.liquid_handling import LiquidHandler
        from pylabrobot.liquid_handling.backends import LiquidHandlerChatterboxBackend, STARBackend
        from pylabrobot.liquid_handling.standard import GripDirection
        from pylabrobot.resources import STARLetDeck
    except Exception as exc:                 # pragma: no cover - depends on install
        print(f"SKIPPED: PyLabRobot checks ({exc})")
        return

    import build_example_deck
    check(build_example_deck.build() == deck,
          "the stored example deck equals a fresh build from PyLabRobot's definitions")
    check(json.loads((ROOT / "web" / "example_starlet_deck.js").read_text().split("=", 1)[1].split(";\nif (")[0]) == deck,
          "the copy of the deck used by the browser page equals the stored deck")

    backend = STARBackend()
    limit = deck["limits"]["traverse_max_exclusive"]
    try:
        backend.set_minimum_iswap_traversal_height(limit)
        accepted_at_limit = True
    except AssertionError:
        accepted_at_limit = False
    backend.set_minimum_iswap_traversal_height(limit - 0.1)
    check(not accepted_at_limit, f"PyLabRobot's STAR backend refuses a travel height of {limit} mm")
    check(backend.iswap_traversal_height == limit - 0.1, "and accepts one just under it")
    check(STARBackend()._iswap_traversal_height == deck["limits"]["traverse_default"],
          "the default travel height equals PyLabRobot's")

    # The same passing moves in PyLabRobot and in the simulator end in the same place.
    moves = [
        ("portrait_2", "front", "right"), ("plates_3", "right", "front"), ("portrait_1", "front", "left"),
        ("plates_5", "left", "front"), ("tray_1", "left", "left"), ("portrait_3", "left", "back"),
        ("plates_1", "back", "left"),
    ]

    async def in_pylabrobot():
        plr_deck = STARLetDeck()
        handler = LiquidHandler(backend=LiquidHandlerChatterboxBackend(num_channels=8), deck=plr_deck)
        carrier, portrait = R.PLT_CAR_L5AC_A00(name="plates"), R.PLT_CAR_P3AC_A00(name="portrait")
        plr_deck.assign_child_resource(carrier, rails=7)
        plr_deck.assign_child_resource(portrait, rails=19)
        tray = by_site["tray_1"]
        holder = R.ResourceHolder(name="tray", size_x=tray["size"][0], size_y=tray["size"][1], size_z=0)
        plr_deck.assign_child_resource(holder, location=R.Coordinate(tray["x"], tray["y"], tray["z"]))
        where = {"tray_1": holder}
        where.update({f"plates_{i + 1}": carrier[i] for i in range(5)})
        where.update({f"portrait_{i + 1}": portrait[i] for i in range(3)})
        plate = R.cor_96_wellplate_360uL_Fb(name="dilution_plate")
        carrier[0] = plate
        found = []
        with contextlib.redirect_stdout(io.StringIO()):
            await handler.setup()
            for site, pick, drop in moves:
                await handler.move_plate(plate, where[site], pickup_direction=getattr(GripDirection, pick.upper()),
                                         drop_direction=getattr(GripDirection, drop.upper()))
                loc, rot = plate.get_absolute_location(), int(plate.get_absolute_rotation().z) % 360
                sx, sy = plate.get_size_x(), plate.get_size_y()
                corner = {0: (loc.x, loc.y), 90: (loc.x - sy, loc.y), 180: (loc.x - sx, loc.y - sy),
                          270: (loc.x, loc.y - sx)}[rot]
                found.append((rot, round(corner[0], 2), round(corner[1], 2), round(loc.z, 2)))
            await handler.stop()
        return found

    by_site = {s["id"]: s for s in deck["sites"]}
    expected = asyncio.run(in_pylabrobot())
    state = sim.new_state(deck)
    for (site, pick, drop), (rot, x0, y0, z0) in zip(moves, expected):
        move = {"plate": "dilution_plate", "to": site, "pickup_direction": pick, "drop_direction": drop}
        result = sim.check_move(deck, state, move)
        check(result["ok"], f"cross-check move to {site} ({pick} to {drop}) passes: {result['message']}")
        state = sim.apply_move(state, move, result)
        box = sim.plate_box(deck, state, "dilution_plate")
        got = (state["plates"]["dilution_plate"]["rot"], round(box[0], 2), round(box[1], 2), round(box[2], 2))
        check(got == (rot, x0, y0, z0),
              f"after {pick} to {drop} at {site}: simulator {got}, PyLabRobot {(rot, x0, y0, z0)}")


def main():
    deck = sim.load_deck()
    test_cases(deck)
    test_engine_basics(deck)
    test_against_pylabrobot(deck)
    if FAILURES:
        print(f"\n{len(FAILURES)} of {CHECKS} checks failed")
        sys.exit(1)
    print(f"OK — {CHECKS} checks passed")


if __name__ == "__main__":
    main()

"""
OpenLabAI deck simulator, checking engine (Python).

Checks planned plate moves on a box model of a liquid-handler deck before any
robot is involved. For each move it answers: would it pass, and if not, why. There
are three kinds of refusal:

    collision     the plate or the gripper would touch something
    rule          a rule is broken (site occupied, plate the wrong way round,
                  too little clearance)
    not_possible  the gripper or the instrument cannot make the move

web/deck_sim.js is the same engine in JavaScript, used by the browser page. Both
are run against simulator/cases.json, so they must give the same answers.

What this is not: it is not Hamilton software, it is not connected to an
instrument, and it has not been compared with one. The deck, carrier and labware
sizes come from PyLabRobot. The gripper is a simple model with assumed dimensions
(see "model" in the deck file). A move that passes here is a move that passed a
model, nothing more.

Usage:
    python simulator/deck_sim.py moves.json
    python simulator/deck_sim.py moves.json --deck simulator/example_starlet_deck.json

moves.json is a list of moves, for example:
    [{"plate": "dilution_plate", "to": "tray_1", "arm": "iswap",
      "pickup_direction": "left", "drop_direction": "left", "traverse_height": 280}]

Exit code 0 if every move passes, 1 if one is refused.
"""

import argparse
import copy
import json
import math
import sys
from pathlib import Path

VERSION = "0.1.0"
EPS = 0.01
DIRECTIONS = ("front", "back", "left", "right")
ARMS = ("iswap", "core")
DEFAULT_DECK = Path(__file__).resolve().parent / "example_starlet_deck.json"

# Turn applied to the plate, in degrees, for (pickup direction, drop direction).
# Same table as PyLabRobot's LiquidHandler.drop_resource.
TURN = {
    ("front", "front"): 0, ("back", "back"): 0, ("left", "left"): 0, ("right", "right"): 0,
    ("front", "right"): 90, ("right", "back"): 90, ("back", "left"): 90, ("left", "front"): 90,
    ("front", "back"): 180, ("back", "front"): 180, ("left", "right"): 180, ("right", "left"): 180,
    ("right", "front"): 270, ("back", "right"): 270, ("left", "back"): 270, ("front", "left"): 270,
}

CHECKS = [
    ("input", "The move names a plate, a site and a gripper that exist"),
    ("arm", "The gripper can make this move"),
    ("limits", "The travel height is one the instrument accepts"),
    ("state", "The destination is free"),
    ("fit", "The plate arrives the right way round for the site"),
    ("pickup", "The gripper reaches the plate without touching anything else"),
    ("travel", "Nothing is in the way at the travel height"),
    ("place", "The plate fits where it is set down"),
    ("release", "The gripper lets go without touching anything else"),
]


def num(value) -> str:
    """Print a number the way the JavaScript engine does: one decimal, none if whole."""
    rounded = math.floor(float(value) * 10 + 0.5) / 10
    return str(int(rounded)) if rounded == int(rounded) else str(rounded)


def r1(value: float) -> float:
    return math.floor(float(value) * 10 + 0.5) / 10


def load_deck(path=DEFAULT_DECK) -> dict:
    return json.loads(Path(path).read_text())


def by_id(items: list, item_id):
    return next((item for item in items if item["id"] == item_id), None)


def new_state(deck: dict) -> dict:
    return {"plates": {p["id"]: {"site": p["site"], "rot": p.get("rot", 0)} for p in deck["plates"]}}


def footprint(plate: dict, rot: int) -> list:
    """Size of a plate along deck x and y for a rotation of 0, 90, 180 or 270 degrees."""
    return [plate["size"][0], plate["size"][1]] if rot % 180 == 0 else [plate["size"][1], plate["size"][0]]


def box_on_site(deck: dict, plate_id: str, site_id: str, rot: int) -> list:
    """Box [x0, y0, z0, x1, y1, z1] of a plate resting on a site with a given rotation."""
    plate, site = by_id(deck["plates"], plate_id), by_id(deck["sites"], site_id)
    fx, fy = footprint(plate, rot)
    z0 = site["z"] - site["sink"].get(plate["type"], 0)
    return [site["x"], site["y"], z0, site["x"] + fx, site["y"] + fy, z0 + plate["size"][2]]


def plate_box(deck: dict, state: dict, plate_id: str) -> list:
    where = state["plates"][plate_id]
    return box_on_site(deck, plate_id, where["site"], where["rot"])


def overlap(a: list, b: list) -> bool:
    return (a[0] < b[3] - EPS and b[0] < a[3] - EPS and
            a[1] < b[4] - EPS and b[1] < a[4] - EPS and
            a[2] < b[5] - EPS and b[2] < a[5] - EPS)


def overlap_xy(a: list, b: list) -> bool:
    return a[0] < b[3] - EPS and b[0] < a[3] - EPS and a[1] < b[4] - EPS and b[1] < a[4] - EPS


def obstacles(deck: dict, state: dict, moving_id: str) -> list:
    """Everything a moving plate or gripper could touch: fixed objects and the other plates."""
    found = [{"id": s["id"], "label": s["label"], "box": s["box"]} for s in deck["solids"]]
    for plate in deck["plates"]:
        if plate["id"] != moving_id:
            found.append({"id": plate["id"], "label": plate["label"],
                          "box": plate_box(deck, state, plate["id"])})
    return found


def clamp_axis(arm: str, direction: str) -> str:
    """Which deck axis the two fingers close along."""
    if arm == "core":
        return "y"
    return "x" if direction in ("front", "back") else "y"


def gripper_boxes(model: dict, box: list, axis: str) -> list:
    """The gripper around a plate box: two fingers and the bar that joins them."""
    gap, t, w = model["open_extra"] / 2, model["finger_thickness"], model["finger_width"]
    top = box[5]
    grip_z = top - model["pickup_from_top"]
    z_low, z_bar = grip_z - model["finger_below_grip"], top + 1
    z_high = z_bar + model["hand_height"]
    cx, cy = (box[0] + box[3]) / 2, (box[1] + box[4]) / 2
    if axis == "x":
        return [
            ("finger", [box[0] - gap - t, cy - w / 2, z_low, box[0] - gap, cy + w / 2, z_bar]),
            ("finger", [box[3] + gap, cy - w / 2, z_low, box[3] + gap + t, cy + w / 2, z_bar]),
            ("hand", [box[0] - gap - t, cy - w / 2, z_bar, box[3] + gap + t, cy + w / 2, z_high]),
        ]
    return [
        ("finger", [cx - w / 2, box[1] - gap - t, z_low, cx + w / 2, box[1] - gap, z_bar]),
        ("finger", [cx - w / 2, box[4] + gap, z_low, cx + w / 2, box[4] + gap + t, z_bar]),
        ("hand", [cx - w / 2, box[1] - gap - t, z_bar, cx + w / 2, box[4] + gap + t, z_high]),
    ]


def first_hit(parts: list, obs: list):
    for part, box in parts:
        for item in obs:
            if overlap(box, item["box"]):
                return part, item
    return None


def sides_text(axis: str) -> str:
    return "the left and right ends of the plate" if axis == "x" else "the front and back sides of the plate"


def check_move(deck: dict, state: dict, move: dict) -> dict:
    """Check one move: {plate, to, arm, pickup_direction, drop_direction, traverse_height}."""
    model, limits = deck["model"], deck["limits"]
    res = {"ok": False, "code": "", "category": "", "message": "", "hit": None, "numbers": {},
           "turn": 0, "after": None, "checks": [], "engine": VERSION}
    status = {}

    def finish(failed, code, category, message, hit=None):
        reached, checks = True, []
        for check_id, label in CHECKS:
            st = "skipped"
            if reached:
                st = "fail" if check_id == failed else "pass"
            if check_id == failed:
                reached = False
            checks.append({"id": check_id, "label": label, "status": st, "detail": status.get(check_id, "")})
        res.update(ok=failed is None, code=code, category=category, message=message, hit=hit, checks=checks)
        return res

    # 1. input
    arm = move.get("arm") or "iswap"
    pick = move.get("pickup_direction") or "front"
    drop = move.get("drop_direction") or pick
    height = move.get("traverse_height")
    if height is None:
        height = limits["traverse_default"]
    plate, site = by_id(deck["plates"], move.get("plate")), by_id(deck["sites"], move.get("to"))
    if plate is None or move.get("plate") not in state["plates"]:
        return finish("input", "E_INPUT", "input", f"There is no plate named \"{move.get('plate')}\" on this deck.")
    if site is None:
        return finish("input", "E_INPUT", "input", f"There is no site named \"{move.get('to')}\" on this deck.")
    if (arm not in ARMS or pick not in DIRECTIONS or drop not in DIRECTIONS
            or isinstance(height, bool) or not isinstance(height, (int, float)) or not math.isfinite(height)):
        return finish("input", "E_INPUT", "input",
                      "The travel height must be a number, the gripper iswap or core, and each direction front, back, "
                      "left or right.")
    cur = state["plates"][plate["id"]]
    turn = TURN[(pick, drop)]
    res["turn"] = turn
    res["numbers"]["traverse_height"] = height

    # 2. arm
    if arm == "core" and turn != 0:
        status["arm"] = f"needs a turn of {turn} degrees"
        return finish("arm", "E_ARM_CANNOT_ROTATE", "not_possible",
                      f"The CO-RE gripper cannot turn a plate, and this move needs a turn of {turn} degrees. "
                      "Use the rotating gripper for it.")

    # 3. limits
    if not 0 < height < limits["traverse_max_exclusive"]:
        status["limits"] = f"{num(height)} mm requested"
        return finish("limits", "E_TRAVERSE_LIMIT", "not_possible",
                      f"The instrument accepts a travel height above 0 and below "
                      f"{num(limits['traverse_max_exclusive'])} mm. {num(height)} mm was requested.")
    status["limits"] = f"{num(height)} mm"

    # 4. state
    if cur["site"] == site["id"]:
        return finish("state", "E_SAME_SITE", "rule", f"{plate['label']} is already at {site['label']}.")
    holder = next((pid for pid, where in state["plates"].items() if where["site"] == site["id"]), None)
    if holder:
        holder_label = by_id(deck["plates"], holder)["label"]
        status["state"] = f"holds {holder_label}"
        return finish("state", "E_DEST_OCCUPIED", "rule", f"{site['label']} already holds {holder_label}.", holder)

    # 5. fit
    rot_after = (cur["rot"] + turn) % 360
    fx, fy = footprint(plate, rot_after)
    tol = model["fit_tolerance"]
    if abs(fx - site["size"][0]) > tol or abs(fy - site["size"][1]) > tol:
        status["fit"] = f"{num(fx)} x {num(fy)} mm plate, {num(site['size'][0])} x {num(site['size'][1])} mm site"
        return finish("fit", "E_ORIENTATION", "rule",
                      f"The plate would arrive the wrong way round. It would measure {num(fx)} x {num(fy)} mm "
                      f"(left to right x front to back) at a site that is {num(site['size'][0])} x "
                      f"{num(site['size'][1])} mm.")
    status["fit"] = "no turn needed" if turn == 0 else f"turned {turn} degrees on the way"

    obs = obstacles(deck, state, plate["id"])
    src_box = plate_box(deck, state, plate["id"])
    dst_box = box_on_site(deck, plate["id"], site["id"], rot_after)
    axis_pick, axis_drop = clamp_axis(arm, pick), clamp_axis(arm, drop)

    # 6. pickup
    hit = first_hit(gripper_boxes(model, src_box, axis_pick), obs)
    if hit:
        return finish("pickup", "E_GRIP_COLLISION_PICKUP", "collision",
                      f"Collision at the pickup: the gripper {hit[0]} would hit {hit[1]['label']}. "
                      f"The fingers close on {sides_text(axis_pick)}.", hit[1]["id"])
    status["pickup"] = f"fingers on {sides_text(axis_pick)}"

    # 7. travel. The plate may take any direct route inside the rectangle between the
    # two sites, so everything under that rectangle has to be cleared.
    extra = model["open_extra"] / 2 + model["finger_thickness"]
    if turn == 0:
        hx = (src_box[3] - src_box[0]) / 2 + (extra if axis_pick == "x" else 0)
        hy = (src_box[4] - src_box[1]) / 2 + (extra if axis_pick == "y" else 0)
    else:
        hx = hy = math.hypot(plate["size"][0], plate["size"][1]) / 2 + extra
    c0 = ((src_box[0] + src_box[3]) / 2, (src_box[1] + src_box[4]) / 2)
    c1 = ((dst_box[0] + dst_box[3]) / 2, (dst_box[1] + dst_box[4]) / 2)
    env = [min(c0[0], c1[0]) - hx, min(c0[1], c1[1]) - hy, 0, max(c0[0], c1[0]) + hx, max(c0[1], c1[1]) + hy, 0]
    underside = min(height + model["pickup_from_top"] - plate["size"][2], height - model["finger_below_grip"])
    lowest = None
    for item in obs:
        if not overlap_xy(env, item["box"]):
            continue
        gap = underside - item["box"][5]
        if lowest is None or gap < lowest[0]:
            lowest = (gap, item)
    res["numbers"]["underside"] = r1(underside)
    if lowest:
        res["numbers"]["clearance"] = r1(lowest[0])
        res["numbers"]["clearance_over"] = lowest[1]["label"]
    if lowest and lowest[0] < 0:
        status["travel"] = f"{num(-lowest[0])} mm too low"
        return finish("travel", "E_PATH_COLLISION", "collision",
                      f"Collision on the way: at a travel height of {num(height)} mm the underside of the plate "
                      f"is {num(-lowest[0])} mm below the top of {lowest[1]['label']}.", lowest[1]["id"])
    if lowest and lowest[0] < model["clearance_margin"]:
        status["travel"] = f"{num(lowest[0])} mm clearance"
        return finish("travel", "E_CLEARANCE", "rule",
                      f"Too close: the plate would pass {num(lowest[0])} mm above {lowest[1]['label']}. "
                      f"The rule is at least {num(model['clearance_margin'])} mm.", lowest[1]["id"])
    status["travel"] = (f"{num(lowest[0])} mm above {lowest[1]['label']}" if lowest
                        else "nothing under the route")

    # 8. place
    for item in obs:
        if overlap(dst_box, item["box"]):
            return finish("place", "E_PLACE_COLLISION", "collision",
                          f"Collision at the destination: set down at {site['label']}, the plate would overlap "
                          f"{item['label']}.", item["id"])

    # 9. release
    hit = first_hit(gripper_boxes(model, dst_box, axis_drop), obs)
    if hit:
        return finish("release", "E_GRIP_COLLISION_DROP", "collision",
                      f"Collision at the destination: the gripper {hit[0]} would hit {hit[1]['label']}. "
                      f"The fingers close on {sides_text(axis_drop)}.", hit[1]["id"])
    status["release"] = f"fingers on {sides_text(axis_drop)}"

    res["after"] = {"site": site["id"], "rot": rot_after}
    tail = (f" The plate passes {num(lowest[0])} mm above {lowest[1]['label']}, "
            "the highest object under its route." if lowest else "")
    return finish(None, "OK", "pass", "No collision and no broken rule." + tail)


def apply_move(state: dict, move: dict, result: dict) -> dict:
    nxt = copy.deepcopy(state)
    if result["ok"]:
        nxt["plates"][move["plate"]] = dict(result["after"])
    return nxt


def check_script(deck: dict, moves: list, state: dict = None) -> dict:
    """Check a list of moves in order. Stops at the first move that is refused."""
    current = copy.deepcopy(state) if state else new_state(deck)
    results = []
    for move in moves:
        result = check_move(deck, current, move)
        results.append(result)
        if not result["ok"]:
            break
        current = apply_move(current, move, result)
    return {"ok": len(results) == len(moves) and all(r["ok"] for r in results),
            "results": results, "state": current}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check planned plate moves on a model of the deck.")
    parser.add_argument("moves", help="JSON file with a list of moves")
    parser.add_argument("--deck", default=str(DEFAULT_DECK), help="deck file (default: the example STARlet deck)")
    args = parser.parse_args(argv)
    deck = load_deck(args.deck)
    moves = json.loads(Path(args.moves).read_text())
    outcome = check_script(deck, moves)
    for index, (move, result) in enumerate(zip(moves, outcome["results"]), start=1):
        verdict = "PASS   " if result["ok"] else "REFUSED"
        print(f"{index}. {verdict} {move.get('plate')} -> {move.get('to')}  [{result['code']}]")
        print(f"   {result['message']}")
    skipped = len(moves) - len(outcome["results"])
    if skipped:
        print(f"{skipped} later move(s) not checked, because a script stops at the first refusal.")
    print("Model only: not Hamilton software, not connected to an instrument, not compared with one.")
    return 0 if outcome["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

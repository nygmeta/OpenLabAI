"""
Build the example deck used by the OpenLabAI deck simulator.

The deck is a Hamilton STARlet as PyLabRobot describes it. Every size and position
of the deck, the carriers, the carrier sites, the tip racks and the plates is read
from PyLabRobot's own resource definitions, so the numbers are not typed by hand.

One object on the deck is NOT from PyLabRobot: the "reader tray", an example
device with side walls. Its dimensions are illustrative. It is there because a
nest with walls is where the direction of a grip matters.

The gripper is a simple model: two fingers and a hand above them. The values under
"model" are assumptions made for this simulator. They are not Hamilton
specifications and have not been measured on an instrument.

Usage (needs pylabrobot):
    python simulator/build_example_deck.py

Writes simulator/example_starlet_deck.json and web/example_starlet_deck.js with
the same content. simulator/test_deck_sim.py rebuilds the deck and fails if the
stored file no longer matches PyLabRobot.
"""

import importlib.metadata
import json
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / "simulator" / "example_starlet_deck.json"
JS_PATH = ROOT / "web" / "example_starlet_deck.js"

DECK_SURFACE_Z = 100.0          # PyLabRobot places carriers at z = 100 on a STAR deck
FLAT_PLATE = "cor_96_wellplate_360uL_Fb"
DEEP_PLATE = "cor_96_wellplate_2mL_Vb"

# Carriers on the deck: (id, label, PyLabRobot class, rail, kind, labware class or None)
CARRIERS = [
    ("tips_1000", "1000 uL tips", "TIP_CAR_480_A00", 1, "tips", "hamilton_96_tiprack_1000uL_filter"),
    ("plates", "Plate carrier", "PLT_CAR_L5AC_A00", 7, "plates", None),
    ("tips_300", "300 uL tips", "TIP_CAR_480_A00", 13, "tips", "hamilton_96_tiprack_300uL_filter"),
    ("portrait", "Portrait carrier", "PLT_CAR_P3AC_A00", 19, "plates", None),
]

# Plates on the deck at the start: (id, label, PyLabRobot class, site id)
PLATES = [
    ("dilution_plate", "Dilution plate", FLAT_PLATE, "plates_1"),
    ("stock_plate", "Stock plate (deep well)", DEEP_PLATE, "plates_2"),
    ("assay_plate", "Assay plate", FLAT_PLATE, "plates_4"),
]

# The example device. Illustrative dimensions, not taken from any product.
TRAY = {
    "rail": 25,
    "base": {"size_x": 135.0, "y0": 240.0, "size_y": 160.0, "top_z": 190.0},
    "nest": {"size_x": 128.0, "size_y": 86.0},
    "wall": {"thickness": 2.5, "height": 25.0, "margin_y": 5.0},
}

# Gripper and rule values. Marked by where each one comes from.
MODEL = {
    "finger_thickness": 5.0,       # assumed
    "finger_width": 20.0,          # assumed
    "finger_below_grip": 8.0,      # assumed
    "hand_height": 60.0,           # assumed
    "open_extra": 3.0,             # PyLabRobot STAR backend: gripper opens to plate width + 3 mm
    "pickup_from_top": 5.0,        # PyLabRobot default distance below the plate top for the grip
    "fit_tolerance": 2.0,          # PyLabRobot STAR backend: plate_width_tolerance = 2.0 mm
    "clearance_margin": 5.0,       # OpenLabAI rule: a carried plate passes at least 5 mm above anything
}


def r2(value: float) -> float:
    return round(float(value), 2)


def box_of(resource) -> list:
    loc = resource.get_absolute_location()
    return [r2(loc.x), r2(loc.y), r2(loc.z),
            r2(loc.x + resource.get_absolute_size_x()),
            r2(loc.y + resource.get_absolute_size_y()),
            r2(loc.z + resource.get_absolute_size_z())]


def build() -> dict:
    warnings.simplefilter("ignore")
    import pylabrobot.resources as R
    from pylabrobot.liquid_handling.backends import STARBackend
    from pylabrobot.resources import STARLetDeck

    deck = STARLetDeck()
    solids, sites, plates = [], [], []
    rail1_x = None

    # Fixed parts of the deck that have a volume (the waste block).
    for child in deck.children:
        if child.get_absolute_size_x() > 0 and child.get_absolute_size_z() > 0:
            solids.append({"id": child.name, "label": "Waste block", "kind": "fixture",
                           "box": box_of(child)})

    holders = {}
    for cid, label, cls, rail, kind, labware in CARRIERS:
        carrier = getattr(R, cls)(name=cid)
        deck.assign_child_resource(carrier, rails=rail)
        if rail == 1:
            rail1_x = carrier.get_absolute_location().x
        site_z = None
        for index, holder in carrier.sites.items():
            sid = f"{cid}_{index + 1}"
            loc = holder.get_absolute_location()
            site_z = loc.z
            if kind == "tips":
                rack = getattr(R, labware)(name=f"{cid}_rack_{index + 1}")
                carrier[index] = rack
                solids.append({"id": rack.name, "label": f"{label}, rack {index + 1}",
                               "kind": "tiprack", "box": box_of(rack)})
            else:
                holders[sid] = holder
                sites.append({
                    "id": sid, "label": f"{label}, site {index + 1}", "carrier": cid,
                    "x": r2(loc.x), "y": r2(loc.y), "z": r2(loc.z),
                    "size": [r2(holder.get_absolute_size_x()), r2(holder.get_absolute_size_y())],
                    "sink": {},
                })
        # A carrier is modelled as one block: as wide as its sites, as deep as the
        # carrier, and as tall as its site surface. PyLabRobot gives only a bounding
        # box for a carrier, which is taller than the surface the labware sits on.
        cbox = box_of(carrier)
        xs = [h.get_absolute_location().x for h in carrier.sites.values()]
        xe = [h.get_absolute_location().x + h.get_absolute_size_x() for h in carrier.sites.values()]
        solids.append({"id": f"{cid}_carrier", "label": f"{label} (carrier, rail {rail})",
                       "kind": "carrier", "rail": rail, "pylabrobot": cls,
                       "footprint": [cbox[0], cbox[1], cbox[3], cbox[4]],
                       "box": [r2(min(xs)), cbox[1], cbox[2], r2(max(xe)), cbox[4], r2(site_z)]})

    # How far each plate type sits below a site surface, as PyLabRobot computes it.
    sizes = {}
    for sid, holder in holders.items():
        for cls in (FLAT_PLATE, DEEP_PLATE):
            probe = getattr(R, cls)(name=f"probe_{sid}_{cls}")
            holder.assign_child_resource(probe)
            sink = holder.get_absolute_location().z - probe.get_absolute_location().z
            sizes[cls] = [r2(probe.get_size_x()), r2(probe.get_size_y()), r2(probe.get_size_z())]
            probe.unassign()
            next(s for s in sites if s["id"] == sid)["sink"][cls] = r2(sink)

    # Carrier bodies are modelled as blocks that end just below the lowest plate bottom,
    # because the pedestals that plates sit on are not modelled.
    max_sink = max(v for s in sites for v in s["sink"].values())
    for solid in solids:
        if solid["kind"] == "carrier" and any(s["carrier"] + "_carrier" == solid["id"] for s in sites):
            solid["box"][5] = r2(solid["box"][5] - max_sink - 1.0)

    for pid, label, cls, sid in PLATES:
        plate = getattr(R, cls)(name=pid)
        holders[sid].assign_child_resource(plate)
        plates.append({"id": pid, "label": label, "type": cls, "size": sizes[cls],
                       "site": sid, "rot": 0, "box": box_of(plate)})

    # The example device, placed by rail like a carrier.
    pitch = 22.5
    x0 = rail1_x + (TRAY["rail"] - 1) * pitch
    base, nest, wall = TRAY["base"], TRAY["nest"], TRAY["wall"]
    nx = x0 + (base["size_x"] - nest["size_x"]) / 2
    ny = base["y0"] + (base["size_y"] - nest["size_y"]) / 2
    solids.append({"id": "tray_base", "label": "Reader tray (example device)", "kind": "device",
                   "rail": TRAY["rail"],
                   "box": [r2(x0), r2(base["y0"]), DECK_SURFACE_Z,
                           r2(x0 + base["size_x"]), r2(base["y0"] + base["size_y"]), r2(base["top_z"])]})
    for side, wx in (("left", x0), ("right", x0 + base["size_x"] - wall["thickness"])):
        solids.append({"id": f"tray_wall_{side}", "label": f"Reader tray, {side} wall", "kind": "device",
                       "box": [r2(wx), r2(ny - wall["margin_y"]), r2(base["top_z"]),
                               r2(wx + wall["thickness"]), r2(ny + nest["size_y"] + wall["margin_y"]),
                               r2(base["top_z"] + wall["height"])]})
    sites.append({"id": "tray_1", "label": "Reader tray", "carrier": "tray_base",
                  "x": r2(nx), "y": r2(ny), "z": r2(base["top_z"]),
                  "size": [nest["size_x"], nest["size_y"]],
                  "sink": {FLAT_PLATE: 0.0, DEEP_PLATE: 0.0}})

    backend = STARBackend()
    return {
        "name": "Example deck: Hamilton STARlet as PyLabRobot describes it",
        "pylabrobot_version": importlib.metadata.version("pylabrobot"),
        "deck": {"size": [r2(deck.get_size_x()), r2(deck.get_size_y())], "surface_z": DECK_SURFACE_Z,
                 "rails": deck.num_rails, "rail_pitch": pitch, "rail1_x": r2(rail1_x)},
        "limits": {"traverse_default": r2(backend._iswap_traversal_height), "traverse_max_exclusive": 285.0},
        "model": MODEL,
        "solids": solids,
        "sites": sites,
        "plates": plates,
    }


def main():
    deck = build()
    text = json.dumps(deck, indent=1)
    JSON_PATH.write_text(text + "\n")
    JS_PATH.write_text("// Written by simulator/build_example_deck.py. Do not edit by hand.\n"
                       "var OPENLABAI_EXAMPLE_DECK = " + text + ";\n"
                       "if (typeof module !== \"undefined\") { module.exports = OPENLABAI_EXAMPLE_DECK; }\n")
    print(f"wrote {JSON_PATH.relative_to(ROOT)} and {JS_PATH.relative_to(ROOT)}")
    print(f"pylabrobot {deck['pylabrobot_version']}: {len(deck['solids'])} solids, "
          f"{len(deck['sites'])} sites, {len(deck['plates'])} plates")


if __name__ == "__main__":
    main()

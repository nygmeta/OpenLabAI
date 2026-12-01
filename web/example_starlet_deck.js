// Written by simulator/build_example_deck.py. Do not edit by hand.
var OPENLABAI_EXAMPLE_DECK = {
 "name": "Example deck: Hamilton STARlet as PyLabRobot describes it",
 "pylabrobot_version": "0.2.2",
 "deck": {
  "size": [
   1005.0,
   653.5
  ],
  "surface_z": 100.0,
  "rails": 32,
  "rail_pitch": 22.5,
  "rail1_x": 100.0
 },
 "limits": {
  "traverse_default": 280.0,
  "traverse_max_exclusive": 285.0
 },
 "model": {
  "finger_thickness": 5.0,
  "finger_width": 20.0,
  "finger_below_grip": 8.0,
  "hand_height": 60.0,
  "open_extra": 3.0,
  "pickup_from_top": 5.0,
  "fit_tolerance": 2.0,
  "clearance_margin": 5.0
 },
 "solids": [
  {
   "id": "waste_block",
   "label": "Waste block",
   "kind": "fixture",
   "box": [
    775.0,
    115.0,
    100.0,
    805.0,
    560.2,
    200.0
   ]
  },
  {
   "id": "tips_1000_rack_1",
   "label": "1000 uL tips, rack 1",
   "kind": "tiprack",
   "box": [
    106.2,
    73.0,
    214.95,
    228.6,
    155.6,
    234.95
   ]
  },
  {
   "id": "tips_1000_rack_2",
   "label": "1000 uL tips, rack 2",
   "kind": "tiprack",
   "box": [
    106.2,
    169.0,
    214.95,
    228.6,
    251.6,
    234.95
   ]
  },
  {
   "id": "tips_1000_rack_3",
   "label": "1000 uL tips, rack 3",
   "kind": "tiprack",
   "box": [
    106.2,
    265.0,
    214.95,
    228.6,
    347.6,
    234.95
   ]
  },
  {
   "id": "tips_1000_rack_4",
   "label": "1000 uL tips, rack 4",
   "kind": "tiprack",
   "box": [
    106.2,
    361.0,
    214.95,
    228.6,
    443.6,
    234.95
   ]
  },
  {
   "id": "tips_1000_rack_5",
   "label": "1000 uL tips, rack 5",
   "kind": "tiprack",
   "box": [
    106.2,
    457.0,
    214.95,
    228.6,
    539.6,
    234.95
   ]
  },
  {
   "id": "tips_1000_carrier",
   "label": "1000 uL tips (carrier, rail 1)",
   "kind": "carrier",
   "rail": 1,
   "pylabrobot": "TIP_CAR_480_A00",
   "footprint": [
    100.0,
    63.0,
    235.0,
    560.0
   ],
   "box": [
    106.2,
    63.0,
    100.0,
    228.6,
    560.0,
    214.95
   ]
  },
  {
   "id": "plates_carrier",
   "label": "Plate carrier (carrier, rail 7)",
   "kind": "carrier",
   "rail": 7,
   "pylabrobot": "PLT_CAR_L5AC_A00",
   "footprint": [
    235.0,
    63.0,
    370.0,
    560.0
   ],
   "box": [
    239.0,
    63.0,
    100.0,
    366.0,
    560.0,
    182.12
   ]
  },
  {
   "id": "tips_300_rack_1",
   "label": "300 uL tips, rack 1",
   "kind": "tiprack",
   "box": [
    376.2,
    73.0,
    214.95,
    498.6,
    155.6,
    234.95
   ]
  },
  {
   "id": "tips_300_rack_2",
   "label": "300 uL tips, rack 2",
   "kind": "tiprack",
   "box": [
    376.2,
    169.0,
    214.95,
    498.6,
    251.6,
    234.95
   ]
  },
  {
   "id": "tips_300_rack_3",
   "label": "300 uL tips, rack 3",
   "kind": "tiprack",
   "box": [
    376.2,
    265.0,
    214.95,
    498.6,
    347.6,
    234.95
   ]
  },
  {
   "id": "tips_300_rack_4",
   "label": "300 uL tips, rack 4",
   "kind": "tiprack",
   "box": [
    376.2,
    361.0,
    214.95,
    498.6,
    443.6,
    234.95
   ]
  },
  {
   "id": "tips_300_rack_5",
   "label": "300 uL tips, rack 5",
   "kind": "tiprack",
   "box": [
    376.2,
    457.0,
    214.95,
    498.6,
    539.6,
    234.95
   ]
  },
  {
   "id": "tips_300_carrier",
   "label": "300 uL tips (carrier, rail 13)",
   "kind": "carrier",
   "rail": 13,
   "pylabrobot": "TIP_CAR_480_A00",
   "footprint": [
    370.0,
    63.0,
    505.0,
    560.0
   ],
   "box": [
    376.2,
    63.0,
    100.0,
    498.6,
    560.0,
    214.95
   ]
  },
  {
   "id": "portrait_carrier",
   "label": "Portrait carrier (carrier, rail 19)",
   "kind": "carrier",
   "rail": 19,
   "pylabrobot": "PLT_CAR_P3AC_A00",
   "footprint": [
    505.0,
    63.0,
    640.0,
    560.0
   ],
   "box": [
    548.85,
    63.0,
    100.0,
    634.85,
    560.0,
    182.12
   ]
  },
  {
   "id": "tray_base",
   "label": "Reader tray (example device)",
   "kind": "device",
   "rail": 25,
   "box": [
    640.0,
    240.0,
    100.0,
    775.0,
    400.0,
    190.0
   ]
  },
  {
   "id": "tray_wall_left",
   "label": "Reader tray, left wall",
   "kind": "device",
   "box": [
    640.0,
    272.0,
    190.0,
    642.5,
    368.0,
    215.0
   ]
  },
  {
   "id": "tray_wall_right",
   "label": "Reader tray, right wall",
   "kind": "device",
   "box": [
    772.5,
    272.0,
    190.0,
    775.0,
    368.0,
    215.0
   ]
  }
 ],
 "sites": [
  {
   "id": "plates_1",
   "label": "Plate carrier, site 1",
   "carrier": "plates",
   "x": 239.0,
   "y": 71.5,
   "z": 186.15,
   "size": [
    127.0,
    86.0
   ],
   "sink": {
    "cor_96_wellplate_360uL_Fb": 3.03,
    "cor_96_wellplate_2mL_Vb": 1.2
   }
  },
  {
   "id": "plates_2",
   "label": "Plate carrier, site 2",
   "carrier": "plates",
   "x": 239.0,
   "y": 167.5,
   "z": 186.15,
   "size": [
    127.0,
    86.0
   ],
   "sink": {
    "cor_96_wellplate_360uL_Fb": 3.03,
    "cor_96_wellplate_2mL_Vb": 1.2
   }
  },
  {
   "id": "plates_3",
   "label": "Plate carrier, site 3",
   "carrier": "plates",
   "x": 239.0,
   "y": 263.5,
   "z": 186.15,
   "size": [
    127.0,
    86.0
   ],
   "sink": {
    "cor_96_wellplate_360uL_Fb": 3.03,
    "cor_96_wellplate_2mL_Vb": 1.2
   }
  },
  {
   "id": "plates_4",
   "label": "Plate carrier, site 4",
   "carrier": "plates",
   "x": 239.0,
   "y": 359.5,
   "z": 186.15,
   "size": [
    127.0,
    86.0
   ],
   "sink": {
    "cor_96_wellplate_360uL_Fb": 3.03,
    "cor_96_wellplate_2mL_Vb": 1.2
   }
  },
  {
   "id": "plates_5",
   "label": "Plate carrier, site 5",
   "carrier": "plates",
   "x": 239.0,
   "y": 455.5,
   "z": 186.15,
   "size": [
    127.0,
    86.0
   ],
   "sink": {
    "cor_96_wellplate_360uL_Fb": 3.03,
    "cor_96_wellplate_2mL_Vb": 1.2
   }
  },
  {
   "id": "portrait_1",
   "label": "Portrait carrier, site 1",
   "carrier": "portrait",
   "x": 548.85,
   "y": 100.5,
   "z": 186.15,
   "size": [
    86.0,
    127.0
   ],
   "sink": {
    "cor_96_wellplate_360uL_Fb": 3.03,
    "cor_96_wellplate_2mL_Vb": 1.2
   }
  },
  {
   "id": "portrait_2",
   "label": "Portrait carrier, site 2",
   "carrier": "portrait",
   "x": 548.85,
   "y": 246.5,
   "z": 186.15,
   "size": [
    86.0,
    127.0
   ],
   "sink": {
    "cor_96_wellplate_360uL_Fb": 3.03,
    "cor_96_wellplate_2mL_Vb": 1.2
   }
  },
  {
   "id": "portrait_3",
   "label": "Portrait carrier, site 3",
   "carrier": "portrait",
   "x": 548.85,
   "y": 392.5,
   "z": 186.15,
   "size": [
    86.0,
    127.0
   ],
   "sink": {
    "cor_96_wellplate_360uL_Fb": 3.03,
    "cor_96_wellplate_2mL_Vb": 1.2
   }
  },
  {
   "id": "tray_1",
   "label": "Reader tray",
   "carrier": "tray_base",
   "x": 643.5,
   "y": 277.0,
   "z": 190.0,
   "size": [
    128.0,
    86.0
   ],
   "sink": {
    "cor_96_wellplate_360uL_Fb": 0.0,
    "cor_96_wellplate_2mL_Vb": 0.0
   }
  }
 ],
 "plates": [
  {
   "id": "dilution_plate",
   "label": "Dilution plate",
   "type": "cor_96_wellplate_360uL_Fb",
   "size": [
    127.76,
    85.48,
    14.2
   ],
   "site": "plates_1",
   "rot": 0,
   "box": [
    239.0,
    71.5,
    183.12,
    366.76,
    156.98,
    197.32
   ]
  },
  {
   "id": "stock_plate",
   "label": "Stock plate (deep well)",
   "type": "cor_96_wellplate_2mL_Vb",
   "size": [
    127.0,
    86.0,
    43.5
   ],
   "site": "plates_2",
   "rot": 0,
   "box": [
    239.0,
    167.5,
    184.95,
    366.0,
    253.5,
    228.45
   ]
  },
  {
   "id": "assay_plate",
   "label": "Assay plate",
   "type": "cor_96_wellplate_360uL_Fb",
   "size": [
    127.76,
    85.48,
    14.2
   ],
   "site": "plates_4",
   "rot": 0,
   "box": [
    239.0,
    359.5,
    183.12,
    366.76,
    444.98,
    197.32
   ]
  }
 ]
};
if (typeof module !== "undefined") { module.exports = OPENLABAI_EXAMPLE_DECK; }

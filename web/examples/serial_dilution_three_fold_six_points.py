from opentrons import protocol_api

metadata = {
    "protocolName": "Serial dilution, OpenLabAI planner v0.1",
    "author": "",
    "description": "3-fold serial dilution, 6 points, 2 replicates, 90 uL final volume. Commands fingerprint 81dd5cd5d3fa2af3.",
}
requirements = {"robotType": "OT-2", "apiLevel": "2.15"}


def run(protocol: protocol_api.ProtocolContext):
    plate = protocol.load_labware("corning_96_wellplate_360ul_flat", 1)
    reservoir = protocol.load_labware("nest_12_reservoir_15ml", 2)
    tips = protocol.load_labware("opentrons_96_tiprack_300ul", 3)
    p300 = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tips])
    diluent, stock, waste = reservoir["A1"], reservoir["A2"], reservoir["A12"]
    rows = ["A","B"]
    points = 6

    # 1. diluent into the dilution wells, one tip
    p300.pick_up_tip()
    for row in rows:
        for col in range(2, points + 1):
            p300.aspirate(90, diluent)
            p300.dispense(90, plate[row + str(col)])
    p300.drop_tip()

    # 2. stock into the first well of each row, one tip
    p300.pick_up_tip()
    for row in rows:
        p300.aspirate(135, stock)
        p300.dispense(135, plate[row + "1"])
    p300.drop_tip()

    # 3. serial transfers with mixing, a new tip for each
    for row in rows:
        for col in range(1, points):
            p300.pick_up_tip()
            p300.aspirate(45, plate[row + str(col)])
            p300.dispense(45, plate[row + str(col + 1)])
            p300.mix(3, 108, plate[row + str(col + 1)])
            p300.drop_tip()

    # 4. remove the extra volume from the last well of each row
    for row in rows:
        p300.pick_up_tip()
        p300.aspirate(45, plate[row + str(points)])
        p300.dispense(45, waste)
        p300.drop_tip()

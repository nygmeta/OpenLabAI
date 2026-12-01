from opentrons import protocol_api

metadata = {
    "protocolName": "Serial dilution, OpenLabAI planner v0.1",
    "author": "",
    "description": "2-fold serial dilution, 8 points, 3 replicates, 100 uL final volume. Commands fingerprint ba72938b04d2082c.",
}
requirements = {"robotType": "OT-2", "apiLevel": "2.15"}


def run(protocol: protocol_api.ProtocolContext):
    plate = protocol.load_labware("corning_96_wellplate_360ul_flat", 1)
    reservoir = protocol.load_labware("nest_12_reservoir_15ml", 2)
    tips = protocol.load_labware("opentrons_96_tiprack_300ul", 3)
    p300 = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tips])
    diluent, stock, waste = reservoir["A1"], reservoir["A2"], reservoir["A12"]
    rows = ["A","B","C"]
    points = 8

    # 1. diluent into the dilution wells and the blank well, one tip
    p300.pick_up_tip()
    for row in rows:
        for col in range(2, points + 1):
            p300.aspirate(100, diluent)
            p300.dispense(100, plate[row + str(col)])
        p300.aspirate(100, diluent)
        p300.dispense(100, plate[row + "12"])
    p300.drop_tip()

    # 2. stock into the first well of each row, one tip
    p300.pick_up_tip()
    for row in rows:
        p300.aspirate(200, stock)
        p300.dispense(200, plate[row + "1"])
    p300.drop_tip()

    # 3. serial transfers with mixing, a new tip for each
    for row in rows:
        for col in range(1, points):
            p300.pick_up_tip()
            p300.aspirate(100, plate[row + str(col)])
            p300.dispense(100, plate[row + str(col + 1)])
            p300.mix(3, 160, plate[row + str(col + 1)])
            p300.drop_tip()

    # 4. remove the extra volume from the last well of each row
    for row in rows:
        p300.pick_up_tip()
        p300.aspirate(100, plate[row + str(points)])
        p300.dispense(100, waste)
        p300.drop_tip()

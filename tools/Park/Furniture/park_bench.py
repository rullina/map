"""Detached bench study. Dimensions are estimates."""


def parts():
    """Return (name, material, centre_xyz, size_xyz, bevel_m) for each solid.

    Metres, +X right, +Y towards the back, +Z up. The origin is on the
    foot plane directly below the centre of the seat.
    """
    boxes = []

    def box(name, material, x, y, z):
        # Use shared face coordinates in mm to keep mating surfaces flush.
        spans = (x, y, z)
        centre = tuple((lo + hi) / 2000 for lo, hi in spans)
        size = tuple((hi - lo) / 1000 for lo, hi in spans)
        bevel = 0.004 if material == "timber" else 0.002
        boxes.append((name, material, centre, size, bevel))

    front, rear = (-230, -190), (205, 245)
    gap = (front[1], rear[0])
    rail = (350, 410)
    for side, sign in (("left", -1), ("right", 1)):
        x = sign * 880
        frame = (x - 20, x + 20)
        box(side + "_front_leg", "steel", frame, front, (0, 610))
        box(side + "_rear_leg", "steel", frame, rear, (0, 610))
        box(side + "_side_rail", "steel", frame, gap, rail)
        box(side + "_arm_rail", "steel", frame, (front[0], rear[1]), (610, 650))
        box(side + "_armrest", "timber", (x - 40, x + 40), (-245, 255), (650, 680))

        # Inferred bracket and upright behind the seat, clear of the armrest.
        x = sign * 800
        support = (x - 20, x + 20)
        box(side + "_back_bracket", "steel", support, (rear[1], 310), rail)
        box(side + "_back_post", "steel", support, (310, 350), (350, 840))

    box("front_rail", "steel", (-860, 860), front, rail)
    box("rear_rail", "steel", (-860, 860), rear, rail)
    for label, x in (("left", -800), ("centre", 0), ("right", 800)):
        box(label + "_seat_support", "steel", (x - 20, x + 20), gap, (370, 410))

    for i in range(5):
        y = -245 + 100 * i
        box(f"seat_{i + 1}", "timber", (-853, 853), (y, y + 90), (410, 450))
    box("back_lower", "timber", (-920, 920), (270, 310), (535, 675))
    box("back_upper", "timber", (-920, 920), (270, 310), (720, 860))
    return boxes

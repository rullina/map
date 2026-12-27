"""North-up Q01 plan. All paths and labels are vectors derived from local readings."""
from math import atan2, degrees, hypot


def draw(data):
    ink, gray, paper = "#152C3E", "#4C6476", "#F2F6F6"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1360 818" width="1360" height="818">',
        '<title>Q01 • Pushkina and Narodnaya • leave-one-out residuals in metres</title>',
        '<desc>Each arrow compares the indicated junction with the mean offset of the other three. '
        'North up. No independent control.</desc>',
        '<rect width="1360" height="818" fill="white"/>',
        '<g font-family="Segoe UI,Arial,sans-serif">',
    ]

    def label(x, y, text, size=16, color=ink, weight=400, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{text}</text>')

    def line(x, y, a, b, color, width):
        out.append(f'<path d="M{x:.2f} {y:.2f} L{a:.2f} {b:.2f}" '
                   f'stroke="{color}" stroke-width="{width}" fill="none"/>')

    def arrow(x, y, dx, dy, color):
        length = hypot(dx, dy)
        if length == 0:
            return
        u, v = dx / length, dy / length
        h = min(10, length * 0.55)
        a, b = x + dx, y + dy
        line(x, y, a - h * u / 2, b - h * v / 2, color, min(4, length / 3))
        left, top = a - h * u, b - h * v
        out.append(f'<path d="M{a:.2f} {b:.2f} L{left-v*h*.55:.2f} {top+u*h*.55:.2f} '
                   f'L{left+v*h*.55:.2f} {top-u*h*.55:.2f} Z" fill="{color}"/>')

    label(42, 38, "TAVDA    /    Q01     +     T-02                                     REGISTRATION REVIEW", 15, gray, 700)
    label(42, 85, "Pushkina × Narodnaya", 38, ink, 700)
    label(1318, 78, "HOLD    /    Independent control missing", 21, "#9B381B", 600, "end")
    label(42, 122, "Each arrow shows the offset left after subtracting the mean of the other three junctions. Labels give its length.", 19)
    coords = data["project_xz_m"]
    for left, sensor, accent in [(42, "WV02", "#006F6C"), (690, "WV03", "#AA4018")]:
        cap = data["captures"][sensor]
        comp = data["comparisons"][sensor]
        out.append(f'<rect x="{left}" y="149" width="628" height="490" rx="10" fill="{paper}"/>')
        label(left+23, 185, f"{sensor}    /    {cap['date']}", 23, accent, 700)
        label(left+604, 183, f"Centered RMS   {comp['rms_centered']:.2f} m", 17, gray, 600, "end")
        # Local frame X east, Z south. 2 display units per metre. Vectors enlarged sixfold.
        pts = {key: (left + 73 + (x+1346)*2, 247 + (z+445)*2) for key, (x, z) in coords.items()}
        for start, end, street in (("KR", "KN", "Kuybysheva"), ("PR", "PN", "Pushkina"),
                                   ("KR", "PR", "Rabochaya"), ("KN", "PN", "Narodnaya")):
            x, y = pts[start]
            a, b = pts[end]
            line(x, y, a, b, "#C4D3D9", 5)
            angle = degrees(atan2(b-y, a-x))
            if angle > 90:
                angle -= 180
            out.append(f'<g transform="translate({(x+a)/2:.2f} {(y+b)/2:.2f}) rotate({angle:.2f})">')
            label(0, -10, street, 15, gray, 600, "middle")
            out.append('</g>')
        for key, (x, y) in pts.items():
            dx, dz, d = comp["held_out"][key]
            out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" fill="white" stroke="{ink}" stroke-width="2"/>')
            arrow(x, y, dx*12, dz*12, accent)
            ox, oy = {"KR": (-40, -17), "KN": (-12, -22), "PR": (-40, 52), "PN": (15, 6)}[key]
            label(round(x+ox), round(y+oy), f"{key}   {d:.2f} m", 18, accent, 700)
        arrow(left+567, 275, 0, -34, ink)
        label(left+567, 231, "N", 16, ink, 700, "middle")
        line(left+476, 492, left+576, 492, ink, 3)
        label(left+526, 519, "50 m plan", 15, gray, 600, "middle")
        arrow(left+496, 552, 60, 0, accent)
        label(left+526, 579, "5 m vector", 15, accent, 600, "middle")
        distance = cap["reported_distance_m"]["PN"]
        label(left+23, 613, f"PN   /   Original pick {distance:.1f} m    ·    Held out {comp['held_out']['PN'][2]:.2f} m", 18, ink, 600)
    label(42, 679, "North up    /    +X east, +Z south    /    Vectors ×6    /    Lines connect project controls only", 18, ink, 600)
    label(42, 714, "Both images list 5 m accuracy. Dirt-road center picks can add several metres. Confidence and shared errors are unknown.", 18)
    label(42, 745, "The 5 m arrow is a scale key. Neither capture provides an independent fifth point. No geometry moved.", 18)
    label(42, 792, "Q01 visual checks   ·   Esri World Imagery / Wayback, Vantor / Maxar   ·   Project geodata © OpenStreetMap contributors, ODbL 1.0", 15, gray)
    return "\n".join(out + ["</g>", "</svg>", ""])

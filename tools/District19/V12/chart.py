"""Original diagnostic plots from referenced TVD1 vertices. No map pixels."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def chart(plot, rows, target):
    img = Image.new('RGB', (1590, 1040), '#f6f7f3')
    ink, muted, red = '#162e38', '#49616b', '#ad3c1e'
    hues = ['#146768', '#176399', '#88511a', '#416928', '#5f528f', '#99475d', '#476178']
    d = ImageDraw.Draw(img)

    def label(x, y, s, size=18, color=ink, bold=False, anchor='la'):
        font = 'segoeuib.ttf' if bold else 'segoeui.ttf'
        d.text((x, y), s, font=ImageFont.truetype(font, size), fill=color, anchor=anchor)

    label(44, 26, 'T12    /    Seven canopy envelopes above the district surface', 36, bold=True)
    label(44, 84, '20 Sep 2024 plan reference     •     Q01 QC3     •     Projected vertices from 308c627     •     Diagnostic only', 21, muted)
    label(44, 147, '01    Plan', 23, bold=True)
    label(582, 147, '02    Height above local ground', 23, bold=True)
    label(44, 191, 'North up   /   east right   /   20 px per metre', 17, muted)
    label(582, 191, 'Looking north   /   east right   /   same scale on both axes   /   35 px per metre', 17, muted)
    x0, y0 = 100, 270
    d.rectangle((x0, y0, x0+425, y0+680), fill='#ffffff')
    for i in range(0, 21, 5):
        x = x0 + 20*i
        d.line((x, y0, x, y0+680), '#dce4e4')
        label(x, y0-24, str(-1138+i), 15, muted, anchor='mm')
    for i in range(0, 34, 5):
        y = y0 + i*20
        d.line((x0, y, x0+425, y), '#dce4e4')
        label(x0-10, y, str(-238+i), 15, muted, anchor='rm')
    y = y0+640
    d.rectangle((x0, y, x0+425, y0+680), fill='#f6e6dc')
    d.line((x0, y, x0+425, y), red, 2)
    label(x0-10, y, '-206', 15, red, True, 'rm')
    label(x0+8, y+8, 'Q02', 16, red, True)

    def scatter(x, y, color):
        pts = np.unique(np.rint(np.column_stack((x, y))).astype(int), axis=0)
        d.point([tuple(p) for p in pts.tolist()], fill=color)

    for i, (row, color) in enumerate(zip(rows, hues)):
        key = row['id']
        pts, gap = plot[key]
        x = x0 + 20*(pts[:, 0]+1138)
        y = y0 + 20*(pts[:, 2]+238)
        scatter(x, y, color)
        side = -1 if i in (0, 5) else 1
        xx = x.min()-6 if side < 0 else x.max()+6
        yy = y.mean()
        if i == 1:
            xx, yy = x.mean(), y.min()-16
        label(xx, yy, key[4:], 17, color, True, 'mm' if i == 1 else ('rm' if side < 0 else 'lm'))
        col, line = i % 4, i // 4
        left, top = 580 + col*244, 241 + line*353
        bottom = top+253
        d.rectangle((left, top+43, left+224, bottom), fill='white')
        label(left, top, key, 20, color, True)
        for step in (0, 2, 4):
            yy = bottom-step*35
            d.line((left, yy, left+224, yy), '#819395' if not step else '#e0e7e5', 2 if not step else 1)
            if col == 0:
                label(left-7, yy, str(step), 15, muted, anchor='rm')
        center = left+112
        px = center + 35*(pts[:, 0]-(pts[:, 0].min()+pts[:, 0].max())/2)
        scatter(px, bottom-35*gap, color)
        label(left, bottom+13, f"Min gap   {row['min_vertex_gap_m']:.3f} m", 18, ink, True)
    label(1312, 612, 'Reading the gaps', 20, bold=True)
    for j, s in enumerate(('Each dot is a mesh', 'vertex relative to the', 'surface below it.', '', 'Height zero marks', 'the terrain. Pivots', 'are omitted.', '', 'No stem is located.')):
        label(1312, 658+27*j, s, 17, red if j == 8 else muted, j == 8)
    label(44, 984, 'X and Z in metres. The S3 envelope extends into Q02. Heights describe the model only. No stem count or real tree height follows.', 18, muted)
    img.save(target)

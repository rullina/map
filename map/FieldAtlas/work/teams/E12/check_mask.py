"""Check the packed PNG independently of the Node image stub. Requires Pillow."""
from pathlib import Path
from base64 import b64decode
from gzip import decompress
from io import BytesIO
from json import loads
from sys import argv
from PIL import Image

out = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[3] / 'outputs/Tavda-Atlas'
info, data = loads((out/'models/tree.js').read_text(encoding='utf-8').split(' = ', 1)[1].rstrip(' ;\r\n'))
leaf, bark, wood = info['materials']
assert leaf['leaf'] and not (bark['leaf'] or wood['leaf'])
offset, length = info['images'][leaf['albedo']]
png = decompress(b64decode(data))[offset:offset+length]
image = Image.open(BytesIO(png)).convert('RGBA')
assert image.size == (2048, 2048)
colors = image.getcolors(2048**2)
assert {c[3] for n, c in colors} == {0, 255}
stems = {(81, 72, 38), (92, 87, 40), (134, 130, 61)}
assert {rgb[:3] for n, rgb in colors if rgb[3] and rgb[0]>=rgb[1]} == stems
linear = [((s/255+.055)/1.055)**2.4 if s>10 else s/3294.6 for s in range(256)]
green = brown = 0
for n, (r,g,b,a) in colors:
    if not a:
        continue
    contrast = (linear[g]-linear[r])/max(.0001,linear[g])
    if (r,g,b) in stems:
        assert contrast < 0
        brown += n
    else:
        assert contrast > .055
        green += n
assert green + brown == 875698
print(f'PASS: {green} green, {brown} protected brown, {2048**2-green-brown} transparent texels at native resolution')

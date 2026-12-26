"""Measure Q01 street grades and compare a northbound section to a pinned Copernicus DSM."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from shapely.geometry import LineString, box

here = Path(__file__).resolve().parent
docs = here.parents[1]/'docs/Q01'
source = json.loads((here/'source.json').read_text(encoding='utf8'))
grid = json.loads((here/'grid.json').read_text())
dem = np.asarray(Image.open(here/'height_Q01.png')).astype(float)*70/65535 + 44


def ground(x,z,terrain):
    i,j = (x-grid['min_x'])/grid['dx'], (z-grid['min_z'])/grid['dz']
    m,n = math.floor(i), math.floor(j)
    a,b,c,d = terrain[n+163:n+165,m+104:m+106].flat
    u,v = i-m,j-n
    return a+(b-a)*u+(c-a)*v+max(0,u+v-1)*(a+d-b-c)


def compare(tile,terr):
    if hashlib.sha256(terr.read_bytes()).hexdigest() != '7a16d7d97a5a1283d4c8b64280572edab25f9e6c89542f6fd2224e0903e0a946':
        raise ValueError('Use the pinned z12/2790/1232 Terrarium tile')
    with Image.open(terr) as im:
        r,g,b = np.asarray(im,dtype=float).transpose(2,0,1)
    heights = r*256+g+b/256-32768
    extended = np.floor((heights-44)*65535/70)*70/65535 + 44
    if not np.array_equal(extended[163:182,104:123],dem):
        raise ValueError('Reference terrain differs from the Q01 grid')
    if hashlib.sha256(tile.read_bytes()).hexdigest() != 'b09fa348085217e9b8c04465c5752cabfed0a3f4749538660c02329872740076':
        raise ValueError('Use the N58 E065 GLO-30 tile from T06_SOURCE_CHECK.md')
    with Image.open(tile) as im:
        raster = np.asarray(im, dtype=float)
    def surface(x,z):
        # Point grid. First pixel center is at 65 E, 59 N.
        i,j = (.274283+x/58918.784086)*2400,(.95658+z/111319.490793)*3600
        m,n = math.floor(i),math.floor(j)
        a,b,c,d = raster[n:n+2,m:m+2].flat
        u,v = i-m,j-n
        return (a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v

    roads = source['roadways']
    paths = {
        'Narodnaya': LineString(roads['93323493']['points'][3:]),
        'Rabochaya': LineString(roads['132737931']['points'][1:]),
        'North section': LineString([(-1220,-306),(-1220,-806)])
    }
    with (docs/'relief.csv').open('w',encoding='utf8',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['route','distance_m','x','z','grid_H_m','copernicus_DSM_m'])
        for name,path in paths.items():
            if name != 'North section':
                path = path.intersection(box(-1369,-506,-1069,-206))
                assert path.coords[0][1]>path.coords[-1][1] and abs(path.coords[-1][1]+506)<.001
            for d in [*range(0,math.ceil(path.length),5),path.length]:
                p = path.interpolate(d)
                model = round(ground(p.x,p.y,extended),3)
                writer.writerow([name,round(d,3),round(p.x,3),round(p.y,3),model,round(surface(p.x,p.y),3)])


if __name__ == '__main__':
    compare(Path(sys.argv[1]),Path(sys.argv[2]))

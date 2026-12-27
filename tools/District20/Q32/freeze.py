"""Reduce the public map response and shared Terrarium tile to replayable Q32 inputs."""
from pathlib import Path
import hashlib
import json
import sys
import xml.etree.ElementTree as ET

import numpy as np
import shapely as s
from PIL import Image

HERE = Path(__file__).resolve().parent
CELL = s.box(-469,94,-169,394)
URL = "https://api.openstreetmap.org/api/0.6/map?bbox=65.2655,58.0394,65.2723,58.0431"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(root, osm, terr):
    if sha(osm) != "a11ac8a92a31a214c217ac5a292cacc988ab3f2c7894742aa70a6309f83fa3fa":
        raise ValueError("Changed OSM snapshot")
    if sha(terr) != "7a16d7d97a5a1283d4c8b64280572edab25f9e6c89542f6fd2224e0903e0a946":
        raise ValueError("Changed DEM")
    base = root/"tools/Q01"
    r,g,b = np.asarray(Image.open(terr),dtype=float)[:,:,:3].transpose(2,0,1)
    codes = np.floor((r*256+g+b/256-32768-44)*65535/70).astype(int)
    if not np.array_equal(codes[163:182,104:123],np.asarray(Image.open(base/"height_Q01.png"))):
        raise ValueError("Different Q01 samples")
    grid = json.loads((base/"grid.json").read_bytes())
    grid.update(col0=45,row0=30,codes=codes[193:210,149:166].tolist())
    tree = ET.parse(osm)
    nodes = {n.get("id"): [(float(n.get("lon"))-65.274283)*58918.784086,
                           (58.04342-float(n.get("lat")))*111319.490793] for n in tree.findall("node")}
    roads, buildings, markers = {}, {}, {}
    for way in tree.findall("way"):
        tags = {t.get("k"):t.get("v") for t in way.findall("tag")}
        refs = [nd.get("ref") for nd in way.findall("nd")]
        points = [nodes[n] for n in refs]
        wid = way.get("id")
        if len(points)<2:
            continue
        if "highway" in tags and tags.get("area")!="yes":
            roads[wid] = dict(version=way.get("version"),edited=way.get("timestamp"),
                              highway=tags["highway"],surface=tags.get("surface","unknown"),
                              oneway=tags.get("oneway"),width=tags.get("width"),nodes=refs,points=points)
        if "building" in tags and refs[0]==refs[-1] and s.Polygon(points).distance(CELL)<=15:
            buildings[wid] = points
    for n in tree.findall("node"):
        tags = {t.get("k"):t.get("v") for t in n.findall("tag") if t.get("k") in
                ("highway","crossing","barrier","access","kerb","ford","traffic_calming")}
        loc = nodes[n.get("id")]
        if tags and s.Point(loc).distance(CELL)<=10:
            markers[n.get("id")] = dict(point=loc,tags=tags)
    return dict(osm_url=URL,credit="\u00a9 OpenStreetMap contributors, ODbL 1.0, retrieved 2026-12-27",
                osm_sha256=sha(osm),terr_sha256=sha(terr),q01_check_nodes=361,
                grid=grid,roads=roads,building_exclusions=buildings,markers=markers)


if __name__=="__main__":
    source = freeze(*map(Path,sys.argv[1:]))
    (HERE/"inputs.json").write_bytes((json.dumps(source,indent=1)+"\n").encode())
    for way,r in source["roads"].items():
        print(way,r["highway"],r["width"],round(s.LineString(r["points"]).distance(CELL),2))
    print(len(source["building_exclusions"]),source["markers"])

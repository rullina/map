"""Produce the integration review queue. Individual worker studies stay in their own cells."""
import argparse,csv,io,json
from pathlib import Path
from Q01 import yards

base=Path(__file__).resolve().parents[1]
q1=base/'docs/Q01'
q2=base/'docs/Q02'
source=list(csv.DictReader((q1/'properties.csv').read_text(encoding='utf8').splitlines()))
row=json.loads((q2/'yards.json').read_bytes())
plots={str(i) for i,*_ in yards.records}
assert {r['osm_way'] for r in source if r['cell']=='Q02'}==set(row)
assert plots<={r['osm_way'] for r in source if r['cell']=='Q01'}
assert len(source)==len({r['osm_way'] for r in source})==198
assert len(plots)==10 and len(row)==18 and plots.isdisjoint(row)
assert {'274846200','274846201','274846205'}<=set(row)
assert len({json.dumps(info['features']) for info in row.values()})==len(row)
east_file=base/'docs/Q04/east-sites.csv'
east={r['way']:r for r in csv.DictReader(east_file.read_text(encoding='utf8').splitlines())}
assert {r['osm_way'] for r in source if r['cell']=='Q04'}==set(east)
assert sum(r['placement']=='active' for r in east.values())==56
output=io.StringIO()
writer=csv.writer(output,lineterminator='\n')
writer.writerow(['cell','feature','house_review','yard_review','garden_review','evidence','owner_accepted'])
for record in source:
    key=record['osm_way']
    house=record['unity_stage']
    yard=garden='awaiting district review'
    evidence=record['source']
    if key in row:
        r=row[key]
        assert all(r[field] for field in ('house','yard','vegetable_garden','station','features'))
        house=r['house']
        yard=r['yard']
        garden=r['vegetable_garden']
        evidence='../Q02/yards.json#'+key
    elif key in east:
        r=east[key]
        assert all(r[field] for field in ('house','yard','vegetable_garden','reference'))
        house=('Edge hold. ' if r['placement']=='hold' else 'Yard only. ' if r['house_state']=='withheld' else '')+r['house']
        yard=r['yard']
        garden=r['vegetable_garden']
        evidence='../Q04/east-sites.csv#'+key
    elif key in plots:
        yard='Satellite study, boundaries open'
        garden='Soil use unknown' if any(str(i)==key and kind in ('earth','loam') for i,_,kind,*_ in yards.records) else 'Obscured, rows unresolved'
        evidence='YARDS.md / '+next(name.split('_')[0] for i,name,*_ in yards.records if str(i)==key)
    if key=='274469332':house='Open plot study'
    if key=='274846165':house='L-shaped roof study, walls open'
    if key=='291268462':house='School study'
    writer.writerow([record['cell'],key,house,yard,garden,evidence,record['owner_accepted']])
path=q1/'yard-review.csv'
parser=argparse.ArgumentParser()
parser.add_argument('--write',action='store_true')
if parser.parse_args().write:path.write_bytes(output.getvalue().encode())
if path.read_text(encoding='utf8')!=output.getvalue():raise SystemExit('Run tools/yard_register.py --write')
print('198 unique sites. 84 outdoor studies, six further Q04 holds. Visual acceptance remains independent.')

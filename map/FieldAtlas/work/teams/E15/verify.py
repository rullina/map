from extract import *
import re
page=Path("index.html").read_text(encoding="utf-8")
actual=json.loads(re.search(r"const surfaces = (.*);",page)[1])
assert actual=={n:p for n,p in polys.items() if n!="terrain_grass"}
a,b=[json.loads(re.search(rf"\b{k}=(\[[^\]]+\])",page)[1]) for k in ("A","B")]
assert tuple(a)==A and tuple(b)==B
for i,j,pos in [(15,16,A),(16,35,B)]:
    headings=[]
    for src,dst in [(i,j),(j,i)]:
        with (s/f'docs/Q{src}/seams.csv').open(encoding="utf-8-sig") as f:
            row,=[r for r in csv.reader(f) if r[1]==f'Q{dst}' and r[2]=='132401373']
        assert tuple(map(float,row[4:6]))==pos
        assert float(row[11])==1.7
        headings.append(float(row[10]))
    assert abs(abs(headings[0]-headings[1])-180)<1e-6
    assert abs(math.degrees(math.atan2(u,-v))-headings[0])<1e-6
    print(i,j,pos,"opposing exits and 1.7 m width match")
for t,owner in [(-.1,15),(.1,16),(L/2,16),(L-.1,16),(L+.1,35)]:
    assert ground(point(t))==(owner,{'sidewalk_grey'})
print("Five sidewalk probes and exact HTML mesh comparison passed.")

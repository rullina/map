"""Prepare a disposable Editor project already populated with the base project."""
from terrain import *
import shutil,sys
dst=Path(sys.argv[1]).resolve()
assert dst!=root and root not in dst.parents and (dst/'ProjectSettings/ProjectVersion.txt').read_text().startswith('m_EditorVersion: 6000.3.30f1')
ed=dst/'Assets/Editor'
ed.mkdir(exist_ok=True)
shutil.copy(here/'Probe.cs.txt',ed/'Q06Probe.cs')
for p in out.glob('q06_*'):shutil.copy(p,dst/'Assets/StreamingAssets/quarters'/p.name)
q1=json.loads((out/'q01_override.json').read_text(encoding='utf8'))
with (dst/'q01origins.csv').open('w') as f:
    for b in q1['modules']:
        if b['cache'] in ['q01_ground.bytes','q01_roads_seams_nw.bytes']:
            print(Path(b['cache']).stem,*b['origin_world'],sep=',',file=f)
with (dst/'probe.csv').open('w') as f:
    for name in streets:
        l=route(name)
        for d in np.arange(.1,l.length-.05,.25):
            p=l.interpolate(d).coords[0]
            print(p[0],H(p),p[1],1,sep=',',file=f)
    for d in np.arange(.1,13.3,.2):
        p=lines[151499959].interpolate(d).coords[0]
        print(p[0],H(p),p[1],1,sep=',',file=f)
    for row in list(csv.reader((docs/'seams.csv').open()))[1:]:
        if row[0]!='S':continue
        a=math.radians(float(row[10]))
        for direction in [1,-1]:
            for d in np.arange(-9.95,10,.1):
                p=(float(row[4])+direction*d*math.sin(a),-506-direction*d*math.cos(a))
                print(p[0],H(p),p[1],0,sep=',',file=f)
with (dst/'move.csv').open('w') as f:
    def paths(l,start,end):
        for direction in [1,-1]:
            distances=np.linspace(start,end,math.ceil((end-start)*10)+1)[::direction]
            for j,d in enumerate(distances):
                p=l.interpolate(d).coords[0]
                print(p[0],H(p),p[1],int(j==0),sep=',',file=f)
    for row in list(csv.reader((docs/'seams.csv').open()))[1:]:
        if row[0]!='S':continue
        l=lines[int(row[2])]
        d=l.project(Point(float(row[4]),-506))
        paths(l,d-10,d+10)
    for name in streets:
        l=route(name)
        paths(l,.6,l.length-.6)
    paths(lines[151499959],0,lines[151499959].length)

"""Regenerate the offline Atlas and GitHub views. Python 3.10+, standard library only."""
from pathlib import Path
from datetime import date
import json,io,csv,sys,re,argparse,base64
root=Path(__file__).resolve().parents[1]
opt=argparse.ArgumentParser(description=__doc__)
opt.add_argument('--check',action='store_true',help='Fail on stale views without changing files')
opt.add_argument('--extract',type=Path,help='Dump map data, app code, template and WebP views for editing')
opt.add_argument('--from-dir',type=Path,help='Use a previously extracted and edited template')
args=opt.parse_args()
def need(ok,reason):
    if not ok: raise SystemExit(str(reason))
def take(p): return p.read_text(encoding='utf8')
def put(p,s): p.write_bytes(s.encode('utf8'))
def raw(p):
    s=take(p)
    json.loads(s)
    return s.replace('<',r'\u003c')
def replace(s,name,value=None):
    key='<script id="'+name+'" type="application/json">'
    need(s.count(key)==1,name)
    l=s.index(key)+len(key)
    r=s.index('</script>',l)
    return s[l:r] if value is None else s[:l]+value+s[r:]
page=root/'index.html'
html=take(page)
pics=json.loads(replace(html,'assets'))
views={'bird','park','eye','top','sport','cut','second','inside','hall'}
need(views<=pics.keys(),'Gallery incomplete')
if args.extract:
    d=args.extract
    d.mkdir(exist_ok=False,parents=True)
    put(d/'data.json',replace(html,'data'))
    for k,v in pics.items():
        need(k.isidentifier(),k)
        (d/(k+'.webp')).write_bytes(base64.b64decode(v.split(',')[1]))
    template=html
    for name in ('assets','data','seed','atlas'):
        template=replace(template,name,'{}')
    a=template.rindex('<script>')+8
    b=template.index('</script>',a)
    put(d/'app.js',template[a:b])
    put(d/'template.html',template[:a]+'@@APP@@'+template[b:])
    print('Extracted',d)
if args.from_dir:
    d=args.from_dir
    js=take(d/'app.js')
    need('</script' not in js.lower(),'Unsafe closing tag in app.js')
    html=take(d/'template.html').replace('@@APP@@',js)
    html=replace(html,'data',raw(d/'data.json'))
    for k in pics:
        b=(d/(k+'.webp')).read_bytes()
        need(b[:4]==b'RIFF' and b[8:12]==b'WEBP',k)
        pics[k]='data:image/webp;base64,'+base64.b64encode(b).decode()
    html=replace(html,'assets',json.dumps(pics))
# Keep the live dashboard editable outside the generated, offline HTML.
for name,marker in [('view.html','<!-- {} -->'),('app.js','/* {} */'),('style.css','/* {} */')]:
    start,end=[marker.format(tag+' '+name) for tag in ('BEGIN','END')]
    need(html.count(start)==html.count(end)==1,name)
    a,b=html.index(start)+len(start),html.index(end)
    html=html[:a]+'\n'+take(root/'map/live'/name)+html[b:]
for ident,file in [('atlas','atlas'),('seed','progress')]:
    html=replace(html,ident,raw(root/'map'/(file+'.json')))
atlas,seed,data=(json.loads(replace(html,k)) for k in ('atlas','seed','data'))
def csvdata(name):
    with (root/'docs/Q01'/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f))[1:]
for tbl in ('sectors','seams','junctions'):
    data[tbl]=csvdata(tbl)
manifest=json.loads(take(root/'Assets/StreamingAssets/quarters/q01_override.json'))
with (root/'tools/Q01/plants.csv').open(encoding='utf8',newline='') as stream:
    plants=list(csv.reader(stream))[1:]
need(sum(p[0]=='tree' for p in plants)==manifest['illustrative_trees'],'Tree count')
need(len({tuple(p[:3]) for p in plants})==len(plants),'Duplicate plant keys')
for kind,x,z,y,size in plants:
    need(kind in ('tree','bush') and -1369<=float(x)<-1069 and -506<=float(z)<-206 and float(size)>0,'Plant location')
data['plants']=plants
data['houses']=[[way,name,x,z] for way,sector,name,_,_,x,z,*rest in csvdata('buildings')
                if int(way) in manifest['house_ids']]
need(len(data['houses'])==len(set(manifest['house_ids']))==atlas['facts']['buildings'],'Q01 inventory')
html=replace(html,'data',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
checks=atlas['facts']
project_version=take(root/'ProjectSettings/ProjectVersion.txt').splitlines()[0].removeprefix('m_EditorVersion: ')
urp_version=json.loads(take(root/'Packages/manifest.json'))['dependencies']['com.unity.render-pipelines.universal']
need(checks['editorVersion']==project_version and checks['urpVersion']==urp_version,'Atlas Unity version differs from the project')
need(checks['seams']==len(data['seams']) and checks['axes']==len(csvdata('roads')),'Road metadata')
need(checks['borderSamples']==len(csvdata('border_heights')) and len(data['sectors'])==9,'Survey metadata')
need(sum(int(row[5]) for row in data['sectors'])==checks['buildings'],'Sector assignment')
need(all(data['grid'][k]==v for k,v in json.loads(take(root/'tools/Q01/grid.json')).items()),'DEM grid')
need(atlas['schema']=='tavda-atlas-v1' and seed['schema']=='tavda-q01-v1','Schema')
date.fromisoformat(atlas['date'])
g=atlas['grid']
need(g['cell']==300 and g['originQ01']==[-1219,-356] and g['axis']==['east','up','south'],'Changed grid')
buf=io.StringIO()
out=csv.writer(buf,lineterminator='\n')
out.writerow('id xmin zmin xmax zmax lat lon buildings streets'.split())
ids={}
for q,x,z,count,streets,names in data['cells']:
    need(re.fullmatch(r'Q[0-9]{2,}',q) and q not in ids and (x+1219)%300==0 and (z+356)%300==0,q)
    ids[q]=(x,z)
    out.writerow([q,x-150,z-150,x+150,z+150,round(g['origin'][0]-z/g['scale'][1],7),round(g['origin'][1]+x/g['scale'][0],7),count,' | '.join(streets)])
x0,z0,x1,z1=g['bounds']
need(set(ids.values())=={(x,z) for x in range(x0+150,x1,300) for z in range(z0+150,z1,300)} and len(set(ids.values()))==len(ids),'Holes or overlapping cells')
need(ids['Q01']==(-1219,-356) and ids['Q02']==(-1219,-56) and ids['Q08']==(-1519,-356),'Grid orientation')
need(all(q in ids for q in atlas['active']+seed['queue']) and len(set(seed['queue']))==len(seed['queue']),'Queue')
need(len(seed['tests'])==10 and all(len(row)==3 for row in seed['tests']),'Checklist')
for q,v in seed['items'].items():
    done=v['done']
    need(q in ids and len(done)==len(set(done)) and all(type(i)==int and 0<=i<len(seed['tests']) for i in done),q)
    need(isinstance(v['started'],bool) and isinstance(v['note'],str) and len(v['note'])<=5000,q)
need(atlas['facts']['editorTested'] or 9 not in seed['items']['Q01']['done'],'Unity proof required')
seen=set()
for key,n in [('events',6),('ideas',7),('tasks',7),('blocked',7)]:
    for row in atlas[key]:
        i=row[0]
        need(len(row)==n and re.fullmatch('[A-Z]+-[0-9]+',i) and i not in seen,i)
        seen.add(i)
        if key!='ideas': need(row[2 if key=='events' else 1] in ids,i)
        if key=='events':date.fromisoformat(row[1])
        if key=='tasks':need(row[3] in ('next','wip','after','done','future'),i)
        if key!='events':need(row[2] in ('P0','P1','P2','P3'),i)
        if key=='blocked': need(row[4].startswith('https://'),i)
        if key=='ideas':
            need(row[1] in ('Идеи','Хотелки','Ограничения','Референсы') and row[3] in ('Рассмотреть','Оставить','Отложить','Убрать'),i)
        if key in ('tasks','events') and not row[-1].startswith('https://'): need((root/row[-1]).is_file(),row[-1])
def ref(key):
    return key if key.startswith('https://') else '../'+key
def header(t):
    return f"# {t} · {atlas['version']}\n\n{atlas['date']} · [Map](../index.html) · [Workflow](WORKFLOW.md) · [Data](../map/atlas.json)\n\n"
state={'next':'Next','wip':'In progress','after':'Needs review','done':'Done','future':'Later'}
plan=header('Tavda Atlas')+f"Unity **{checks['editorVersion']}** · URP {checks['urpVersion']}\n\n## Active cells\n\n"
for q in atlas['active']:
    done=seed['items'][q]['done']
    plan+=f"### {q} · {len(done)} of {len(seed['tests'])}\n\n"
    for j,(t,common,detail) in enumerate(seed['tests']):
        plan+=f"- [{'x' if j in done else ' '}] **{t}**. {detail if q=='Q01' else common}\n"
plan+='\n## Plan\n\n'
for i,q,p,s,t,desc,r in atlas['tasks']:
    plan+=f"### {i} · {p} · {q} · {state[s]}\n\n**{t}**. {desc} [Source]({ref(r)})\n\n"
plan+='## Journal\n\n'
for i,d,q,t,desc,r in atlas['events']:
    plan+=f"### {i} · {q} · {d} · {t}\n\n{desc} [Materials]({ref(r)})\n\n"
idea_labels={"Идеи": "Ideas", "Хотелки": "Wishes", "Ограничения": "Constraints", "Референсы": "References", "Рассмотреть": "Consider", "Оставить": "Keep", "Отложить": "Defer", "Убрать": "Remove"}
ideas=header('Design')+'Owner decisions are separate from hypotheses and test results. P0 has the highest priority.\n'
for k in dict.fromkeys(row[1] for row in atlas['ideas']):
    ideas+=f'\n<a id="{k.lower()}"></a>\n\n## {idea_labels[k]}\n'
    for i,kind,p,s,t,desc,r in atlas['ideas']:
        if kind==k:
            source=f"[Source]({ref(r)})" if r.startswith(('docs/','https://')) else r
            ideas+=f"\n### {i} · {t}\n\n{p} · {idea_labels[s]} · {source}\n\n{desc}\n"
web=header('Pages to check locally')+'[Agent task](LOCAL_AGENT.md) · [Source log](Q01/SOURCES.md)\n\nNo entry below proves an image exists. Keep each ID until closure.\n'
for i,q,p,t,url,err,w in atlas['blocked']:
    need(i in atlas['attempts'],i)
    attempted=atlas['attempts'][i]
    date.fromisoformat(attempted)
    web+=f"\n### {i} · {q} · {p} · [{t}]({url})\n\n{attempted} · {err}\n\n{w}\n"
for name,s in [('index.html',html),('map/cells.csv',buf.getvalue()),('docs/ATLAS.md',plan),('docs/IDEAS.md',ideas),('docs/WEB_BACKLOG.md',web)]:
    file=root/name
    if args.check: need(file.exists() and take(file)==s,'Stale '+name+' — run python map/build.py')
    else: put(file,s)
print('OK',atlas['version'],len(ids),'cells,',len(pics),'images,',len(seen),'records')

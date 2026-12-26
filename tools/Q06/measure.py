"""Compare unrounded OSM, published cuts, imagery checks and three profiles."""
from terrain import *
from shapely.ops import unary_union

# Pixel centres estimated in the specified north-up WV03 export. No image redistribution.
checks=[
 ('9 January x Rabochaya',132737931,(-1246.39,-669.07),443,541),
 ('Zebra midpoint',135291612,(-1243.46,-678.47),447,518),
 ('Kalinina passage x Rabochaya',128971244,(-1275.51,-570.3),350,838),
 ('Kalinina passage x Narodnaya',128971244,(-1129.47,-525.45),779,954),
 ('9 January x Narodnaya',93323493,(-1098.68,-627.21),869,666),
 ('9 January x garage access',129286275,(-1136.11,-638.16),787,640),
 ('9 January x courtyard access',205086717,(-1196.38,-654.78),586,583)]
def merc(lat):return math.asinh(math.tan(math.radians(lat)))
rows=[]
for name,i,p,u,v in checks:
    assert lines[i].distance(Point(p))<1e-6
    lat=math.degrees(math.atan(math.sinh(merc(58.0511)+(merc(58.0475)-merc(58.0511))*(v+.5)/1163)))
    lon=65.2505+.0062*(u+.5)/1060
    d=np.array([(lon-65.274283)*58918.784086,(58.04342-lat)*111319.490793])-p
    rows.append([sector(p),name,i,*p,u,v,*np.round(d,3),round(np.linalg.norm(d),3)])
write('control.csv','sector,feature,osm,X,Z,u,v,image_minus_X,image_minus_Z,distance',rows)
raw=[]
for r in list(csv.reader((docs/'seams.csv').open(encoding='utf8')))[1:]:
    side,i=r[0],int(r[2]);p=Point(float(r[4]),float(r[5]))
    q=min(get_parts(LineString(ways[i]['raw']).intersection(edges[side])),key=p.distance)
    raw.append([side,i,*np.round(q.coords[0],8),round((q.x-p.x)*1000,4),round((q.y-p.y)*1000,4),round((H(q.coords[0])-H(p.coords[0]))*1000,5)])
write('raw_exits.csv','side,way,raw_X,raw_Z,raw_minus_preview_X_mm,raw_minus_preview_Z_mm,dY_mm',raw)
allfacets=list(native())
rows=[]
for j in range(3):
    for i in range(3):
        x,z=-1369+i*100,-806+j*100
        b=box(x,z,x+100,z+100)
        h=[44+H(p) for t in allfacets for r in get_parts(t.intersection(b)) if r.area>0 for p in r.exterior.coords]
        rows.append([sector((x+50,z+50)),round(min(h),3),round(max(h),3),sum(r.intersection(b).area>0 for r in houses.values()),round(sum(l.intersection(b).length for l in lines.values()),2)])
write('sectors.csv','sector,low_H,high_H,footprints_touching,centerline_m',rows)
rows=[]
for i,l in lines.items():
    if not l.intersects(Q):continue
    for j,g in enumerate(get_parts(l.intersection(Q))):
        for w in [10,25,50]:
            if g.length<w:continue
            offsets=np.unique(np.r_[np.arange(0,g.length-w,1),g.length-w])
            points=lambda d:g.interpolate(d).coords[0]
            def delta(d,f=H):return f(points(d+w))-f(points(d))
            for source,f in [('preview',H),('Cop',cop),('GED',ged)]:
                d=max(offsets,key=lambda z:abs(delta(z,f)))
                rows.append([i,ways[i]['kind'],j,source,w,*np.round([d,*points(d),*points(d+w),100*delta(d,f)/w,delta(d),delta(d,cop),delta(d,ged)],5)])
write('all_ways.csv','way,kind,part,peak_source,run,along_way,X0,Z0,X1,Z1,peak_pct,preview_dH,Cop_dH,GED_dH',rows)
for w in [10,25,50]:
    print(max((r for r in rows if r[3]=='preview' and r[4]==w),key=lambda r:abs(r[-4])))
# Raw bilinear DSM and GEDTM versus the preview, never vertically registered.
rows=[]
for s,l in edges.items():
    for d in range(301):
        p=l.interpolate(d).coords[0]
        rows.append([s,d,*p,*np.round([H(p),cop(p),ged(p),cop(p)-H(p),ged(p)-H(p)],6)])
write('edge_sources.csv','edge,station,X,Z,Y,Cop_minus44,GED_minus44,Cop_delta,GED_delta',rows)

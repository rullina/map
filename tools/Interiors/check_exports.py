"""Verify the Blender GLB scenes against Unity room positions, counts and handedness."""
import json,math,struct,sys
from pathlib import Path
from build import TARGET,check

def verify(folder):
    views=json.loads(TARGET.read_text(encoding='utf8'))['views']
    meshes=0
    for view in views:
        name=view['id']
        raw=(folder/(name+'.glb')).read_bytes()
        magic,version,n,size,kind=struct.unpack_from('<4sIII4s',raw)
        check((magic,version,n,kind)==(b'glTF',2,len(raw),b'JSON'),name)
        data=json.loads(raw[20:20+size])
        check(not data.get('images') and len(data['scenes'])==1,name)
        check(all('uri' not in buf for buf in data['buffers']),name)
        camera,=data['cameras']
        check(abs(math.degrees(camera['perspective']['yfov'])-view['fov'])<.001,name)
        eye,=[o for o in data['nodes'] if 'camera' in o]
        e=view['eye']
        check(math.dist(eye.get('translation',[0,0,0]),[e['x'],e['y'],-e['z']])<.0001,name)
        h,t=map(lambda deg: -math.radians(deg)/2,(view['yaw'],view['pitch']))
        expected=[math.cos(h)*math.sin(t),math.sin(h)*math.cos(t),-math.sin(h)*math.sin(t),math.cos(h)*math.cos(t)]
        q=eye.get('rotation',[0,0,0,1])
        check(abs(abs(sum(a*b for a,b in zip(q,expected)))-1)<.000001,(name,'camera orientation'))
        nodes=[a for a in data['nodes'] if 'mesh' in a]
        check(len(nodes)==len(view['parts']),name)
        seen=set()
        for obj in nodes:
            order=int(obj['name'].split(' ')[0])-1
            check(order not in seen and order>=0,name)
            seen.add(order)
            p=view['parts'][order]
            actual=obj.get('translation',[0,0,0])
            c=p['center']
            check(math.dist(actual,[c['x'],c['y'],-c['z']])<.0001,(name,order,actual,c))
            q=obj.get('rotation',[0,0,0,1])
            theta=math.radians(-p['yaw'])/2
            check(abs(abs(q[1]*math.sin(theta)+q[3]*math.cos(theta))-1)<.0001,(name,order,q))
            for prim in data['meshes'][obj['mesh']]['primitives']:
                check('material' in prim and 'NORMAL' in prim['attributes'],(name,order))
                if p['finish']=='clear':
                    mat=data['materials'][prim['material']]
                    check(mat.get('alphaMode')=='BLEND' and mat['pbrMetallicRoughness']['baseColorFactor'][3]<.2,(name,order,'glass'))
                pos=data['accessors'][prim['attributes']['POSITION']]
                for axis,k in enumerate('xyz'):
                    check(abs(pos['max'][axis]-pos['min'][axis]-p['size'][k])<.001,(name,order,k))
            meshes+=1
    print(f'{len(views)} self-contained GLBs, {meshes} components. Positions, yaw, bounds, normals, material references, clear panes, camera poses and vertical fields of view checked.')

if __name__=='__main__':
    verify(Path(sys.argv[1]))

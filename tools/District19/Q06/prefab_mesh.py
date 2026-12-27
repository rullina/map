"""Read Unity YAML position and index streams in the pinned Q06 prefab format."""
from pathlib import Path
import numpy as np


def prefab(site,base,fid,pins):
    assert site['yaw']==0
    root = base/'Assets/Q06Review'
    folder = root/Path(site['resource']).name
    pf = (root/'Resources'/site['resource']).with_suffix('.prefab')
    text = pf.read_text()
    pins.append(pf)
    files = sorted(folder.glob('*.asset'))
    assert text.count('m_Mesh:')==len(files)>0
    if site['id']==fid:
        assert text.count('MeshCollider:')==2 and text.count('m_IsActive: 0')==1
        assert text.split('m_Name: Optional')[1].split('m_IsActive: ')[1][0]=='0'

    def fields(field):
        return [l.strip().split(': ',1)[1] for l in text.splitlines() if l.strip().startswith(field+': ')]
    assert set(fields('m_LocalScale'))=={'{x: 1, y: 1, z: 1}'}
    assert set(fields('m_LocalRotation'))=={'{x: 0, y: 0, z: 0, w: 1}'}
    pose, = [p for p in fields('m_LocalPosition') if p!='{x: 0, y: 0, z: 0}']
    pos = np.array([float(v.split(': ')[1]) for v in pose[1:-1].split(', ')])
    assert np.linalg.norm(pos-site['position'])<.001
    assets = {}
    for f in files:
        meta = Path(str(f)+'.meta')
        guid = meta.read_text().split('guid: ')[1].splitlines()[0]
        assert 'm_Mesh: {fileID: 4300000, guid: '+guid in text
        pins.extend([f,meta])
        data = f.read_text()
        def value(k):
            return data.partition(k+': ')[2].partition('\n')[0]
        assert all(line.startswith('0\n') for line in data.split('baseVertex: ')[1:])
        fmt = ['<u2','<u4'][int(value('m_IndexFormat'))]
        idx = np.frombuffer(bytes.fromhex(value('m_IndexBuffer')),fmt)
        assert len(idx)==sum(int(line.partition('\n')[0]) for line in data.split('indexCount: ')[1:])
        verts = np.frombuffer(bytes.fromhex(value('_typelessdata')),'<f4').reshape(int(value('m_VertexCount')),-1)
        assert verts.shape[1] in (3,12) and idx.max()<len(verts)
        assets[f.stem[len(folder.name)+1:]] = verts[idx.reshape(-1,3),:3]+pos
    return assets

"""Export opt-in review models into a separate Atlas catalog, never into live Unity caches."""
import argparse
import json
import tempfile
import sys
from pathlib import Path

import pack


def build(project, handoffs, dest):
    sys.path.insert(0,str(project/'tools/District15'))
    from common import sha, read
    import geometry
    catalog={}
    original=geometry.TARGET
    (dest/'models').mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        geometry.TARGET=Path(tmp)
        try:
            for key in ['K53','K61','K63','K65','K67']:
                folder=handoffs/key
                manifest=folder/'placement.json'
                assert sha(manifest) in (folder/'READY.txt').read_text('utf-8-sig'),key
                data=read(manifest)
                item,=data['objects']
                assert item['status']=='review' and item['yaw']==0 and item['replace']==[item['feature']]
                assert item['id']==key+'-'+item['feature']
                src=folder/item['glb']
                mesh=geometry.bake(src,item['id'],'building')
                assert mesh['degenerate']==0 and mesh['opposed']==0 and mesh['source']==sha(src)
                for m in mesh['materials']:
                    m['leaf']=bool(m['cutoff'] and m['both'] and m['albedo'])
                pack.PARCELS[key]=item['id']
                meta=dict(sourceId=item['id'],title=item['address'],cell=data['cell'],epoch=item['epoch'],
                          xyz=item['world_xyz'],kind='draft',glbSha256=sha(src),placementSha256=sha(manifest))
                file=pack.payload(geometry.TARGET,key,mesh,item,meta)
                (dest/'models'/(key+'.js')).write_bytes(file)
                print(key,meta['triangles'],meta['textures'],len(file),flush=True)
                catalog[key]=meta
        finally:
            geometry.TARGET=original
    (dest/'drafts.js').write_text('Object.assign(window.TAVDA_MODELS,'+pack.compact(catalog)+');\n',encoding='utf8')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--project',type=Path,default=Path('D:/Unity/Projects/Tavda-Stitch'))
    cli.add_argument('--handoffs',type=Path,default=Path('D:/Unity/Projects/Tavda-Map/Model16'))
    cli.add_argument('--out',type=Path,default=Path(__file__).parent/'dist')
    args=cli.parse_args()
    build(args.project.resolve(),args.handoffs.resolve(),args.out.resolve())

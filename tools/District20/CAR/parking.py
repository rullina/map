"""HQ integration. Rebuild six visual buffers beside the original solid TVD1 files."""
from hashlib import sha256
from pathlib import Path
import sys

TOOLS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(TOOLS), str(TOOLS/'District15')]
from common import ROOT, read, save, sha
from geometry import TARGET, bake
from District20.CAR.body import build_body, PROFILES

PLACEMENT = 'docs/District15/Sources/V01/placement.json'
PIN = 'de170ff20d6fe424466e6e0f7ea5c60e83e407244908ac0070390c0242761c54'
LEGACY = {
    'V01-01': '2779a7343870e6f0c1c82221e7c97d7320e8e82c7e59118449f69e5434907afa',
    'V01-02': '65bba62651907b6cca7ba3dc7a036213449f1664bccfa3ec1df87bba8704867c',
    'V01-03': 'be67860f370407e288ff027c4a0fc60317054317b201cc651e75916b934e68cc',
    'V01-04': '4f536b0ba51bcb6cb902f6d41647cd7c4cf122311203c4fd8f9f4fd725e900dc',
    'V01-05': '2a67b56f0ce5d39ed2107941c21763be9ddf8c373d2b432102b8be36b6792c64',
    'V01-06': '6a3304e842ad3411cd1d032889fc874bc8e760caf4de2ec0176ece04b8401a1c',
    'V01-07': '86e76133286f4c87ba87cae862eb6aec36978b769482fb0858fa013ae355f09c'
}


def text_sha(path):
    return sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def inputs(objects, root=ROOT, details=TARGET):
    path = root/PLACEMENT
    if text_sha(path) != PIN:
        raise ValueError('Review S24 register')
    rows = read(path)['objects']
    studies = [o for o in objects if o['owner'] == 'V01']
    by_key = {o['key']: o for o in studies}
    if len(studies) != 7 or set(by_key) != set(LEGACY):
        raise ValueError('Review V01 inventory')
    selected = []
    for rec in rows:
        key = rec['id']
        study = by_key[key]
        legacy = study.get('collision', study['mesh'])
        mode = 'parking' if key in PROFILES else 'edge'
        if not (study['mode'] == mode and study['kind'] == 'car' and study['solid'] is True
                and not study['parent'] and study['epoch'] == rec['capture'] == '2024-09-20'
                and study['origin'] == rec['unity_xyz'] and study['yaw'] == rec['unity_yaw_deg']
                and rec['scale'] == [1, 1, 1] and rec['front'] is None
                and legacy['file'] == key+'.bytes' and not legacy.get('lower')
                and sha(details/legacy['file']) == legacy['sha256'] == LEGACY[key]):
            raise ValueError('Review placement or collision '+key)
        if 'collision' in study and (mode != 'parking' or study['mesh']['file'] != key+'-visual.bytes'):
            raise ValueError('Unexpected existing override '+key)
        if mode == 'parking':
            selected.append((rec, study, legacy))
    if len(selected) != 6:
        raise ValueError('Six parking studies required')
    return selected


def install(objects):
    from District20.WHEEL import wheels
    body = Path(__file__).with_name('body.py')
    source = sha256((PIN+text_sha(body)+text_sha(Path(wheels.__file__))).encode('ascii')).hexdigest()
    for rec, study, legacy in inputs(objects):
        parts = [*build_body(rec), *wheels.build_wheels(rec)]
        visual = bake(body, rec['id']+'-visual', 'car', items=parts)
        if visual['opposed'] or visual['degenerate']:
            raise ValueError('Invalid parking geometry '+rec['id'])
        visual['source'] = source
        study.update(mesh=visual, collision=legacy)


if __name__ == '__main__':
    path = TARGET/'index.json'
    data = read(path)
    install(data['objects'])
    save(path, data)

"""Return a P33-only Q01M variant. Keep the original for restoration and compose masks before filtering."""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def filtered(path, selection, load_part):
    """Filter the pinned original once. Call District15 probe.write_part(output, *result) in staging."""
    if hashlib.sha256(path.read_bytes()).hexdigest() != selection['sha256']:
        raise ValueError(f'{path.name} changed or already filtered')
    vertices, groups = load_part(path)
    spans = {}
    for item in selection['ranges']:
        spans.setdefault(item['material'], []).append((item['first'], item['stop']))
    result = []
    for name, color, faces in groups:
        keep = [True]*len(faces)
        for first, stop in spans.pop(name, ()):
            if not 0 <= first < stop <= len(faces) or not all(keep[first:stop]):
                raise ValueError(f'Invalid or repeated interval {name} [{first},{stop})')
            keep[first:stop] = [False]*(stop-first)
        if not any(keep):
            raise ValueError(f'Unexpected empty submesh {name}')
        result.append((name, color, faces[keep]))
    if spans:
        raise ValueError(f'Unknown materials {list(spans)}')
    return vertices, result


def test(repo, pack, scratch):
    import tempfile
    from copy import deepcopy
    sys.path.insert(0, str(repo/'tools/District15'))
    from common import read, sha, QUARTERS, STREAM, cache
    from probe import load_part, write_part
    if not __debug__ or repo.resolve() != STREAM.parents[1]:
        raise ValueError('Enable assertions and use the requested checkout')
    pins = read(Path(__file__).with_name('findings.json'))['inputs_sha256']
    assert sha(pack/'suppression.json') == pins['P33/suppression.json']
    own = read(pack/'suppression.json')['selection']
    report = {}
    for peer in ['P31A', 'Q01P']:
        source = pack.parent/peer/'suppression.json'
        report[peer+'_control_sha256'] = sha(source)
        controls = read(source)['selection']
        for name, selection in own.items():
            assert controls[name]['sha256'] == selection['sha256']
            for a in selection['ranges']:
                for b in controls[name]['ranges']:
                    assert a['material'] != b['material'] or a['stop'] <= b['first'] or b['stop'] <= a['first']
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        for name, selection in own.items():
            folder = STREAM/'Details' if name.startswith('plants-') else QUARTERS
            raw = folder/name
            path = Path(tmp)/name
            v, g = filtered(raw, selection, load_part)
            write_part(path, v, g)
            nv, nt = cache(path)
            check_v, check_g = load_part(path)
            assert len(v) == nv and v.tobytes() == check_v.tobytes()
            assert len(g) == len(check_g)
            for a, b in zip(g, check_g):
                assert a[:2] == b[:2] and a[2].tobytes() == b[2].tobytes()
            removed = cache(raw)[1]-nt
            assert removed == {'q01_g3_ne_row.bytes':244, 'q01_static_details.bytes':96}.get(name, 242)
            review = deepcopy(selection)
            review['ranges'].append(review['ranges'][0])
            for source, spec in [(path, selection), (raw, review)]:
                try:
                    filtered(source, spec, load_part)
                except ValueError:
                    continue
                raise AssertionError('Accepted double filtering')
            report[name] = dict(vertices=nv, triangles=nt, removed=removed, sha256=sha(path))
            write_part(path, *load_part(raw))
            assert sha(path) == sha(raw) == selection['sha256']
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ['repo', 'pack', 'scratch']:
        parser.add_argument(arg, type=Path)
    result = test(**vars(parser.parse_args()))
    pin = Path(__file__).with_name('variants.json')
    if pin.exists():
        assert result == json.loads(pin.read_bytes())
    print(json.dumps(result, indent=2))

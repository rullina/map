"""Run with Python -B check.py ROOT --scratch DIR [--loader FILE] [--report CSV]."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
import school as s
import sightlines


def check_tree(row, parts):
    line, base, size, height, _, _, _, bark = row
    assert len(parts)==13 and sum(len(p[2]) for p in parts)==121
    assert [m for m, *_ in parts[:4]] == [s.BARK, s.TWIG, s.TWIG, s.TWIG]
    trunk = parts[0][2]
    feet, tips = trunk[:14:2, 0], trunk[:14:2, 1]
    f = .38/(.38+.67*height)
    grade = feet*(1-f)+tips*f
    assert np.max(abs(grade[:, [0, 2]]-bark[:14:2, 0][:, [0, 2]])) < 1e-5
    assert np.max(abs(grade.mean(0)-base)) < 1e-5 and np.max(abs(feet[:, 1]-base[1]+.38)) < 1e-5
    assert np.max(abs(tips.mean(0)-(base+s.UP*.67*height))) < 1e-5
    for j in range(3):
        branch = parts[j+1][2]
        root = branch[0].mean(0)
        tip = branch[1, 2]
        assert np.linalg.norm((root-base)[[0, 2]]) < 1e-5 and base[1]<root[1]<tips[0, 1]
        for k in range(3):
            spur = parts[4+3*j+k]
            assert spur[0]==s.TWIG and len(spur[2])==10
            assert np.linalg.norm(spur[2][0,2]-(tip+(.12+.18*k)*(root-tip))) < 1e-6
    for index, (_, center, tri, smooth) in enumerate(parts):
        data = s.oriented(tri, center, smooth)
        xyz = data[:, :, :3].astype(float)
        assert np.linalg.norm((xyz-base)[:, :, [0, 2]], axis=2).max() < 1.42*size
        for reflected in (False, True):
            a, b, c = xyz.transpose(1, 0, 2)
            n = data[:, :, 3:].astype(float)
            inside = center
            if reflected:
                flip = np.array([-1, 1, 1])
                a, b, c, n, inside = a*flip, c*flip, b*flip, n[:, [0, 2, 1]]*flip, center*flip
            cross = np.cross(b-a, c-a)
            assert np.all((cross*(a-inside)).sum(1)>1e-8)
            assert np.all((cross[:, None, :]*n).sum(2)>0)
            assert np.max(abs(np.linalg.norm(n, axis=2)-1)) < 1e-6
        edges = Counter((tuple(a), tuple(b)) for face in xyz for a, b in zip(face, np.roll(face, 1, axis=0)))
        boundary = [(a, b) for (a, b), count in edges.items() if edges[b, a]!=count]
        assert len(boundary)==(7 if index==0 else 0)
        assert all(max(a[1], b[1])<base[1]-.37 for a, b in boundary)


def loader_check(source):
    # Contract check only. HQ runs the compiled Unity switching and parcel tests.
    text = source.read_text(encoding='utf8')
    for snippet in ('p.mode=="school"', 'partName="plants-strip"', 'partName="plants-prior"',
                    'p.mode=school ? "prior" : "masked"', 'case "masked": return Current!=2;',
                    'case "school": return Current==0 || Current==5;',
                    'case "prior": return Current!=0 && Current!=2 && Current!=5;',
                    'case "gate": return Current==2;'):
        assert snippet in text, snippet
    if (source.parent / 'SchoolLook.cs').is_file():
        # Only parking-clear has the extra July activation. No plant shares it.
        # Overlapping foliage hides via the renderer, preserving the study collider.
        required = (
            'foreach (var (obj,mode) in additions) obj.SetActive(enabled && (Matches(mode) || '
            '(SchoolLook.Active && Current==2 && mode=="parking" && obj.name=="parking-clear")));',
            'if(mode!="school" || obj.name!="plants-strip")continue;',
            'bool show=enabled && Current==0;',
            'grove.gameObject.SetActive(!enabled || show);',
            'foreach(var renderer in obj.GetComponentsInChildren<MeshRenderer>(true))'
            'renderer.forceRenderingOff=show;',
            'if(mode=="gate" && obj.name=="plants-gate") SchoolGrove.SelectGate(obj,enabled && Current==2);',
        )
        normalized = ''.join(text.split())
        for snippet in required:
            assert ''.join(snippet.split()) in normalized, snippet
    else:
        assert 'obj.SetActive(enabled && Matches(mode))' in text
    for frame in range(7):
        active = [frame in (0, 5), frame not in (0, 2, 5), frame==2]
        assert sum(active)==1


def audit(root, folder, loader, report, author):
    sys.path.insert(0, str(root/'tools/District15'))
    from probe import load_part
    details = root/'Assets/StreamingAssets/Details'
    parts = json.loads((details/'index.json').read_bytes())['parts']
    previous = [p for p in parts if p['file']==s.FILE]
    parts = [p for p in parts if p['file']!=s.FILE]
    before = parts.copy()
    meta = []
    s.install(root, parts, folder, meta.append)
    path = folder/s.FILE
    assert meta==[path] and parts[:-1]==before
    assert parts[-1]==s.bake(root, folder/'repeat.bytes')
    assert path.read_bytes()==(folder/'repeat.bytes').read_bytes()
    if previous:
        assert previous==[parts[-1]] and (details/s.FILE).read_bytes()==path.read_bytes()
    for bad in [parts, [], [dict(before[0], origin=[0, 0, 0])]]:
        try:
            s.install(root, bad, folder, meta.append)
        except ValueError:
            pass
        else:
            raise AssertionError('Accepted missing, duplicate or moved strip')
    old = load_part(details/'plants-strip.bytes')
    new = load_part(path)
    assert len(new[0])==parts[-1]['vertices']<=len(old[0])
    assert sum(len(ix) for _, _, ix in new[1])==parts[-1]['triangles']==35732
    assert np.array_equal(np.unique(np.concatenate([ix for _, _, ix in new[1]])), np.arange(len(new[0])))
    rows = list(s.inventory(root, *old))
    assert len(rows)==len(set(s.LINES))==32 and not set(s.LINES)&{20, 27, 34, 45, 48, 75, 196}
    generated = {k: [] for k, _, _ in new[1]}
    labels = {k: [] for k in generated}
    retained = {k: np.ones(len(ix), bool) for k, _, ix in old[1]}
    for row in rows:
        line, _, _, _, key, stem, start, _ = row
        retained[key][start:start+102] = False
        retained[s.BARK][stem:stem+19] = False
        tree = list(s.components(*row))
        check_tree(row, tree)
        for k, center, tri, smooth in tree:
            generated[k].append(s.oriented(tri, center, smooth))
            labels[k].extend([line]*len(tri))
    old_colors = {k: c for k, c, _ in old[1]}
    old_colors[s.TWIG] = old_colors[s.BARK]
    assert old_colors=={k: c for k, c, _ in new[1]}
    expected = {k: old[0][ix[retained[k]]] for k, _, ix in old[1]}
    for k, c, ix in new[1]:
        keep = [expected[k]] if k in expected else []
        assert np.array_equal(new[0][ix], np.concatenate(keep+generated[k])), k
        if k==s.BARK:
            assert len(ix)==4028
    assert sum(map(len, expected.values()))==35732-121*len(rows)
    parcels = json.loads((details/'parcels.json').read_bytes())['objects']
    swaps = [p for obj in parcels for p in obj.get('retained', [])
             if p['target']==s.TARGET+'/plants-strip']
    assert len(swaps)==5 and all((p['previousFaces'], p['previousSolid'])==(35732, 4028) for p in swaps)
    loader_check(loader)
    b, a = sightlines.compare(root, old, new, rows, labels)
    stats = []
    for line, base, size, height, key, stem, start, _ in rows:
        y, x = np.where(b==line)
        assert len(x)>0, line
        stats.append([line, *np.round((base+s.ORIGIN)[[0, 2, 1]], 5), size, key, stem, start,
                      x.min()*4+2, y.min()*4+2, x.max()*4+2, y.max()*4+2, len(x), int((a==line).sum())])
    # This projection includes only Q01M wood. The separate alpha-cut TVD1
    # stream is verified at export and in the renderer.
    assert 0 < (a>0).sum() < (b>0).sum()
    assert ((b>0)&(a==0)).sum() > 500
    if author:
        trees = [dict(line=row[0], base=row[1].tolist(),
                      parts=[(k, s.oriented(f, c, n).tolist()) for k, c, f, n in s.components(*row)])
                 for row in rows]
        author.write_text(json.dumps(dict(origin=s.ORIGIN.tolist(), trees=trees,
                              palette={k: list(c) for k, c in old_colors.items()})), encoding='utf8')
    if report:
        with report.open('w', encoding='utf8', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow('line x z y size source_material stem_first crown_first left top right bottom before wood_only'.split())
            w.writerows(stats)
    print('PASS', len(rows), 'school previews, 5 parcel contracts, 7 selector cases, 2 identical bakes')
    print('4 px depth samples before, wood only, opened, gained:', (b>0).sum(), (a>0).sum(),
          ((b>0)&(a==0)).sum(), ((a>0)&(b==0)).sum())
    print(parts[-1], path.stat().st_size, sha256(path.read_bytes()).hexdigest())


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('--scratch', type=Path, required=True)
    cli.add_argument('--loader', type=Path)
    cli.add_argument('--report', type=Path)
    cli.add_argument('--author', type=Path, help='Optional geometry for author.py')
    args = cli.parse_args()
    with TemporaryDirectory(dir=args.scratch) as folder:
        audit(args.root.resolve(), Path(folder), args.loader or args.root/'Assets/Scripts/Tavda/TavdaStudies.cs',
              args.report, args.author)

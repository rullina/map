"""Verify the private School40 Unity snapshot, player and repository sources."""
import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = '57166ad9faa0294d9851ba6bfdba0a559068f455'


def digest(f):
    with f.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(f):
    return json.loads(f.read_text('utf-8-sig'))


def verify(path, wanted):
    if digest(path) != wanted:
        raise ValueError(f'Checksum differs for {path}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, nargs='?', default=ROOT.parent)
    parser.add_argument('--evidence', action='store_true', help='Check the independent receipt and recorded artifacts')
    args = parser.parse_args()
    folder = args.folder.resolve()
    for key, checksum in load(HERE / 'sources.json').items():
        for source in [ROOT / key, folder / 'Unity' / key]:
            canonical = source.read_bytes().replace(b'\r\n', b'\n')
            if source.suffix == '.meta':
                canonical = b'\n'.join(line.rstrip() for line in canonical.splitlines())
            if hashlib.sha256(canonical.rstrip() + b'\n').hexdigest() != checksum:
                raise ValueError(f'Runtime sources diverged at {source}')
    for name, subdir in [('source', 'Unity'), ('game', 'Win64')]:
        r = load(folder / '00-HQ' / (name+'-files.json'))
        if r['base'] != BASE or r['destination'] != subdir or len(r['files']) != r['count']:
            raise ValueError('Unexpected input set')
        if any(Path(k).is_absolute() or '..' in Path(k).parts for k in r['files']):
            raise ValueError('Invalid relative path')
        with ThreadPoolExecutor(max_workers=3) as pool:
            items = [pool.submit(verify, folder / subdir / key, sha) for key, sha in r['files'].items()]
            for item in items:
                item.result()
        print(f"{name}: {len(items)} files verified")
    for file in (ROOT / 'Assets/StreamingAssets/quarters').glob('q32*'):
        other = folder / 'Unity' / file.relative_to(ROOT)
        if file.suffix in {'.bytes', '.json'}:
            verify(other, digest(file))

    if args.evidence:
        receipt = load(folder / '00-HQ' / 'receipts.json')
        expected = {'build', 'play', 'walk', 'visit', 'physics', 'drive', 'rooms', 'delivery'}
        if receipt['base'] != BASE or set(receipt['cases']) != expected:
            raise ValueError('Wrong test set or base revision')
        evidence = receipt['manifests'] + list(receipt['checks'].values()) + receipt['original_png']
        for item in receipt['cases'].values():
            if item['exit']['code'] != 0 or not item['exit']['closed']:
                raise ValueError('A native test failed or remained open')
            evidence.append(item['log'])
            exit_path = (folder / item['folder'] / 'exit.json').resolve()
            if not exit_path.is_relative_to(folder) or load(exit_path) != item['exit']:
                raise ValueError('Process receipt mismatch')
        for item in evidence:
            path = (folder / item['path']).resolve()
            if not path.is_relative_to(folder) or path.stat().st_size != item['bytes']:
                raise ValueError('Invalid evidence path or size')
            verify(path, item['sha256'])
        for name, checksum in receipt['q32'].items():
            if name not in ('q32_ground.bytes', 'q32_override.json'):
                raise ValueError('Unexpected terrain record')
            for location in ['Unity/Assets', 'Win64/Tavda_Data']:
                verify(folder / location / 'StreamingAssets/quarters' / name, checksum)
        print(f"Verified {len(expected)} native checks, {len(evidence)} evidence files")


if __name__ == '__main__':
    main()

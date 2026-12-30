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


if __name__ == '__main__':
    main()

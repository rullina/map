"""District delivery helpers. Keep the artist handoffs immutable."""
import hashlib,json,uuid,re,shutil,struct,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ASSETS=ROOT/'Assets'
STREAM=ASSETS/'StreamingAssets'
QUARTERS=STREAM/'quarters'
DOC=ROOT/'docs/District15'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def checked(p,digest):
    if sha(p)!=digest:raise ValueError(f'Unexpected SHA256 {p.name}')
    return p
def read(p):return json.loads(p.read_bytes())
def metadata(p):
    if p==ASSETS or not p.is_relative_to(ASSETS):return
    fm=Path(str(p)+'.meta')
    if not fm.exists():
        uid=uuid.uuid5(uuid.NAMESPACE_URL,'tavda/'+p.relative_to(ROOT).as_posix()).hex
        flag='folderAsset: yes\n' if p.is_dir() else ''
        importer='MonoImporter' if p.suffix=='.cs' else 'DefaultImporter'
        tail='  serializedVersion: 2\n  defaultReferences: []\n  executionOrder: 0\n  icon: {instanceID: 0}\n' if p.suffix=='.cs' else ''
        fm.write_bytes(f'fileFormatVersion: 2\nguid: {uid}\n{flag}{importer}:\n  externalObjects: {{}}\n{tail}'.encode())
    metadata(p.parent)
def save(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    if not isinstance(data,bytes):data=(data if isinstance(data,str) else json.dumps(data,indent=1,ensure_ascii=False)+'\n').encode('utf8')
    if not p.exists() or p.read_bytes()!=data:p.write_bytes(data)
    if not p.name.endswith('.meta'):metadata(p)
def cache(p):
    with p.open('rb') as f:
        magic,version,n,k=struct.unpack('<4siii',f.read(16))
        if magic!=b'Q01M' or version!=1 or not 3<=n<=1000000 or not 1<=k<=512:raise ValueError(p)
        f.seek(24*n,1)
        m=0
        for j in range(k):
            name=f.read(f.read(1)[0]).decode('ascii');rgb=f.read(3)
            cnt=struct.unpack('<i',f.read(4))[0]
            if cnt<=0 or cnt%3 or cnt>3000000:raise ValueError(name)
            f.seek(cnt*4,1)
            m+=cnt//3
        if f.tell()!=p.stat().st_size:raise ValueError(p)
    return n,m

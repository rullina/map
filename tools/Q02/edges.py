"""Read-only edge audit. Pass the coordination Q03 folder when available."""
import sys,csv
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'tools'))
from check_border_profile import load_bounds,reference_curves,compare_curves
grid=load_bounds(root/'map/cells.csv')
def read(d,q,k):
    c=reference_curves(d/'border_heights.csv',grid[q])[k]
    with (d/'seams.csv').open(encoding='utf-8-sig') as f:rows=list(csv.reader(f))[1:]
    return c,{r[2]:r for r in rows if r[0]==k}
def check(d,q,k,side):
    a,m=read(root/'docs/Q02','Q02',side)
    b,n=read(d,q,k)
    count,delta=compare_curves(a,b)
    print(f'Q02 {side} / {q} {k} | {count} knots | {delta*1000:.7f} mm')
    assert delta<=.001
    for i in sorted(set(m)|set(n)):
        if i not in m or i not in n:
            raise AssertionError(f'{q} unpaired exit {i}')
        r,s=m[i],n[i]
        dx,dz,dy,ds,dw=[float(r[j])-float(s[j]) for j in [4,5,8,9,11]]
        angle=abs((float(r[10])-float(s[10]))%360-180)
        ok=max(map(abs,[dx,dz,dy,ds,dw]))<=.001 and angle<=.1 and r[12]==s[12]
        print(i,'match' if ok else 'BLOCKED',f'dx {dx:.8f} dz {dz:.8f} dy {dy:.8f} dw {dw:.4f} bearing error {angle:.6f}')
        if not ok:assert i=='245779802' and abs(dx+.0023014)<1e-7 and max(abs(dz),abs(dy),abs(ds),abs(dw))<.001
check(root/'docs/Q01','Q01','S','N')
if len(sys.argv)>1:check(Path(sys.argv[1]),'Q03','W','E')
print('Diagnostic complete. District clearance withheld.')

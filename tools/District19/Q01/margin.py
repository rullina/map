"""Retain western margin. Test a whole-tree selector in memory for joint review only."""
import numpy as np
from rays import hits
from residual import STRIP


def run(base, folder, parts, visual, collision):
    from probe import load_part
    origin = parts[STRIP]['origin']
    v,g = load_part(base/'Assets/StreamingAssets/Details'/STRIP)
    a,h = load_part(folder/parts[STRIP]['file'])
    raw = {name:v[idx,:3]+origin for name,_,idx in g}
    kept = {name:a[idx,:3]+origin for name,_,idx in h}
    before = {'bark_trunk':[3382,3400],'foliage_olive':[5508,5609]}
    after = {'bark_trunk':[3363,3381],'foliage_olive':[5508,5609]}
    for key,(i,j) in before.items():
        low,high = after[key]
        tree = raw[key][i:j+1]
        assert np.array_equal(tree,kept[key][low:high+1])
        assert np.linalg.norm(tree[:,:,[0,2]]-[-1155.203,-257.532],axis=2).max()<1.353*1.42
        trial = np.delete(kept[key],np.s_[low:high+1],axis=0)
        assert np.array_equal(trial[low-1:low+1],kept[key][[low-1,high+1]])
        assert not np.isin(trial.reshape(len(trial),9).copy().view('V72'),
                           tree.reshape(len(tree),9).copy().view('V72')).any()
    crown = kept['foliage_olive'][5508:5610]
    findings = {}
    for name,t in [('visual',visual['Y05']),('solid',collision['Y05'])]:
        found = {}
        for i,tri in enumerate(crown,5508):
            for j in range(3):
                a,b = tri[j-1],tri[j]
                u = hits(t,a,b)
                if len(u):
                    found[i] = (a+u[0]*(b-a)).tolist()
                    break
        assert len(found)==21
        idx = min(found)
        findings[name] = dict(crown_faces_with_edge_hits=len(found),first_face=idx,point_world=found[idx])
    return dict(line=241,active_exclusion=False,subject='Y05',tests=findings,
                conditional_only_original_strip=before,conditional_only_after_swap=after)

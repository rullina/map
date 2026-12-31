"""Optional Q16 authoring pass on crossing.paint() only. Return new sRGB, never mutate inputs."""
from hashlib import sha256
import numpy as np

REFERENCE = "4f7a14176a9287b2dd662e06ac7715588e820b708bf92052e44b5908ed5490a1"


def paint_rgb(xyz, rgb, faces, node, basis):
    """Use node and basis from crossing._street(). Reject changed ordering, other sheets or a second pass."""
    if sha256(xyz.tobytes()+rgb.tobytes()+faces.tobytes()).hexdigest() != REFERENCE:
        raise ValueError("Recheck the Q16 source, vertex order and grit sequence")
    uv = (xyz[:, ::2]-node) @ basis.T
    u, v = uv.T
    bar = np.rint(v/.48).astype(int)
    pigment = np.array([[232, 226, 207], [237, 191, 62]])[(bar+7) % 2]
    toward = np.array([115, 115, 108])-pigment
    # Separate the seeded scalar in crossing._tint from its fixed edge and wheel-track terms.
    g = np.random.default_rng(275868778).random(len(xyz))
    grain, chip = .14*g, .39*g**10
    fleck = grain + chip
    track = abs(abs(v)-1.875)-.76
    edge = np.minimum(1.9-abs(u), .19-abs(v-bar*.48))
    fade = .28*np.clip(1-edge/.03,0,1)
    wear = .06+fleck+.17*np.exp(-(track/.25)**2)+fade

    def encode(x):
        return np.rint(pigment+np.minimum(x,.85)[:,None]*toward).astype('u1')

    if not np.array_equal(encode(wear), rgb):
        raise ValueError("Changed street frame or paint recipe")
    pairs = np.sort(faces[:, [[0,1],[1,2],[2,0]]].reshape(-1,2), axis=1)
    edges, counts = np.unique(pairs, axis=0, return_counts=True)
    rim = edges[counts == 1]
    interior = np.ones(len(xyz),bool)
    interior[rim] = False
    a,b,c = uv[faces].transpose(1,0,2)
    area = abs((b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0])/2
    mass = np.bincount(faces.ravel(), weights=np.repeat(area/3,3))
    delta = np.zeros(len(xyz))
    for k in range(-7,8):
        ix = np.flatnonzero(interior & (bar == k))
        # Counter the common falling diagonal of the 131 x 80 mm cells.
        x = np.subtract.outer(u[ix],u[ix])/.12
        z = np.subtract.outer(v[ix],v[ix])/.075
        rho = .82
        kernel = np.exp(-(x*x+z*z-2*rho*x*z)/(2*(1-rho*rho)))
        # Symmetric exchange preserves each bar's area integral before sRGB quantisation.
        density = kernel @ mass[ix]
        transfer = kernel / np.maximum.outer(density,density) * mass[ix]
        delta[ix] = .43 * np.sum(transfer * (fleck[None,ix]-fleck[ix,None]),axis=1)

    # Spread isolated chips along the actual contour. Favour recessed notches
    # where the nominal fade is weaker, and sharpen the existing fine grain.
    bias = .10*(grain-chip) - .20*fade
    i, j = rim[(wear[rim] < .85).all(axis=1)].T
    # Soften alternating chips at both tips of the seven school-side stripes.
    # Keep the centre stripe, park side and clipped corner links unchanged.
    tip = (bar > 0) & (abs(u) > 1.87) & (abs(v-bar*.48) <= .16 + 1e-9)
    links = tip[i] & tip[j]
    ti, tj = i[links], j[links]
    drive = bias[i]-bias[j]
    blend = .20*drive[links]
    tip_bias = bias - fleck/16
    np.add.at(tip_bias, ti, -blend)
    np.add.at(tip_bias, tj, blend)
    drive[links] = tip_bias[ti]-tip_bias[tj]

    # Two neighbours per closed rim. Limit each exchange to half the available
    # fleck and headroom, then balance by area even on short clipped segments.
    shift = np.clip(drive, -.5*np.minimum(fleck[i], .85-wear[j]),
                            .5*np.minimum(fleck[j], .85-wear[i]))
    flow = shift * np.minimum(mass[i], mass[j])
    np.add.at(delta, i, flow/mass[i])
    np.add.at(delta, j, -flow/mass[j])
    return encode(wear+delta)

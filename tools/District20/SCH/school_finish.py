"""Original render-only finish for the modeled 29 Pushkina shell, in metres."""

import math
import random

PREFIX = "trim_window_sch_"
COLORS = {
    PREFIX + "chalk": "ede8d7",
    PREFIX + "wash": "e5dfce",
    PREFIX + "runoff": "d9d2c0",
    PREFIX + "return": "c6bfac",
    PREFIX + "bead": "465053",
    PREFIX + "lining": "b8b4a9",
    PREFIX + "shade": "304754",
    PREFIX + "haze": "465f70",
    PREFIX + "sky": "526d80",
}


class SchoolFinish:
    colors = COLORS

    def __init__(self, face):
        self.face = face

    @staticmethod
    def plane(p, axis):
        """Local x follows the ordered wall. Positive depth points outside."""
        def vertex(x, y, depth):
            return (p[0] + x*axis[0] + depth*axis[1], y,
                    p[1] + x*axis[1] - depth*axis[0])
        return vertex

    def plaster(self, p, q, base, top, *, joint=False):
        """Continuous shallow render, with softer dry edges below the eaves.

        The two connector joints have no openings. Their lower wash follows
        the existing roof junction in height only. No masonry pattern is known.
        """
        length = math.dist(p, q)
        v = self.plane(p, (q-p)/length)
        rng = random.Random(f"{p[0]:.3f}/{p[1]:.3f}/{top:.3f}")
        n = max(2, math.ceil(length / (.19 if joint else .72)))
        phase = rng.uniform(0, math.tau)
        tones = ("runoff", "wash", "chalk", "chalk", "wash", "runoff")
        for i in range(n+1):
            x = length * (i + (rng.uniform(-.27, .27) if 0 < i < n else 0)) / n
            # Broad changes in exposure plus short, irregular rain tails.
            drift = .5 + .25*math.sin(1.8*x+phase) + .25*math.sin(4.6*x-phase)
            wet = rng.random()**5
            low = (.93 + .28*drift + .14*wet if joint else .115 + .10*drift + .055*wet)
            high = (.51 + .27*(1-drift) + .36*rng.random()**6 if joint
                    else .415 + .095*drift + .09*rng.random()**6)
            if joint:
                shadow = .57*high
            else:
                # Match corners in world space. A 140-220 mm drop leaves
                # a strip of wash above the limestone band at 250 mm.
                east, _, south = v(x, top, 0)
                shadow = (.18 + .026*math.sin(.64*east + .41*south)
                          + .014*math.sin(.91*south - 1.27*east))
            heights = (base, base+.48*low, base+low, (top+base)/2,
                       top-high, top-shadow, top)
            depth = rng.uniform(.014, .021)
            col = [v(x, y, depth) for y in heights]
            foot = v(x, base, 0)
            if i:
                for k, tone in enumerate(tones):
                    self.face(PREFIX+tone, prev[k], prev[k+1], col[k+1], col[k])
                if not joint:
                    self.face(PREFIX+"return", prev[0], col[0], foot, prev_foot)
            if i in (0, n):
                for k in range(len(tones)):
                    side = [v(x, heights[k], 0), v(x, heights[k+1], 0), col[k+1], col[k]]
                    self.face(PREFIX+"wash", *(side if i == 0 else side[::-1]))
            prev, prev_foot = col, foot

        if not joint:
            # Close the underside and top of existing projecting limestone bands.
            bands = [(top-.40, top-.25, .055)]
            if length >= 2.8 and top-base > 7:
                bands.append((base+3.46, base+3.62, .047))
            for bottom, cap, d in bands:
                self.face(PREFIX+"return", v(0,bottom,d), v(length,bottom,d),
                          v(length,bottom,0), v(0,bottom,0))
                self.face(PREFIX+"wash", v(0,cap,0), v(length,cap,0),
                          v(length,cap,d), v(0,cap,d))

    def glaze(self, p, axis, width, b, t):
        """Seat a single opaque glass sheet behind the six existing lights."""
        v = self.plane(p, axis)
        half = width/2
        mid = t-.48
        glass, rail, stile = .033, .094, .085

        # The projection is unbroken between uprights. Vary the height of the
        # two soft color transitions over metres of frontage, never per light.
        # Band edges are shared. Only glass_s1 receives the loader's .77 gloss.
        def profile(x):
            east, y, south = v(x, b, glass)
            phase = .30*east + .23*south
            field = .58*math.sin(phase) + .42*math.cos(.51*east-.38*south)
            low = b + .26 + .135*field + .075*math.cos(.75*y)
            high = mid - .24 - .155*field - .095*math.sin(.6*y + .13*south)
            # Keep both transitions clear of the rails and the sloped bead.
            return [v(x, h, glass) for h in
                    (b, max(low, b+.095), min(high, mid-.085), mid, t-.112, t)]

        left, right = profile(-half), profile(half)
        for i, key in enumerate((PREFIX+"shade", "glass_s1", PREFIX+"haze",
                                 PREFIX+"sky", "glass_s1")):
            self.face(key, left[i], left[i+1], right[i+1], right[i])

        # A dark, splayed edge seats the pane against the frame. The whole
        # sheet continues under the bead. Only the returns enter the recess.
        bars = [-half, -.14*width, .18*width, half]
        for lo, hi in ((b+.04, mid-.04), (mid+.04, t-.04)):
            for a, z in zip(bars, bars[1:]):
                for x, side in ((a+.034, 1), (z-.034, -1)):
                    edge = x + side*.013
                    strip = [v(x,lo,stile), v(x,hi,stile),
                             v(edge,hi,glass), v(edge,lo,glass)]
                    self.face(PREFIX+"bead", *(strip if side == 1 else strip[::-1]))
            for y, side in ((lo, 1), (hi, -1)):
                edge = y + side*.014
                strip = [v(-half,edge,glass), v(half,edge,glass),
                         v(half,y,rail), v(-half,y,rail)]
                self.face(PREFIX+"bead", *(strip if side == 1 else strip[::-1]))

        # Keep the original limestone head and sill. The 78 mm deep inner
        # cheek and overhanging head cast real shadows from oblique light.
        h = half+.09
        nose = .163
        for sign in (-1, 1):
            profile_x = [(sign*(half+.034), stile), (sign*(half+.043), nose),
                         (sign*(half+.077), nose), (sign*h, 0)]
            for a, z, tone in zip(profile_x, profile_x[1:], ("lining", "wash", "return")):
                (x, d), (x1, d1) = (a, z) if sign > 0 else (z, a)
                self.face(PREFIX+tone, v(x,b-.042,d), v(x,t+.041,d),
                          v(x1,t+.041,d1), v(x1,b-.042,d1))
        self.face(PREFIX+"return", v(-h,t+.041,rail), v(h,t+.041,rail),
                  v(h,t+.041,0), v(-h,t+.041,0))
        self.face(PREFIX+"wash", v(-h,t+.14,0), v(h,t+.14,0),
                  v(h,t+.14,rail), v(-h,t+.14,rail))
        for x, d0, d1 in ((-h, 0, rail), (h, rail, 0)):
            self.face(PREFIX+"return", v(x,t+.041,d0), v(x,t+.14,d0),
                      v(x,t+.14,d1), v(x,t+.041,d1))

        # Sloped cap returns to the existing head, inside the sill projection.
        lip, cap = t+.041, t+.079
        self.face(PREFIX+"lining", v(-h,lip,nose), v(h,lip,nose),
                  v(h,lip,rail), v(-h,lip,rail))
        self.face(PREFIX+"wash", v(-h,lip,nose), v(-h,cap,nose),
                  v(h,cap,nose), v(h,lip,nose))
        self.face(PREFIX+"wash", v(-h,cap+.009,rail), v(h,cap+.009,rail),
                  v(h,cap,nose), v(-h,cap,nose))
        for x in (-h, h):
            end = [v(x,lip,rail), v(x,cap+.009,rail), v(x,cap,nose), v(x,lip,nose)]
            self.face(PREFIX+"return", *(end if x < 0 else end[::-1]))

        # Estimated drip edge. The existing limestone front at 250 mm closes
        # the back. Slope the top outwards and mitre both ends by 12 mm.
        sill = half+.11
        edge = [(sill, b-.042, .250), (sill-.012, b-.046, .262),
                (sill-.012, b-.070, .262), (sill, b-.064, .250)]
        left = [v(-x, y, d) for x, y, d in edge]
        right = [v(x, y, d) for x, y, d in edge]
        for i, tone in enumerate(("wash", "wash", "return")):
            self.face(PREFIX+tone, left[i], right[i], right[i+1], left[i+1])
        self.face(PREFIX+"return", *left)
        self.face(PREFIX+"return", *right[::-1])

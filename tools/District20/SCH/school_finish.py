"""Original render-only finish for the modeled 29 Pushkina shell, in metres."""

import math
import random

PREFIX = "trim_window_sch_"
COLORS = {
    PREFIX + "chalk": "ede8d7",
    PREFIX + "wash": "e5dfce",
    PREFIX + "runoff": "d9d2c0",
    PREFIX + "return": "c6bfac",
    PREFIX + "bead": "989991",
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
            heights = (base, base+.48*low, base+low, (top+base)/2,
                       top-high, top-.57*high, top)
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
        """Retain the existing projected aperture, frame grid and pane depth."""
        v = self.plane(p, axis)
        half = width/2
        mid = t-.48
        glass, rail, stile = .054, .094, .085
        for y0, y1, key in ((b, mid, "glass_s1"), (mid, t, PREFIX+"sky")):
            self.face(key, v(-half,y0,glass), v(-half,y1,glass),
                      v(half,y1,glass), v(half,y0,glass))

        # Existing flat 68 mm uprights and 80 mm rails get inward-facing returns.
        bars = [-half, -.14*width, .18*width, half]
        for lo, hi in ((b+.04, mid-.04), (mid+.04, t-.04)):
            for a, z in zip(bars, bars[1:]):
                for x, d0, d1 in ((a+.034, stile, glass), (z-.034, glass, stile)):
                    self.face(PREFIX+"bead", v(x,lo,d0), v(x,hi,d0),
                              v(x,hi,d1), v(x,lo,d1))
            for y, d0, d1 in ((lo, glass, rail), (hi, rail, glass)):
                self.face(PREFIX+"bead", v(-half,y,d0), v(half,y,d0),
                          v(half,y,d1), v(-half,y,d1))

        # A narrow splayed surround returns to the render outside each jamb.
        for sign in (-1, 1):
            inner = (sign*(half+.034), stile)
            lip = (sign*(half+.069), .102)
            outer = (sign*(half+.09), 0)
            for start, end, tone in ((inner, lip, "wash"), (lip, outer, "return")):
                (x, d), (z, e) = (start, end) if sign > 0 else (end, start)
                self.face(PREFIX+tone, v(x,b-.042,d), v(x,t+.041,d),
                          v(z,t+.041,e), v(z,b-.042,e))
        h = half+.09
        self.face(PREFIX+"return", v(-h,t+.041,.094), v(h,t+.041,.094),
                  v(h,t+.041,0), v(-h,t+.041,0))
        self.face(PREFIX+"wash", v(-h,t+.14,0), v(h,t+.14,0),
                  v(h,t+.14,.094), v(-h,t+.14,.094))
        for x, d0, d1 in ((-h, 0, .094), (h, .094, 0)):
            self.face(PREFIX+"return", v(x,t+.041,d0), v(x,t+.14,d0),
                      v(x,t+.14,d1), v(x,t+.041,d1))

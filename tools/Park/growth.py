"""Separate stem and crown studies. Local XYZ metres, +X east, +Z south.

The number and direction of visible lobes guide each silhouette. All angles,
attachment heights and secondary axes are authored within that uncertainty.
"""
import math
import numpy as np


# Lateral count, open sector (+X toward +Z), sector width, vertical bias,
# spread perpendicular to the opening, terminal droop.
HABIT = {
    "W1": (18,  31,  64,  .09, 1.06, .089),
    "W2": (15, 223,  47, -.08,  .91, .123),
    "W3": (16, 146,  72,  .06,  .87, .067),
    "W4": (17, 350,  42,  .11, 1.05, .101),
    "W5": (14,  94,  77, -.11, 1.08, .119),
    "W6": (18, 263,  57, -.05,  .97, .110),
    "W7": (14,   6,  62,  .10,  .95, .086),
    "E1": (19, 119,  95, -.04, 1.03, .094),
    "E2": (16,  99,  74,  .07, 1.08, .085),
    "E3": (13,  37,  86,  .14,  .78, .079),
    "E4": (17, 201,  81, -.10, 1.02, .118),
    "B1": (22,  20,  39,  .06,  .93, .315),
    "B2": (19, 193,  53,  .03, 1.06, .280),
    "B3": (23, 245,  31, -.08, 1.02, .304),
    "Q16-CROWN-W01": (19,  67, 52,  .04, 1.06, .136),
    "Q16-CROWN-E01": (21, 186, 70, -.07,  .92, .172),
    "Q17-W2-W01":    (22, 308, 39, -.03, 1.08, .110),
    "Q17-W2-E01":    (20, 118, 58,  .08,  .99, .147),
}

# Height at split, X/Z offset relative to the leader at split, fraction of
# main leader height and radius. All start on their parent's centre line.
# B1–B3 are three visual groups. Shared bases are a modelling convention.
FORKS = {
    "E1": ((.34,  -.67, -.20, .91, .71),),
    "E2": ((1.53,  .57,  .01, .96, .70),),
    "B1": ((.28,   .09, -.25, .92, .69),),
    "B2": ((.42,  -.64,  .37, .86, .74),),
    "B3": ((.19,  -.53, -.32, .91, .65), (.35, 1.17, -.59, .80, .54)),
}


def on_axis(line, y):
    if not line[0, 1] <= y <= line[-1, 1]:
        raise ValueError("branch outside stem")
    return np.array([np.interp(y, line[:, 1], col) for col in line.T])


def leaders(label, line, base, length, radius, clipped):
    for split, x, z, fraction, scale in FORKS.get(label, ()):
        root = on_axis(line, base[1]+split)
        u = np.array([0., .047, .11, .19, .29, .41, .55, .68, .80, .92, 1.])
        # Leave the crotch early, then rise in a shallow arc.
        spine = root + (u*(1.50-.50*u))[:, None]*[x, 0., z]
        spine += (.13*np.sin(u*4.4)*u)[:, None]*[-z, 0., x]
        spine[:, 1] = root[1] + u*(length*fraction-split)
        end = .69 if clipped else .067
        yield spine, radius*scale*(1-(1-end)*u)


def branch_habit(habit, phase, k, rng):
    count, gap, width, bias, spread, droop = habit
    # Distribute the golden-angle sequence in the occupied arc. Each plant
    # keeps a different opening even when neighbouring crowns overlap.
    layer = (k+rng.uniform(.1,.9))/count
    sweep = (phase + k*.381966 + rng.uniform(-.038,.038)) % 1
    az = width*.5 + sweep*(360-width)
    angle = math.radians(gap+az)
    lateral = 1+(spread-1)*math.sin(math.radians(az))**2
    return layer, angle, lateral, layer+bias*math.sin(math.pi*layer), droop

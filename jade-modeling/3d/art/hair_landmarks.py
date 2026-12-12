"""Shared native-canvas control points for modelling and painting the bangs."""
import numpy as np

def spline(points, t):
    """Catmull-Rom sweep through the drawing landmarks, including lifted tips."""
    p = min(1., max(0., t))*(len(points)-1)
    i = min(len(points)-2, int(p))
    u = p-i
    prev, a, b, after = (points[min(len(points)-1,max(0,k))] for k in (i-1,i,i+1,i+2))
    return .5*((2*a)+(-prev+b)*u+(2*prev-5*a+4*b-after)*u*u+
               (-prev+3*a-3*b+after)*u*u*u)


# Native horizontal bounds of the two sweeping temple bangs, followed by
# sagittal centre and thickness. Eye-level sections retreat behind the iris.
TEMPLES=np.array([
    (264,57,79,-44,23),(302,103,189,-33,69),(374,151,296,-17,105),
    (465,191,354,-20,144),(576,205,375,-28,157),(666,211,377,-43,121),
    (738,215,366,-62,91),(787,211,345,-47,88),(832,185,305,-6,82),
    (866,152,247,56,62),(881,136,188,109,32),(887,136,138,125,1)])



SIDE_LOCKS=np.array([(806,304,-21,5,8),(846,290,-42,33,40),(939,247,-24,54,76),
                    (1052,240,-16,60,91),(1154,235,8,79,98),(1228,219,45,75,83),
                    (1275,195,78,59,62),(1314,163,116,29,39),(1330,148,136,1,1)])

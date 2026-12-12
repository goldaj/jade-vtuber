"""Measured orthographic landmarks for the new side/back painting.

Image X grows rearwards in the profile. Each interval describes a named
physical section in that image, in the unscaled coordinates of the PNG.
"""
import numpy as np

ROWS = [(88,14),(269,66),(490,111),(665,150),(754,177),(855,201),(930,225),
        (1032,246),(1160,275),(1340,316),(1560,374),(1970,464),(2850,687),
        (3009,725),(3550,844),(4430,1080),(4515,1109),(4740,1165)]

# sy, profile front, profile rear, back screen left, back screen right.
# The arm is on top of the printed material in the side drawing. The cloth
# sampler removes that coloured occluder before painting the skirt volume.
PARTS = {
    "head":[(146,302,372,0,1),(157,304,372,0,1),(169,306,373,0,1),
            (180,305,374,0,1),(189,304,374,0,1),(196,300,375,0,1),
            (201,294,375,0,1),(205,295,375,0,1),(212,298,374,0,1),
            (218,299,374,0,1),(221,298,372,0,1),(225,302,369,0,1),
            (232,307,358,0,1),(242,310,332,0,1),(247,320,321,0,1)],
    "torso":[(251,352,400,868,954),(278,337,403,849,972),(308,317,416,823,998),
             (355,299,429,801,1018),(374,294,429,795,1026),(387,296,419,813,1013),
             (405,301,410,842,980),(435,305,404,852,971),(468,311,399,856,966)],
    "skirt":[(440,310,399,858,965),(462,309,401,855,968),(477,308,406,851,973),
             (530,290,427,827,997),(586,273,449,800,1025),(650,253,472,772,1048),
             (708,240,488,758,1065),(729,246,482,769,1059)],
    "arm":[(358,372,422,1002,1030),(386,363,418,994,1020),(431,363,406,995,1022),
           (492,360,403,1002,1033),(548,355,398,1012,1040),
           (616,351,387,1025,1050),(651,346,390,1034,1059),(694,350,386,1047,1071),
           (718,367,377,1063,1068)],
    "leg":[(682,315,413,917,991),(727,321,403,917,992),(775,334,398,920,981),
           (827,341,398,925,971),(867,355,404,931,974),(929,359,416,929,984),
           (985,363,415,931,978),(1045,367,405,935,967),(1098,357,402,934,960),
           (1112,341,410,930,961),(1135,308,414,924,962),(1156,295,411,921,959),(1165,315,404,929,952)],
    "scalp":[(65,345,392,891,934),(79,319,419,875,948),(108,294,456,843,979),
             (135,282,470,826,994),(161,286,480,819,1006),(179,303,487,839,987),
             (193,301,474,834,991),(201,294,475,831,994),(213,298,485,828,999),
             (227,304,481,835,991),(240,309,478,831,998),(250,324,491,822,1009),
             (266,376,489,815,1014),(281,389,505,803,1025),(312,411,505,788,1036),
             (333,424,523,773,1050),(354,430,503,784,1042),(373,441,474,809,1017),
             (386,449,455,873,948)]
}


def drawing_row(row):
    return float(np.interp(row,*np.transpose(ROWS)))


def original_row(sy):
    x,y=np.transpose(ROWS)
    return float(np.interp(sy,y,x))


def section(name,sy):
    table=np.array(PARTS[name])
    front,rear,left,right=(float(np.interp(sy,table[:,0],table[:,i])) for i in range(1,5))
    if name=="scalp":
        # The cheek and ear each have their own surface. Keep facial skin
        # and the white ear off the occiput beneath them.
        front=max(front,float(np.interp(sy,[65,108,140,165,185,225,249,277,309,380],
                                        [337,325,355,370,381,372,376,392,414,451])))
        # Individual painted wisps provide the saw-tooth accents. A smoother
        # underlying occipital contour keeps a single large ring from
        # repeating each accent as a crease across the whole back.
        rear=float(np.interp(sy,[65,81,106,140,176,214,254,293,319,339,358,384],
                             [391,424,454,475,484,485,489,507,516,510,490,456]))
    return front,rear,left,right


def axis(sy):
    return float(np.interp(sy,[14,230,380,475,700,844,1100,1165],
                           [352,350,357,358,360,372,382,382]))


# A reference pixel spans four of the original full-resolution front pixels.
DEPTH_SCALE = 3.95

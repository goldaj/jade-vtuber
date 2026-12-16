"""Silhouette guides on the shoulders, behind the ears and at the nape."""
import numpy as np

from lock_sweep import sweep


# Outward flicks from the front drawing, never flattened onto the shoulder.
# Separate roots at different depths keep each overlapping arc visible in 3/4.
FANS = [
    ("sea", 32, 19, [
        (279,621,-144,14,15),(316,770,-155,58,65),(343,897,-182,68,72),
        (379,999,-178,57,79),(428,1060,-226,48,58),(483,1099,-278,31,34),
        (548,1121,-323,11,15),(596,1111,-341,.5,.5)]),
    ("jade", 45, 13, [
        (232,734,-196,31,24),(297,883,-211,80,73),(339,1014,-216,95,88),
        (377,1103,-229,65,57),(421,1135,-249,30,36),(490,1131,-279,1,.7)]),
    ("sea", 27, 24, [
        (248,800,-213,12,14),(306,954,-254,63,79),(347,1079,-318,73,71),
        (407,1179,-333,61,65),(487,1244,-377,53,60),(573,1272,-402,27,39),
        (646,1264,-412,.5,.5)]),
    ("honey", 23, 3, [
        (278,942,-226,17,14),(321,1067,-292,57,62),(377,1179,-283,73,71),
        (451,1264,-275,58,68),(535,1317,-288,46,54),(604,1344,-301,23,36),
        (679,1332,-351,.6,.7)]),
    ("ash", 18, 30, [
        (222,974,-262,14,19),(299,1093,-289,61,70),(363,1211,-311,91,83),
        (438,1310,-348,78,84),(535,1383,-371,62,68),(606,1403,-416,33,38),
        (669,1378,-512,.8,.6)]),
    ("frill", 17, 15, [
        (326,1152,-316,14,17),(395,1253,-281,30,31),(463,1327,-259,36,39),
        (527,1369,-259,41,38),(595,1384,-286,33,27),(674,1360,-326,.5,.5)]),
    ("jade", 18, 22, [
        (206,1028,-273,32,31),(279,1172,-313,91,93),(344,1294,-347,116,106),
        (426,1392,-395,96,87),(518,1442,-434,58,55),(601,1451,-451,24,24),
        (668,1428,-453,.5,.5)]),
    ("under", 20, -14, [
        (203,1104,-258,28,21),(278,1220,-278,78,79),(331,1344,-308,99,86),
        (386,1420,-313,81,61),(460,1462,-319,56,41),(526,1488,-330,29,29),
        (588,1465,-298,.5,.5)]),
    ("under", 8, 24, [
        (171,1196,-266,35,41),(232,1313,-299,69,76),(291,1418,-312,81,71),
        (363,1522,-299,63,58),(416,1574,-289,47,45),(477,1604,-297,28,30),
        (545,1601,-312,.6,.5)]),
]


# Rear layers. Each ends on its own curve, leaving narrow wedges of dark
# underpainting rather than drawing a second set of tips over the same mass.
REAR = [
    ("laurel", 131, -22, [
        (88,289,-139,11,12),(167,373,-243,66,51),(237,476,-310,84,61),
        (290,589,-354,99,76),(315,702,-400,88,68),(342,799,-457,63,51),
        (371,838,-526,34,32),(413,828,-601,.7,.5)]),
    ("sage", 123, -21, [
        (157,437,-210,11,16),(228,572,-308,89,64),(266,709,-358,95,67),
        (297,839,-396,93,69),(329,943,-459,83,60),(389,1017,-532,57,51),
        (422,1049,-604,28,28),(477,1048,-663,.8,.6)]),
    ("laurel", 161, -14, [
        (37,266,-136,12,11),(90,333,-248,68,39),(141,435,-354,99,58),
        (178,572,-420,108,66),(185,715,-462,104,65),(201,849,-480,100,67),
        (231,967,-503,73,58),(286,1045,-542,41,38),(343,1067,-584,.7,.5)]),
    ("jade", 143, -20, [
        (116,636,-337,20,19),(194,758,-389,77,52),(249,921,-414,106,82),
        (275,1069,-441,116,83),(335,1171,-514,92,74),(399,1223,-582,55,51),
        (463,1245,-642,27,29),(519,1227,-693,.7,.6)]),
    ("moss", 143, -21, [
        (88,742,-303,19,17),(151,889,-369,86,67),(207,1058,-418,122,91),
        (254,1201,-480,132,107),(323,1338,-555,118,101),(405,1387,-606,87,76),
        (487,1394,-654,48,46),(563,1351,-692,.7,.5)]),
    ("sea", 157, -6, [
        (59,839,-318,20,19),(111,1003,-409,83,60),(146,1165,-457,114,86),
        (197,1309,-485,121,95),(263,1431,-530,112,87),(349,1482,-578,78,67),
        (444,1491,-619,44,41),(526,1450,-633,.6,.5)]),
    ("nape", 159, -24, [
        (90,1029,-312,15,23),(113,1176,-359,71,55),(164,1330,-427,94,83),
        (208,1451,-451,98,78),(256,1555,-472,66,54),(315,1593,-477,33,30),
        (389,1602,-489,.6,.5)]),
]


# Depth of the return at the free end of each guide. In strict profile the
# last half of the same sweep must still clear its root. Keep the two pale
# fans on different arcs where the side meets the back.
FAN_RETURN = (35, 83, 91, 126, 182, 170, 114, 191, 170)
ACCENT_RETURN = (40, 55, 129, 158, 162, 167, 47)


def flow_back(path, depth):
    t = np.linspace(0, 1, len(path))
    bend = np.clip((t-.23)/.77,0,1)
    path[:,2] -= depth*bend*bend*(1.71-.71*bend)


def accents(surface,atlas,sign):
    # The upper flick is darker underneath. Give it a thin companion, then
    # leave negative space all the way to the pair of fans below it.
    for i,(paint,angle,roll,guide) in enumerate((
        ("sea", 27, -24, [
            (354,853,-205,13,16),(381,948,-195,28,30),(407,1017,-209,31,34),
            (450,1074,-235,22,25),(492,1113,-259,13,16),(551,1124,-284,.4,.4)]),
        ("honey", 25, 34, [
            (363,955,-197,17,19),(399,1014,-221,16,19),(449,1063,-240,11,15),
            (519,1096,-264,6,9),(576,1098,-302,.25,.25)]),
        ("moss", 10, 21, [
            (356,1144,-226,15,16),(408,1202,-225,24,28),(483,1266,-236,30,33),
            (551,1283,-251,22,24),(624,1289,-288,11,14),(669,1282,-315,.5,.5)]),
        ("ash", 20, -8, [
            (410,1315,-292,13,20),(455,1380,-282,21,32),(513,1411,-284,19,23),
            (561,1410,-295,10,16),(612,1388,-308,.3,.3)]),
        ("dark", 16, -24, [
            (352,1361,-282,14,24),(401,1430,-276,29,33),(456,1475,-291,22,25),
            (507,1498,-306,13,12),(556,1503,-317,.4,.5)]),
        ("jade", 24, 21, [
            (336,1435,-331,20,18),(375,1502,-278,38,34),(420,1561,-267,33,27),
            (472,1592,-251,19,21),(523,1576,-271,.5,.5)]),
        ("nape", 165, -16, [
            (209,1326,-436,25,26),(260,1431,-489,35,32),(304,1497,-497,34,32),
            (355,1524,-510,17,20),(431,1530,-520,.5,.4)]),
    )):
        path = np.asarray(guide,dtype=float)
        flow_back(path, ACCENT_RETURN[i])
        if sign < 0:
            path[:,1] += (44 if path[0,1] < 1200 else -12)*np.linspace(0,1,len(path))**2
        sweep(surface,atlas,paint,path,sign=sign,azimuth=angle,roll=roll,sides=10,steps=22)


def mantle(surface, atlas):
    # Recessed lining. Its low edge stays inside the independently pointed locks.
    core = [(0,469,-196,95,61),(0,671,-206,264,114),(0,824,-209,301,121),
            (0,1007,-235,329,139),(0,1154,-267,355,152),(0,1302,-299,331,139),
            (0,1390,-312,235,96),(0,1456,-333,85,40),(0,1476,-343,4,3)]
    sweep(surface, atlas, "inner", core, steps=26, sides=26)
    for sign in (-1,1):
        # The profile study has a cool, swept arc at the back of the ear.
        # Cover the join to the cap, following the skull before lifting off.
        mantle_lock = [
            (56,276,-107,12,8),(181,331,-171,51,36),(278,415,-240,68,44),
            (333,541,-264,86,52),(348,659,-281,80,54),(348,767,-296,68,48),
            (340,864,-337,56,37),(358,946,-382,37,29),(394,994,-433,.4,.4)]
        sweep(surface,atlas,"wing",mantle_lock,sign=sign,azimuth=114,roll=-16,steps=40,sides=16)
        accents(surface,atlas,sign)
        for i,(name,angle,roll,stations) in enumerate(FANS):
            path = np.asarray(stations,dtype=float)
            flow_back(path, FAN_RETURN[i])
            if sign < 0:
                u = np.linspace(0,1,len(path))
                path[:,1] += [45,31,51,-6,-12,-28,-14,-13,-5][i]*u**2
                path[:,0] -= [28,22,30,-15,21,6,24,17,0][i]*u
            sweep(surface,atlas,name,path,sign=sign,azimuth=angle,roll=roll,steps=24,sides=12)
        for i,(name,angle,roll,stations) in enumerate(REAR):
            path = np.asarray(stations,dtype=float)
            if sign > 0:
                path[:,1] += np.linspace(0, [29,11,-24,24,7,21,-12][i],len(path))
                # Offset the breaks between layers on the two sides.
                a = np.linspace(0, 1, len(path))
                path[:,0] += [4,16,-24,32,-28,13,16][i]*a*a
                path[:,2] += [15,-16,-7,14,-23,10,9][i]*a*a
            element = ("overear","upper","arch","cloud","lower",None,None)[i]
            key = (name,element) if element else name
            if i == 5:
                key = ("nape","deep")
            mural = atlas.from_study(element) if element else None
            sweep(surface,atlas,key,path,sign=sign,azimuth=angle,roll=roll,steps=29,sides=14,mural=mural)

    # The long pointed whorl in the back study is off-centre. Stagger its
    # lower echoes left and right so the profile reads as three lifted tips.
    crown = [(0,247,-91,9,4), (5,289,-207,78,30), (8,375,-325,120,51),
             (11,493,-413,140,66),(9,624,-478,143,72),(5,754,-512,126,66),
             (-3,869,-526,91,62),(-25,956,-548,53,43),(-56,1006,-579,29,25),
             (-98,1034,-604,.5,.7)]
    sweep(surface,atlas,("crown","part"),crown,azimuth=180,roll=-16,steps=52,sides=22,
          mural=atlas.from_study("part"))
    center = [(0,707,-362,31,21),(14,855,-433,174,86),(20,990,-469,162,94),
              (31,1110,-483,143,80),(2,1204,-510,108,66),(-63,1263,-555,69,55),
              (-157,1301,-606,33,29),(-225,1298,-653,.6,.7)]
    sweep(surface,atlas,("honey","middle"),center,azimuth=180,roll=19,steps=36,sides=18,
          mural=atlas.from_study("middle"))
    bottom = [(30,984,-342,21,19),(53,1111,-390,89,79),(31,1258,-445,143,97),
              (15,1381,-464,126,91),(-33,1486,-491,88,68),(-89,1557,-532,43,38),
              (-174,1577,-561,1,.7)]
    sweep(surface,atlas,("jade","tail"),bottom,azimuth=180,roll=26,steps=36,sides=16,
          mural=atlas.from_study("tail"))
    for i,x in enumerate((-238,-133,-42,64,165,242)):
        y = [1510,1570,1600,1578,1582,1567][i]
        sign = -1 if x<0 else 1
        # Follow the whorl. Alternate the partings near the tips so the
        # six small locks converge and overlap above the neckline.
        turn = [-53, 65, 140, -64, 46, 67][i]
        path = [(x*.58,1077,-315,23,18),(x*.74,1236,-352,81,74),
                (x*.93,1369,-397,91,93),(x,1450,-425,76,88),
                (x+turn*.30,y-37,-471,43,41),(x+turn,y+12,-515,.5,.5)]
        sweep(surface,atlas,"nape" if i%2 else "dark",path,azimuth=180,mural=atlas.from_study("tuft"),
              roll=sign*28,steps=21,sides=12)

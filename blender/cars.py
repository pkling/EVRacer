"""KAIDO K-4 rally hatch and MIRAI S9 grand tourer, from one shared recipe. python3 blender/cars.py k4|s9 [--thumb | --preview <dir> [views]] [--fast]
A closed spline shell is trimmed into panels exactly like the NA-01; lights, trim and aero are then placed by casting rays at it."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.dirname(HERE)); sys.path.insert(0, HERE)
from lib import *
from parts import *
ID = sys.argv[1]; HATCH = ID == 'k4'; FAST = '--fast' in sys.argv; reset(); K = Kit()
D = dict(k4=dict(ax=1.27, tr=.80, R=.335, W=.245, rim=.248, arch=.385, flare=(.052, .085), paint=(.75, .13, .02)),
         s9=dict(ax=1.50, tr=.84, R=.355, W=.255, rim=.280, arch=.392, flare=(.016, .05), paint=(.02, .16, .13)))[ID]
AX, TR, R, ARCH = D['ax'], D['tr'], D['R'], D['arch']; A = lambda V: np.abs(V[:, 1]); xz = lambda V: (V[:, 0], V[:, 2])

# ===================== BODY SHELL =====================
# station: x, centre height, shoulder height, shoulder half-width, widest half-width, its height, sill half-width, floor height
ST = [(1.965,.745,.725,.72,.82,.56,.79,.19), (1.90,.785,.765,.755,.85,.57,.82,.165), (1.62,.845,.825,.775,.865,.59,.84,.15), (1.27,.88,.86,.785,.87,.60,.85,.145), (.95,.91,.885,.795,.868,.61,.85,.145),
      (.5,.925,.90,.81,.866,.61,.85,.145), (0,.935,.915,.82,.866,.61,.85,.145), (-.5,.945,.93,.82,.868,.62,.85,.145), (-.95,.955,.945,.815,.874,.63,.85,.15), (-1.27,.96,.95,.805,.876,.63,.85,.16),
      (-1.62,.96,.95,.79,.87,.63,.84,.19), (-1.86,.95,.94,.775,.855,.62,.82,.24), (-1.935,.93,.92,.75,.835,.61,.79,.28)] if HATCH else [
      (2.33,.585,.575,.60,.76,.45,.76,.19), (2.27,.63,.62,.70,.84,.47,.83,.165), (2.0,.72,.72,.75,.90,.51,.88,.15), (1.70,.785,.80,.775,.925,.54,.90,.14), (1.42,.83,.84,.78,.93,.55,.90,.14),
      (1.0,.875,.845,.785,.905,.55,.885,.14), (.45,.885,.85,.795,.895,.55,.88,.14), (-.2,.89,.865,.80,.895,.56,.88,.14), (-.8,.91,.90,.80,.91,.57,.885,.145), (-1.3,.94,.945,.80,.935,.59,.895,.15),
      (-1.65,.95,.95,.79,.935,.60,.89,.18), (-2.05,.945,.93,.76,.905,.60,.85,.26), (-2.27,.945,.93,.71,.86,.60,.80,.34), (-2.33,.935,.92,.67,.82,.61,.76,.38)]
def section(x, zt, ze, we, wm, zm, wl, zf):
    return np.array([(x, 0, zt), (x, .45 * we, zt), (x, .82 * we, (zt + 2 * ze) / 3), (x, we, ze), (x, we + .025, ze - .04), (x, (we + 2.4 * wm) / 3.4, zm + .10), (x, wm, zm), (x, wm - .01, zm - .12), (x, wl, .30 if zf < .24 else zf + .10), (x, wl, zf + .035), (x, wl - .03, zf), (x, .5 * wl, zf - .005), (x, 0, zf - .005)])
def closed(s, dx): # nose or tail face: the outline folds on to a horizontal line
    o = section(*s); zc = .5 * (s[2] + s[7]); r = lambda y, z, d: np.stack([o[:, 0] + d, o[:, 1] * y, zc + (o[:, 2] - zc) * z], 1); return [r(.45, 0, dx), r(.86, .72, dx * .8), r(.985, .955, dx * .35)]
net = np.stack(closed(ST[0], .035) + [section(*s) for s in ST] + closed(ST[-1], -.035)[::-1])
def push(P):
    d = np.zeros(len(P)); a, w = D['flare']; side = np.clip((P[:, 1] - .72) / .10, 0, 1)
    for ax in (AX, -AX):
        r = np.maximum(np.hypot(P[:, 0] - ax, P[:, 2] - R) - ARCH, 0); d += a * (np.exp(-(r / w) ** (5 if HATCH else 1.6)))
    x, z = P[:, 0], P[:, 2]; zl = (.76 + .02 * x if HATCH else .665 - .045 * x); w2 = np.clip((AX - .42 - np.abs(x)) / .18, 0, 1)
    d += .013 * w2 * np.exp(-np.abs(z - zl) / .03) - (.022 if HATCH else .030) * w2 * np.exp(-((z - (.42 if HATCH else .38)) / .10) ** 2); return d * side
S, probe = shell(net, *((130, 70) if FAST else (200, 100)), push)
nose = lambda y, z, l=.0: probe((4, y, z), (-1, 0, 0), l); rear = lambda y, z, l=.0: probe((-4, y, z), (1, 0, 0), l); flank = lambda x, z, l=0., s=1: probe((x, 3 * s, z), (0, -s, 0), l); deck = lambda x, y, l=0.: probe((x, y, 3), (0, 0, -1), l)

side = lambda poly, r=.02, y0=.62: lambda V: np.where(A(V) > y0 - .02, np.maximum(sd_poly(*xz(V), poly, r), y0 - A(V)), .05)
topc = lambda poly, r=.02, z0=.55: lambda V: np.where(V[:, 2] > z0, sd_poly(V[:, 0], V[:, 1], poly, r), .05)
face = lambda poly, x0, r=.012: lambda V: np.where(V[:, 0] * np.sign(x0) > abs(x0), sd_poly(V[:, 1], V[:, 2], poly, r), .05)
arch = lambda V: np.maximum(np.minimum(np.hypot(V[:, 0] - AX, V[:, 2] - R), np.hypot(V[:, 0] + AX, V[:, 2] - R)) - ARCH, .64 - A(V))
sym = lambda p: p + [(x, -y) for x, y in p[::-1]]; wide = lambda p: p + [(-y, z) for y, z in p[::-1]]
split = lambda V: V[:, 2] - (.215 if HATCH else .20) - .12 * np.clip((-AX - .25 - V[:, 0]) / .4, 0, 1)
if HATCH:
    cuts = dict(cabin=topc([(.93,-.70),(.93,.70),(-1.70,.70),(-1.70,-.70)], .02, .7), door=side([(.80,.25),(.84,.80),(.80,1.1),(-.36,1.1),(-.42,.80),(-.40,.25)]), hood=topc(sym([(1.80,.60),(1.0,.68)]), .02, .72),
        scoop=topc(sym([(1.36,.24),(1.22,.27)]), .012, .7), mask=face(wide([(.70,.71),(.76,.60),(.70,.56)]), 1.75), grille=face(wide([(.46,.42),(.54,.26)]), 1.75), duct=lambda V: np.where(V[:, 0] > 1.7, sd_poly(A(V), V[:, 2], [(.60,.44),(.74,.44),(.72,.28),(.64,.28)], .012), .05),
        tailm=face(wide([(.72,.87),(.78,.70),(.72,.66)]), -1.75), plate=face(wide([(.27,.58),(.24,.44)]), -1.75), vent=side([(.90,.72),(.86,.50),(.80,.50),(.82,.72)], .008), gate=face(wide([(.70,1.2),(.70,.60),(.62,.42)]), -1.72))
    open_ = ['scoop', 'grille', 'duct', 'vent']; screen = ['mask', 'tailm']
else:
    cuts = dict(cabin=topc(sym([(.98,.66),(-1.30,.64),(-1.72,.44)]), .02, .7), door=side([(.86,.22),(.90,.66),(.78,1.1),(-.28,1.1),(-.34,.70),(-.30,.22)]), rdoor=side([(-.29,.22),(-.33,.70),(-.27,1.1),(-1.0,1.1),(-1.16,.80),(-.98,.60),(-.92,.22)]), hood=topc(sym([(2.12,.42),(1.7,.60),(1.04,.67)]), .02, .6),
        grille=face(wide([(.60,.31),(.66,.22)]), 2.0), duct=lambda V: np.where(V[:, 0] > 1.9, sd_poly(A(V), V[:, 2], [(.71,.45),(.80,.45),(.79,.25),(.74,.25)], .01), .05), tailm=face(wide([(.62,.85),(.74,.80),(.72,.74),(.40,.755)]), -2.05, .008),
        vent=side([(1.02,.70),(.99,.42),(.95,.42),(.965,.70)], .006), lid=lambda V: np.where((V[:, 0] < -1.76) & (V[:, 2] > .80), np.maximum(A(V) - .60, V[:, 0] + 1.80), .05))
    open_ = ['grille', 'duct', 'vent']; screen = ['tailm']
B = {k: 1 << i for i, k in enumerate(['arch', 'split', *cuts])}; S.cut(arch, 1); S.cut(split, 2)
for k, f in cuts.items(): S.cut(f, B[k])
has = lambda k: (S.R & B[k]) > 0; solid = ~has('arch') & ~has('cabin'); taken = ~solid
def cavity(m, d, material): v, f, n = S.region(m); K.add(material, v - n * d, f, n)
for k in open_: m = has(k) & ~taken; cavity(m, .06, 'mesh' if k == 'grille' else 'black'); taken |= m
for k in screen: m = has(k) & ~taken; v, f, n = S.region(m); K.add('black_gloss', *panel(v - n * .006, f, n, gap=.001, depth=.02, bevel=.002)); taken |= m
m = has('split') & ~taken; v, f, n = S.region(m); K.add('carbon', *panel(v, f, n, gap=.001, depth=.02, bevel=.003)); taken |= m
for k in [k for k in cuts if k not in open_ + screen + ['cabin']] + [None]:
    m = ~taken & (has(k) if k else True); taken |= m
    if m.sum(): v, f, n = S.region(m); K.add('paint', *panel(v, f, n, gap=.0018, depth=.03, bevel=.0045))

# ===================== GREENHOUSE =====================
# station: x, roof height, roof half-width, belt half-width, belt height
GS = [(1.04,.88,.56,.70,.86), (.93,.93,.60,.715,.87), (.62,1.18,.60,.735,.89), (.38,1.36,.585,.745,.90), (.10,1.415,.585,.75,.905), (-.5,1.43,.585,.755,.92), (-1.05,1.42,.58,.75,.93), (-1.45,1.40,.57,.735,.94), (-1.66,1.36,.56,.72,.94), (-1.74,1.16,.57,.71,.94), (-1.82,.98,.58,.70,.93), (-1.85,.90,.58,.68,.90)] if HATCH else [
      (1.20,.84,.52,.68,.82), (1.05,.89,.58,.70,.84), (.70,1.07,.58,.715,.85), (.36,1.225,.55,.72,.855), (0,1.30,.53,.725,.86), (-.45,1.31,.52,.725,.87), (-.95,1.245,.49,.71,.885), (-1.40,1.10,.45,.67,.90), (-1.75,.985,.40,.60,.91), (-1.95,.925,.36,.52,.89)]
def gsec(x, zr, wr, wb, zb): mx = lambda t: (x, wr + (wb - wr) * t, (zr - .05) + (zb - zr + .05) * t); return np.array([(x, 0, zr + .012), (x, .5 * wr, zr + .008), (x, .85 * wr, zr - .004), (x, wr, zr - .035), mx(.22), mx(.6), mx(1.), (x, wb, zb - .07)])
G, _ = shell(np.stack([gsec(*g) for g in GS]), *((90, 40) if FAST else (150, 64)))
if HATCH: win = [(.70,.955), (.24,1.315), (-1.02,1.325), (-1.20,.985)]; ws = lambda V: np.where(V[:, 0] > .15, sd_poly(V[:, 1], V[:, 2], wide([(.50,1.335), (.62,.93)]), .015), .05); rw = lambda V: np.where(V[:, 0] < -1.5, sd_poly(V[:, 1], V[:, 2], wide([(.48,1.33), (.56,1.01)]), .02), .05); roof = topc(sym([(-.02,.42),(-1.2,.42)]), .03, 1.3)
else: win = [(.84,.905), (.36,1.145), (-.10,1.215), (-.60,1.205), (-1.16,1.03), (-1.36,.945), (-1.1,.915)]; ws = lambda V: np.where(V[:, 0] > .12, A(V) - (.50 - .06 * np.clip((1 - V[:, 0]) / .9, 0, 1)), .05); rw = lambda V: np.where((V[:, 0] < -.62) & (V[:, 0] > -1.80), np.maximum(A(V) - (.40 + .10 * np.clip((V[:, 0] + 1.8) / 1.2, 0, 1)), np.maximum(V[:, 0] + .64, -1.78 - V[:, 0])), .05); roof = topc(sym([(.04,.40),(-.54,.40)]), .03, 1.1)
G.cut(lambda V: np.where(A(V) > .36, sd_poly(*xz(V), win, .012), .05), 1); G.cut(ws, 2); G.cut(rw, 4); G.cut(roof, 8); G.cut(lambda V: V[:, 2] - .845, 16); keep = (G.R & 16) == 0
for bit in (1, 2, 4, 8):
    m = keep & ((G.R & 15) == bit)
    if m.sum(): v, f, n = G.region(m); K.add('glass', *panel(v, f, n, gap=.002, depth=.012, bevel=.0025))
v, f, n = G.region(keep & ((G.R & 15) == 0)); K.add('paint' if not HATCH else 'paint', *panel(v, f, n, gap=.0015, depth=.02, bevel=.004))
gb = BVHTree.FromPolygons(G.V.tolist(), G.F.tolist()); gside = lambda x, z, s: np.array(gb.ray_cast(Vector((x, 3 * s, z)), Vector((0, -s, 0)))[0])
for s in (1, -1): # window pillars and belt trim
    for x in ((-.36,) if HATCH else (-.33,)):
        zs = np.linspace(.985 if HATCH else .92, 1.31 if HATCH else 1.20, 8); K.sweep('black_gloss', np.array([gside(x, z, s) for z in zs]), rrect(.055, .006, .002), up=(0, s, .3))
    xs = np.linspace(.66, -1.15, 24) if HATCH else np.linspace(.80, -1.30, 24); K.sweep('accent_dim' if not HATCH else 'black_gloss', np.array([gside(x, (.945 if HATCH else .900), s) for x in xs]) + [0, s * .002, 0], rrect(.006, .008, .002), up=(0, s, 0))

# ===================== INTERIOR =====================
K.box('interior', (-.3, 0, .30), (2.4, 1.40, .04), .01); K.sweep('interior', [(.78, y, .80) for y in (-.62, -.3, 0, .3, .62)], rrect(.34, .13, .05), up=(0, 0, 1)); K.box('screen', (.60, .12, .885), (.008, .95 if not HATCH else .70, .085), .003, rot=(0, -.2, 0))
for x0 in ((0, -.88) if not HATCH else (0,)):
    for y in (.35, -.35):
        z0 = .08 if HATCH else 0; seat = [(.42 + x0,.38 + z0), (.42 + x0,.47 + z0), (.30 + x0,.50 + z0), (-.02 + x0,.44 + z0), (-.10 + x0,.50 + z0), (-.25 + x0,.95 + z0), (-.28 + x0,1.06 + z0), (-.37 + x0,1.06 + z0), (-.35 + x0,.80 + z0), (-.22 + x0,.40 + z0), (-.10 + x0,.36 + z0)]; K.extrude('interior', seat, -y - .20, -y + .20, 'xz', .03)
th = np.linspace(0, 2 * math.pi, 32); K.sweep('interior', np.stack([.46 + .06 * np.sin(th), .35 + np.cos(th) * .16, .86 + np.sin(th) * .14], 1), circle(.013, 8), up=(1, 0, .3), caps=False)
if HATCH: # roll cage
    for x in (-.55, -1.45): K.sweep('metal', curve([(x,-.60,.4), (x,-.60,1.2), (x,-.44,1.375), (x,.44,1.375), (x,.60,1.2), (x,.60,.4)], 40), circle(.02, 8), up=(1, 0, 0))
    for s in (1, -1): K.sweep('metal', [(-.55, .5 * s, 1.34), (-1.0, .5 * s, .95), (-1.45, .5 * s, .6)], circle(.018, 8), up=(0, 1, 0))

# ===================== LIGHTS =====================
def strip(m, pts, w, h, up, n=70): K.sweep(m, curve(pts, n), rrect(w, h, min(w, h) * .3), up=up)
if HATCH: # square pixels behind smoked panels
    for s in (1, -1):
        for i in range(3):
            for j in range(2): p = nose(s * (.42 + i * .115), .607 + j * .058, .006); K.box('head' if i else 'drl', p, (.016, .088, .040), .005, rot=(0, 0, -s * .04)); K.box('metal', p - [.004, 0, 0], (.012, .100, .052), .005)
        for i in range(5):
            for j in range(3): p = rear(s * (.34 + i * .083), .698 + j * .062, .005); K.box('tail' if j == 2 or i == 4 else 'brake' if j == 1 else 'tail_dim', p, (.014, .064, .044), .005)
        p = nose(s * .69, .36); K.box('accent', p + [-.012, 0, .07], (.012, .10, .010), .003)
    for i in range(7): K.box('accent', nose((i - 3) * .085, .637, .004), (.012, .060, .010), .002)
    for i in range(6): K.box('tail_dim', rear((i - 2.5) * .085, .822, .004), (.010, .060, .012), .002)
else: # one unbroken line at each end
    yy = np.linspace(-.80, .80, 61); front = np.array([nose(y, .600 - .035 * abs(y / .8) ** 2, .003) if abs(y) < .66 else nose(math.copysign(.66 + (abs(y) - .66) * .9, y), .5762 - .02 * (abs(y) - .66), .003) for y in yy]); K.sweep('drl', front, rrect(.010, .008, .003), up=(0, 0, 1)); K.sweep('black_gloss', front - [.012, 0, 0], rrect(.03, .026, .008), up=(0, 0, 1))
    for s in (1, -1):
        for i in range(4): p = nose(s * (.50 + i * .072), .535 - .004 * i, .001); K.box('black_gloss', p, (.03, .060, .030), .006, rot=(0, 0, -s * .3)); K.box('head', p + [.013, 0, 0], (.012, .046, .012), .003, rot=(0, 0, -s * .3))
        for i in range(12): K.box('brake', rear(s * (.10 + i * .044), .792 + .012 * (i / 11), .003), (.014, .010, .030), .002)
    yy = np.linspace(-.73, .73, 61); bar = np.array([rear(y, .825 - .035 * abs(y / .73) ** 3, .004) for y in yy]); K.sweep('tail', bar, rrect(.012, .012, .004), up=(0, 0, 1))
for i in range(4): K.box('rain', (ST[-1][0] - .012, 0, .30 + i * .026 if HATCH else .385 + i * .02), (.03, .08 - .012 * i, .013), .002)

# ===================== AERO, TRIM =====================
nx = ST[0][0]; ys = np.linspace(-.86, .86, 41); lip = nx + (.075 if HATCH else .055) - (.16 if HATCH else .30) * np.abs(ys / .86) ** 3
K.extrude('carbon', list(np.stack([lip, ys], 1)) + list(np.stack([ys * 0 + nx - .5, ys], 1))[::-1], .118, .134, 'xy', .003)
for i in range(3 if HATCH else 4): z = (.29 + i * .05) if HATCH else (.225 + i * .028); K.box('carbon' if HATCH else 'black_gloss', nose(0, z) - [.022, 0, 0], (.03, .96 if HATCH else 1.24, .006), .002)
tx = ST[-1][0]; prof = curve([(-AX - .05,.135), (-AX - .25,.15), (tx + .12,.24 if HATCH else .28), (tx - .05,.33 if HATCH else .40)], 18); w = .60
v = np.array([(x, y, z) for x, z in prof for y in np.linspace(-w, w, 9)]); f = tri(grid_faces(18, 9)); nn = vnormals(v, f); f = f if nn[:, 2].sum() < 0 else f[:, ::-1]; K.add('carbon', v, f); K.add('carbon', v + [0, 0, .006], f[:, ::-1])
for y in (-.56, -.34, -.14, .14, .34, .56): zz = .33 if HATCH else .40; K.extrude('carbon', [(-AX - .1,.135), (tx + .1,.17), (tx - .07,zz - .10), (tx - .05,zz + .02), (tx + .15,zz - .02), (-AX - .2,.17)], -y - .006, -y + .006, 'xz', .002)
for s in (1, -1):
    px = np.linspace(AX - .43, -AX + .43, 24); K.sweep('carbon', np.stack([px, px * 0 + s * (.885 if HATCH else .905), px * 0 + .15], 1), rrect(.09, .014, .005), up=(0, 0, 1)); K.sweep('accent', np.stack([px[2:-2], px[2:-2] * 0 + s * (.932 if HATCH else .952), px[2:-2] * 0 + .15], 1), rrect(.003, .005, .001), up=(0, 0, 1))
    for ax in (AX, -AX): # arch liners
        lo, hi = sorted((s * .62, s * (.90 if HATCH else .885 if ax > 0 else .90))); K.lathe('black', [(ARCH + .012, lo), (ARCH + .012, hi)], 40, 'y', (ax, 0, R), arc=(-.35, math.pi + .35)); K.lathe('black', [(.001, s * .625), (ARCH + .012, s * .625)][::s], 32, 'y', (ax, 0, R))
    for x in ((-.24,) if HATCH else (-.16, -.86)): p = flank(x, .80 if HATCH else .765, .002, s); K.box('black_gloss', p, (.17, .010, .022), .004); K.box('accent_dim', p + [0, s * .006, -.009], (.15, .002, .002), 0)
    # mirrors
    m0 = np.array([.70, s * .72, .955 if HATCH else .905]); st = curve([m0, m0 + [0, s * .10, .03], m0 + [-.03, s * .19, .05]], 10); K.sweep('carbon', st, rrect(.05, .012, .005), up=(0, 0, 1))
    if HATCH: K.box('paint', m0 + [-.02, s * .20, .080], (.10, .16, .11), .022); K.box('glass', m0 + [-.072, s * .20, .080], (.008, .135, .085), .003)
    else: a = np.linspace(0, 1, 12); K.sweep('paint', np.stack([m0[0] + .05 - .20 * a, a * 0 + s * .925, a * 0 + m0[2] + .055], 1), rrect(.075, .05, .02, 5), up=(0, 0, 1), scale=np.maximum(np.sin(np.pi * np.clip(a, .02, .98) ** .7) ** .55, .05))
if HATCH:
    # roof spoiler with end plates, bonnet scoop hood, mud flaps, tow strap, riveted flares, roof vent
    K.extrude('paint', [(-1.48,1.375), (-1.58,1.402), (-1.96,1.425), (-1.98,1.41), (-1.66,1.345)], -.56, .56, 'xz', .006); K.box('tail', (-1.975, 0, 1.408), (.012, .46, .010), .003)
    for s in (1, -1): K.extrude('carbon', [(-1.56,1.375), (-1.68,1.445), (-2.00,1.465), (-2.00,1.34), (-1.80,1.28), (-1.64,1.27)], -s * .572 - .007, -s * .572 + .007, 'xz', .003)
    K.box('carbon', (-1.24, 0, 1.445), (.26, .34, .035), .012); K.box('black', (-1.12, 0, 1.448), (.03, .29, .022), .004)
    z = deck(1.30, 0)[2]; K.extrude('paint', [(1.40,z - .02), (1.34,z + .035), (1.20,z + .038), (1.02,z + .012), (1.00,z - .02)], -.29, .29, 'xz', .010); K.box('black', (1.385, 0, z + .012), (.02, .48, .03), .004)
    for s in (1, -1):
        for ax in (AX, -AX): K.box('black', (ax - .43, s * .85, .22), (.012, .20, .20), .003)
        for i in range(3): p = deck(1.12 - i * .055, s * .48, -.002); K.box('carbon', p, (.034, .20, .012), .003, rot=(0, .25, 0))
        for ax in (AX, -AX):
            for q in np.linspace(.35, math.pi - .35, 7): x, zz = ax + math.cos(q) * (ARCH + .045), R + math.sin(q) * (ARCH + .045); K.box('metal', flank(x, zz, .001, s), (.011, .006, .011), .002)
    p = nose(-.36, .235, .01); K.box('accent', p, (.05, .028, .06), .006)
else:
    # ducktail, rear blade, bonnet creases
    sp = np.array([deck(-2.24, y, .006) for y in np.linspace(-.64, .64, 41)]); K.sweep('carbon', sp + [-.02, 0, .008], rrect(.12, .012, .005), up=(0, 0, 1))
    for s in (1, -1): K.sweep('carbon', curve([rear(s * .70, .66, .006), rear(s * .735, .56, .006), rear(s * .71, .46, .006)], 20), rrect(.012, .03, .004), up=(0, 1, 0))
    p = deck(2.10, 0, .001); K.extrude('metal', [(p[0]+.03, 0), (p[0]-.02, .035), (p[0]-.008, 0), (p[0]-.02, -.035)], p[2] - .004, p[2] + .005, 'xy', .0015)
K.box('carbon', (0, 0, .150), (2 * AX - .9, 1.60, .02), .004); K.box('black', (0, 0, .24), (2 * AX - .9, 1.55, .14), .02)
for s in (1, -1): K.box('black', (s * AX, 0, .36), (.8, 1.18, .30), .05)

# ===================== WHEELS =====================
def rally(R, W, rr): # deep-dish turbofan
    k = wheel_base(R, W, rr); h = W / 2; k.lathe('paint', [(rr - .030, h * .60), (rr - .020, h * .93), (rr - .034, h * .95), (rr - .060, h * .74), (.075, h * .60), (.070, h * .70), (.045, h * .80), (.001, h * .80)], 64)
    for i in range(20):
        a = 2 * math.pi * i / 20; r_ = np.linspace(.092, rr - .062, 6); q = a + .28 * (r_ - .09) / .12; K_ = np.stack([r_ * np.cos(q), h * (.63 + .14 * (r_ - .09) / .12), r_ * np.sin(q)], 1); k.sweep('black', K_, rrect(.016, .010, .003), up=(0, 1, 0), scale=np.stack([np.linspace(.6, 1.5, 6), np.ones(6)], 1))
    for i in range(5): a = 2 * math.pi * i / 5; k.lathe('metal', [(.010, h * .70), (.010, h * .82), (.007, h * .85), (.001, h * .85)], 8, center=(.050 * math.cos(a), 0, .050 * math.sin(a)))
    return k
def aero(R, W, rr): # near-solid disc with ten slim slots and a lit rim
    k = wheel_base(R, W, rr); h = W / 2; k.lathe('rim', [(rr - .012, h * .62), (rr - .010, h * .90), (rr - .022, h * .93), (rr - .05, h * .90), (.09, h * .76), (.06, h * .80), (.03, h * .84), (.001, h * .84)], 80)
    for i in range(10):
        a = 2 * math.pi * i / 10; r_ = np.linspace(.105, rr - .035, 10); q = a + .5 * ((r_ - .1) / .16) ** 1.3; k.sweep('black_gloss', np.stack([r_ * np.cos(q), h * (.768 + .14 * (r_ - .09) / (rr - .14)), r_ * np.sin(q)], 1), rrect(.022, .008, .003), up=(0, 1, 0), scale=np.stack([np.linspace(.5, 1.5, 10), np.ones(10)], 1))
    k.lathe('accent', [(rr - .026, h * .930), (rr - .023, h * .944), (rr - .020, h * .930)], 80); return k
M = materials(); rays = 0 if FAST else 14; w = (rally if HATCH else aero)(R, D['W'], D['rim']); c = caliper(R, D['rim'])
sets = dict(body=K.build('body', M, ao_dist=.6, ao_rays=rays, ao_floor=0), wheelF=w.build('wheelF', M, ao_dist=.12, ao_rays=rays), caliperF=c.build('caliperF', M, ao_dist=.12, ao_rays=rays))
print('TRIS', {k: sum(len(o.data.polygons) for o in v) for k, v in sets.items()})
finish(ID, sets, M, dict(F=(AX, R, TR), R=(-AX, R, TR)), D['paint'])

"""APEX NA-01: fully modelled electric hypercar. x forward, y left, z up, metres. python3 blender/car.py [--preview]"""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.dirname(HERE)); sys.path.insert(0, HERE)
from lib import *
PREVIEW = '--preview' in sys.argv; FAST = '--fast' in sys.argv
AX_F, AX_R, WZ_F, WZ_R, R_F, R_R = 1.36, -1.36, .345, .358, .345, .358
ARCH_F, ARCH_R = .392, .405
reset(); K = Kit()

# ===================== BODY SURFACE =====================
# columns: longerons from centreline round to the floor; rows: stations nose -> tail  (x, y, z)
def col(xs, ys, zs): return np.stack([xs, ys, zs], 1)
X = np.array([2.30, 2.24, 2.02, 1.70, 1.36, 1.02, .62, .10, -.45, -.95, -1.36, -1.75, -2.05, -2.20])
o = np.ones_like(X)
L = [
 col(X,                                       o * 0,  [.40,.44,.53,.62,.70,.78,.84,.86,.87,.89,.92,.94,.935,.925]),
 col(X,                                       o * .30, [.40,.44,.53,.62,.70,.775,.83,.85,.86,.885,.92,.94,.935,.925]),
 col(X - [.01,.01,.01,0,0,0,0,0,0,0,0,0,0,0], np.minimum(o*.60, [.52,.55,.58,.60,.60,.60,.60,.60,.60,.60,.60,.60,.60,.60]), [.395,.44,.53,.63,.715,.755,.78,.79,.80,.845,.89,.915,.915,.905]),
 col(X - [.05,.05,.04,0,0,0,0,0,0,0,0,0,0,0], [.66,.69,.74,.76,.78,.78,.77,.76,.76,.77,.78,.78,.77,.76], [.39,.445,.58,.755,.845,.80,.745,.735,.77,.90,.985,.985,.955,.93]),
 col(X - [.11,.10,.08,.03,0,0,0,0,0,0,0,0,.0,.0], [.76,.81,.87,.91,.93,.92,.89,.87,.87,.92,.955,.95,.91,.88], [.38,.435,.565,.745,.85,.79,.72,.705,.735,.885,.985,.985,.945,.915]),
 col(X - [.20,.18,.13,.05,0,0,0,0,0,0,0,0,.02,.02], [.80,.86,.94,.985,1.01,.985,.945,.92,.92,.985,1.035,1.02,.965,.925], [.36,.40,.49,.63,.73,.69,.64,.625,.65,.76,.85,.86,.85,.84]),
 col(X - [.22,.20,.15,.06,0,0,0,0,0,0,0,0,.03,.03], [.81,.875,.95,.99,1.0,.955,.89,.84,.83,.94,1.02,1.01,.955,.92], [.32,.34,.40,.48,.54,.53,.50,.48,.49,.56,.62,.66,.70,.71]),
 col(X - [.20,.18,.14,.06,0,0,0,0,0,0,0,0,.03,.03], [.80,.865,.945,.985,.985,.95,.90,.865,.86,.93,.995,.985,.93,.90], [.27,.28,.31,.34,.36,.35,.34,.33,.33,.37,.42,.48,.55,.58]),
 col(X - [.16,.15,.12,.05,0,0,0,0,0,0,0,0,.03,.03], [.78,.845,.93,.98,.98,.975,.97,.965,.965,.97,.98,.965,.91,.88], [.21,.21,.215,.215,.215,.215,.215,.215,.215,.22,.25,.34,.44,.48]),
 col(X - [.14,.13,.12,.05,0,0,0,0,0,0,0,0,.03,.03], [.74,.80,.89,.94,.95,.95,.95,.95,.95,.95,.95,.93,.88,.85], [.15,.15,.145,.14,.14,.14,.14,.14,.14,.15,.18,.29,.41,.45]),
 col(X - [.12,.12,.12,.05,0,0,0,0,0,0,0,0,.03,.03], [.60,.65,.72,.76,.78,.80,.80,.80,.80,.80,.78,.76,.74,.72], [.13,.13,.125,.12,.12,.12,.12,.12,.12,.13,.16,.27,.40,.44]),
]
net = np.stack(L, 1)
NU, NV = (150, 70) if FAST else (230, 104)
P = surface(net, NU, NV)
V = P.reshape(-1, 3)
# arch flares + crisp character lines pushed out of the smooth surface
def flares(V):
    side = np.clip((np.abs(V[:, 1]) - .70) / .16, 0, 1); d = np.zeros(len(V))
    for ax, wz, R in [(AX_F, WZ_F, ARCH_F), (AX_R, WZ_R, ARCH_R)]:
        r = np.hypot(V[:, 0] - ax, V[:, 2] - wz) - R
        d += .014 * np.exp(-(np.maximum(r, 0) / .035) ** 1.6)
    return d * side
def crease(V):
    # sharp shoulder line running from the front arch into the rear haunch
    x, z = V[:, 0], V[:, 2]; zl = .605 + .035 * (x - .9) ** 2 * .35 - .03 * x
    w = np.clip((.95 - x) / .25, 0, 1) * np.clip((x + .92) / .25, 0, 1) * (np.abs(V[:, 1]) > .7)
    return .012 * w * np.exp(-np.abs(z - zl) / .035)
V = V.copy(); sg = np.sign(V[:, 1] + 1e-9); V[:, 1] += sg * (flares(V) + crease(V))
q = grid_faces(NU, NV)
n = vnormals(V, tri(q))
if (n[:, 2] * (V[:, 2] > .6)).sum() < 0: q = q[:, ::-1]
c0 = V[:, 1] < 1e-6; V[c0, 1] = 0
F = tri(q); N = vnormals(V, F); N[c0, 1] = 0; N /= np.linalg.norm(N, axis=1)[:, None]
# mirror + weld centreline
nv = len(V); Vm = V * [1, -1, 1]; Nm = N * [1, -1, 1]; mp = np.arange(nv) + nv; mp[np.flatnonzero(c0)] = np.flatnonzero(c0)
S = Surf(np.concatenate([V, Vm]), np.concatenate([F, mp[F][:, ::-1]]), np.concatenate([N, Nm]))
A = lambda V: np.abs(V[:, 1])
big = lambda c, f: np.where(c, f, .05)

# ---------- cut fields ----------
def arch(V):
    f = np.hypot(V[:, 0] - AX_F, V[:, 2] - WZ_F) - ARCH_F; r = np.hypot(V[:, 0] - AX_R, V[:, 2] - WZ_R) - ARCH_R
    return np.maximum(np.minimum(f, r), .70 - A(V))
def can_half(x):  # half-width of the cockpit opening
    t = np.clip((x + 1.62) / 2.62, 0, 1); return .69 * np.clip(np.sin(math.pi * t ** 1.12) , 0, 1) ** .42
def cockpit(V):
    x = V[:, 0]; ok = (x > -1.60) & (x < .98) & (V[:, 2] > .5)
    return np.where(ok, np.maximum(A(V) - can_half(x) + .015, np.maximum(x - .97, -1.58 - x)), .05)
def under(V): return np.where(V[:, 2] < .45, .115 + .0 * V[:, 0] + (np.clip((A(V) - .8) / .1, 0, 1)) * -.0 - V[:, 2] * 0 - (A(V) < .0) * 1, .05)
up = lambda V: V[:, 2] > .40
top = lambda V, N=None: A(V) < .72
def sidep(poly, r, ymin=.70): return lambda V: np.where(A(V) > ymin - .02, np.maximum(sd_poly(V[:, 0], V[:, 2], poly, r), ymin - A(V)), .05)
def topp(poly, r, zmin=.3): return lambda V: np.where(V[:, 2] > zmin, sd_poly(V[:, 0], A(V), poly, r), .05)
door = [(.76,.27), (.80,.66), (.66,.90), (-.52,.95), (-.62,.72), (-.40,.42), (-.30,.27)]
intake = [(-.50,.60), (-.80,.69), (-.86,.62), (-.80,.40), (-.70,.34)]
sill = [(1.1,.205), (1.1,.0), (-1.1,.0), (-1.1,.205)]
hood = [(1.98,-.44), (1.98,.44), (1.50,.545), (1.02,.60), (.90,.70),(.80,.70),(.80,-.70),(.90,-.70),(1.02,-.60),(1.5,-.545)]
headl = [(2.06,.50), (2.10,.62), (1.93,.835), (1.60,.885), (1.72,.80), (1.90,.655)]
vent_f = [(1.22,.18), (1.30,.50), (1.16,.53), (1.08,.20)]
louvre = [(-1.52,.0), (-1.52,.50), (-1.98,.46), (-1.98,0)]
grille_l = lambda V: np.where((V[:, 0] > 1.6) & (A(V) < .60), np.maximum(sd_poly(V[:, 1], V[:, 2], [(-.44,.185),(.44,.185),(.50,.285),(-.50,.285)], .012), 1.75 - V[:, 0]), .05)
duct_f = lambda V: np.where((V[:, 0] > 1.55) & (A(V) > .5), np.maximum(sd_poly(A(V), V[:, 2], [(.655,.20),(.82,.20),(.88,.36),(.72,.345)], .012), 1.78 - V[:, 0]), .05)
splitl = lambda V: np.where(V[:, 2] < .3, np.where(V[:, 0] > -3, V[:, 2] - (.168 + .04 * np.clip((.98 - V[:, 0]) / .1, 0, 1) * np.clip((V[:, 0] + .95) / .1, 0, 1) + .16 * np.clip((-1.55 - V[:, 0]) / .6, 0, 1)), .05), .05)
port = lambda V: np.where((V[:, 1] > .7), np.hypot(V[:, 0] - .93, V[:, 2] - .665) - .045, .05)
tailcut = lambda V: V[:, 0] * 0 + .05
bumper_f = lambda V: np.where(V[:, 0] > 1.3, np.where(V[:, 2] < .72, np.maximum((V[:, 2] - (.47 + .55 * np.clip(1.93 - V[:, 0], 0, 1) * (A(V) > .8) + .0)), 1.36 - V[:, 0]), .05), .05)
B = dict(arch=1, cockpit=2, door=4, intake=8, hood=16, head=32, vent=64, louvre=128, grille=256, duct=512, split=1024, port=2048, bump=4096)
for nme, fn in [('arch', arch), ('cockpit', cockpit), ('split', splitl), ('door', sidep(door, .035, .60)), ('intake', sidep(intake, .02)), ('hood', topp(hood, .02, .45)),
                ('head', topp(headl, .008, .3)), ('vent', topp(vent_f, .012, .5)), ('louvre', topp(louvre, .02, .7)), ('grille', grille_l), ('duct', duct_f), ('port', port), ('bump', bumper_f)]:
    S.cut(fn, B[nme])
R = S.R; has = lambda k: (R & B[k]) > 0
solid = ~has('arch') & ~has('cockpit')
hole = has('intake') | has('head') | has('vent') | has('louvre') | has('grille') | has('duct')
carbon = has('split') & solid & ~hole
regs = {
 'hood': has('hood') & solid & ~hole & ~carbon, 'door': has('door') & ~has('hood') & solid & ~hole & ~carbon,
 'port': has('port') & solid & ~hole & ~carbon & ~has('door') & ~has('hood')}
regs['bump'] = has('bump') & solid & ~hole & ~carbon & ~regs['hood'] & ~regs['door'] & ~regs['port']
regs['main'] = solid & ~hole & ~carbon & ~regs['hood'] & ~regs['door'] & ~regs['port'] & ~regs['bump']
def clean(V, F): return F
for k, m in regs.items():
    if m.sum() == 0: continue
    v, f, nn = S.region(m); K.add('paint', *panel(v, f, nn, gap=.0016, depth=.03, bevel=.0045))
v, f, nn = S.region(carbon); K.add('carbon', *panel(v, f, nn, gap=.001, depth=.02, bevel=.003))
# cavities behind openings: same surface pushed inwards
def cavity(mask, d, m, scale=1):
    v, f, nn = S.region(mask); K.add(m, v - nn * d, f, nn)
    return v, f, nn
cavity(has('intake') & ~has('arch'), .085, 'black'); cavity(has('vent'), .05, 'black'); cavity(has('grille'), .07, 'black'); cavity(has('duct'), .10, 'black'); cavity(has('louvre'), .06, 'black')
cavity(has('head') & solid, .05, 'black')
v, f, nn = S.region(has('head') & solid); v2, f2, n2 = panel(v, f, nn, gap=.0015, depth=.01, bevel=.002); K.add('lens', v2 - n2 * .001, f2, n2)
# charge-port halo
def surf_pt(x, z=None, y=None, side=1):
    """nearest body point in side view (x,z) or top view (x,y)"""
    if z is not None: d = np.hypot(V0[:, 0] - x, V0[:, 2] - z) + (V0[:, 1] * side < .6) * 9
    else: d = np.hypot(V0[:, 0] - x, V0[:, 1] - y) + (V0[:, 2] < .38) * 9
    i = int(np.argmin(d)); return V0[i], N0[i]
V0 = np.concatenate([V, Vm]); N0 = np.concatenate([N, Nm])
def snap_side(x, z):
    P = surface(net, 400, 200) if not hasattr(snap_side, 'P') else snap_side.P; snap_side.P = P
    Q = P.reshape(-1, 3); m = Q[:, 1] > .6; Q = Q[m]; d = (Q[:, 0] - x) ** 2 + (Q[:, 2] - z) ** 2; i = np.argpartition(d, 6)[:6]; w = 1 / (d[i] + 1e-7); return (Q[i] * w[:, None]).sum(0) / w.sum()
def snap_top(x, y):
    P = snap_side.P if hasattr(snap_side, 'P') else surface(net, 400, 200); snap_side.P = P
    Q = P.reshape(-1, 3); m = Q[:, 2] > .37; Q = Q[m]; d = (Q[:, 0] - x) ** 2 + (Q[:, 1] - abs(y)) ** 2; i = np.argpartition(d, 6)[:6]; w = 1 / (d[i] + 1e-7); r = (Q[i] * w[:, None]).sum(0) / w.sum(); r[1] = r[1] * (1 if y >= 0 else -1); return r
ring = np.array([snap_side(.93 + .030 * math.cos(a), .665 + .030 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)])
K.sweep('accent_dim', ring, circle(.0016, 5), up=(0, 1, 0), caps=False)

# ===================== GREENHOUSE =====================
xs = np.array([1.12, .98, .72, .40, .05, -.30, -.70, -1.10, -1.45, -1.72])
def gl(y, z, dx=0): return np.stack([xs + dx, y, z], 1)
G = np.stack([
 gl(xs * 0,            [.74,.82,.985,1.125,1.185,1.185,1.14,1.06,.975,.925]),
 gl(xs * 0 + .20,      [.74,.82,.98,1.12,1.18,1.18,1.135,1.055,.97,.92]),
 gl([.40,.42,.44,.45,.46,.45,.42,.37,.31,.26], [.73,.81,.955,1.09,1.15,1.15,1.10,1.02,.945,.90], -.02),
 gl([.55,.56,.565,.565,.565,.55,.51,.45,.37,.30], [.72,.79,.91,1.035,1.09,1.09,1.045,.98,.92,.885], -.06),
 gl([.62,.645,.66,.665,.665,.65,.61,.53,.43,.34], [.70,.76,.84,.93,.97,.975,.955,.92,.89,.87], -.09),
 gl([.66,.69,.715,.725,.725,.715,.68,.60,.49,.38], [.66,.72,.77,.82,.84,.85,.86,.86,.86,.85], -.09),
 gl([.67,.70,.725,.735,.735,.725,.69,.61,.50,.39], [.60,.66,.69,.71,.72,.73,.75,.78,.79,.79], -.09)], 1)
gu, gv = (90, 44) if FAST else (140, 62)
Gp = surface(G, gu, gv).reshape(-1, 3); gq = grid_faces(gu, gv); gn = vnormals(Gp, tri(gq))
if gn[:, 2].sum() < 0: gq = gq[:, ::-1]; gn = -gn
cc = np.abs(Gp[:, 1]) < 1e-6; gn[cc, 1] = 0; gn /= np.linalg.norm(gn, axis=1)[:, None]
nv = len(Gp); mp = np.arange(nv) + nv; mp[np.flatnonzero(cc)] = np.flatnonzero(cc); gF = tri(gq)
C = Surf(np.concatenate([Gp, Gp * [1, -1, 1]]), np.concatenate([gF, mp[gF][:, ::-1]]), np.concatenate([gn, gn * [1, -1, 1]]))
sidewin = [(.86,.845), (.50,.985), (.12,1.072), (-.25,1.075), (-.62,1.01), (-.88,.935), (-.70,.905), (.2,.862)]
C.cut(lambda V: np.where(A(V) > .30, sd_poly(V[:, 0], V[:, 2], sidewin, .006), .05), 1)
wsh = lambda V: np.maximum(A(V) - (.545 - .13 * np.clip((.95 - V[:, 0]) / .9, 0, 1.3)), .30 - V[:, 0])
C.cut(lambda V: np.where(V[:, 2] > .7, wsh(V), .05), 2)
roofg = [(.22,-.30), (.22,.30), (-.42,.29), (-.42,-.29)]
C.cut(lambda V: sd_poly(V[:, 0], V[:, 1], roofg, .04), 4)
rearg = [(-.56,-.22), (-.56,.22), (-1.40,.15), (-1.40,-.15)]
C.cut(lambda V: sd_poly(V[:, 0], V[:, 1], rearg, .03), 8)
C.cut(lambda V: V[:, 2] - .70, 16)
r = C.R; ok = (r & 16) == 0; glass = ok & ((r & 15) > 0)
for bit, m in [(1, 'glass'), (2, 'glass'), (4, 'glass')]:
    k = ok & ((r & 15) == bit)
    if k.sum(): v, f, nn = C.region(k); K.add(m, *panel(v, f, nn, gap=.002, depth=.012, bevel=.0025))
v, f, nn = C.region(ok & ((r & 15) == 0)); K.add('paint', *panel(v, f, nn, gap=.0015, depth=.02, bevel=.004))
v, f, nn = C.region(ok & ((r & 8) > 0)); K.add('black', v - nn * .045, f, nn)
# spine louvres in the rear screen
for i in range(9):
    x = -.62 - i * .092; hw = .235 - .075 * (i / 9); d = np.abs(Gp[:, 0] - x) + Gp[:, 1]; z = Gp[np.argmin(d), 2]
    K.box('carbon', (x, 0, z - .012), (.075, hw * 2, .006), .0025, rot=(0, .32, 0))
# central rear spine fin
K.extrude('carbon', [(-.95,1.08), (-1.2,1.062), (-1.62,1.045), (-1.80,1.03), (-1.80,.93), (-1.3,.98), (-.95,1.05)], -.005, .005, 'xz', .002)

# ===================== INTERIOR =====================
K.box('interior', (.05, 0, .30), (2.0, 1.25, .04), .01)
K.sweep('interior', [(.70,-.60,.66), (.70,-.3,.705), (.70,0,.71), (.70,.3,.705), (.70,.60,.66)], rrect(.30, .14, .05), up=(0,0,1))
K.box('screen', (.545, 0, .745), (.008, .92, .085), .003, rot=(0, -.25, 0))
for y in (.33, -.33):
    seat = [(.42,.38), (.42,.47), (.30,.50), (-.02,.44), (-.10,.50), (-.27,.92), (-.31,1.0), (-.40,1.0), (-.36,.80), (-.22,.40), (-.10,.36)]
    K.extrude('interior', seat, -y - .20, -y + .20, 'xz', .03)
    for s in (-1, 1): K.extrude('interior', [(p[0] + .03, p[1] + .035) for p in seat[:-1]], -y + s * .20 - .035, -y + s * .20 + .035, 'xz', .02)
    K.box('accent_dim', (-.305, y, .93), (.012, .16, .01), .002)
th = np.linspace(0, 2 * math.pi, 40); sq = 1 / np.maximum(np.abs(np.cos(th)) ** 4 + np.abs(np.sin(th) * 1.25) ** 4, 1e-6) ** .25
wheelp = np.stack([.50 + .35 * np.sin(th) * sq * .14, .33 + np.cos(th) * sq * .155, .765 + np.sin(th) * sq * .13], 1)
K.sweep('interior', wheelp, circle(.013, 8), up=(1, 0, .3), caps=False)
K.box('interior', (.52, .33, .765), (.03, .24, .05), .01); K.box('screen', (.503, .33, .775), (.004, .09, .035), .001)

# ===================== FRONT =====================
def loft_plate(outer, inner, z, t, mat_='carbon'):
    poly = list(outer) + list(inner)[::-1]; K.extrude(mat_, poly, z - t / 2, z + t / 2, 'xy', .003)
ys = np.linspace(-.92, .92, 41); fx = 2.36 - .02 * np.cos(ys * 3) - .42 * np.abs(ys / .92) ** 3.2
loft_plate(np.stack([fx, ys], 1), np.stack([fx * 0 + 1.80, ys], 1), .112, .016)
for s in (1, -1):
    K.extrude('carbon', [(2.12,.115), (1.86,.115), (1.84,.235), (1.93,.235), (2.08,.155)], -s * .925 - .004, -s * .925 + .004, 'xz', .0015)
for z in (.215, .24, .265): K.box('carbon', (2.02 if z < .23 else 2.03, 0, z), (.05, .92, .005), .002)
for y in np.linspace(-.42, .42, 9): K.box('carbon', (2.02, y, .24), (.05, .005, .085), .002)
# headlights: four stacked LED blades + projector eyes, continuous DRL across the nose
for s in (1, -1):
    for i, (x, y) in enumerate([(1.985, .60), (1.93, .675), (1.865, .745), (1.79, .80)]):
        p = snap_top(x, y); p = p * [1, s, 1] + np.array([.0, 0, -.022])
        K.box('black', p + [-.01, 0, -.012], (.075, .062, .03), .008, rot=(0, .38, -s * .55))
        K.box('head', p + [.012, 0, .003], (.045, .052, .008), .003, rot=(0, .38, -s * .55))
    pts = np.array([snap_top(x, y) for x, y in [(2.075,.545), (2.07,.62), (2.0,.72), (1.90,.815), (1.78,.86), (1.64,.878)]]); pts = curve(pts, 26) * [1, s, 1] + [0, 0, -.004]
    K.sweep('drl', pts, rrect(.010, .008, .003), up=(0, 0, 1))
yy = np.linspace(-.50, .50, 41); pts = np.array([snap_top(2.115 - .04 * abs(y / .5) ** 2, y) for y in yy]) + [.004, 0, .001]
K.sweep('drl', pts, rrect(.007, .006, .002), up=(0, 0, 1))
# nose emblem
em = snap_top(2.03, 0); K.extrude('metal', [(em[0]+.04, 0), (em[0]-.03, .028), (em[0]-.012, 0), (em[0]-.03, -.028)], em[2] - .002, em[2] + .007, 'xy', .0015)
# hood vent vanes
for s in (1, -1):
    for i in range(4):
        x = 1.255 - i * .038; y = .345; z = snap_top(x, y)[2]; K.box('carbon', (x, s * y, z - .016), (.03, .33, .004), .0015, rot=(0, .5, s * .22))
# wiper
K.sweep('black_gloss', [(.93, -.30, .845), (.90, .0, .868), (.86, .28, .885)], rrect(.012, .012, .003), up=(0, 0, 1))

# ===================== SIDES =====================
for s in (1, -1):
    # side blade: carbon sill wing kicking up before the rear wheel
    px = np.linspace(.93, -.90, 30); py = .985 + .035 * np.sin(np.linspace(0, math.pi, 30)); pz = .128 + .0 * px
    K.sweep('carbon', np.stack([px, py * s, pz], 1), rrect(.10, .012, .005), up=(0, 0, 1))
    K.extrude('carbon', [(-.62,.125), (-.90,.125), (-.945,.33), (-.90,.335), (-.80,.20)], -s * 1.028 - .005, -s * 1.028 + .005, 'xz', .002)
    K.sweep('accent', np.stack([px[2:-3], (py[2:-3] + .0505) * s, pz[2:-3] + .0], 1), rrect(.003, .005, .001), up=(0, 0, 1))
    # floating intake vane + inner turning vanes
    vp = curve([(-.50,.80,.655), (-.66,.86,.60), (-.76,.90,.50), (-.74,.905,.38)], 20) * [1, s, 1]
    K.sweep('paint', vp, rrect(.055, .012, .005, 4), up=(0, s, .2), scale=np.stack([np.linspace(.6, 1, 20), np.ones(20)], 1))
    for i in range(4): K.box('black_gloss', (-.79 + .012 * i, s * .86, .63 - i * .062), (.12, .06, .005), .002, rot=(.0, .25, s * .3))
    # flush handle
    p = snap_side(-.28, .70); K.box('black_gloss', (p[0], s * (p[1] + .001), p[2]), (.17, .010, .022), .004, rot=(s * -.25, 0, 0)); K.box('accent_dim', (p[0], s * (p[1] + .0065), p[2] - .009), (.15, .002, .002), 0)
    # camera mirror
    st = curve([(.66,.735,.80), (.665,.84,.845), (.63,.93,.875)], 12) * [1, s, 1]
    K.sweep('carbon', st, rrect(.05, .012, .005), up=(0, 0, 1), scale=np.linspace(1, .8, 12))
    a = np.linspace(0, 1, 14); w = np.sin(np.pi * np.clip(a, .02, .98) ** .7) ** .55
    K.sweep('paint', np.stack([.73 - .22 * a, np.full(14, s * .955), np.full(14, .878)], 1), rrect(.075, .05, .02, 5), up=(0, 0, 1), scale=np.maximum(w, .05))
    K.box('black_gloss', (.505, s * .955, .878), (.02, .05, .034), .006); K.box('accent', (.62, s * .993, .878), (.09, .003, .004), 0)
    # wheel-arch liners
    for ax, wz, R_ in [(AX_F, WZ_F, ARCH_F + .012), (AX_R, WZ_R, ARCH_R + .012)]:
        K.lathe('black', [(R_, .705), (R_, .985)], 40, 'y', (ax, 0, wz), arc=(-.35, math.pi + .35)) if s > 0 else K.lathe('black', [(R_, -.985), (R_, -.705)], 40, 'y', (ax, 0, wz), arc=(-.35, math.pi + .35))
        K.lathe('black', [(.001, .708), (R_, .708)] if s > 0 else [(R_, -.708), (.001, -.708)], 32, 'y', (ax, 0, wz))

# ===================== REAR =====================
tail = P[-1]                      # half outline of the open tail
half = curve(np.concatenate([tail[::6], tail[-1:]]), 60); out = np.concatenate([half, (half * [1, -1, 1])[::-1][:-1]]); cen = np.array([-2.2, 0, .67])
def inset(o_, k, dx): q = o_.copy(); q[:, 1] = q[:, 1] * (1 - k * .9); q[:, 2] = cen[2] + (q[:, 2] - cen[2]) * (1 - k * 1.25); q[:, 0] += dx; return q
bot = np.array([out[len(half) - 1], out[len(half)]])
rings = [inset(out, 0, 0), inset(out, .012, -.012), inset(out, .03, -.014), inset(out, .045, 0), inset(out, .06, .06), inset(out, .10, .085)]
def ringmesh(rs):
    m = len(rs[0]); V = np.concatenate(rs); F = tri(grid_faces(len(rs), m, wrap_v=True)); return V, F
for a, m in [(rings[:4], 'paint'), (rings[3:], 'black_gloss')]:
    v, f = ringmesh(a); nn = vnormals(v, f); f = f if (nn[:, 0].mean() < 0) else f[:, ::-1]; K.add(m, v, f, None, 50)
last = rings[-1]; m = len(last); ctr = last.mean(0); ctr[0] += 0; v = np.concatenate([last, [ctr]]); f = np.array([(i, (i + 1) % m, m) for i in range(m)]); nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
if nn[:, 0].sum() > 0: f = f[:, ::-1]
K.add('mesh', v, f, None, 60, uv=v[f.ravel()][:, 1:3])
# honeycomb over the rear heat exchanger (real geometry)
hx = .021
for i in range(-34, 35):
    for j in range(-6, 7):
        y = i * hx * 1.0; z = .655 + j * hx * .9 + (i % 2) * hx * .45
        if abs(y) > .73 - .12 * abs(z - .66) / .1 or z < .56 or z > .755: continue
        a = np.linspace(0, 2 * math.pi, 6, endpoint=False); ro, ri = hx * .60, hx * .49
        o_ = [(-2.172, y + math.cos(t) * ro * 1.0, z + math.sin(t) * ro * .9) for t in a]; i_ = [(-2.172, y + math.cos(t) * ri, z + math.sin(t) * ri * .9) for t in a]; b_ = [(-2.150, p[1], p[2]) for p in i_]
        vv = np.array(o_ + i_ + b_); ff = []
        for k in range(6): k2 = (k + 1) % 6; ff += [(k, k + 6, k2 + 6), (k, k2 + 6, k2), (k + 6, k + 12, k2 + 12), (k + 6, k2 + 12, k2 + 6)]
        K.add('black_gloss', vv, np.array(ff), None, 30)
# full-width light bar: follows the upper lip, drops down the corners like a blade
def bar(pts, w, h, mt, n=90): K.sweep(mt, curve(pts, n), rrect(w, h, min(w, h) * .3), up=(0, 0, 1))
lb = [(-2.17,-.80,.60), (-2.185,-.835,.70), (-2.20,-.82,.80), (-2.215,-.70,.835), (-2.225,-.40,.842), (-2.225,0,.846), (-2.225,.40,.842), (-2.215,.70,.835), (-2.20,.82,.80), (-2.185,.835,.70), (-2.17,.80,.60)]
K.sweep('black_gloss', curve(lb, 100) + [.012, 0, 0], rrect(.03, .044, .01), up=(-1, 0, 0))
K.sweep('tail', curve(lb, 100) + [-.006, 0, 0], rrect(.016, .012, .004), up=(-1, 0, 0))
# layered brake elements: 2 x 14 individual prisms
for s in (1, -1):
    for i in range(14):
        y = .30 + i * .034; z = .795 - .0009 * i * i * .25; K.box('brake', (-2.186 + .0011 * i, s * y, z - .004), (.022, .006, .042), .0015, rot=(0, 0, s * .35)); 
    K.sweep('tail', [(-2.165, s * .30, .762), (-2.16, s * .55, .757), (-2.148, s * .755, .742)], rrect(.005, .005, .0015), up=(-1, 0, 0))
# wordmark in thin strokes
GL = {'A': [[(0,0),(.5,1),(1,0)]], 'P': [[(0,0),(0,1),(1,1),(1,.45),(0,.45)]], 'E': [[(1,0),(0,0),(0,1),(1,1)],[(0,.5),(.8,.5)]], 'X': [[(0,0),(1,1)],[(0,1),(1,0)]]}
for i, ch in enumerate('APEX'):
    for st in GL[ch]:
        pts = np.array([(-2.178, .165 - (i * .095 + p[0] * .052), .782 + p[1] * .024) for p in st]); 
        for a, b in zip(pts[:-1], pts[1:]): K.sweep('tail_dim', np.array([a, (a + b) / 2, b]), circle(.0022, 5), up=(1, 0, 0))
# lower rear: bumper blade, diffuser tunnel, fins, rain light
ys = np.linspace(-.84, .84, 41); K.sweep('carbon', np.stack([-2.235 + .10 * np.abs(ys / .84) ** 3, ys, .515 + .03 * np.abs(ys / .84) ** 2], 1), rrect(.075, .022, .009), up=(0, 0, 1))
prof = curve([(-1.30,.115), (-1.6,.125), (-1.95,.23), (-2.22,.42), (-2.25,.50)], 24)
v = np.array([(x, y, z + .03 * (abs(y) / .8) ** 4) for x, z in prof for y in np.linspace(-.84, .84, 25)]); f = tri(grid_faces(24, 25)); nn = vnormals(v, f); f = f if nn[:, 2].sum() < 0 else f[:, ::-1]; K.add('carbon', v, f); K.add('carbon', v + [0, 0, .006], f[:, ::-1])
for y in (-.70, -.50, -.30, -.12, .12, .30, .50, .70):
    k = .0 if abs(y) < .6 else .02; tip = -2.31 + .10 * abs(y) ** 2
    K.extrude('carbon', [(-1.55,.125), (-1.62,.112), (-2.02,.165 + k), (tip,.255 + k), (tip - .01,.34), (tip + .03,.47), (-2.18,.47), (-1.95,.25), (-1.65,.14)], -y - .006, -y + .006, 'xz', .0025)
K.box('black_gloss', (-2.262, 0, .345), (.03, .13, .17), .012); 
for i in range(5): K.box('rain', (-2.279, 0, .285 + i * .030), (.006, .085 - .010 * i, .016), .002)
for s in (1, -1):
    K.sweep('carbon', curve([(-2.02, s * .93, .60), (-2.12, s * .915, .50), (-2.14, s * .90, .36), (-2.02, s * .93, .24), (-1.86, s * .965, .20)], 24), rrect(.012, .05, .005), up=(0, 1, 0))
    for i in range(3): K.box('black', (-2.065 + i * .01, s * .915, .54 - i * .07), (.09, .02, .035), .008, rot=(0, .2, s * .25))
# deck louvres
for i in range(6):
    x = -1.56 - i * .072
    for s in (1, -1): z = snap_top(x, .28)[2]; K.box('carbon', (x, s * .275, z - .014), (.062, .37, .005), .002, rot=(0, .38, s * .04))
K.box('paint', (-1.75, 0, snap_top(-1.75, 0)[2] - .005), (.50, .055, .02), .006)
# active wing: airfoil bridging the haunches, anhedral tips, swan-neck mounts
def airfoil(c, t, camber=.05, n=14):
    u = (1 - np.cos(np.linspace(0, math.pi, n))) / 2; th = 5 * t * (.2969 * np.sqrt(u) - .126 * u - .3516 * u ** 2 + .2843 * u ** 3 - .1015 * u ** 4); cm = -camber * 4 * u * (1 - u)
    return np.concatenate([np.stack([u - .5, cm + th], 1), np.stack([u - .5, cm - th], 1)[::-1][1:-1]]) * c
sp = curve([(-2.05,-.965,.93), (-2.10,-.935,1.03), (-2.135,-.80,1.085), (-2.15,-.4,1.10), (-2.155,0,1.103), (-2.15,.4,1.10), (-2.135,.80,1.085), (-2.10,.935,1.03), (-2.05,.965,.93)], 80)
af = airfoil(.27, .10); 
T = np.gradient(sp, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; chord = np.array([1., 0, .16]); chord /= np.linalg.norm(chord); vv = []
for p, t in zip(sp, T):
    c_ = chord - t * (chord @ t); c_ /= np.linalg.norm(c_); u_ = np.cross(c_, t); vv.append(p - c_[None] * af[:, :1] + u_[None] * af[:, 1:])
vv = np.concatenate(vv); m = len(af); f = tri(grid_faces(80, m, wrap_v=True)); cn = vnormals(vv, f); mid = np.repeat(sp, m, 0); f = f if ((vv - mid) * cn).sum() > 0 else f[:, ::-1]; K.add('carbon', vv, f, None, 50)
K.sweep('tail', sp[10:-10] + [-.137, 0, -.024], rrect(.004, .005, .001), up=(0, 0, 1))
for s in (1, -1):
    K.extrude('carbon', [(-1.90,.92), (-1.98,1.03), (-2.03,1.10), (-2.13,1.125), (-2.13,1.10), (-2.07,1.075), (-2.08,.92)], -s * .42 - .006, -s * .42 + .006, 'xz', .0025)
# shark-fin antenna, tow hook, rear camera
K.box('black_gloss', (-2.262, 0, .515), (.02, .04, .02), .005)
# floor
K.box('carbon', (0, 0, .125), (3.0, 1.40, .02), .004); K.box('black', (0, 0, .30), (1.9, 1.5, .30), .02)
K.box('black', (1.85, 0, .30), (.35, 1.2, .25), .05); K.box('black', (-1.85, 0, .55), (.35, 1.3, .35), .05)

# ===================== WHEELS (own object, hub at origin, outer face +y) =====================
def wheel(R, W, rimR, name):
    k = Kit(); h = W / 2
    tread = []
    gro = [-.62, -.24, .24, .62]; ts = np.linspace(-.80, .80, 41)
    for t in ts: tread.append((R - .006 * abs(t) ** 2.5 - (.007 if min(abs(t - g) for g in gro) < .045 else 0), t * h))
    prof = [(rimR + .004, -h * .80), (rimR + .02, -h * .93), (rimR + .05, -h * 1.0), (R - .035, -h * .985), (R - .012, -h * .91)] + tread + [(R - .012, h * .91), (R - .035, h * .985), (R - .045, h * 1.0), (rimR + .055, h * 1.0), (rimR + .05, h * 1.012), (rimR + .022, h * .97), (rimR + .012, h * .90), (rimR + .004, h * .80)]
    k.lathe('tire', prof, 96, angle=28, flip=False)
    k.lathe('rim', [(rimR - .01, -h * .8), (rimR + .008, -h * .86), (rimR + .008, -h * .80), (rimR - .012, -h * .72), (rimR - .02, 0), (rimR - .022, h * .55), (rimR - .012, h * .72), (rimR + .0, h * .80), (rimR + .008, h * .86), (rimR + .010, h * .92), (rimR + .004, h * .95), (rimR - .006, h * .93), (rimR - .014, h * .84), (rimR - .022, h * .60), (rimR - .024, 0), (rimR - .02, -h * .7), (rimR - .01, -h * .8)], 80)
    k.lathe('accent', [(rimR - .0065, h * .945), (rimR - .0045, h * .955), (rimR - .002, h * .948)], 80)
    # 5 split spokes: two curved blades each, concave face
    ns = 5
    for i in range(ns):
        for sgn in (-1, 1):
            a0 = 2 * math.pi * i / ns; n = 16; rr = np.linspace(.052, rimR - .012, n); u = np.linspace(0, 1, n)
            ang = a0 + sgn * (.13 + .20 * u ** 1.4) * (1 - .25 * (1 - u)) + .10 * u; yy = h * (.50 + .36 * u ** 1.6)
            path = np.stack([rr * np.cos(ang), yy, rr * np.sin(ang)], 1); w = .040 - .016 * u + .008 * u ** 6; t = .034 - .012 * u
            k.sweep('rim', path, rrect(1, 1, .28, 4), up=(0, 1, 0), scale=np.stack([w, t], 1), angle=50)
        # aero blade between spoke pairs, with a coloured edge
        a0 = 2 * math.pi * (i + .5) / ns; rs = np.linspace(.09, rimR - .016, 12); as_ = np.linspace(-.20, .20, 7); vv = []
        for r_ in rs:
            u = (r_ - .09) / (rimR - .106)
            for q_ in as_: a = a0 + .10 * u + q_ * (.55 + .55 * u); vv.append((r_ * math.cos(a), h * (.42 + .33 * u ** 1.5) + .02 * q_, r_ * math.sin(a)))
        f = tri(grid_faces(12, 7)); vv = np.array(vv); nn = vnormals(vv, f); f = f if nn[:, 1].sum() > 0 else f[:, ::-1]; k.add('carbon', vv, f); k.add('carbon', vv - [0, .008, 0], f[:, ::-1])
    k.lathe('rim', [(.001, h * .66), (.030, h * .66), (.034, h * .64), (.036, h * .56), (.062, h * .54), (.068, h * .50), (.068, h * .30), (.001, h * .30)][::-1], 40)
    k.lathe('caliper', [(.001, h * .73), (.020, h * .73), (.024, h * .71), (.024, h * .64), (.001, h * .64)][::-1], 6, angle=20)
    for i in range(10): a = 2 * math.pi * i / 10; k.lathe('metal', [(.001, h * .60), (.005, h * .60), (.006, h * .58), (.006, h * .5)][::-1], 6, center=(.049 * math.cos(a), 0, .049 * math.sin(a)))
    # brake disc: ventilated, drilled
    rd = rimR - .045
    for y0, y1 in [(.012, .022), (-.012, -.002)]: k.lathe('disc', [(.085, y0), (.085, y1), (rd, y1), (rd, y0), (.085, y0)], 64, angle=30)
    k.lathe('metal', [(.085, .0), (.085, .03), (.07, .04), (.001, .04)], 40)
    for i in range(72):
        a = 2 * math.pi * i / 72 * 1.0; r_ = .105 + (i % 4) * (rd - .125) / 3.4; a += (i % 4) * .02
        k.lathe('black', [(.0045, .0224), (.001, .0224)], 7, center=(r_ * math.cos(a), 0, r_ * math.sin(a)))
    return k
def caliper(R, rimR):
    k = Kit(); rd = rimR - .045; a = np.linspace(-.55, .55, 14); r_ = rd - .03
    path = np.stack([np.cos(a) * r_, a * 0 + .005, np.sin(a) * r_], 1)
    k.sweep('caliper', path, rrect(.10, .075, .014, 4), up=(1, 0, 0) if False else (0, 1, 0), angle=50, scale=np.stack([.75 + .25 * np.cos(a * 2.2) ** .5, np.ones(14)], 1) if False else None)
    for q in (-.35, 0, .35): k.lathe('metal', [(.001, .049), (.012, .049), (.014, .045), (.014, .03)][::-1], 14, center=(math.cos(q) * r_, 0, math.sin(q) * r_))
    return k

# ===================== EXPORT / PREVIEW =====================
M = dict(paint=mat('paint', (.012, .016, .028), .28, .75, coat=1), carbon=mat('carbon', (.02, .02, .022), .35, .2, coat=.6), glass=mat('glass', (.006, .008, .01), .03, 0, coat=1),
 lens=mat('lens', (.6, .7, .8), .02, 0, trans=.95), black=mat('black', (.006, .006, .007), .8), black_gloss=mat('black_gloss', (.01, .01, .012), .12, 0, coat=1), interior=mat('interior', (.03, .03, .035), .7),
 screen=mat('screen', (0, 0, 0), .2, emit=(.1, .6, 1), es=3), accent=mat('accent', (0, 0, 0), .3, emit=(0, .75, 1), es=10), accent_dim=mat('accent_dim', (0, 0, 0), .3, emit=(0, .6, 1), es=3),
 head=mat('head', (1, 1, 1), .2, emit=(.8, .9, 1), es=30), drl=mat('drl', (1, 1, 1), .2, emit=(.75, .9, 1), es=14), tail=mat('tail', (.2, 0, 0), .2, emit=(1, .015, .02), es=14), tail_dim=mat('tail_dim', (.2, 0, 0), .2, emit=(1, .015, .02), es=5),
 brake=mat('brake', (.25, 0, 0), .2, emit=(1, .02, .02), es=3), rain=mat('rain', (.2, 0, 0), .2, emit=(1, .02, .02), es=8), metal=mat('metal', (.6, .6, .62), .25, 1), mesh=mat('mesh', (.01, .01, .01), .6),
 tire=mat('tire', (.018, .018, .019), .75), rim=mat('rim', (.10, .10, .11), .22, 1), disc=mat('disc', (.32, .31, .30), .3, 1), caliper=mat('caliper', (0, .35, .55), .3, .2, coat=1))
rays = 0 if FAST else 24
body = K.build('body', M, ao_dist=.6, ao_rays=rays, ao_floor=0)
sets = {'body': body}
for nm, R_, W_, rr in [('wheelF', R_F, .265, .262), ('wheelR', R_R, .325, .272)]:
    sets[nm] = wheel(R_, W_, rr, nm).build(nm, M, ao_dist=.12, ao_rays=rays); sets[nm.replace('wheel', 'caliper')] = caliper(R_, rr).build(nm.replace('wheel', 'caliper'), M, ao_dist=.12, ao_rays=rays)
tot = 0
for k, obs in sets.items():
    t = sum(len(o.data.polygons) for o in obs); tot += t * (2 if k != 'body' else 1); print(k, t)
print('TOTAL TRIS', tot)
if not PREVIEW:
    ex = []
    for k, obs in sets.items():
        e = bpy.data.objects.new(k, None); bpy.context.scene.collection.objects.link(e); ex.append(e)
        for o in obs: o.parent = e; ex.append(o)
    export('public/assets/car.glb', ex)
else:
    for nm, ax, wz, y in [('F', AX_F, WZ_F, .845), ('R', AX_R, WZ_R, .835)]:
        for s in (1, -1):
            for src in sets['wheel' + nm] + sets['caliper' + nm]:
                d = src.copy(); bpy.context.scene.collection.objects.link(d); d.location = (ax, s * y, wz); d.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
        for src in sets['wheel' + nm] + sets['caliper' + nm]: src.hide_render = True
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.render.resolution_x = 900; sc.render.resolution_y = 500; sc.view_settings.view_transform = 'AgX'
    sc.cycles.max_bounces = 5; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .06, .08, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.
    bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(mat('floor', (.03, .03, .035), .25))
    def area(loc, rot, sx, sy, e, col=(1, 1, 1)): bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot); l = bpy.context.object.data; l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = col
    area((0, 0, 4.2), (0, 0, 0), 5, 1.2, 260); area((0, 4.5, 2.4), (-1.15, 0, 0), 6, .8, 160, (.8, .9, 1)); area((0, -4.5, 2.4), (1.15, 0, 0), 6, .8, 160, (1, .85, .8)); area((-6, 0, 2.6), (0, -1.1, 0), .8, 4, 160); area((6, 0, 2.6), (0, 1.1, 0), .8, 4, 160)
    cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co; cd.lens = 58
    views = dict(rear34=((-5.6, 3.2, 1.7), (-.3, 0, .55)), front34=((5.4, 3.4, 1.35), (.3, 0, .5)), side=((0, 8.2, .95), (0, 0, .58)), rear=((-7.2, 0, 1.5), (0, 0, .62)), top=((-1.5, .1, 8.5), (-.05, 0, .5)), tailz=((-3.7, 1.2, 1.15), (-2.0, .15, .68)), wheelz=((-1.0, 3.2, .7), (-1.36, .9, .42)), headz=((3.9, 1.9, .95), (1.9, .55, .5)))
    want = [a for a in sys.argv if a in views] or list(views)
    for nme in want:
        loc, tgt = views[nme]; co.location = loc; co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'/tmp/claude-0/s/624280142452/scratchpad/car_{nme}.png'; bpy.ops.render.render(write_still=True)

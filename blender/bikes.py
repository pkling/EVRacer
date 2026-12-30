"""VOLTAIC VX-1 superbike and PULSE LR-2 power cruiser, with riders. python3 blender/bikes.py vx1|lr2 [--thumb | --preview <dir> [views]] [--fast]
Bodywork is trimmed spline shells like the cars; riders are blended distance fields. The fork is its own object, hub at the origin, so it can steer."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.dirname(HERE)); sys.path.insert(0, HERE)
from lib import *
from parts import *
ID = sys.argv[1]; VX = ID == 'vx1'; FAST = '--fast' in sys.argv; reset(); K = Kit(); FK = Kit()
AX, RF, RR, WF, WR_ = (.72, .305, .315, .120, .190) if VX else (.88, .325, .335, .140, .230)
A = lambda V: np.abs(V[:, 1]); wide = lambda p: p + [(-y, z) for y, z in p[::-1]]
sidec = lambda poly, r=.01, y0=.05: lambda V: np.where(A(V) > y0, sd_poly(V[:, 0], V[:, 2], poly, r), .05)

# ===================== DISTANCE FIELDS =====================
def seg(P, a, b, ra, rb): # tapered capsule
    a, b = np.array(a, float), np.array(b, float); e = b - a; t = np.clip(((P - a) @ e) / (e @ e), 0, 1); return np.linalg.norm(P - a - t[:, None] * e, axis=1) - (ra + (rb - ra) * t)
def ell(P, c, r, rot=(0, 0, 0)): q = (P - np.array(c)) @ rotm(*rot) / np.array(r); l = np.linalg.norm(q, axis=1); return l * (l - 1) / np.maximum(np.linalg.norm(q / np.array(r), axis=1), 1e-6)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def blend(ds, k):
    o = ds[0]
    for d in ds[1:]: o = smin(o, d, k)
    return o
def mesh(fn, lo, hi, h): # naive surface nets with normals from the field's gradient
    h = h * (1.6 if FAST else 1); lo = np.array(lo, float); n = np.ceil((np.array(hi) - lo) / h).astype(int) + 1; I = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1); f = fn(lo + I.reshape(-1, 3) * h).reshape(n)
    cs = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]; g = np.stack([f[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k] for i, j, k in cs], -1); act = (g.min(-1) < 0) & (g.max(-1) >= 0); idx = -np.ones(act.shape, int); idx[act] = np.arange(act.sum()); ga = g[act]; s = np.zeros((len(ga), 3)); w = np.zeros(len(ga))
    for a in range(8):
        for b in range(a + 1, 8):
            d = np.array(cs[b]) - cs[a]
            if np.abs(d).sum() != 1: continue
            x = (ga[:, a] < 0) != (ga[:, b] < 0); t = np.where(x, ga[:, a] / np.where(x, ga[:, a] - ga[:, b], 1), 0); s += x[:, None] * (np.array(cs[a]) + t[:, None] * d); w += x
    V = lo + (np.argwhere(act) + s / w[:, None]) * h; F = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3; sl = [slice(None)] * 3; a = [slice(1, -1)] * 3; a[ax] = slice(0, -1); b = list(a); b[ax] = slice(1, None); fa, fb = f[tuple(a)], f[tuple(b)]; c = np.argwhere((fa < 0) != (fb < 0)); o = np.array([x.start for x in a]); neg = fa[tuple(c.T)] < 0; c = c + o; eu, ev = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]
        q = np.stack([idx[tuple((c - eu - ev).T)], idx[tuple((c - ev).T)], idx[tuple(c.T)], idx[tuple((c - eu).T)]], 1); q[~neg] = q[~neg][:, ::-1]; F.append(q)
    F = tri(np.concatenate(F)); e = 1e-3; N = np.stack([fn(V + e * np.eye(3)[k]) - fn(V - e * np.eye(3)[k]) for k in range(3)], 1); return V, F, N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
mir = lambda P: P * [1, 0, 1] + np.abs(P[:, 1:2]) * [0, 1, 0]      # left-right symmetric fields are written for y > 0

# ===================== RIDER =====================
J = dict(hip=(-.40,.10,.885), knee=(.02,.235,.735), ankle=(-.345,.175,.43), toe=(-.20,.185,.37), waist=(-.24,0,1.0), chest=(-.03,0,1.075), shoulder=(.03,.165,1.085), elbow=(.21,.285,.865), wrist=(.415,.265,.865), hand=(.475,.235,.875), head=(.215,0,1.165), hr=(0,.10,0)) if VX else \
    dict(hip=(-.34,.10,.665), knee=(.10,.25,.80), ankle=(.42,.215,.44), toe=(.56,.225,.47), waist=(-.33,0,.86), chest=(-.24,0,1.07), shoulder=(-.21,.185,1.145), elbow=(-.02,.34,.93), wrist=(.205,.345,.955), hand=(.27,.325,.965), head=(-.135,0,1.325), hr=(0,.12,0))
j = {k: np.array(v, float) for k, v in J.items()}; head = j['head']; c0 = lambda k: j[k] * [1, 0, 1]
limb = lambda q: blend([seg(q, j['hip'], j['knee'], .098, .068), seg(q, j['knee'], j['knee'] * .55 + j['ankle'] * .45, .058, .060), seg(q, j['knee'] * .55 + j['ankle'] * .45, j['ankle'], .060, .044)], .03)
arm = lambda q: blend([seg(q, j['shoulder'], j['elbow'], .070, .053), seg(q, j['elbow'], j['wrist'], .054, .040)], .025)
def torso(q): return blend([ell(q, c0('hip') + [-.015, 0, .015], (.125, .175, .115)), seg(q, c0('hip') + [0, .04, 0], j['waist'] + [0, .055, 0], .108, .108), seg(q, j['waist'] + [0, .055, 0], j['chest'] + [0, .085, 0], .108, .118), seg(q, j['chest'] + [0, .08, 0], j['shoulder'] - [0, .02, 0], .112, .078), seg(q, c0('shoulder'), head - [.02 if VX else 0, 0, .05], .078, .068)], .075)
def suit(P): q = mir(P); return blend([torso(q), limb(q), arm(q)], .035)
V, F, N = mesh(suit, (-.62, -.46, .34), (.66, .46, 1.36), .0095); K.add('suit', V, F, N)
def armour(fn, t): # raised panels: the suit offset outwards wherever the mask says so
    return lambda P: -smin(t - suit(P), -fn(mir(P)), .008)
bone = lambda a, b, r: lambda q: seg(q, j[a] * .82 + j[b] * .18, j[a] * .35 + j[b] * .65, r, r * .8)
off = lambda a, d, r: lambda q: np.linalg.norm(q - (j[a] + np.array(d)), axis=1) - r
for fn, m in [(off('shoulder', (0, .075, .035), .068), 'paint'), (off('knee', (.05, .035, .035), .062), 'carbon'), (off('elbow', (.0, .045, -.01), .048), 'carbon'), (lambda q: np.maximum(np.abs(q[:, 1] - .0) - .035, seg(q, j['waist'] + [-.03, 0, .06], j['chest'] + [-.06, 0, .09], .09, .09)), 'paint')]: V, F, N = mesh(armour(fn, .007), (-.62, -.46, .34), (.66, .46, 1.36), .0075); K.add(m, V, F, N)
gl = lambda P: (lambda q: blend([seg(q, j['wrist'] * 1.15 - j['elbow'] * .15 - (j['wrist'] - j['elbow']) * .30, j['wrist'], .047, .041), ell(q, j['hand'], (.048, .036, .042)), seg(q, j['hand'] + [.02, .03, -.005], j['hand'] + [.015, -.045, -.012], .021, .019)], .02))(mir(P)); V, F, N = mesh(gl, (.0 if not VX else .26, -.44, .74), (.60, .44, 1.08), .006); K.add('black', V, F, N)
bt = lambda P: (lambda q: blend([seg(q, j['ankle'] * .72 + j['knee'] * .28, j['ankle'], .064, .052), seg(q, j['ankle'] + [0, 0, -.03], j['toe'], .047, .036)], .03))(mir(P)); V, F, N = mesh(bt, np.minimum(j['ankle'], j['toe']) * [1, 0, 1] - [.12, .32, .10], np.maximum(j['ankle'], j['knee']) * [1, 0, 1] + [.24, .32, .12], .0065); K.add('black_gloss', V, F, N)
# helmet: shell, visor, chin vent, crest and a lit line
hp = lambda P: (P - head) @ rotm(*j['hr'])
hel = lambda q: blend([ell(q, (0, 0, .012), (.142, .118, .132)), ell(q, (.055, 0, -.062), (.105, .086, .068)), ell(q, (-.07, 0, .035), (.115, .070, .078))], .03)
visor = lambda q: np.maximum(np.maximum(np.abs(q[:, 2] - .018 - .12 * (q[:, 0] - .1)) - .044, -q[:, 0] + .012), np.abs(q[:, 1]) - .3)
lo, hi = head - .24, head + .24
V, F, N = mesh(lambda P: np.maximum(hel(hp(P)), -np.maximum(visor(hp(P)) - .004, -(hel(hp(P)) + .012))), lo, hi, .0052); K.add('paint', V, F, None, 50)
V, F, N = mesh(lambda P: np.maximum(hel(hp(P)) + .002, visor(hp(P))), lo, hi, .0052); K.add('glass', V, F, N)
H = lambda p: np.asarray(p) @ rotm(*j['hr']).T + head
K.box('black', H((.158, 0, -.070)), (.012, .07, .018), .004, rot=J['hr'])
for s in (1, -1): K.sweep('accent', H(curve([(-.06, s * .106, .062), (-.12, s * .082, .062), (-.165, s * .045, .052)], 16)), rrect(.005, .010, .002), up=(0, 0, 1))
K.sweep('carbon', H(curve([(.03, 0, .146), (-.06, 0, .148), (-.15, 0, .115), (-.19, 0, .075)], 20)), rrect(.045, .012, .005), up=(0, 0, 1), scale=np.linspace(.6, 1.2, 20))

# ===================== BODY SHELLS =====================
def sec(x, zt, w, wt, zb, zm=None, wb=None): # top height, widest half-width, top half-width, bottom height
    zm = zt - (zt - zb) * .42 if zm is None else zm; wb = w * .55 if wb is None else wb
    return np.array([(x, 0, zt), (x, wt * .7, zt), (x, wt, zt - .012), (x, w * .93, zm + (zt - zm) * .45), (x, w, zm), (x, w * .97, zm - (zm - zb) * .4), (x, wb + (w - wb) * .35, zb + (zm - zb) * .16), (x, wb, zb), (x, wb * .5, zb - .004), (x, 0, zb - .004)])
def body(st, cuts=(), nu=110, nv=56, mats=None, ends=(.03, .03), lean=0): # cuts: (field, material or None to remove, depth)
    def cl(s, d): o = sec(*s); zc = (s[1] + s[4]) / 2; return [np.stack([o[:, 0] + d * a, o[:, 1] * y, zc + (o[:, 2] - zc) * z], 1) for y, z, a in ((.35, 0, 1), (.85, .75, .8), (.985, .96, .3))]
    net = np.stack(cl(st[0], ends[0]) + [sec(*s) for s in st] + cl(st[-1], -ends[1])[::-1]); net[:, :, 0] += lean * (net[:, :, 2] - .7); S, pr = shell(net, *((nu * 6 // 10, nv * 6 // 10) if FAST else (nu, nv)))
    for i, c in enumerate(cuts): S.cut(c[0], 1 << i)
    done = np.zeros(len(S.R), bool)
    for i, (f, m, d) in enumerate(cuts):
        k = ((S.R >> i) & 1 > 0) & ~done; done |= k
        if m and k.any(): v, f_, n = S.region(k); K.add(m, *(panel(v, f_, n, gap=.0012, depth=.012, bevel=.0025) if d == 0 else (v - n * d, f_, n)))
    v, f_, n = S.region(~done); K.add(mats or 'paint', *panel(v, f_, n, gap=.0012, depth=.022, bevel=.0035)); return pr
cx = lambda x0, lt=True: (lambda V: V[:, 0] - x0) if lt else (lambda V: x0 - V[:, 0])
circ = lambda x, z, r: lambda V: np.hypot(V[:, 0] - x, V[:, 2] - z) - r
if VX:
    # full fairing: nose to belly, open at the back where the frame shows
    pr = body([(.80,.865,.075,.040,.745), (.74,.915,.125,.075,.69), (.62,.985,.165,.105,.62), (.50,1.02,.185,.110,.52), (.38,1.0,.195,.105,.38), (.26,.93,.20,.11,.27), (.12,.87,.20,.12,.215), (-.04,.84,.195,.12,.205), (-.18,.80,.185,.11,.215)], [
        (circ(AX, RF, .355), None, 0), (lambda V: np.where(V[:, 2] > .86, np.maximum(A(V) - .125, np.maximum(V[:, 0] - .70, .30 - V[:, 0])), .05), 'glass', 0), (lambda V: np.where(V[:, 2] > .80, V[:, 0] - .28, .05), None, 0),
        (sidec([(.30,.70), (.17,.755), (.02,.70), (.06,.54), (.20,.47)], .012), 'black', .05), (sidec([(.40,.52), (.29,.42), (.245,.30), (.32,.33)], .008), 'black', .03), (sidec([(.62,.80), (.44,.855), (.40,.83), (.58,.765)], .006), 'black_gloss', .004), (lambda V: V[:, 2] - .30 - .10 * np.clip(-V[:, 0], 0, 1), 'carbon', 0)])
    body([(.32,.885,.10,.07,.76), (.24,.925,.135,.10,.72), (.08,.945,.155,.115,.70), (-.08,.915,.145,.105,.70), (-.22,.855,.105,.08,.70), (-.32,.835,.09,.07,.70)], [(lambda V: np.where(V[:, 2] > .8, np.maximum(A(V) - .045, V[:, 0] - .20), .05), 'black_gloss', 0)])   # battery cover, where a tank would be
    body([(-.20,.845,.09,.07,.74), (-.34,.855,.125,.10,.755), (-.52,.885,.135,.10,.785), (-.70,.945,.115,.075,.835), (-.88,.975,.075,.045,.90), (-.97,.98,.045,.03,.935)], [(lambda V: np.where((V[:, 2] > .8) & (V[:, 0] > -.60), A(V) - .10, .05), 'black', 0), (sidec([(-.62,.885), (-.86,.945), (-.86,.925), (-.62,.85)], .006), 'black', .02)])
    # frame, battery case, motor
    for s in (1, -1):
        K.sweep('metal', curve([(.50, s * .055, .80), (.34, s * .125, .77), (.10, s * .165, .69), (-.12, s * .165, .58), (-.24, s * .13, .46)], 30), rrect(.032, .085, .010), up=(0, 0, 1)); K.sweep('metal', curve([(-.10, s * .12, .66), (-.30, s * .10, .76), (-.60, s * .07, .84)], 16), circle(.014, 8))
        for i in range(7): K.box('black_gloss', (.02, s * .150, .32 + i * .042), (.30, .012, .012), .003)
        K.lathe('carbon', [(.11, .10), (.11, .165), (.10, .178), (.05, .182), (.045, .175), (.001, .175)] if s > 0 else [(.11, .10), (.11, .165), (.10, .178), (.05, .182), (.045, .175), (.001, .175)], 40, 'y', (-.10, 0, .40)) if s > 0 else K.lathe('carbon', [(.001, -.175), (.045, -.175), (.05, -.182), (.10, -.178), (.11, -.165), (.11, -.10)], 40, 'y', (-.10, 0, .40))
        K.lathe('accent', [(.074, s * .1815), (.071, s * .1845), (.068, s * .1815)][::s], 40, 'y', (-.10, 0, .40))
        K.box('metal', (-.33, s * .165, .375), (.05, .09, .016), .005); K.extrude('black_gloss', [(-.20,.47), (-.31,.40), (-.37,.385), (-.36,.36), (-.29,.365), (-.17,.43)], -s * .135 - .006, -s * .135 + .006, 'xz', .002)
    K.box('black', (.03, 0, .47), (.34, .28, .40), .03); K.box('black', (.32, 0, .70), (.24, .18, .20), .03)
    # swingarm, shock, chain-free drive, underslung light
    for s in (1, -1): K.sweep('metal', curve([(-.18, s * .10, .44), (-.32, s * .135, .44), (-.52, s * .140, .375), (-AX, s * .130, RR)], 24), rrect(.036, .070, .010), up=(0, 0, 1), scale=np.linspace(1.15, .75, 24)); K.lathe('metal', [(.032, s * .112), (.032, s * .150), (.020, s * .156), (.001, s * .156)][::s], 16, 'y', (-AX, 0, RR))
    K.sweep('caliper', [(-.22,0,.66), (-.26,0,.56), (-.30,0,.46)], circle(.032, 14)); K.sweep('carbon', curve([(-.45,.0,.60), (-.62,0,.655), (-.80,0,.645), (-.93,0,.585)], 20), rrect(.17, .008, .003), up=(0, 0, 1)); [K.sweep('metal', [(-.50, s * .13, .39), (-.52, s * .105, .50), (-.54, s * .08, .625)], circle(.008, 8)) for s in (1, -1)]
    # lights and screen
    for s in (1, -1): pts = np.array([pr((2, s * y, z), (-1, 0, 0), .003) for y, z in ((.035,.80), (.065,.812), (.095,.835), (.115,.862))]); K.sweep('drl', curve(pts, 20), rrect(.008, .010, .003), up=(0, 0, 1)); p = pr((2, s * .062, .775), (-1, 0, 0), .002); K.box('head', p, (.014, .050, .016), .004, rot=(s * .35, 0, -s * .5))
    K.box('tail', (-1.0, 0, .962), (.012, .085, .012), .003)
    for s in (1, -1): K.sweep('tail', curve([(-.995, s * .042, .960), (-.95, s * .068, .940), (-.86, s * .090, .918)], 14), rrect(.006, .010, .002), up=(0, 0, 1)); K.box('brake', (-1.0, s * .022, .943), (.012, .034, .014), .003)
    K.box('screen', (.47, 0, .925), (.008, .12, .06), .003, rot=(0, -.5, 0))
    for s in (1, -1): K.sweep('carbon', curve([(.60, s * .135, .895), (.60, s * .21, .925), (.575, s * .265, .945)], 10), rrect(.028, .008, .003), up=(0, 0, 1)); K.box('glass', (.565, s * .285, .950), (.012, .10, .045), .005)
else:
    # one long, low spine from the nose over the battery to the tail
    pr = body([(.98,.80,.085,.045,.60), (.90,.86,.135,.075,.52), (.72,.905,.175,.10,.44), (.48,.86,.20,.115,.30), (.24,.77,.205,.13,.20), (.0,.665,.20,.135,.165), (-.24,.60,.195,.14,.165), (-.42,.60,.185,.14,.19), (-.56,.64,.17,.13,.26)], [
        (circ(AX, RF, .385), None, 0), (circ(-AX, RR, .385), None, 0), (lambda V: np.where(V[:, 2] > .72, np.maximum(A(V) - .115, np.maximum(V[:, 0] - .93, .62 - V[:, 0])), .05), 'glass', 0), (sidec([(.40,.60), (.02,.54), (-.40,.50), (-.42,.30), (-.02,.27), (.34,.34)], .015), 'black', .035), (sidec([(.72,.76), (.50,.73), (.48,.66), (.66,.62)], .008), 'black', .03), (lambda V: V[:, 2] - .235, 'carbon', 0), (lambda V: np.where((V[:, 2] > .5) & (V[:, 0] < .02), np.maximum(A(V) - .135, V[:, 0] + .10), .05), 'black', 0)], nu=140)
    pt = body([(-.44,.66,.10,.08,.60), (-.50,.80,.150,.115,.60), (-.62,.835,.165,.12,.62), (-.80,.805,.16,.115,.655), (-1.00,.76,.135,.09,.665), (-1.14,.725,.10,.06,.665)], [(lambda V: np.where(V[:, 0] > -.545, V[:, 0] * 0 - 1, .05), 'black', .0), (sidec([(-.68,.745), (-1.02,.715), (-1.02,.695), (-.70,.70)], .006), 'black', .02)])
    K.box('black', (.02, 0, .40), (.80, .30, .30), .03)
    for s in (1, -1):
        for i in range(11): K.box('metal', (.28 - i * .062, s * .175, .425), (.016, .020, .20), .004, rot=(0, .22, 0))     # battery fins
        K.sweep('accent', curve([(.36, s * .197, .60), (.02, s * .206, .545), (-.38, s * .196, .505)], 30), rrect(.004, .009, .002), up=(0, 0, 1)); K.sweep('accent', curve([(.30, s * .188, .315), (-.02, s * .196, .262), (-.38, s * .186, .285)], 30), rrect(.004, .006, .002), up=(0, 0, 1))
        K.box('metal', (.47, s * .205, .40), (.14, .11, .018), .006, rot=(0, -.15, 0)); K.sweep('metal', [(.36, s * .13, .33), (.42, s * .16, .36), (.47, s * .18, .39)], circle(.013, 8))
        K.sweep('paint', curve([(-.36, s * .150, .36), (-.52, s * .185, .37), (-.70, s * .185, .345), (-AX, s * .172, RR)], 24), rrect(.036, .085, .012), up=(0, 0, 1), scale=np.linspace(1.2, .8, 24)); K.lathe('metal', [(.045, s * .15), (.045, s * .195), (.030, s * .203), (.001, s * .203)][::s], 20, 'y', (-AX, 0, RR))
        K.sweep('caliper', [(-.46, s * .10, .62), (-.53, s * .13, .52), (-.60, s * .16, .42)], circle(.024, 12))
        pts = np.array([pr((2, s * y, z), (-1, 0, 0), .003) for y, z in ((.004,.715), (.04,.712), (.08,.700), (.105,.675))]); K.sweep('drl', curve(pts, 20), rrect(.008, .012, .003), up=(0, 0, 1)); pts = np.array([pt((-3, s * y, z), (1, 0, 0), .003) for y, z in ((.004,.705), (.04,.704), (.075,.698))]); K.sweep('tail', curve(pts, 14), rrect(.008, .014, .003), up=(0, 0, 1)); K.box('brake', pt((-3, s * .035, .685), (1, 0, 0), .002), (.012, .05, .012), .003)
        K.sweep('carbon', curve([(.60, s * .125, .84), (.52, s * .26, .93), (.47, s * .335, 1.0)], 12), rrect(.020, .007, .002), up=(0, 0, 1)); K.box('glass', (.462, s * .355, 1.012), (.012, .11, .040), .005)
    for i in range(3): K.box('head', pr((2, (i - 1) * .046, .675), (-1, 0, 0), .002), (.016, .034, .020), .004)
    K.sweep('carbon', curve([(-1.00,0,.668), (-1.13,0,.635), (-1.21,0,.555)], 14), rrect(.19, .010, .004), up=(0, 0, 1)); K.box('black_gloss', (.56, 0, .885), (.02, .14, .055), .006, rot=(0, -.8, 0)); K.box('screen', (.548, 0, .893), (.006, .10, .030), .003, rot=(0, -.5, 0))

# ===================== FORK, BARS, WHEELS (hub at origin) =====================
rk = math.radians(24 if VX else 33); up = np.array([-math.sin(rk), 0, math.cos(rk)]); gap = .098 if VX else .112; top = .60 if VX else .60
for s in (1, -1):
    y = np.array([0, s * gap, 0]); FK.sweep('metal', [y + up * .20 , y + up * .42, y + up * top], circle(.026, 16)); FK.sweep('caliper', [y - up * .02, y + up * .12, y + up * .27], circle(.021, 14)); FK.box('metal', y, (.07, .030, .085), .012, rot=(0, -rk, 0)); FK.box('caliper', y * .82 + np.array([-math.cos(.35), 0, math.sin(.35)]) * (.125 if VX else .13), (.055, .040, .11), .010, rot=(0, .35, 0))
    bar = up * (top - .03) + np.array([.0, 0, 0]); hand = j['hand'] - [AX, 0, RF]; FK.sweep('metal', curve([bar + y, (bar + y * 1.5) * .5 + (hand * [1, s, 1]) * .5, hand * [1, s, 1] + [0, -s * .03, 0]], 12), circle(.013, 8)); FK.sweep('black', [hand * [1, s, 1] + [.012 * k, s * k * .055, -.004 * k] for k in (-1, 0, 1)], circle(.018, 10)); FK.sweep('metal', curve([hand * [1, s, 1] + [.03, -s * .04, .0], hand * [1, s, 1] + [.075, 0, -.005], hand * [1, s, 1] + [.07, s * .08, -.012]], 10), rrect(.010, .008, .002))
FK.box('metal', up * (top - .02), (.06, gap * 2 + .05, .03), .008, rot=(0, -rk, 0)); FK.box('metal', up * (top - .20), (.06, gap * 2 + .05, .035), .008, rot=(0, -rk, 0))
a = np.linspace(.35, 2.35 if VX else 2.5, 22); r_ = RF + .022; v = np.array([((r_ - .035 * abs(t) ** 2.4) * math.cos(q), t * (WF / 2 + .012), (r_ - .035 * abs(t) ** 2.4) * math.sin(q)) for q in a for t in np.linspace(-1, 1, 11)]); f = tri(grid_faces(22, 11)); n = vnormals(v, f); f = f if (n * v).sum() > 0 else f[:, ::-1]; FK.add('paint' if VX else 'carbon', v, f); FK.add('black', v - v * [1, 0, 1] / np.linalg.norm(v * [1, 0, 1], axis=1)[:, None] * .004, f[:, ::-1])
def bwheel(R, W, rr, rear):
    k = Kit(); h = W / 2; q = np.linspace(-1.32, 1.32, 27); cr = (R - rr) * .92; k.lathe('tire', [(rr, -h * .72)] + [(R - cr + cr * math.cos(t), h * math.sin(t) * 1.0 / math.sin(1.32)) for t in q] + [(rr, h * .72)], 96, angle=40)
    for g in (-.45, .45): # sipes
        for i in range(24): t = 2 * math.pi * i / 24; e = [((R - cr + cr * math.cos(g * u) + .0006) * math.cos(t + u * .10), h * math.sin(g * u) / math.sin(1.32), (R - cr + cr * math.cos(g * u) + .0006) * math.sin(t + u * .10)) for u in (.5, 1.1, 1.7)]; k.sweep('black', e, rrect(.006, .001, .0003), up=(math.cos(t), 0, math.sin(t)))
    k.lathe('rim', [(rr + .008, -h * .74), (rr + .006, -h * .60), (rr - .016, -h * .45), (rr - .018, h * .45), (rr + .006, h * .60), (rr + .008, h * .74), (rr - .002, h * .74), (rr - .026, h * .45), (rr - .026, -h * .45), (rr - .002, -h * .74), (rr + .008, -h * .74)][::1], 80)
    for s in (1, -1): k.lathe('accent', [(rr + .001, s * h * .742), (rr - .002, s * (h * .742 + .003)), (rr - .005, s * h * .735)][::s], 80)
    if VX:
        for i in range(5):
            for d in (-1, 1): t = 2 * math.pi * i / 5; u = np.linspace(0, 1, 10); r_ = .045 + (rr - .062) * u; z = t + d * .30 * np.clip(u - .35, 0, 1) ** 1.2 + .1 * u; k.sweep('rim', np.stack([r_ * np.cos(z), u * 0, r_ * np.sin(z)], 1), rrect(1, 1, .3, 3), up=(0, 1, 0), scale=np.stack([.026 - .010 * u, .036 - .012 * u], 1), angle=50)
        k.lathe('rim', [(.001, -.052), (.040, -.052), (.052, -.030), (.052, .030), (.040, .052), (.001, .052)], 32)
    else: # solid disc, lit from inside
        k.lathe('rim', [(.001, -h * .62), (.075, -h * .62), (.085, -h * .50), (rr - .05, -h * .34), (rr - .02, -h * .42), (rr - .02, h * .42), (rr - .05, h * .34), (.085, h * .50), (.075, h * .62), (.001, h * .62)], 80)
        for s in (1, -1):
            for ra in (.62, .70): b = (.085 + (rr - .135) * ra); yy = h * (.50 - .16 * ra); k.lathe('accent' if ra > .65 else 'accent_dim', [(b + .004, s * yy), (b, s * (yy + .003)), (b - .004, s * yy)][::s], 80)
            for i in range(12): t = 2 * math.pi * i / 12; k.lathe('black', [(.012, s * h * .40), (.012, s * (h * .455)), (.001, s * (h * .455))][::s], 10, center=((rr - .075) * math.cos(t), 0, (rr - .075) * math.sin(t)))
    rd = rr - (.045 if VX else .06)
    for s in ((1, -1) if not rear else (1,)): y = s * (.066 if VX else .074); k.lathe('disc', [(rd * .72, y - .003), (rd * .72, y + .003), (rd, y + .003), (rd, y - .003), (rd * .72, y - .003)], 64, angle=30); k.lathe('metal', [(.001, y - .004), (.055, y - .004), (.055, y + .004), (.001, y + .004)], 24); [k.sweep('metal', [(q_ * math.cos(t + .5 * q_), y, q_ * math.sin(t + .5 * q_)) for q_ in np.linspace(.05, rd * .75, 5)], rrect(.012, .005, .001), up=(0, 1, 0)) for t in np.arange(6) * math.pi / 3]
    return k
M = materials(); rays = 0 if FAST else 14; rr = .216
sets = dict(body=K.build('body', M, ao_dist=.4, ao_rays=rays, ao_floor=0), forkF=FK.build('forkF', M, ao_dist=.2, ao_rays=rays), wheelF=bwheel(RF, WF, rr, False).build('wheelF', M, ao_dist=.10, ao_rays=rays), wheelR=bwheel(RR, WR_, rr, True).build('wheelR', M, ao_dist=.10, ao_rays=rays))
print('TRIS', {k: sum(len(o.data.polygons) for o in v) for k, v in sets.items()})
finish(ID, sets, M, dict(F=(AX, RF, None), R=(-AX, RR, None)), dict(vx1=(.62, .01, .04), lr2=(.20, .21, .26))[ID])

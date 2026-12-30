"""Architecture + trackside kit. Every item is one mesh with uv + colour = (AO, material id / 8, parameter). z up, metres."""
import sys, os, math, random, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.dirname(HERE)); sys.path.insert(0, HERE)
from lib import *
PREVIEW = '--preview' in sys.argv; reset()
PANEL, WIN, NEON, CURTAIN, SIGN, LAMPM, METAL, HOLO = range(8)
FL, MOD = 3.8, 3.4   # floor height, window module
R = random.Random(7)

class B:
    def __init__(s): s.V = []; s.F = []; s.UV = []; s.M = []; s.P = []; s.n = 0
    def add(s, V, F, mat, param=0., uv=None):
        V = np.asarray(V, float); F = np.asarray(F)
        if F.shape[1] == 4: F = tri(F)
        s.V.append(V); s.F.append(F + s.n); s.n += len(V)
        s.UV.append(np.zeros((F.size, 2)) if uv is None else np.asarray(uv)); s.M.append(np.full(F.size, mat)); s.P.append(np.full(F.size, param))
    def wall(s, a, b, z0, z1, mat, param=0., su=11., sv=16., taper=None, off=0):
        """outward wall from a to b (counter-clockwise footprint); uv counts window modules / floors"""
        a, b = np.array(a, float), np.array(b, float); a1, b1 = (a, b) if taper is None else map(np.array, taper)
        L = np.linalg.norm(b - a); n = max(1, round(L / MOD)); nu = max(1, round(L / su)); nv = max(1, round((z1 - z0) / sv))
        t, w = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1); V = []; U = []
        for k in w:
            for q in t:
                p = (a + (b - a) * q) * (1 - k) + (a1 + (b1 - a1) * q) * k; V.append((*p, z0 + (z1 - z0) * k)); U.append((q * n + off, (z0 + (z1 - z0) * k) / FL))
        f = tri(grid_faces(nv + 1, nu + 1)); s.add(V, f, mat, param, np.array(U)[f.ravel()])
    def prism(s, poly, z0, z1, mat=WIN, param=0., top=PANEL, scale=1., rot=0., cap=True, **kw):
        P = np.array(poly, float); c = P.mean(0); cr, sr = math.cos(rot), math.sin(rot); Q = (P - c) * scale @ np.array([[cr, sr], [-sr, cr]]) + c; n = len(P)
        for i in range(n): s.wall(P[i], P[(i + 1) % n], z0, z1, mat, param, taper=(Q[i], Q[(i + 1) % n]), **kw)
        if cap: s.add([(*q, z1) for q in Q] + [(*Q.mean(0), z1)], [(i, (i + 1) % n, n) for i in range(n)], top, param)
        return Q
    def rect(s, cx, cy, w, d, z0, z1, mat=WIN, param=0., **kw): return s.prism([(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2), (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)], z0, z1, mat, param, **kw)
    def box(s, c, size, mat=PANEL, param=0., rot=None):
        V, F = beveled_box(size, 0); V = V if rot is None else V @ rotm(*rot).T; n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        s.add(V + np.array(c, float), F, mat, param)
    def tube(s, path, r, mat=METAL, param=0., n=6, up=(0, 0, 1), prof=None):
        V, F = sweep_mesh(path, circle(r, n) if prof is None else prof, up); s.add(V, F, mat, param)
    def ring(s, poly, z, w, h, mat=PANEL, param=0.):
        P = np.array(poly, float); c = P.mean(0); n = len(P); d = P - c; l = np.linalg.norm(d, axis=1)[:, None]; O = P + d / l * w * 1.3; V = [(*p, z) for p in P] + [(*p, z) for p in O] + [(*p, z + h) for p in O] + [(*p, z + h) for p in P]; F = []
        for i in range(n):
            j = (i + 1) % n
            for k in range(3): F.append((k * n + j, k * n + i, (k + 1) * n + i, (k + 1) * n + j)) if False else F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i)[::1 if k else 1])
        F = np.array(F); F0 = F.copy(); V = np.array(V); T = tri(F); nn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); ctr = V[T].mean(1) - np.array([*c, z + h / 2]); 
        rad = np.linalg.norm(P - c, axis=1).mean(); mid = V[T].mean(1); mid2 = mid.copy(); dirv = mid[:, :2] - c; dirv = dirv / np.linalg.norm(dirv, axis=1)[:, None] * (np.linalg.norm(dirv, axis=1).min() + w * .5)[..., None] if False else dirv
        want = np.zeros_like(nn); up = np.abs(nn[:, 2]) > np.linalg.norm(nn[:, :2], axis=1); want[up, 2] = np.sign(mid[up, 2] - (z + h / 2)); want[~up, :2] = dirv[~up]; bad = (nn * want).sum(1) < 0; T[bad] = T[bad][:, ::-1]; s.add(V, T, mat, param)
    def sign(s, c, w, h, kind, idx, face, tilt=0, back=True, mat=SIGN):
        """kind: 0 square screen (8), 1 wide (16), 2 tall (16); face = yaw of the outward normal"""
        n = np.array([math.cos(face), math.sin(face), 0]); t = np.array([-n[1], n[0], 0]); u = np.array([0, 0, 1.]); c = np.array(c, float)
        uv = {0: lambda i: ((i % 4) / 4, .75 - (i // 4) / 4, 1 / 4, 1 / 4), 1: lambda i: ((i % 4) / 4, .25 + (3 - i // 4) / 16, 1 / 4, 1 / 16), 2: lambda i: (i / 16, 0, 1 / 16, 1 / 4)}[kind](idx)
        q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; V = [c + t * a * w / 2 + u * b * h / 2 for a, b in q]; U = np.array([(uv[0] + (a + 1) / 2 * uv[2], uv[1] + (b + 1) / 2 * uv[3]) for a, b in q]); f = np.array([(0, 1, 2), (0, 2, 3)])
        s.add(V, f, mat, (kind * .25 + .1), U[f.ravel()])
        if back: s.box(c - n * .35, (.5, w + .7, h + .7), METAL, rot=(0, 0, face))
    def obj(s, name, ao=14., rays=14, floor=0.):
        V = np.concatenate(s.V); F = np.concatenate(s.F); ob = make_object(name, [(V, F, None, 25, np.concatenate(s.UV), None)], None)
        if rays:
            VV, FF = V, F
            if floor is not None: k = len(V); e = 400; VV = np.concatenate([V, [[-e, -e, floor], [e, -e, floor], [e, e, floor], [-e, e, floor]]]); FF = np.concatenate([F, [[k, k + 1, k + 2], [k, k + 2, k + 3]]])
            bake_ao(ob, BVHTree.FromPolygons(VV.tolist(), FF.tolist()), ao, rays)
        me = ob.data; at = me.color_attributes['Color']; C = np.ones(F.size * 4, 'f'); at.data.foreach_get('color', C); C = C.reshape(-1, 4); C[:, 1] = np.concatenate(s.M) / 8; C[:, 2] = np.concatenate(s.P); C[:, 3] = 1; at.data.foreach_set('color', C.ravel())
        print(name, len(F)); return ob

def ngon(n, r, rot=0, sx=1, sy=1): return [(math.cos(rot + 2 * math.pi * i / n) * r * sx, math.sin(rot + 2 * math.pi * i / n) * r * sy) for i in range(n)]
def rec(w, d, cx=0, cy=0): return [(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2), (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)]
# ---- dressing ----
def roof(b, w, d, z, n=7, cx=0, cy=0, mast=True):
    b.ring(rec(w - .8, d - .8, cx, cy), z, .5, 1.3)
    for _ in range(n):
        x, y = cx + R.uniform(-.36, .36) * w, cy + R.uniform(-.36, .36) * d; sx, sy, h = R.uniform(2, w * .22), R.uniform(2, d * .22), R.uniform(1.6, 5); b.box((x, y, z + h / 2), (sx, sy, h), PANEL, .5)
        if R.random() < .5: b.box((x, y, z + h + .3), (sx * .7, sy * .7, .6), METAL)
    if mast:
        x, y = cx + R.uniform(-.2, .2) * w, cy + R.uniform(-.2, .2) * d; h = R.uniform(14, 34); b.tube([(x, y, z), (x, y, z + h * .5), (x, y, z + h)], .22, n=5); b.box((x, y, z + h), (.7, .7, .7), NEON, .0)
        for k in range(3): b.box((x, y, z + h * (.35 + .2 * k)), (2.2 - .4 * k, .12, .12), METAL); b.box((x, y, z + h * (.4 + .2 * k)), (.12, 2.2 - .4 * k, .12), METAL)
def face_pts(w, d, side): # centre, normal yaw, tangent extent
    return [((0, -d / 2), -math.pi / 2, w), ((w / 2, 0), 0, d), ((0, d / 2), math.pi / 2, w), ((-w / 2, 0), math.pi, d)][side]
def acs(b, w, d, z0, z1, n, cx=0, cy=0):
    for _ in range(n):
        (px, py), yaw, L = face_pts(w, d, R.randrange(4)); t = round(R.uniform(-.42, .42) * L / MOD) * MOD; z = round(R.uniform(z0, z1) / FL) * FL + .7
        x = cx + px - math.sin(yaw) * t + math.cos(yaw) * .5; y = cy + py + math.cos(yaw) * t + math.sin(yaw) * .5; b.box((x, y, z), (1., 1.5, 1.), METAL, .3, rot=(0, 0, yaw))
def pipes(b, w, d, z0, z1, n, cx=0, cy=0):
    for _ in range(n):
        (px, py), yaw, L = face_pts(w, d, R.randrange(4)); t = R.uniform(-.46, .46) * L; o = R.uniform(.3, .6); x = cx + px - math.sin(yaw) * t + math.cos(yaw) * o; y = cy + py + math.cos(yaw) * t + math.sin(yaw) * o; a, c = sorted([R.uniform(z0, z1), R.uniform(z0, z1)]); c = max(c, a + 12)
        b.tube([(x, y, a), (x, y, (a + c) / 2), (x, y, min(c, z1))], R.uniform(.15, .38), n=5)
def balconies(b, w, d, z0, z1, side, cols, param=.2, cx=0, cy=0, depth=1.5):
    (px, py), yaw, L = face_pts(w, d, side); ca, sa = math.cos(yaw), math.sin(yaw); z = z0
    while z < z1:
        for c in cols:
            t = c * L; x = cx + px - sa * t + ca * depth / 2; y = cy + py + ca * t + sa * depth / 2; b.box((x, y, z), (depth, MOD * 1.8, .22), PANEL, param, rot=(0, 0, yaw)); b.box((x + ca * depth * .48, y + sa * depth * .48, z + .6), (.08, MOD * 1.8, 1.), METAL, .2, rot=(0, 0, yaw))
        z += FL
def vstrip(b, x, y, z0, z1, hue, w=.45): b.box((x, y, (z0 + z1) / 2), (w, w, z1 - z0), NEON, hue)
def shopfront(b, w, d, h=7.5):
    for sd in range(4):
        (px, py), yaw, L = face_pts(w, d, sd); ca, sa = math.cos(yaw), math.sin(yaw); n = max(2, int(L / 7))
        b.box((px + ca * 1.2, py + sa * 1.2, h), (2.6, L * .96, .35), PANEL, .3, rot=(0, 0, yaw)); b.box((px + ca * 2.5, py + sa * 2.5, h), (.12, L * .96, .22), NEON, R.random(), rot=(0, 0, yaw))
        for i in range(n):
            t = (i + .5) / n * L - L / 2; x, y = px - sa * t + ca * .25, py + ca * t + sa * .25; b.sign((x + ca * .5, y + sa * .5, h + 2.), L / n * .86, 1.9, 1, R.randrange(16), yaw)
            b.box((x, y, 3.2), (.3, L / n * .8, 4.6), LAMPM, R.random(), rot=(0, 0, yaw))
def bigsigns(b, w, d, z0, z1, n, cx=0, cy=0):
    for _ in range(n):
        sd = R.randrange(4); (px, py), yaw, L = face_pts(w, d, sd); ca, sa = math.cos(yaw), math.sin(yaw); k = R.random(); t = R.uniform(-.3, .3) * L; z = R.uniform(z0, z1)
        if k < .4: b.sign((cx + px - sa * t + ca * .9, cy + py + ca * t + sa * .9, z), 5, 20, 2, R.randrange(16), yaw)
        elif k < .75: # blade sign, perpendicular, both faces
            x, y = cx + px - sa * t + ca * 2.6, cy + py + ca * t + sa * 2.6; i = R.randrange(16)
            for q in (1, -1): b.sign((x + -sa * .3 * q, y + ca * .3 * q, z), 3.6, 14.4, 2, i, yaw + q * math.pi / 2, back=q > 0)
        else: b.sign((cx + px - sa * t + ca * .9, cy + py + ca * t + sa * .9, z), 13, 13, 0, R.randrange(8), yaw)

def megablock():
    b = B(); w, d = 34, 28; b.rect(0, 0, w, d, 0, 9, PANEL, .2, cap=False); shopfront(b, w, d); z = 9; k = 0
    while z < 92:
        h = FL * R.choice([4, 5, 6]); ox, oy = R.uniform(-2.5, 2.5), R.uniform(-2.5, 2.5); ww, dd = w + R.uniform(-5, 3), d + R.uniform(-4, 3); b.rect(ox, oy, ww, dd, z, z + h, WIN, R.choice([.05, .2, .35])); b.ring(rec(ww, dd, ox, oy), z, .5, .7)
        for sd in (0, 1, 2, 3):
            if R.random() < .55: balconies(b, ww, dd, z + FL, z + h, sd, [R.uniform(-.38, .38) for _ in range(2)], .2, ox, oy)
        acs(b, ww, dd, z, z + h - 1, 12, ox, oy); pipes(b, ww, dd, z, z + h, 3, ox, oy); z += h; k += 1
    roof(b, w - 4, d - 4, z); bigsigns(b, w + 3, d + 3, 24, 70, 6); vstrip(b, w / 2 + 1.5, -d / 2 - 1.5, 12, 80, .1); return b.obj('b_megablock')
def finned():
    b = B(); z = 0; w = 38; b.rect(0, 0, w + 6, w + 6, 0, 14, PANEL, .1); shopfront(b, w + 6, w + 6, 9); z = 14
    for ww, h in [(38, 76), (30, 62), (22, 46)]:
        b.rect(0, 0, ww, ww, z, z + h, CURTAIN, .3); n = int(ww / 4.2)
        for sd in range(4):
            (px, py), yaw, L = face_pts(ww, ww, sd)
            for i in range(n + 1): t = (i / n - .5) * L; b.box((px - math.sin(yaw) * t + math.cos(yaw) * .6, py + math.cos(yaw) * t + math.sin(yaw) * .6, z + h / 2 + 1.5), (1.3, .5, h + 3), PANEL, .6, rot=(0, 0, yaw))
        z += h; b.ring(rec(ww, ww), z - 1.4, 1.6, 1.4, NEON, .55); b.ring(rec(ww, ww), z, 1.4, 1.6)
    b.rect(0, 0, 13, 13, z, z + 16, PANEL, .5, scale=.5); b.tube([(0, 0, z + 16), (0, 0, z + 34), (0, 0, z + 56)], .5, n=6); b.box((0, 0, z + 56), (1, 1, 1), NEON, 0); bigsigns(b, 39, 39, 30, 70, 4); return b.obj('b_finned')
def cylinder():
    b = B(); n = 28; b.prism(ngon(n, 21), 0, 11, PANEL, .2); z = 11; r = 17
    for k in range(7):
        h = FL * 5; rr = r + (1.6 if k % 2 else 0); b.prism(ngon(n, rr), z, z + h, CURTAIN, .15, cap=False, su=99); b.ring(ngon(n, rr), z - .5, 1.5, 1.); b.ring(ngon(n, rr + .3), z + h - 1.4, 1., .3, NEON, .75 if k % 2 else .5); z += h
    b.add([(*p, z) for p in ngon(n, r)] + [(0, 0, z)], [(i, (i + 1) % n, n) for i in range(n)], PANEL); b.prism(ngon(n, 12), z, z + 9, PANEL, .5, scale=.8); b.prism(ngon(n, 22), z + 9, z + 12, METAL, .2, scale=1.06); b.ring(ngon(n, 23.4), z + 10, .4, .6, NEON, .5); b.tube([(0, 0, z + 12), (0, 0, z + 24), (0, 0, z + 40)], .4)
    for i in range(6): a = i * math.pi / 3; b.box((math.cos(a) * 19.6, math.sin(a) * 19.6, z / 2), (1.2, 2.2, z), PANEL, .7, rot=(0, 0, a))
    return b.obj('b_cylinder')
def twisted():
    b = B(); z = 0; n = 34; base = rec(32, 32); b.rect(0, 0, 40, 40, 0, 10, PANEL, .2); shopfront(b, 40, 40); z = 10
    for k in range(n):
        a0, a1 = k * .052, (k + 1) * .052; s0, s1 = 1 - .010 * k, 1 - .010 * (k + 1); P = np.array(base) * s0 @ np.array([[math.cos(a0), math.sin(a0)], [-math.sin(a0), math.cos(a0)]]); h = FL * 1.6
        b.prism(P, z, z + h, CURTAIN, .8, cap=False, scale=s1 / s0, rot=.052, su=9); b.ring(P, z - .3, .9, .6, PANEL, .8)
        for p in P: b.box((*p, z + h / 2), (1.1, 1.1, h), NEON if k % 1 == 0 else PANEL, .85)
        z += h
    b.add([(*p, z) for p in np.array(base) * s1 @ np.array([[math.cos(a1), math.sin(a1)], [-math.sin(a1), math.cos(a1)]])], [(0, 1, 2), (0, 2, 3)], PANEL); roof(b, 14, 14, z, 4); return b.obj('b_twisted')
def arcology():
    b = B(); z = 0; w = 92
    for k in range(6):
        h = 26; s1 = .86; Q = b.prism(rec(w, w * .8), z, z + h, WIN, .62, scale=s1, su=14); b.ring(rec(w, w * .8), z, 1.8, 2.2); b.ring(rec(w + 1, w * .8 + 1), z + .6, 1.6, .5, NEON, .08 if k % 2 else .55)
        for sd in range(4):
            (px, py), yaw, L = face_pts(w, w * .8, sd)
            for i in range(5): t = (i / 4 - .5) * L * .84; sl = (1 - s1) * (w if sd % 2 else w * .8) / 2; b.box((px - math.sin(yaw) * t * .93 - math.cos(yaw) * (sl / 2 - 1.), py + math.cos(yaw) * t * .93 - math.sin(yaw) * (sl / 2 - 1.), z + h / 2), (2.4, 2.4, h * 1.03), PANEL, .4, rot=(0, -math.atan2(sl, h), yaw))
        w = w * s1 - 4; z += h
    roof(b, w, w * .8, z, 9); bigsigns(b, 86, 70, 14, 24, 3); return b.obj('b_arcology')
def twin():
    b = B(); b.rect(0, 0, 62, 28, 0, 13, PANEL, .15); shopfront(b, 62, 28, 8)
    for s, H in ((-1, 172), (1, 146)):
        cx = s * 19; b.rect(cx, 0, 21, 21, 13, H, CURTAIN, .5)
        for x in (-1, 1):
            for y in (-1, 1): b.box((cx + x * 10.6, y * 10.6, (13 + H) / 2), (2.2, 2.2, H - 10), PANEL, .5); vstrip(b, cx + x * 11.9, y * 11.9, 20, H, .52 if s < 0 else .9, .28)
        for z in range(30, H, 19): b.ring(rec(21, 21, cx, 0), z, .9, 1.6)
        roof(b, 21, 21, H, 5, cx, 0)
    for z in (58, 96, 128):
        b.rect(0, 0, 19, 8, z, z + FL * 2, CURTAIN, .1); b.add([(-9.5, -4, z), (9.5, -4, z), (9.5, 4, z), (-9.5, 4, z)], [(0, 2, 1), (0, 3, 2)], PANEL); b.box((0, -4.2, z), (19, .3, .3), NEON, .52); b.box((0, 4.2, z), (19, .3, .3), NEON, .52)
        for x in np.linspace(-9, 9, 7): b.box((x, 0, z - .8), (.4, 8, 1.4), METAL)
    b.sign((0, -14.6, 34), 14, 14, 0, 2, -math.pi / 2); b.sign((0, 14.6, 34), 14, 14, 0, 5, math.pi / 2); return b.obj('b_twin')
def diagrid():
    b = B(); P = ngon(6, 20); b.prism(ngon(6, 24), 0, 10, PANEL, .2); H = 158; b.prism(P, 10, H, CURTAIN, .95); O = np.array(ngon(6, 21.2)); st = 18.5
    for i in range(6):
        a, c = O[i], O[(i + 1) % 6]; m = (a + c) / 2; z = 10.; k = 0
        while z < H - 2:
            for p, q in ((a, m), (c, m)): p, q = (p, q) if k % 2 == 0 else (q, p); b.tube([(*p, z), (*((p + q) / 2), z + st / 2), (*q, z + st)], .62, PANEL, .7, n=4)
            z += st; k += 1
        b.tube([(*a, 10), (*a, H / 2), (*a, H + 6)], .8, PANEL, .7, n=5); b.box((*(a * 1.03), H / 2), (.35, .35, H - 20), NEON, .5)
    for z in np.arange(10, H, st * 2): b.ring(ngon(6, 20.4), z, 1.2, 1.2)
    b.prism(ngon(6, 14), H, H + 12, WIN, .5, scale=.7); roof(b, 12, 12, H + 12, 3); return b.obj('b_diagrid')
def slab():
    b = B(); w, d, H = 52, 18, 104; b.rect(0, 0, w + 4, d + 4, 0, 11, PANEL, .2); shopfront(b, w + 4, d + 4); b.rect(0, 0, w, d, 11, H, WIN, .45)
    for i in range(9): x = (i / 8 - .5) * w; b.box((x, 0, H / 2 + 5), (1.1, d + 2.2, H - 8), PANEL, .3)
    for z in np.arange(11, H, FL * 4): b.box((0, 0, z), (w + 1.4, d + 1.6, .7), PANEL, .4)
    acs(b, w, d, 14, H - 5, 60); pipes(b, w, d, 12, H, 8); b.sign((-8, -d / 2 - 1.6, 62), 30, 30, 0, 1, -math.pi / 2); b.sign((9, d / 2 + 1.6, 58), 30, 30, 0, 4, math.pi / 2); bigsigns(b, w + 2, d + 2, 20, 40, 6); roof(b, w, d, H, 10); return b.obj('b_slab')
def cantilever():
    b = B(); z = 0; b.rect(0, 0, 20, 20, 0, 128, PANEL, .35); shopfront(b, 20, 20); z = 14; k = 0
    while z < 120:
        a = k * 1.35; h = FL * R.choice([3, 4]); ox, oy = math.cos(a) * 9, math.sin(a) * 9; w, d = R.uniform(20, 28), R.uniform(18, 25); b.rect(ox, oy, w, d, z, z + h, WIN, R.choice([.1, .55, .9])); b.add([(ox - w / 2, oy - d / 2, z), (ox + w / 2, oy - d / 2, z), (ox + w / 2, oy + d / 2, z), (ox - w / 2, oy + d / 2, z)], [(0, 2, 1), (0, 3, 2)], PANEL, .3)
        b.ring(rec(w, d, ox, oy), z - .2, .7, .8); b.ring(rec(w + .4, d + .4, ox, oy), z - .5, .3, .25, NEON, .08); b.ring(rec(w, d, ox, oy), z + h, .5, 1.); acs(b, w, d, z, z + h, 8, ox, oy); z += h + 2.5; k += 1
    roof(b, 18, 18, 128, 6); return b.obj('b_cantilever')
def spire():
    b = B(); b.prism(ngon(8, 30), 0, 18, PANEL, .2); z = 18; r = 21
    for k, (h, s) in enumerate([(70, .88), (64, .84), (56, .80), (46, .72), (40, .55)]):
        b.prism(ngon(8, r), z, z + h, CURTAIN, .25, scale=s, su=99)
        for i in range(8): a = 2 * math.pi * i / 8; b.tube([(math.cos(a) * r * 1.03, math.sin(a) * r * 1.03, z), (math.cos(a) * r * (1 + s) / 2 * 1.03, math.sin(a) * r * (1 + s) / 2 * 1.03, z + h / 2), (math.cos(a) * r * s * 1.03, math.sin(a) * r * s * 1.03, z + h)], .7, PANEL, .7, n=4)
        r *= s; z += h; b.ring(ngon(8, r), z - 1, 2.2, 2.4); b.ring(ngon(8, r + 2.4), z, .6, .7, NEON, .85 if k % 2 else .5); r -= 1.2
    b.tube([(0, 0, z), (0, 0, z + 30), (0, 0, z + 66)], .9); b.box((0, 0, z + 66), (1.4, 1.4, 1.4), NEON, 0)
    for k in range(5): b.prism(ngon(8, 4 - k * .6), z + 6 + k * 9, z + 7 + k * 9, METAL)
    return b.obj('b_spire')
def market():
    b = B(); w, d = 30, 18; b.rect(0, 0, w, d, 0, 20, WIN, .3); shopfront(b, w, d); z = 20
    for sd in range(4): balconies(b, w, d, 11.4, 20, sd, [-.3, 0, .3])
    acs(b, w, d, 11, 18, 22); pipes(b, w, d, 9, 20, 8); roof(b, w, d, z, 12); b.rect(-6, 2, 12, 10, 20, 31, WIN, .05); bigsigns(b, w, d, 14, 22, 6); b.sign((6, -d / 2 + 2, 27), 13, 13, 0, 3, -math.pi / 2)
    for x in (1, 11): b.tube([(x, -d / 2 + 3, 20), (x, -d / 2 + 3, 26), (x, -d / 2 + 3, 32)], .25, n=5)
    b.prism(ngon(12, 3.2, 0, 1, 1), 20, 27, PANEL, .7) if False else None
    for i in range(3): b.tube([(-13 + i * .9, d / 2 + .5, 0), (-13 + i * .9, d / 2 + .5, 10), (-13 + i * .9, d / 2 + .5, 20)], .3)
    return b.obj('b_market')
def midrise():
    b = B(); w, d = 26, 24; b.rect(0, 0, w, d, 0, 9, PANEL, .3); shopfront(b, w, d); b.rect(0, 0, w - 2, d - 2, 9, 47, WIN, .15); b.rect(3, -2, w - 11, d - 9, 47, 62, WIN, .35)
    for sd in range(4): balconies(b, w - 2, d - 2, 12.5, 46, sd, [-.33, .02, .36] if sd % 2 else [-.2, .22])
    for x in (-1, 1):
        for y in (-1, 1): b.box((x * (w / 2 - .9), y * (d / 2 - .9), 28), (1.5, 1.5, 38), PANEL, .5)
    acs(b, w - 2, d - 2, 10, 45, 30); pipes(b, w - 2, d - 2, 9, 47, 9); bigsigns(b, w, d, 18, 40, 6); roof(b, w - 2, d - 2, 47, 5, mast=False); roof(b, w - 12, d - 10, 62, 4, 3, -2); return b.obj('b_midrise')
# ---- trackside kit. local frame: x along the track, y to the left, z up, origin on the centreline road surface ----
HALF = 8.5
def lamp():
    b = B(); y = HALF + 1.5
    b.prism(ngon(8, .26, 0) , 0, .5, METAL); V = curve([(0, 0, .3), (0, 0, 4), (0, 0, 7.5), (0, -.5, 9.6), (0, -2.6, 10.3), (0, -5.2, 10.3)], 20); b.tube(V, .14, n=8, up=(1, 0, 0)); b.tube(V[:14] + [.0, .16, 0], .035, NEON, .5, n=4, up=(1, 0, 0))
    b.box((0, -4.3, 10.22), (.62, 2.3, .16), METAL); b.box((0, -4.3, 10.12), (.46, 2.1, .06), LAMPM, .5); b.box((0, -.6, 7.3), (.5, .5, .7), METAL); b.box((.3, 0, 2.2), (.25, .4, .8), METAL)
    return b.obj('p_lamp', 2, 12, None)
def gantry():
    b = B(); y = HALF + 2.; H = 9.2
    for s in (1, -1):
        for x in (-1.1, 1.1): b.box((x, s * y, H / 2), (.42, .42, H), METAL, .5)
        for i in range(5): z = .6 + i * 1.75; b.tube([(-1.1, s * y, z), (0, s * y, z + .85), (1.1, s * y, z + 1.7)], .09, n=4); b.tube([(1.1, s * y, z), (0, s * y, z + .85), (-1.1, s * y, z + 1.7)], .09, n=4)
        b.box((0, s * y, .5), (3.2, 1.5, 1.), PANEL, .5); vstrip(b, -1.36, s * (y - .1), 1, H, .5, .1); b.box((0, s * (y + .5), 3.), (1.1, .5, 1.8), METAL)
    for x in (-1.1, 1.1):
        for z in (H, H + 1.9): b.box((x, 0, z), (.26, 2 * y + .6, .26), METAL, .5)
    n = 14
    for i in range(n): y0, y1 = [(j / n - .5) * 2 * y for j in (i, i + 1)]; za, zb = (H, H + 1.9) if i % 2 else (H + 1.9, H); [b.tube([(x, y0, za), (x, (y0 + y1) / 2, (za + zb) / 2), (x, y1, zb)], .08, n=4) for x in (-1.1, 1.1)]; b.box((0, y0, H), (2.2, .14, .14), METAL)
    b.box((0, 0, H - .1), (1.7, 2 * y - 2, .06), METAL)
    for s in (-1, 1): b.box((s * 1.0, 0, H - .16), (.14, 2 * HALF, .08), LAMPM, .9)
    for i, yy in enumerate((-5.6, 0, 5.6)): b.sign((-1.45, yy, H + .95), 5.2, 1.7, 1, [0, 1, 0][i], math.pi)
    b.sign((1.45, 0, H + .95), 12, 2.0, 1, 2, 0); return b.obj('p_gantry', 3, 12)
def tunnelring():
    b = B(); L = 14.; n = 26; a = np.linspace(-.42, math.pi + .42, n); rx, rz, cz = HALF + 2.2, 7.4, 1.6; P = np.stack([np.cos(a) * rx, cz + np.sin(a) * rz], 1); O = np.stack([np.cos(a) * (rx + .0), cz + np.sin(a) * rz], 1)
    # shell facing inward
    V = [(x, p[0], p[1]) for x in np.linspace(-L / 2, L / 2, 5) for p in P]; f = tri(grid_faces(5, n)); V = np.array(V); nn = vnormals(V, f); inn = -(V - [0, 0, 2]); f = f if (nn * inn).sum() > 0 else f[:, ::-1]; U = np.array([(v[0], i % n) for i, v in enumerate(V)]); b.add(V, f, PANEL, .85, U[f.ravel()])
    def rib(x, w, t, m, h, k0=0, k1=n, sc=1.):
        pts = [(x, np.cos(q) * rx * sc, cz + np.sin(q) * rz * sc) for q in a[k0:k1]]; b.tube(pts, 0, m, h, up=(1, 0, 0), prof=rrect(t, w, min(w, t) * .2, 2))
    rib(-L / 2, .9, .7, METAL, .3, sc=.985); rib(-L / 2 + .62, .16, .22, NEON, .5, sc=.975); rib(-L / 2 - .62, .16, .22, NEON, .5, sc=.975); rib(0, .4, .35, METAL, .3, sc=.99)
    for q in (.62, math.pi - .62): y, z = math.cos(q) * rx * .975, cz + math.sin(q) * rz * .975; b.box((0, y, z), (L * .62, .5, .14), LAMPM, .5, rot=(q - math.pi / 2, 0, 0))
    for q, r_ in ((.25, .16), (.32, .10), (.38, .10), (math.pi - .25, .16), (math.pi - .33, .12), (1.35, .22), (1.8, .22), (1.5, .1)): y, z = math.cos(q) * rx * .955, cz + math.sin(q) * rz * .955; b.tube([(-L / 2, y, z), (0, y, z), (L / 2, y, z)], r_, METAL, .4, n=7)
    for s in (1, -1): b.sign((3.2, s * (rx - .75), 3.1), 5.6, 1.1, 1, 3, -s * math.pi / 2)
    b.box((0, 0, cz + rz - .7), (3.4, 1.5, .8), METAL, .4); b.tube([(-1.8, 0, cz + rz - 1.3), (0, 0, cz + rz - 1.3), (1.8, 0, cz + rz - 1.3)], .55, METAL, .5, n=14); return b.obj('p_tunnel', 3, 14, None)
def pylon():
    b = B(); H = 74; y = HALF + 3.4
    for s in (1, -1):
        pa = curve([(0, s * y, -60), (0, s * y * 1.05, -10), (0, s * y * 1.08, 14), (0, s * y * .85, 42), (0, s * 3.2, H)], 26); b.tube(pa, 0, PANEL, .5, up=(1, 0, 0), prof=rrect(2.6, 4.2, .5, 2)); b.tube(pa[8:] + [-2.16, 0, 0], .12, NEON, .5, n=4, up=(1, 0, 0)); b.tube(pa[8:] + [2.16, 0, 0], .12, NEON, .5, n=4, up=(1, 0, 0))
        for i in range(11):
            for sx in (1, -1): zt = 34 + i * 3.6; yy = np.interp(zt, pa[:, 2], pa[:, 1]); b.tube([(sx * 1.2, yy, zt), (sx * (6 + i * 5), (yy + s * (HALF + 1.6)) / 2, zt / 2 - i * .5), (sx * (12 + i * 11), s * (HALF + 1.6), .6)], .11, METAL, .2, n=4)
    b.box((0, 0, H), (4.4, 8, 3), PANEL, .5); b.box((0, 0, 24), (3, 2 * y * .98, 1.8), PANEL, .5); b.box((-1.6, 0, 24), (.15, 2 * y * .9, .3), NEON, .5); b.box((0, 0, H + 6), (.4, .4, 10), METAL); b.box((0, 0, H + 11), (1, 1, 1), NEON, 0); return b.obj('p_pylon', 8, 14, None)
def pier():
    b = B(); b.prism(ngon(8, 2.1, math.pi / 8), -60, -3.4, PANEL, .5, cap=False, sv=30); V = [(-1.6, -HALF - 1, -1.5), (-1.6, HALF + 1, -1.5), (-1.6, 3, -5.5), (-1.6, -3, -5.5)]; V += [(1.6, y, z) for _, y, z in V]; b.add(V, tri(np.array([(0, 1, 2, 3)[::-1], (4, 5, 6, 7), (0, 4, 7, 3)[::-1], (1, 2, 6, 5)[::-1], (3, 7, 6, 2)[::-1], (0, 1, 5, 4)])), PANEL, .5)
    b.box((-1.7, 0, -3.5), (.1, 6, .16), NEON, .08); b.box((1.7, 0, -3.5), (.1, 6, .16), NEON, .08); return b.obj('p_pier', 6, 10, None)
def skybridge():
    b = B(); L = 64; H = 6.5; b.rect(0, 0, 7, L, 0, H, CURTAIN, .1); b.add([(-3.5, -L / 2, 0), (3.5, -L / 2, 0), (3.5, L / 2, 0), (-3.5, L / 2, 0)], [(0, 2, 1), (0, 3, 2)], PANEL, .3)
    for s in (1, -1): b.box((s * 3.7, 0, 0), (.5, L, .7), PANEL, .5); b.box((s * 3.7, 0, H), (.5, L, .7), PANEL, .5); b.box((s * 4., 0, -.1), (.14, L, .14), NEON, .92)
    for i in range(17): y = (i / 16 - .5) * L; b.box((0, y, -.5), (7.6, .35, .8), METAL, .4); b.box((-3.75, y, H / 2), (.25, .3, H), METAL); b.box((3.75, y, H / 2), (.25, .3, H), METAL)
    for i in range(5): b.box((R.uniform(-1.5, 1.5), R.uniform(-.4, .4) * L, H + .9), (2.4, 4, 1.4), METAL, .4)
    b.sign((-4.4, 0, H / 2 + 1.), 22, 5.5, 1, 4, math.pi); b.sign((4.4, 0, H / 2 + 1.), 22, 5.5, 1, 5, 0); return b.obj('p_skybridge', 4, 12, None)
def billboard():
    b = B(); 
    for y in (-3.6, 3.6): b.box((0, y, 5), (.5, .5, 10), METAL, .5)
    b.box((.3, 0, 13.2), (.8, 14.6, 8.2), METAL, .4); b.sign((-.45, 0, 13.2), 14, 7.6, 0, 6, math.pi, back=False); b.box((-1.2, 0, 8.7), (1.6, 14, .12), METAL)
    for y in np.linspace(-6, 6, 5): b.tube([(-.2, y, 8.8), (-1.2, y, 8.7), (-1.9, y, 9.3)], .05, n=4); b.box((-1.95, y, 9.4), (.3, .5, .2), LAMPM, .5)
    for z in (9., 17.4): b.box((-.5, 0, z), (.14, 14.8, .14), NEON, .9)
    return b.obj('p_billboard', 3, 10, None)
def flyer():
    b = B(); V, F = beveled_box((5.2, 2.2, 1.2), .5, 1); V[:, 2] += np.where(V[:, 0] > 1, -.15 * (V[:, 0] - 1), 0); b.add(V, F, PANEL, .8); V2, F2 = beveled_box((2.6, 1.8, .9), .4, 1); b.add(V2 + [-.2, 0, .8], F2, CURTAIN, .9)
    for sx in (1.7, -1.7):
        for s in (1, -1): b.prism(np.array(ngon(10, .7)) + [sx, s * 1.6], -.5, 0, METAL, .4); b.prism(np.array(ngon(10, .5)) + [sx, s * 1.6], -.56, -.5, NEON, .5)
    b.box((2.62, 0, 0), (.1, 1.7, .16), LAMPM, .5); b.box((-2.62, 0, .1), (.1, 1.9, .14), NEON, 0.); return b.obj('p_flyer', 2, 10, None)
def startarch():
    b = B(); y = HALF + 3.6; H = 15.
    for sx in (-3.2, 3.2): pa = curve([(sx * 1.5, -y - 1, 0), (sx * 1.2, -y - .5, 7), (sx, -y + 2.6, H), (sx * .8, 0, H + 2.4), (sx, y - 2.6, H), (sx * 1.2, y + .5, 7), (sx * 1.5, y + 1, 0)], 54); b.tube(pa, 0, PANEL, .8, up=(1, 0, 0), prof=rrect(1.5, 1.7, .35, 3)); q = -.95 if sx < 0 else .95; b.tube(pa + [q, 0, 0], .11, NEON, .5, n=4, up=(1, 0, 0)); b.tube(pa * [1, .93, .955] + [0, 0, .1], .09, NEON, .92, n=4, up=(1, 0, 0))
    for i in range(4, 50, 3): t = i / 53; k = np.clip(t, 0, 1); a, c = [curve([(sx * 1.5, -y - 1, 0), (sx * 1.2, -y - .5, 7), (sx, -y + 2.6, H), (sx * .8, 0, H + 2.4), (sx, y - 2.6, H), (sx * 1.2, y + .5, 7), (sx * 1.5, y + 1, 0)], 54)[i] for sx in (-3.2, 3.2)]; b.tube([a, (a + c) / 2, c], .16, n=5)
    b.box((-3.3, 0, H - 2.6), (.6, 14.6, 3.9), METAL, .4); b.sign((-3.7, 0, H - 2.6), 14, 3.5, 1, 6, math.pi, back=False); b.sign((3.7, 0, H - 2.6), 14, 3.5, 1, 7, 0, back=True)
    for i in range(5): b.box((-3.2, (i - 2) * 2.4, H - 5.5), (.7, 1.2, 1.2), METAL, .5); b.prism(np.array(ngon(12, .42)) * 1, 0, .01, PANEL) if False else b.box((-3.6, (i - 2) * 2.4, H - 5.5), (.1, .8, .8), NEON, .02)
    return b.obj('p_start', 5, 12)
def stand():
    b = B(); L = 40
    for i in range(12): b.box((0, -i * 1.1, 2.2 + i * .62), (L, 1.1, .62), PANEL, .5); b.box((0, -i * 1.1 + .5, 2.55 + i * .62), (L, .06, .06), NEON, .5 if i % 2 else .9)
    for x in np.linspace(-L / 2, L / 2, 6): b.box((x, -14, 9), (.6, .6, 18), METAL); b.tube([(x, -14, 18), (x, -7, 17.5), (x, 1, 16)], .25, n=5); b.box((x, -6, 2.5), (.4, 12, 5), METAL)
    b.box((0, -6.5, 17.6), (L + 2, 16, .25), PANEL, .5, rot=(-.12, 0, 0)); b.box((0, 1.5, 16.5), (L + 2, .2, .5), NEON, .5); b.box((0, .7, 1.4), (L, .4, 2.8), PANEL, .4)
    for i in range(5): b.sign(((i - 2) * 8, 1., 1.5), 7.6, 1.9, 1, 8 + i, math.pi / 2, back=False)
    return b.obj('p_stand', 5, 10)
BL = [megablock, finned, cylinder, twisted, arcology, twin, diagrid, slab, cantilever, spire, market, midrise]; PR = [lamp, gantry, tunnelring, pylon, pier, skybridge, billboard, flyer, startarch, stand]
if __name__ == '__main__':
    objs = [f() for f in BL + PR]; print('TOTAL', sum(len(o.data.polygons) for o in objs))
    if not PREVIEW: export('public/assets/city.glb', objs)
    else:
        sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.render.resolution_x = 1500; sc.render.resolution_y = 640; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .55, .65, 1); sc.view_settings.view_transform = 'Standard'
        m = bpy.data.materials.new('v'); m.use_nodes = True; nt = m.node_tree; a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Color'; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(a.outputs[0], sp.inputs[0]); cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
        cols = [(.4, .4, .42), (.1, .2, .35), (1, .1, .6), (.05, .3, .5), (1, .8, .1), (1, .9, .7), (.15, .15, .15)]; e = cr.color_ramp.elements; e[0].color = (*cols[0], 1); e[1].position = 1 / 8 - .03; e[1].color = (*cols[1], 1)
        for i in range(2, 7): q = e.new(i / 8 - .03); q.color = (*cols[i], 1)
        nt.links.new(sp.outputs[1], cr.inputs[0]); mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'; nt.links.new(cr.outputs[0], mx.inputs[0]); nt.links.new(sp.outputs[0], mx.inputs['Scale']); nt.links.new(mx.outputs[0], bs.inputs['Base Color'])
        x = 0
        for i, o_ in enumerate(objs): o_.data.materials.append(m); big = i < len(BL); o_.location = ((i * 85 - 460) if big else ((i - len(BL)) * 60 - 260), 0 if big else -260, 0 if big else 30); 
        bpy.ops.object.light_add(type='SUN', rotation=(.7, .4, 0)); bpy.context.object.data.energy = 3; cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co; cd.clip_end = 5000
        for nme, loc, tgt, le in [('city_b', (0, -760, 330), (0, 0, 95), 26), ('city_p', (0, -430, 100), (0, -260, 28), 17)]: cd.lens = le; co.location = loc; co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'/tmp/claude-0/s/624280142452/scratchpad/{nme}.png'; bpy.ops.render.render(write_still=True)

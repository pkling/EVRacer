"""Chongqing's own architecture, used together with the kit in city.py: upswept roofs, stilt houses, the arch bridge, the monorail and the dragon.
python3 blender/chongqing.py [--preview <dir> [name ...]]"""
from city import *
LAC = 7   # lacquer, timber and tile. parameter: .05 grey tile, .2 jade tile, .5 vermilion, .7 timber, .95 gold, 1 lit red lantern
GREY, GREEN, RED, WOOD, GILT = .05, .2, .5, .7, .95
AMBER, JADE = .1, .5   # neon

def facing(b, V, F, want, mat, param=0., uv=None):
    """add triangles, each turned to face `want` (one vector, or one per triangle)"""
    V, F = np.asarray(V, float), np.asarray(F); F = tri(F) if F.shape[1] == 4 else F.copy(); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (n * np.asarray(want, float)).sum(1) < 0; F[bad] = F[bad][:, ::-1]; b.add(V, F, mat, param, None if uv is None else np.asarray(uv)[F.ravel()])
def eave(b, P, z, over=2.4, h=2.6, lift=1.5, inner=.55, tile=GREY, led=AMBER, n=6, rows=3):
    """sweeping tiled roof round the walls P (counter-clockwise): corners reach out and turn up. `inner` = size of the opening or ridge at the top, as a share of P"""
    P = np.array(P, float); c = P.mean(0); Q = c + (P - c) * inner; k = len(P)
    E = np.roll(P, -1, 0) - P; O = np.stack([E[:, 1], -E[:, 0]], 1) / np.linalg.norm(E, axis=1)[:, None]; m = O + np.roll(O, 1, 0); m = m / (m * O).sum(1)[:, None]      # outward normals, mitred at the corners
    for i in range(k):
        j = (i + 1) % k; a, e, o = P[i], P[j], O[i]; qa, qe = Q[i], Q[j]; t = np.array([-o[1], o[0]]); a2, e2 = a + m[i] * over, e + m[j] * over; V, U = [], []
        for v in np.linspace(0, 1, rows):
            for u in np.linspace(0, 1, n + 1):
                s = abs(2 * u - 1) ** 4; out = a2 + (e2 - a2) * u + (m[i] if u < .5 else m[j]) * over * .24 * s; q = qa + (qe - qa) * u
                p = out * (1 - v) + q * v; V.append((*p, z + (lift * s) * (1 - v) ** 2 + h * v ** 1.45)); U.append((p @ t, v * math.hypot(over, h) + .01))
        facing(b, V, grid_faces(rows, n + 1), (*o * .4, 1), LAC, tile, U); edge = np.array(V[:n + 1])
        W = [(*(a + (e - a) * u), z - .15) for u in np.linspace(0, 1, n + 1)]; facing(b, list(edge - [0, 0, .22]) + W, grid_faces(2, n + 1), (0, 0, -1), LAC, RED); facing(b, list(edge) + list(edge - [0, 0, .22]), grid_faces(2, n + 1), (*o, 0), LAC, GILT)
        if led is not None: b.tube(edge + [*(o * .08), -.06], .10, NEON, led, n=3)
        rib = np.array([V[r * (n + 1)] for r in range(rows)]); b.tube(rib + [0, 0, .12], .2, LAC, tile, n=3)      # hip rib
    return Q
def crown(b, w, d, z, cx=0, cy=0, over=2.6, h=5.5, tile=GREY, led=AMBER, lift=1.8):
    """closed hip roof with a ridge and finials"""
    along = w >= d; P = rec(w, d, cx, cy); eave(b, P, z, over, h * .5, lift, .62, tile, led); w2, d2 = w * .62, d * .62; r = abs(w2 - d2) / 2 + .8; e = (1, 0) if along else (0, 1); A, C = [(cx + s * e[0] * r, cy + s * e[1] * r, z + h) for s in (-1, 1)]; p = [(*q, z + h * .5) for q in rec(w2, d2, cx, cy)]; V = p + [A, C]
    F = [(0, 1, 5), (0, 5, 4), (2, 3, 4), (2, 4, 5), (1, 2, 5), (3, 0, 4)] if along else [(1, 2, 5), (1, 5, 4), (3, 0, 4), (3, 4, 5), (0, 1, 4), (2, 3, 5)]
    V = np.array(V); T = np.array(F); facing(b, V, T, V[T].mean(1) - [cx, cy, z - 2], LAC, tile, [(q[0] if along else q[1], q[2] * .8) for q in V]); b.box((cx, cy, z + h + .2), (2 * r + .8, .5, .9) if along else (.5, 2 * r + .8, .9), LAC, tile)
    for s in (-1, 1): b.box((cx + s * e[0] * (r + .5), cy + s * e[1] * (r + .5), z + h + .9), (.8, .55, 1.6) if along else (.55, .8, 1.6), LAC, GILT, rot=(0, -s * .35 * e[0], 0) if along else (s * .35, 0, 0))
def lantern(b, x, y, z, s=1., mat=LAC, param=1.):
    pr = [(.28, .62), (.62, .42), (.74, 0), (.62, -.42), (.28, -.62)]; n = 8; a = np.linspace(0, 2 * math.pi, n, endpoint=False); V = np.array([(x + math.cos(q) * r * s, y + math.sin(q) * r * s, z + h * s) for r, h in pr for q in a]); f = tri(grid_faces(len(pr), n, wrap_v=True)); facing(b, V, f, V[f].mean(1) - [x, y, z], mat, param)
    b.box((x, y, z + .68 * s), (.5 * s, .5 * s, .14 * s), LAC, GILT); b.box((x, y, z - .95 * s), (.16 * s, .16 * s, .7 * s), LAC, GILT)
def gallery(b, w, d, z, h, cx=0, cy=0, glow=True, sides=(0, 1, 2, 3), step=3.4, lamps=.2, rails=2):
    """timber storey: lit rooms behind red posts, a lattice transom and a balustrade"""
    b.rect(cx, cy, w - 2.2, d - 2.2, z, z + h, LAMPM if glow else WIN, .12 if glow else .1, cap=False); b.box((cx, cy, z + .1), (w + .5, d + .5, .28), LAC, WOOD); b.box((cx, cy, z + h - .3), (w - .1, d - .1, .5), LAC, RED)
    for sd in sides:
        (px, py), yaw, L = face_pts(w, d, sd); ca, sa = math.cos(yaw), math.sin(yaw); n = max(2, round(L / step)); at = lambda t, o: (cx + px - sa * t + ca * o, cy + py + ca * t + sa * o)
        for i in range(n + 1): t = (i / n - .5) * (L - .5); b.box((*at(t, -.25), z + h / 2), (.36, .36, h), LAC, RED, rot=(0, 0, yaw))
        for q, s_ in ((1.05, .12), (.62, .07), (h - .95, .10)): b.box((*at(0, -.2), z + q), (.12, L - .4, s_), LAC, WOOD, rot=(0, 0, yaw))
        for i in range(n * rails): t = ((i + .5) / (n * rails) - .5) * (L - .5); b.box((*at(t, -.2), z + .62), (.07, .09, .85), LAC, WOOD, rot=(0, 0, yaw)); b.box((*at(t, -1.02), z + h / 2), (.08, .10, h), LAC, WOOD, rot=(0, 0, yaw))
        for i in range(n):
            if R.random() < lamps: lantern(b, *at(((i + .5) / n - .5) * (L - .5), .55), z + h - 1.3, .62)
def stilts(b, w, d, z0, z1, cx=0, cy=0, nx=6, ny=3):
    for i in range(nx):
        for j in range(ny): x, y = cx + (i / (nx - 1) - .5) * (w - 1), cy + (j / (ny - 1) - .5) * (d - 1); b.box((x, y, (z0 + z1) / 2), (.55, .55, z1 - z0), LAC, WOOD)
        x = cx + (i / (nx - 1) - .5) * (w - 1)
        if i < nx - 1:
            q = (w - 1) / (nx - 1)
            for y in (cy - d / 2 + .5, cy + d / 2 - .5): b.tube([(x, y, z0 + .5), (x + q / 2, y, (z0 + z1) / 2), (x + q, y, z1 - .5)], .14, LAC, WOOD, n=4)

# ---------- buildings ----------
def stilt():
    b = B(); w, d = 30, 21; b.rect(0, 0, w, d, -14, 9, PANEL, .2); shopfront(b, w, d, 7); z = 9.2
    for k in range(5): # storeys jut out over one another
        ww, dd, ox, oy = w - 1 + R.uniform(-4, 2.5), d - 1 + R.uniform(-3, 2), R.uniform(-1.4, 1.4), R.uniform(-1.2, 1.2)
        if k == 1: stilts(b, ww - 3, dd - 3, z, z + 3.6, ox, oy); b.rect(ox, oy, ww - 9, dd - 8, z, z + 3.6, WIN, .05); z += 3.6
        gallery(b, ww, dd, z, 4., ox, oy, k % 2 == 0, step=4.2, rails=1); z += 4.; eave(b, rec(ww - 2, dd - 2, ox, oy), z, 2.6, 1.9, 1.1, .82, GREY, AMBER); z += 1.1
    crown(b, 19, 13, z + .6, -3, 0, 2.6, 6); b.rect(-3, 0, 18, 12, z - .6, z + .7, LAMPM, .1); gallery(b, 9, 9, z, 4.2, 10, 1); crown(b, 8.4, 8.4, z + 4.2, 10, 1, 2., 4.6)
    acs(b, w - 1, d - 1, 14, z - 6, 8); bigsigns(b, w + 1, d + 1, 14, 28, 5); return b.obj('b_stilt')
def tenement():
    b = B(); w, d, H = 38, 22, 82; b.rect(0, 0, w + 3, d + 3, -14, 9.5, PANEL, .2); shopfront(b, w + 3, d + 3); eave(b, rec(w + 1, d + 1), 10.4, 3.4, 2., 1.3, .9, GREEN, AMBER); b.rect(0, 0, w, d, 9.5, H, WIN, .2); relief(b, w, d, 9.5, H, 0, 0, 2)
    for z in np.arange(FL * 4, H - 3, FL): # open corridors along the front, cages and awnings
        b.box((0, -d / 2 - .9, z), (w - 2, 1.8, .22), PANEL, .3); b.box((0, -d / 2 - 1.75, z + .55), (w - 2, .1, 1.), LAC if int(z) % 5 == 0 else METAL, RED)
    for x in (-w / 2 + 1, -w / 6, w / 6, w / 2 - 1): b.box((x, -d / 2 - 1.7, (H + 9) / 2), (.7, .7, H - 9), PANEL, .4)
    for sd in (1, 2, 3): balconies(b, w, d, 16, H - 4, sd, [-.36, -.02, .33])
    acs(b, w, d, 12, H - 4, 70); pipes(b, w, d, 10, H, 10); b.ring(rec(w, d), H, .6, 1.2)
    for cx, ww, dd, n in ((-10, 13, 14, 2), (9, 15, 12, 1)): # houses that people have built on the roof
        z = H
        for k in range(n): gallery(b, ww, dd, z, 4., cx, 0, True); z += 4
        crown(b, ww - 1, dd - 1, z, cx, 0, 2.4, 5.4, GREEN if n > 1 else GREY)
    b.sign((8, d / 2 + 1.2, 58), 20, 20, 0, 0, math.pi / 2); bigsigns(b, w + 3, d + 4, 20, 60, 8); return b.obj('b_tenement')
def eavetower():
    b = B(); w = 34; b.rect(0, 0, w + 8, w + 8, -14, 12, PANEL, .15); shopfront(b, w + 8, w + 8, 9); eave(b, rec(w + 6, w + 6), 12.6, 3.6, 3, 2., .8, GREEN, JADE); z = 12
    for k in range(6):
        h = FL * [8, 7, 7, 6, 6, 5][k]; b.rect(0, 0, w, w, z, z + h, CURTAIN, .3, cap=False)
        for sd in range(4):
            (px, py), yaw, L = face_pts(w, w, sd)
            for t in (-.5, -.17, .17, .5): b.box((px - math.sin(yaw) * t * L + math.cos(yaw) * .3, py + math.cos(yaw) * t * L + math.sin(yaw) * .3, z + h / 2), (1.2, 1.2 if abs(t) < .4 else 1.8, h), LAC if abs(t) > .4 else PANEL, RED if abs(t) > .4 else .6, rot=(0, 0, yaw))
        z += h; b.ring(rec(w, w), z - 2.6, 1., .4, NEON, AMBER); eave(b, rec(w, w), z, 4.2, 3.2, 3., .84, GREEN, AMBER if k % 2 else JADE, n=10); w *= .88
    gallery(b, w, w, z + 2.4, 6, 0, 0, True, step=4.5, lamps=.9); crown(b, w - 1, w - 1, z + 8.4, 0, 0, 4.4, 11, GREEN, AMBER, 3.4); b.tube([(0, 0, z + 19), (0, 0, z + 30), (0, 0, z + 44)], .4, LAC, GILT); lantern(b, 0, 0, z + 27, 3.2); b.box((0, 0, z + 44), (.9, .9, .9), NEON, 0)
    bigsigns(b, 35, 35, 28, 60, 4); return b.obj('b_eave')
def lattice():
    b = B(); w, H = 30, 151.5; b.rect(0, 0, w + 6, w + 6, -14, 11, PANEL, .2); shopfront(b, w + 6, w + 6); b.rect(0, 0, w, w, 11, H, CURTAIN, .5); c = 12.5
    for sd in range(4): # window lattice standing off the glass: nested squares
        (px, py), yaw, L = face_pts(w, w, sd); ca, sa = math.cos(yaw), math.sin(yaw); n = 3; m = int((H - 14) / c)
        bar = lambda t, z, lt, lz, mt, p, o=1.5, th=.3: b.box((px - sa * t + ca * o, py + ca * t + sa * o, z), (th, lt, lz), mt, p, rot=(0, 0, yaw))
        for i in range(n):
            for j in range(m):
                t, z = (i + .5) / n * L - L / 2, 14 + (j + .5) * c; lit = (i + j * 3 + sd) % 7 == 0
                for q, mt, p in ((.40, LAC, RED), (.2, NEON if lit else LAC, AMBER if lit else GILT)):
                    for s in (-1, 1): bar(t, z + s * q * c, 2 * q * c, .32, mt, p); bar(t + s * q * c, z, .32, 2 * q * c, mt, p)
        for i in range(n + 1): bar((i / n - .5) * L, H / 2 + 7, .5, H - 14, LAC, RED, 1.2, .8)
    b.ring(rec(w + 3, w + 3), H - 1, 1, 1.6, LAC, GILT); b.rect(0, 0, 20, 20, H, H + 20, LAMPM, .1); [b.box((sx * 10.4, sy * 10.4, H + 10), (1.4, 1.4, 21), LAC, RED) for sx in (-1, 1) for sy in (-1, 1)]     # the lantern on top
    for z in (H + 5, H + 10, H + 15): b.ring(rec(20, 20), z, .8, .5, LAC, RED)
    for x in (-5, 0, 5): [b.box((x if a else s * 10.3, s * 10.3 if a else x, H + 10), (.5, .5, 20), LAC, RED) for s in (-1, 1) for a in (0, 1)]
    crown(b, 20, 20, H + 20, 0, 0, 3.4, 8, GREY, AMBER, 2.6); bigsigns(b, 35, 35, 26, 70, 3); return b.obj('b_lattice')
def pagoda():
    b = B(); r = 25.; b.prism(ngon(8, r + 6, math.pi / 8), -14, 7, PANEL, .2); b.ring(ngon(8, r + 6, math.pi / 8), 6.6, .5, .4, NEON, AMBER); z = 7
    for k in range(13):
        h = 8.6 - k * .22; P = ngon(8, r, math.pi / 8); b.prism(P, z, z + h, CURTAIN if k % 3 else LAMPM, .12, cap=False, su=99)
        for p in P: b.box((*(np.array(p) * 1.01), z + h / 2), (1., 1., h), LAC, RED, rot=(0, 0, math.atan2(p[1], p[0])))
        b.ring(P, z + h - 1.3, .3, .8, LAC, GILT); b.ring(P, z + .1, .7, .9, LAC, RED); z += h; eave(b, P, z, 3.6 - k * .08, 2.7, 1.7, .86, GREEN, AMBER if k % 2 else 0., n=4)
        [lantern(b, *(np.array(p) * (1 + 3.4 / r)), z - .3, .9) for p in (P if k % 2 == 0 else [])]; z += 1.7; r *= .948
    eave(b, ngon(8, r, math.pi / 8), z, 3, 8, 1.6, .06, GREEN, AMBER, n=6, rows=6); b.tube([(0, 0, z + 7), (0, 0, z + 20), (0, 0, z + 34)], .5, LAC, GILT, n=8)
    for i in range(6): b.prism(ngon(10, 2.6 - i * .32), z + 10 + i * 2.6, z + 10.8 + i * 2.6, LAC, GILT)
    b.box((0, 0, z + 34), (1.2, 1.2, 1.2), NEON, 0); return b.obj('b_pagoda')
def hongya():
    """cliff-side stack of stilt houses, front toward -y"""
    b = B(); W, D = 104, 26; b.rect(0, 5, W + 6, D - 4, -16, 8, PANEL, .5)
    for i in range(14): x = (i + .5) / 14 * W - W / 2; b.box((x, -6.4, 3.6), (5.2, .5, 6.4), LAMPM, .1); b.box((x - W / 28, -6.8, 4), (1.4, 1.6, 9), PANEL, .4)       # arches at the quay
    b.box((0, -8, 8.2), (W + 6, 7, .5), LAC, WOOD); b.box((0, -11.4, 8.2), (W + 6, .14, .2), NEON, AMBER)
    for cx, w, n, dy in ((-41, 20, 5, 0), (-21, 23, 8, -1.5), (2, 26, 10, .5), (25, 22, 7, -2), (43, 17, 5, 0)):
        z = 8.4; back = 0.
        for k in range(n):
            ww, dd = w - k * .5 + R.uniform(-.8, .8), 15 - k * .35; cy = -2 + dy + back; b.rect(cx, cy + dd / 2 + 4, ww - 1, 9, z - 5 if k else z, z + 5.2, PANEL if k < n - 2 else WIN, .1)      # the rock they lean on
            if k % 3 == 1: stilts(b, ww - 1, dd - 1, z, z + 2.6, cx, cy, 5, 2); b.rect(cx, cy + 1, ww - 4, dd - 4, z, z + 2.6, LAC, WOOD); z += 2.6
            gallery(b, ww, dd, z, 4., cx, cy, True, (0,), 3.9, .5, 0); z += 4.; eave(b, rec(ww - 1.6, dd - 1.6, cx, cy), z, 2.5, 1.6, 1.2, .86, GREY, AMBER); z += 1.; back += .55
        crown(b, w - 6, 11, z + .4, cx, -1 + dy + back, 2.8, 6.4); b.rect(cx, -1 + dy + back, w - 7, 10, z - .8, z + .6, LAMPM, .1, cap=False)
        if n > 6: gallery(b, 8, 8, z + 4.6, 3.6, cx, -1 + dy + back); crown(b, 7.4, 7.4, z + 8.2, cx, -1 + dy + back, 2.2, 5.2)
    b.sign((2, -13.6, 36), 5, 20, 2, 0, -math.pi / 2); b.sign((-31, -11.4, 24), 3.6, 14.4, 2, 3, -math.pi / 2); return b.obj('b_hongya')
def sail():
    """riverside towers bowed like sails, four of them carrying a glazed garden 250 m long in life, 150 here"""
    b = B(); b.rect(0, 0, 172, 40, -16, 14, PANEL, .15); shopfront(b, 172, 40, 9); b.ring(rec(172, 40), 14, .8, .5, NEON, AMBER); top = 142.
    for i, x in enumerate((-72, -43, -14, 14, 43, 72)):
        H = 212 if i in (2, 3) else 140; w, d, m = 20, 17, int(H / 11); bow = lambda z: -13 * (z / 212) ** 1.7 + 6; pw = lambda z: w * (1 - .12 * (z / 212) ** 2); P = lambda z: rec(pw(z), d * (1 - .25 * (z / 212) ** 2), x, bow(z)); zs = np.linspace(14, H, m)
        for z0, z1 in zip(zs, zs[1:]): p, q = P(z0), P(z1); [b.wall(p[k], p[(k + 1) % 4], z0, z1, CURTAIN, .5, taper=(q[k], q[(k + 1) % 4]), su=99) for k in range(4)]
        b.add([(*p, H) for p in P(H)], [(0, 1, 2), (0, 2, 3)], PANEL)
        for sx in (-1, 1): # luminous edges and white fins
            L = [(x + sx * (pw(z) / 2 + .2), bow(z) - d * (1 - .25 * (z / 212) ** 2) / 2 - .4, z) for z in zs]; b.tube(L, .28, NEON, AMBER if i in (2, 3) else JADE, n=4, up=(1, 0, 0)); b.tube([(p[0], p[1] + d * .5, p[2]) for p in L], 0, PANEL, .8, up=(1, 0, 0), prof=rrect(1.1, 1.4, .1, 1))
        for z in np.arange(30, H, 19): b.ring(P(z), z, .5, 1.1)
        if H > 200: b.tube([(x, bow(H), H), (x, bow(H), H + 8), (x, bow(H), H + 18)], .4); b.box((x, bow(H), H + 18), (.9, .9, .9), NEON, 0)
    xs = np.linspace(-90, 90, 19); r = 8.6 * np.sqrt(np.clip(1 - (xs / 91) ** 8, .02, 1)); y0 = -3.5; n = 14; a = np.linspace(0, 2 * math.pi, n, endpoint=False); V = np.array([(X, y0 + math.cos(q) * q_ * 1.25, top + 6 + math.sin(q) * q_ * .8) for X, q_ in zip(xs, r) for q in a]); f = tri(grid_faces(len(xs), n, wrap_v=True)); ctr = V[f].mean(1); facing(b, V, f, (ctr - [0, y0, top + 6]) * [.02, 1, 1], CURTAIN, .1, [(v[0] / MOD, i % n * .9) for i, v in enumerate(V)])
    for X, q_ in zip(xs[1:-1], r[1:-1]): b.tube([(X, y0 + math.cos(q) * q_ * 1.29, top + 6 + math.sin(q) * q_ * .83) for q in np.linspace(0, 2 * math.pi, 15)], .22, METAL, .6, n=4, up=(1, 0, 0))
    for s in (-1, 1): b.tube([(X, y0 + s * q_ * 1.29, top + 5) for X, q_ in zip(xs, r)], .3, NEON, AMBER, n=4)
    b.sign((0, -21, 24), 20, 20, 0, 1, -math.pi / 2); b.sign((-56, -21, 22), 15, 15, 0, 4, -math.pi / 2); b.sign((56, -21, 22), 15, 15, 0, 7, -math.pi / 2); return b.obj('b_sail')
def station():
    """tower block with the monorail running through it. Rail along x at z = 0"""
    b = B(); L, W = 52, 34; b.rect(0, 0, L, W, -60, -3.4, WIN, .2); relief(b, L, W, -30, -3.4, 0, 0, 2); acs(b, L, W, -28, -6, 40)
    for s in (-1, 1): b.rect(0, s * 10.6, L, 12.8, -3.4, 9, WIN, .35, cap=False); b.box((0, s * 4.3, 2.2), (L - 1, .2, 2.6), LAMPM, .5); b.box((0, s * 3.9, -1.2), (L - 1, 1., .3), PANEL, .6); b.box((0, s * 3.4, -1.), (L - 1, .1, .12), NEON, AMBER)
    facing(b, [(x, y, 9) for x, y in rec(L, 8.6)], [(0, 1, 2), (0, 2, 3)], (0, 0, -1), PANEL, .3); b.rect(0, 0, L, W, 9, 62, WIN, .2); relief(b, L, W, 9, 62, 0, 0, 2); acs(b, L, W, 12, 58, 70); pipes(b, L, W, 10, 60, 8)
    for s in (-1, 1): # framed mouths
        for y in (-4.7, 4.7): b.box((s * (L / 2 + .4), y, 2.8), (1.4, 1., 13), LAC, RED)
        b.box((s * (L / 2 + .4), 0, 9.4), (1.6, 11, 1.4), LAC, RED); b.box((s * (L / 2 + 1.2), 0, 8.6), (.2, 8.4, .22), NEON, AMBER); [b.box((s * (L / 2 + 1.2), y, 2.8), (.2, .22, 11.6), NEON, AMBER) for y in (-4.2, 4.2)]; b.sign((s * (L / 2 + 1.3), 0, 13.4), 16, 4, 1, 1, 0 if s > 0 else math.pi)
    for sd in (0, 2): balconies(b, L, W, 16, 60, sd, [-.36, -.12, .12, .36])
    for z in (-3, 9): b.ring(rec(L, W), z, .8, .8, LAC, RED)
    gallery(b, 30, 20, 62, 4.4, -6, 0); crown(b, 29, 19, 66.4, -6, 0, 3, 7.5, GREEN); gallery(b, 10, 12, 62, 4., 18, 0); crown(b, 9, 11, 66, 18, 0, 2.2, 5); b.sign((14, -W / 2 - 1.4, 40), 18, 18, 0, 3, -math.pi / 2); b.sign((-14, W / 2 + 1.4, 36), 18, 18, 0, 5, math.pi / 2); bigsigns(b, L + 1, W + 1, 18, 50, 6); return b.obj('b_station')

# ---------- trackside and fixed works. local frame as in city.py ----------
def paifang():
    """memorial gate over the start line"""
    b = B(); y = HALF + 3.3; sig = lambda x, z, w, h, i, f: b.sign((x, 0, z), w, h, 1, i, f, back=False)
    for s in (-1, 1):
        for x in (-2.2, 2.2): b.box((x, s * y, 8), (1.1, 1.1, 16), LAC, RED); b.box((x, s * y, .8), (1.9, 1.9, 1.6), PANEL, .7); b.box((x, s * y, 1.8), (1.5, 1.5, .4), LAC, GILT); b.box((x + (.6 if x > 0 else -.6), s * y, 8.6), (.1, .16, 12), NEON, AMBER)
        for z in (4.2, 11): b.box((0, s * y, z), (4.6, .5, .5), LAC, RED)
        lantern(b, -3.4, s * (y - 1.6), 9.4, 1.25); lantern(b, 3.4, s * (y - 1.6), 9.4, 1.25)
    for z, h in ((10.7, .8), (14.9, 1.)): b.box((0, 0, z), (4.9, 2 * y + 1.4, h), LAC, RED); [b.box((sx * 2.52, 0, z - h / 2 + .1), (.08, 2 * y, .14), LAC, GILT) for sx in (-1, 1)]
    b.box((0, 0, 12.8), (3.4, 2 * y - 1, 3.2), LAC, GREEN)
    for x in np.linspace(-9.6, 9.6, 13): b.box((0, x, 15.9), (3.6, .5, .9), LAC, GILT); b.box((0, x, 16.5), (4.6, .3, .4), LAC, RED)       # brackets
    crown(b, 4.4, 2 * y + 1, 16.9, 0, 0, 2.4, 4.4, GREEN, AMBER, 2.4); b.box((0, 0, 21.8), (2.6, 9.6, 2.8), LAC, RED); crown(b, 3.4, 10.4, 23.2, 0, 0, 2.2, 4.2, GREEN, AMBER, 2.2)
    sig(-2.75, 12.8, 13, 3.25, 6, math.pi); sig(2.75, 12.8, 13, 3.25, 7, 0); sig(-1.5, 21.8, 8, 2, 7, math.pi)
    for i in range(5): b.box((-2.3, (i - 2) * 2.4, 9.7), (.7, 1.2, 1.1), METAL, .5); b.box((-2.7, (i - 2) * 2.4, 9.7), (.1, .8, .8), NEON, .02)
    return b.obj('p_paifang', 4, 12)
def lanterns():
    """a string of lanterns across the road; the game sets their colour"""
    b = B(); y = HALF + 1.5
    for s in (-1, 1): b.tube([(0, s * y, -.5), (0, s * y, 5), (0, s * y, 10.4)], .13, LAC, RED, n=6); b.box((0, s * y, 10.5), (.4, .4, .3), LAC, GILT); b.box((0, s * y, .5), (.5, .5, 1), PANEL, .5)
    q = np.linspace(-1, 1, 21); sag = lambda t: 10.3 - 1.35 * (1 - t * t); b.tube([(0, t * y, sag(t)) for t in q], .03, n=4, up=(1, 0, 0))
    for i in range(9): t = (i - 4) / 4.6; lantern(b, 0, t * y, sag(t) - .95, .78 if i % 2 else .95, LAMPM, .5)
    return b.obj('p_lanterns', 2, 12, None)
def arch():
    """steel through-arch, 336 m, springing below the deck. Origin at mid-span on the road surface"""
    b = B(); L, y = 336, HALF + 3.7; f = lambda x: -28 + 96 * (1 - (x / (L / 2)) ** 2); g = lambda x: f(x) - 6.5 + 3 * (1 - (x / (L / 2)) ** 2); xs = np.linspace(-L / 2, L / 2, 43)
    for s in (-1, 1):
        for fn in (f, g): b.tube([(x, s * y, fn(x)) for x in xs], 0, LAC, RED, up=(0, 1, 0), prof=rrect(1.25, 1.25, .12, 1))
        for i, (p, q) in enumerate(zip(xs, xs[1:])): b.tube([(p, s * y, f(p)), (p, s * y, (f(p) + g(p)) / 2), (p, s * y, g(p))], .26, LAC, RED, n=4, up=(1, 0, 0)); A, C = (f(p), g(q)) if i % 2 else (g(p), f(q)); b.tube([(p, s * y, A), ((p + q) / 2, s * y, (A + C) / 2), (q, s * y, C)], .24, LAC, RED, n=4, up=(0, 1, 0))
        for o in (-.72, .72): b.tube([(x, s * y + o, f(x) + .2) for x in xs], .13, NEON, AMBER, n=4, up=(0, 1, 0))
        for x in np.arange(-132, 133, 12): # hangers with their sockets, and deck beams
            if g(x) > 3: b.tube([(x, s * y, g(x)), (x, s * y, g(x) / 2), (x, s * y, -.6)], .09, METAL, .4, n=6, up=(1, 0, 0)); b.box((x, s * y, .1), (.5, .5, 1.6), LAC, RED); b.box((x, s * y, 1.1), (.3, .3, .2), NEON, AMBER)
        b.box((0, s * y, -.95), (L - 40, 1.1, 1.5), LAC, RED); b.box((0, s * (y + .6), -.9), (L - 40, .12, .2), NEON, 0.)
        for sx in (-1, 1): b.box((sx * L / 2, s * y, -44), (13, 9, 40), PANEL, .5); b.box((sx * L / 2, s * y, -27), (9, 6, 9), PANEL, .5)
    for x in np.arange(-144, 145, 12): b.box((x, 0, -2.3), (.7, 2 * y, 1.1), LAC, RED)
    for x in np.arange(-108, 109, 18): # wind bracing, only where it clears the traffic
        z = f(x); b.box((x, 0, z), (.8, 2 * y, .8), LAC, RED); x2 = x + 18
        if x < 108:
            for s in (-1, 1): b.tube([(x, -s * y, z), (x + 9, 0, (z + f(x2)) / 2), (x2, s * y, f(x2))], .28, LAC, RED, n=4)
    for x in (-108, 108): b.sign((x * 1.012, 0, f(x) - 3), 13, 3.25, 1, 2, 0 if x > 0 else math.pi)
    return b.obj('p_arch', 6, 12, None)
def rail():
    b = B(); b.box((0, 0, -.8), (30.02, .85, 1.5), PANEL, .6); [b.box((0, s * .75, -1.7), (30, .12, .12), NEON, AMBER) for s in (-1, 1)]; b.box((0, 0, -1.7), (30, 1.7, .16), METAL)
    for x in np.arange(-13.5, 15, 3): b.box((x, 0, -1.55), (.2, 1.6, .3), METAL)
    return b.obj('p_rail', 2, 8, None)
def railpier():
    b = B(); b.prism(ngon(8, 1.15, math.pi / 8), -70, -4.4, PANEL, .5, cap=False, sv=33); V = [(sx * 1., y, z) for sx in (-1, 1) for y, z in ((-2.4, -1.8), (2.4, -1.8), (1., -4.6), (-1., -4.6))]; V = np.array(V); F = tri(np.array([(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)])); facing(b, V, F, V[F].mean(1) - V.mean(0), PANEL, .5); b.ring(ngon(8, 1.2, math.pi / 8), -6, .2, .2, NEON, AMBER); return b.obj('p_railpier', 4, 8, None)
def train():
    b = B(); n = 3; Lc = 15.2
    for i in range(n):
        x = (i - 1) * Lc; e = Lc / 2 - .25; xs = np.array([-e, -e + .3, 0, e - .3, e]); sc = np.array([.94, 1, 1, 1, .94])
        if i == 0: xs[:2] = [-e - .2, -e + 1.7]; sc[0] = .66
        if i == n - 1: xs[3:] = [e - 1.7, e + .2]; sc[4] = .66
        b.add(*sweep_mesh(np.stack([xs + x, xs * 0, 1.75 - (1 - sc) * 1.2], 1), rrect(3.0, 3.3, .5, 3), scale=np.stack([sc, sc], 1)), PANEL, .8)
        for s in (-1, 1): b.box((x, 0, 0), (.01, .01, .01), METAL); b.box((x, s * 1.52, 2.25), (Lc - 3.4, .06, 1.05), LAMPM, .5); b.box((x, s * 1.53, 1.25), (Lc - 2.6, .06, .22), NEON, JADE); b.box((x, s * 1.12, -.65), (Lc - 1.2, .5, 1.7), PANEL, .4); [b.box((x + q, s * 1.55, 1.9), (.12, .06, 2.3), METAL) for q in (-3.4, -2.2, 2.2, 3.4)]
        b.box((x, 0, 3.5), (Lc * .6, 1.6, .3), METAL)
        if i < n - 1: b.box((x + Lc / 2, 0, 1.7), (.7, 2.3, 2.6), METAL, .2)
    for s in (-1, 1): X = s * (n * Lc / 2 + .02); b.box((X - s * .4, 0, 2.3), (.5, 1.9, .9), CURTAIN, .3, rot=(0, -s * .25, 0)); [b.box((X - s * .05, y, 1.15), (.2, .4, .2), LAMPM if s > 0 else NEON, .5 if s > 0 else 0) for y in (-.7, .7)]
    return b.obj('p_train', 2, 12, None)
def cableway():
    b = B(); L = 400.
    for X in (0, L):
        for sx in (-1, 1):
            for sy in (-1, 1): b.tube([(X + sx * 5, sy * 7, -34), (X + sx * 3.4, sy * 6.4, 10), (X + sx * 2, sy * 5.6, 47)], .55, LAC, RED, n=6)
        for z in range(-20, 47, 11):
            k = np.interp(z, [-34, 47], [5, 2]); q = np.interp(z, [-34, 47], [7, 5.6]); [b.box((X, s * q, z), (2 * k, .4, .5), LAC, RED) for s in (-1, 1)]; [b.box((X + s * k, 0, z), (.4, 2 * q, .5), LAC, RED) for s in (-1, 1)]
            if z < 34: k2 = np.interp(z + 11, [-34, 47], [5, 2]); q2 = np.interp(z + 11, [-34, 47], [7, 5.6]); [b.tube([(X + s * k, -q, z), (X + s * (k + k2) / 2, 0, z + 5.5), (X + s * k2, q2, z + 11)], .2, METAL, .4, n=4) for s in (-1, 1)]
        b.box((X, 0, 47.4), (7, 13, 1.4), PANEL, .6); crown(b, 6, 12, 48.4, X, 0, 1.8, 4.4, GREY, AMBER, 1.6); b.box((X, 0, 46.5), (6, 13.2, .2), NEON, AMBER)
    for y in (-4.5, 4.5):
        for o in (-.35, .35): b.tube([(t * L, y + o, 46 - 36 * t * (1 - t)) for t in np.linspace(0, 1, 31)], .07, METAL, .3, n=4)
    return b.obj('p_cableway', 5, 8, None)
def cabin():
    b = B(); b.tube([(0, 0, 2.1), (0, 0, 0), (0, 0, -1.8)], .12, LAC, RED, n=6); b.box((0, 0, 2.05), (2.2, .9, .3), METAL); b.box((0, 0, -1.95), (6, 2.7, .3), LAC, RED); b.box((0, 0, -4.3), (6, 2.7, .9), LAC, RED); b.box((0, 0, -2.95), (5.7, 2.4, 1.9), LAMPM, .2)
    for x in (-2.9, -1, 1, 2.9): [b.box((x, s * 1.26, -2.95), (.16, .16, 1.9), LAC, RED) for s in (-1, 1)]
    [b.box((0, s * 1.38, -3.9), (5.8, .05, .12), NEON, AMBER) for s in (-1, 1)]; return b.obj('p_cabin', 1.5, 10, None)
def portal():
    """tunnel mouth: x runs into the hill"""
    b = B(); rx, rz, cz = HALF + 2.0, 7.2, 1.6; W, H0, H1 = 27, -8, 15.5; a = np.linspace(-.42, math.pi + .42, 29)[::-1]; In = np.stack([np.cos(a) * rx, cz + np.sin(a) * rz], 1); t = (In - [0, 4]); k = 1 / np.maximum(np.abs(t[:, 0]) / W, np.where(t[:, 1] > 0, t[:, 1] / (H1 - 4), -t[:, 1] / (4 - H0))); Out = [0, 4] + t * k[:, None]; n = len(a)
    for i in range(n - 1): # square the two upper corners
        for c in ((W, H1), (-W, H1)):
            if (Out[i][1] < H1 - .01) != (Out[i + 1][1] < H1 - .01) and np.sign(Out[i][0]) == np.sign(c[0]): facing(b, [(-1.5, *Out[i]), (-1.5, *c), (-1.5, *Out[i + 1])], [(0, 1, 2)], (-1, 0, 0), PANEL, .5)
    facing(b, [(-1.5, *p) for p in In] + [(-1.5, *p) for p in Out], grid_faces(2, n), (-1, 0, 0), PANEL, .5); V = np.array([(-1.5, *p) for p in In] + [(1.2, *p) for p in In]); f = tri(grid_faces(2, n)); facing(b, V, f, np.array([0, 0, 2.]) - V[f].mean(1), PANEL, .5)
    b.tube([(-1.6, *p) for p in In * [1.03, 1.0] + [0, .25]], .16, NEON, AMBER, n=5, up=(1, 0, 0)); b.tube([(-1.7, *p) for p in In * [1.12, 1.05] + [0, .6]], 0, LAC, RED, up=(1, 0, 0), prof=rrect(.5, .9, .08, 1))
    b.box((16, 0, H1 - 1.4), (35, 2 * W, 2.8), PANEL, .5); [b.box((16, s * (W - 1), (H0 + H1) / 2), (35, 2, H1 - H0), PANEL, .5) for s in (-1, 1)]; [b.box((-1.7, s * y, 4), (1., 1.4, 23), LAC, RED) for s in (-1, 1) for y in (13.2, 19.5, 26.3)]
    b.box((-1.9, 0, H1 - .2), (1.2, 2 * W + 1, 1.), LAC, RED); eave(b, rec(9, 2 * W, 3.2, 0), H1 + .6, 2.8, 3., 2., .6, GREEN, AMBER, n=16); gallery(b, 6, 24, H1 + 2.4, 4.4, 3.6, 0); crown(b, 5.4, 23, H1 + 6.8, 3.6, 0, 2.8, 5.4, GREEN, AMBER, 2.2)
    b.sign((-2.2, 0, 12.3), 11, 2.75, 1, 1, math.pi, back=False); [lantern(b, -2.9, s * 11.6, 9.6, 1.2) for s in (-1, 1)]; return b.obj('p_portal', 5, 12, None)
def dragon():
    """hologram, 240 long. nose at x = 0, tail at +x, z up. colour = (AO, fin, eye); uv = along, around (body) or ray coordinates (fins)"""
    b = B(); L, N, M = 240., 170, 12; x = np.linspace(9, L, N); r = np.interp(x, [9, 16, 40, 110, 180, 225, L], [1.55, 1.75, 2.35, 2.6, 1.8, .7, .12]); a = np.linspace(0, 2 * math.pi, M + 1); V = np.array([(X, math.cos(q) * k * .9, math.sin(q) * k) for X, k in zip(x, r) for q in a]); U = [(X / L, q / (2 * math.pi)) for X in x for q in a]; f = tri(grid_faces(N, M + 1)); facing(b, V, f, V[f].mean(1) * [0, 1, 1], 0, 0., U)
    def fin(P0, P1, nv=4, rays=1.): # membrane between two curves
        n = len(P0); v = np.linspace(0, 1, nv); V = [np.array(p) * (1 - k) + np.array(q) * k for p, q in zip(P0, P1) for k in v]; b.add(V, tri(grid_faces(n, nv)), 8, 0., np.array([(i / (n - 1) * rays, k) for i in range(n) for k in v])[tri(grid_faces(n, nv)).ravel()])
    X = np.linspace(14, 228, 256); R_ = np.interp(X, x, r); saw = (X / 4.2) % 1; fin([(q, 0, k * .95) for q, k in zip(X, R_)], [(q + 1.6, 0, k * (1.25 + .75 * s) + .3 * s) for q, k, s in zip(X, R_, saw)], 3, 51)      # crest
    # head: skull and open jaws, lofted
    def loft(xs, w, h, z, m=0): b.add(*sweep_mesh(np.stack([np.array(xs, float), 0 * np.array(xs), z], 1), circle(1, 14), scale=np.stack([w, h], 1)), m)
    loft([.0, .5, 1.6, 3.2, 5, 6.6, 8.2, 10.5], [.5, .95, 1.1, 1.05, 1.5, 1.85, 1.75, 1.6], [.28, .5, .55, .62, 1.05, 1.45, 1.6, 1.6], np.array([.55, .6, .62, .75, 1., .95, .5, 0])); loft([1.1, 1.8, 3.4, 5.4, 7.4], [.4, .7, .8, 1., 1.1], [.15, .24, .3, .5, .8], np.array([-1.75, -1.7, -1.45, -1.1, -.5]))
    for s in (-1, 1):
        V, F = beveled_box((.62, .3, .5), .14, 2); b.add(V + [4.7, s * 1.36, 1.55], F, 0, 1.); b.tube(curve([(5.3, s * 1.2, 1.9), (4.6, s * 1.5, 2.15), (3.9, s * 1.35, 1.8)], 8), .16, 8, 0., n=5)      # eye and brow
        for p in ([(6.2, s * .8, 2.2), (8., s * 1.5, 4.), (10.5, s * 2., 5.2), (13.4, s * 2.3, 5.6)], [(8.4, s * 1.55, 4.2), (8.7, s * 2.2, 5.5), (9.8, s * 2.6, 6.6)], [(10.6, s * 2., 5.2), (11.2, s * 2.7, 6.1), (12.6, s * 3., 6.9)]): b.tube(curve(p, 14), .17, 8, 0., n=5)      # antlers
        b.tube(curve([(.5, s * .8, .5), (-1.4, s * 2.6, .9), (.6, s * 4.4, 1.9), (5., s * 5., .9), (9.5, s * 5.6, 2.2)], 34), .09, 8, 0., n=4); b.tube(curve([(1.6, s * .6, -1.8), (2.2, s * 1., -3.2), (4., s * 1.3, -4.2), (6.4, s * 1.4, -4.)], 16), .1, 8, 0., n=4)      # whiskers and beard
        for i in range(7): t = i / 6; p = np.array([7.4 + .5 * i, s * 1.6 * math.cos(-.7 + 1.9 * t), 1.7 * math.sin(-.7 + 1.9 * t)]); q = curve([p, p * [1, 1.5, 1.5] + [2., 0, 0], p * [1, 2.1, 2.0] + [4.6, 0, .5], p * [1, 2.2, 1.8] + [7.4, 0, -.2]], 10); w = np.linspace(.75, .05, 10)[:, None] * [0, -.35 * math.sin(t * 3), .9]; fin(q + w, q - w, 3)      # mane
        for i in range(6): b.tube([(1.1 + i * .7, s * .8, .2), (1.15 + i * .7, s * .82, -.15), (1.25 + i * .7, s * .8, -.55 + .05 * i)], .07, 8, 0., n=4)      # teeth
        for X0, sc in ((46, 1.), (138, .9)): # legs with four claws
            k = np.interp(X0, x, r); kn = np.array([X0 + 3.4 * sc, s * (k + 2.2), -1.2]); ft = np.array([X0 - 1.6 * sc, s * (k + 3.4), -4.6 * sc]); b.tube(curve([(X0, s * k * .7, -.6), kn, (kn + ft) / 2 + [1., 0, -.6], ft], 14), .55 * sc, 0, 0., n=8)
            for j in range(4): d_ = np.array([-1.5 if j < 3 else 1.3, (j - 1) * .85 * s if j < 3 else 0, 0]); b.tube(curve([ft, ft + d_ * .7 + [0, 0, .25], ft + d_ * 1.3 + [0, 0, -.7]], 8), .17, 8, 0., n=5)
            q = curve([kn, kn + [2.5, s * .6, .8], kn + [5.4, s * .5, .5]], 9); fin(q + [0, 0, .6], q - [0, 0, .6], 3)
    for ang in np.linspace(0, 2 * math.pi, 7, endpoint=False): o = np.array([0, math.cos(ang), math.sin(ang)]); q = curve([np.array([L - 9, 0, 0]) + o * .5, np.array([L - 2, 0, 0]) + o * 2.6, np.array([L + 5, 0, 0]) + o * 2.2, np.array([L + 11, 0, 0]) + o * .7], 12); w = (np.sin(np.linspace(.2, 3.1, 12)) * .8)[:, None] * np.array([0, -o[2], o[1]]); fin(q + w, q - w, 3)      # tail flame
    return b.obj('p_dragon', .2, 4, None)
if __name__ == '__main__': produce([stilt, tenement, eavetower, lattice, pagoda, hongya, sail, station, paifang, lanterns, arch, rail, railpier, train, cableway, cabin, portal, dragon], 'public/assets/chongqing.glb')

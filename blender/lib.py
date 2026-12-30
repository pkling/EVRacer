"""Mesh toolkit used by the asset generators: spline surfaces, trimming, panel gaps, sweeps, AO."""
import bpy, math, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ---------- splines ----------
def bspline_basis(n, m, p=3):
    knots = np.concatenate([np.zeros(p), np.linspace(0, 1, n - p + 1), np.ones(p)])
    t = np.linspace(0, 1, m)
    t[-1] = 1 - 1e-9
    B = np.zeros((m, n + p))
    for i in range(n + p):
        B[:, i] = (t >= knots[i]) & (t < knots[i + 1])
    for k in range(1, p + 1):
        N = np.zeros((m, n + p - k))
        for i in range(n + p - k):
            a = knots[i + k] - knots[i]
            b = knots[i + k + 1] - knots[i + 1]
            if a > 0: N[:, i] += (t - knots[i]) / a * B[:, i]
            if b > 0: N[:, i] += (knots[i + k + 1] - t) / b * B[:, i + 1]
        B = N
    return B

def surface(net, mu, mv):
    net = np.asarray(net, float)
    return np.einsum('ui,vj,ijk->uvk', bspline_basis(net.shape[0], mu), bspline_basis(net.shape[1], mv), net)

def curve(pts, m, p=3):
    pts = np.asarray(pts, float)
    return bspline_basis(len(pts), m, min(p, len(pts) - 1)) @ pts

def grid_faces(nu, nv, flip=False, wrap_v=False):
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv if wrap_v else nv - 1), indexing='ij')
    a = i * nv + j; b = i * nv + (j + 1) % nv; c = (i + 1) * nv + (j + 1) % nv; d = (i + 1) * nv + j
    q = np.stack([a, b, c, d], -1).reshape(-1, 4)
    if flip: q = q[:, ::-1]
    return q

def tri(q):
    q = np.asarray(q)
    return np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])

def vnormals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)

# ---------- 2D signed distance ----------
def sd_poly(x, y, poly, r=0.0):
    P = np.stack([x, y], -1); poly = np.asarray(poly, float); n = len(poly)
    d = np.full(len(P), 1e9); s = np.ones(len(P))
    for i in range(n):
        a = poly[i]; b = poly[i - 1]; e = b - a; w = P - a
        h = np.clip((w @ e) / (e @ e), 0, 1)
        d = np.minimum(d, ((w - h[:, None] * e) ** 2).sum(1))
        c1 = P[:, 1] >= a[1]; c2 = P[:, 1] < b[1]; c3 = e[0] * w[:, 1] > e[1] * w[:, 0]
        m = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(m, -s, s)
    return s * np.sqrt(d) - r

# ---------- trimming ----------
class Surf:
    """Triangle surface with analytic normals; regions are produced by cutting along scalar fields."""
    def __init__(s, V, F, N=None):
        s.V = np.asarray(V, float); s.F = np.asarray(F, int)
        s.N = vnormals(s.V, s.F) if N is None else N
        s.R = np.zeros(len(s.F), int)

    def cut(s, fn, bit):
        f = fn(s.V)
        f = np.where(np.abs(f) < 4e-4, 4e-4, f)
        inside = f < 0
        V = [s.V]; N = [s.N]; nv = len(s.V); cache = {}; newV = []; newN = []
        side = inside[s.F]; cnt = side.sum(1)
        keep = (cnt == 0) | (cnt == 3)
        F = [s.F[keep]]; R = [s.R[keep] | np.where(cnt[keep] == 3, bit, 0)]
        def mid(a, b):
            nonlocal nv
            k = (a, b) if a < b else (b, a)
            if k in cache: return cache[k]
            t = f[a] / (f[a] - f[b])
            newV.append(s.V[a] + t * (s.V[b] - s.V[a])); m = s.N[a] + t * (s.N[b] - s.N[a])
            newN.append(m / np.linalg.norm(m)); cache[k] = nv; nv += 1
            return cache[k]
        nF = []; nR = []
        for T, sd, r in zip(s.F[~keep], side[~keep], s.R[~keep]):
            k = int(np.argmax(sd)) if sd.sum() == 1 else int(np.argmin(sd))
            a, b, c = int(T[k]), int(T[(k + 1) % 3]), int(T[(k + 2) % 3])
            ab, ac = mid(a, b), mid(a, c)
            ra = bit if sd[k] else 0; rb = 0 if sd[k] else bit
            nF += [(a, ab, ac), (ab, b, c), (ab, c, ac)]; nR += [r | ra, r | rb, r | rb]
        if nF: F.append(np.array(nF)); R.append(np.array(nR))
        if newV: V.append(np.array(newV)); N.append(np.array(newN))
        s.V = np.concatenate(V); s.N = np.concatenate(N); s.F = np.concatenate(F); s.R = np.concatenate(R)

    def region(s, mask):
        F = s.F[mask]; u, inv = np.unique(F, return_inverse=True)
        return s.V[u].copy(), inv.reshape(-1, 3), s.N[u].copy()

def boundary(F):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    k = set(map(tuple, e.tolist()))
    return [(a, b) for a, b in k if (b, a) not in k]

def panel(V, F, N, gap=0.0022, depth=0.02, bevel=0.003, keep_open=None):
    """Turn a trimmed region into a physical panel: pulled back from its edge, rounded lip, inner flange."""
    B = boundary(F); V = V.copy(); N = N.copy()
    if not B: return V, F, N
    idx = sorted({i for e in B for i in e}); inward = {i: np.zeros(3) for i in idx}
    for a, b in B:
        t = V[b] - V[a]; w = np.cross(N[a], t); l = np.linalg.norm(w)
        if l > 1e-9:
            inward[a] += w / l; inward[b] += w / l
    pos = {}; W = {}
    for i in idx:
        w = inward[i]; w = w / max(np.linalg.norm(w), 1e-9); W[i] = w
        lock = keep_open is not None and keep_open(V[i])
        if not lock: V[i] = V[i] + w * (gap + bevel)
        pos[i] = lock
    nv = len(V); addV = []; addN = []; addF = []; layers = []
    # lip profile: (outward, down, normal tilt) then a straight flange into the gap
    for (out, down, tilt) in [(0, 0, 0), (0.6 * bevel, 0.18 * bevel, 0.55), (bevel, bevel, 1), (bevel, depth, 1)]:
        m = {}
        for i in idx:
            nn = N[i] * (1 - tilt) - W[i] * tilt
            addV.append(V[i] - W[i] * out - N[i] * down); addN.append(nn / max(np.linalg.norm(nn), 1e-9)); m[i] = nv; nv += 1
        layers.append(m)
    for l0, l1 in zip(layers[:-1], layers[1:]):
        for a, b in B:
            if pos[a] and pos[b]: continue
            addF += [(l0[b], l0[a], l1[a]), (l0[b], l1[a], l1[b])]
    return np.concatenate([V, np.array(addV)]), np.concatenate([F, np.array(addF)]) if addF else F, np.concatenate([N, np.array(addN)])

# ---------- collector ----------
class Kit:
    def __init__(s): s.parts = {}
    def add(s, mat, V, F, N=None, angle=35, uv=None, hue=None):
        F = np.asarray(F)
        if F.ndim == 2 and F.shape[1] == 4: F = tri(F)
        s.parts.setdefault(mat, []).append((np.asarray(V, float), F, N, angle, uv, hue))
    def mirror(s, mat, V, F, N=None, angle=35):
        s.add(mat, V, F, N, angle)
        m = np.array([1, -1, 1.])
        s.add(mat, V * m, np.asarray(F)[:, ::-1], None if N is None else N * m, angle)

    def box(s, mat, c, size, bevel=0.0, rot=None, mirror=False, seg=2, taper=None):
        V, F = beveled_box(size, bevel, seg)
        if taper is not None:
            k = 1 - (V[:, 2] / size[2] + .5) * (1 - taper); V[:, 0] *= k; V[:, 1] *= k
        if rot is not None: V = V @ rotm(*rot).T
        V = V + np.array(c)
        (s.mirror if mirror else s.add)(mat, V, F)

    def lathe(s, mat, prof, seg=48, axis='y', center=(0, 0, 0), angle=35, arc=(0, 2 * math.pi), mirror=False, flip=False):
        prof = np.asarray(prof, float); full = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-6
        a = np.linspace(arc[0], arc[1], seg, endpoint=not full)
        r = prof[:, 0][None, :]; h = np.broadcast_to(prof[:, 1][None, :], (seg, len(prof)))
        ca, sa = np.cos(a)[:, None] * r, np.sin(a)[:, None] * r
        V = {'y': np.stack([ca, h, sa], -1), 'z': np.stack([ca, sa, h], -1), 'x': np.stack([h, ca, sa], -1)}[axis].reshape(-1, 3)
        n = len(prof); i, j = np.meshgrid(np.arange(seg if full else seg - 1), np.arange(n - 1), indexing='ij')
        A = i * n + j; B = A + 1; C = ((i + 1) % seg) * n + j + 1; D = ((i + 1) % seg) * n + j
        F = np.stack([A, B, C, D], -1).reshape(-1, 4)
        if flip: F = F[:, ::-1]
        V = V + np.array(center)
        (s.mirror if mirror else s.add)(mat, V, tri(F), None, angle)

    def sweep(s, mat, path, prof, up=(0, 0, 1), closed_prof=True, caps=True, scale=None, angle=35, mirror=False, twist=None):
        V, F = sweep_mesh(path, prof, up, closed_prof, caps, scale, twist)
        (s.mirror if mirror else s.add)(mat, V, F, None, angle)

    def extrude(s, mat, poly, h0, h1, plane='xy', bevel=0.0, mirror=False, angle=30):
        """Extrude a (possibly concave) polygon; triangulated with mathutils."""
        from mathutils.geometry import tessellate_polygon
        P = np.asarray(poly, float); n = len(P)
        area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
        if area < 0: P = P[::-1]
        def lift(p, h): return {'xy': (p[0], p[1], h), 'xz': (p[0], -h, p[1]), 'yz': (h, p[0], p[1])}[plane]
        ins = P
        if bevel > 0:
            d0 = P - np.roll(P, 1, 0); d1 = np.roll(P, -1, 0) - P
            n0 = np.stack([-d0[:, 1], d0[:, 0]], 1) / np.linalg.norm(d0, axis=1)[:, None]
            n1 = np.stack([-d1[:, 1], d1[:, 0]], 1) / np.linalg.norm(d1, axis=1)[:, None]
            nn = n0 + n1; nn /= np.maximum(np.linalg.norm(nn, axis=1)[:, None], 1e-6)
            ins = P + nn * bevel
        rings = [(ins, h0), (P, h0 + bevel), (P, h1 - bevel), (ins, h1)] if bevel > 0 else [(P, h0), (P, h1)]
        V = np.array([lift(p, h) for R, h in rings for p in R]); F = []
        for k in range(len(rings) - 1):
            for i in range(n):
                a = k * n + i; b = k * n + (i + 1) % n
                F += [(a, b, b + n), (a, b + n, a + n)]
        T = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in ins]])
        off = (len(rings) - 1) * n
        for t in T:
            a, b, c = t
            cr = (ins[b][0] - ins[a][0]) * (ins[c][1] - ins[a][1]) - (ins[b][1] - ins[a][1]) * (ins[c][0] - ins[a][0])
            if cr < 0: b, c = c, b
            F += [(a + off, b + off, c + off), (a, c, b)]
        (s.mirror if mirror else s.add)(mat, V, np.array(F), None, angle)

    def build(s, name, mats, ao_dist=0.5, ao_rays=20, ao_floor=None, join=True, extra=None):
        objs = []
        allV = []; allF = []; off = 0
        for mat, lst in s.parts.items():
            for V, F, *_ in lst:
                allV.append(V); allF.append(F + off); off += len(V)
        bvh = None
        if ao_rays:
            VV = np.concatenate(allV); FF = np.concatenate(allF)
            if ao_floor is not None:
                k = len(VV); e = 60 * max(ao_dist, 1); VV = np.concatenate([VV, [[-e, -e, ao_floor], [e, -e, ao_floor], [e, e, ao_floor], [-e, e, ao_floor]]])
                FF = np.concatenate([FF, [[k, k + 1, k + 2], [k, k + 2, k + 3]]])
            bvh = BVHTree.FromPolygons(VV.tolist(), FF.tolist())
        for mat, lst in s.parts.items():
            o = make_object(f'{name}_{mat}', lst, mats.get(mat))
            if bvh: bake_ao(o, bvh, ao_dist, ao_rays)
            objs.append(o)
        return objs

def rotm(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])

def beveled_box(size, bevel, seg=2):
    hx, hy, hz = np.array(size) / 2; b = min(bevel, hx * .95, hy * .95, hz * .95)
    if b <= 0:
        V = np.array([[x, y, z] for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)], float)
        return V, tri(np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]))
    # rounded box from a subdivided cube: clamp then push out by radius
    k = seg + 1; ts = lambda h: np.concatenate([np.linspace(0, 1, k) - 1, np.linspace(0, 1, k)])
    V = []; F = []; ang = np.linspace(-math.pi / 4, math.pi / 4, 2)
    g = np.concatenate([-h_arr(seg), h_arr(seg)[::-1]])
    for ax in range(3):
        for sgn in (-1, 1):
            m = len(g); off = len(V)
            for u in g:
                for v in g:
                    p = np.zeros(3); p[ax] = sgn; p[(ax + 1) % 3] = u; p[(ax + 2) % 3] = v
                    core = np.sign(p) * (np.array([hx, hy, hz]) - b)
                    q = np.zeros(3); q[ax] = sgn
                    uu = (abs(u)); vv = abs(v)
                    d = np.array([0, 0, 0.]); d[ax] = sgn; d[(ax + 1) % 3] = np.sign(u) * math.tan(edge(u)); d[(ax + 2) % 3] = np.sign(v) * math.tan(edge(v))
                    d /= np.linalg.norm(d); V.append(core + d * b)
            q = grid_faces(m, m, flip=(sgn < 0)); F.append(q + off)
    V = np.array(V); F = tri(np.concatenate(F))
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    bad = (n * V[F].mean(1)).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    # weld
    key = np.round(V, 6); u, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); F = inv.reshape(-1)[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return u, F
def h_arr(seg): return 1 + np.linspace(1, 0, seg + 1)   # encodes bevel param: 2 => 45deg, 1 => flat
def edge(u): return (abs(u) - 1) * math.pi / 4

def sweep_mesh(path, prof, up=(0, 0, 1), closed_prof=True, caps=True, scale=None, twist=None):
    P = np.asarray(path, float); prof = np.asarray(prof, float); n = len(P); m = len(prof)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    U = np.broadcast_to(np.array(up, float), P.shape); S = np.cross(T, U); S /= np.maximum(np.linalg.norm(S, axis=1)[:, None], 1e-9)
    U = np.cross(S, T); sc = np.ones(n) if scale is None else np.asarray(scale)
    sc = sc if sc.ndim == 2 else np.stack([sc, sc], 1)
    px = prof[None, :, 0] * sc[:, :1]; py = prof[None, :, 1] * sc[:, 1:]
    if twist is not None:
        c, s_ = np.cos(twist)[:, None], np.sin(twist)[:, None]; px, py = px * c - py * s_, px * s_ + py * c
    V = (P[:, None] + S[:, None] * px[..., None] + U[:, None] * py[..., None]).reshape(-1, 3)
    F = tri(grid_faces(n, m, wrap_v=closed_prof))
    area = 0.5 * np.sum(prof[:, 0] * np.roll(prof[:, 1], -1) - np.roll(prof[:, 0], -1) * prof[:, 1])
    if area > 0: F = F[:, ::-1]
    if caps and closed_prof:
        cap = []
        for k in range(1, m - 1):
            a = (0, k, k + 1); b = ((n - 1) * m, (n - 1) * m + k + 1, (n - 1) * m + k)
            cap += [a[::-1], b[::-1]] if area < 0 else [a, b]
        nv = len(V); cap = np.array(cap)
        V = np.concatenate([V, V[:m], V[-m:]]); cap = np.where(cap < m, cap + nv, cap - (n - 1) * m + nv + m)
        F = np.concatenate([F, cap[:, ::-1]])
    return V, F

def circle(r, n=12, r2=None): a = np.linspace(0, 2 * math.pi, n, endpoint=False); return np.stack([np.cos(a) * r, np.sin(a) * (r2 or r)], 1)
def rrect(w, h, r, k=3):
    out = []
    for cx, cy, a0 in [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)]:
        for t in np.radians(np.linspace(a0, a0 + 90, k)): out.append((cx + math.cos(t) * r, cy + math.sin(t) * r))
    return np.array(out)

def make_object(name, lst, mat):
    V = np.concatenate([p[0] for p in lst]); off = 0; Fs = []
    for p in lst: Fs.append(p[1] + off); off += len(p[0])
    F = np.concatenate(Fs); me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f').ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype('i').ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype='i'))
    me.update(calc_edges=True)
    # split normals: analytic where provided, angle-weighted-by-crease otherwise
    LN = np.zeros((F.size, 3)); o = 0
    for V_, F_, N_, ang, *_ in lst:
        k = F_.size
        LN[o:o + k] = N_[F_.ravel()] if N_ is not None else crease_normals(V_, F_, ang)
        o += k
    me.polygons.foreach_set('use_smooth', np.ones(len(F), dtype=bool))
    me.normals_split_custom_set(LN.tolist())
    if any(p[4] is not None for p in lst):
        uv = me.uv_layers.new(name='UVMap'); U = np.concatenate([p[4] if p[4] is not None else np.zeros((p[1].size, 2)) for p in lst])
        uv.data.foreach_set('uv', U.astype('f').ravel())
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    return ob

def crease_normals(V, F, angle):
    key = np.round(V, 5); _, inv = np.unique(key, axis=0, return_inverse=True); G = inv.reshape(-1)[F]
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = np.linalg.norm(n, axis=1, keepdims=True); u = n / np.maximum(A, 1e-12)
    c = math.cos(math.radians(angle)); flat = G.ravel(); order = np.argsort(flat, kind='stable'); fs = flat[order]
    st = np.flatnonzero(np.r_[True, fs[1:] != fs[:-1]]); en = np.r_[st[1:], len(fs)]; out = np.zeros((F.size, 3))
    fi = order // 3
    for a, b in zip(st, en):
        t = fi[a:b]; un = u[t]; w = n[t]; M = (un @ un.T) >= c; out[order[a:b]] = M @ w
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)

_rng = np.random.default_rng(4)
def hemi(n):
    i = np.arange(n) + .5; r = np.sqrt(i / n); th = math.pi * (1 + 5 ** .5) * i
    return np.stack([r * np.cos(th), r * np.sin(th), np.sqrt(1 - i / n)], 1)
def bake_ao(ob, bvh, dist, rays):
    me = ob.data; nl = len(me.loops)
    N = np.zeros(nl * 3, 'f'); me.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3)
    vi = np.zeros(nl, 'i'); me.loops.foreach_get('vertex_index', vi); co = np.zeros(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co); P = co.reshape(-1, 3)[vi]
    key = np.round(np.concatenate([P, N * .2], 1), 2 if False else 3); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    H = hemi(rays); vals = np.zeros(len(i), 'f'); rc = bvh.ray_cast
    for k, l in enumerate(i):
        n = N[l]; t = np.cross(n, [0, 0, 1.] if abs(n[2]) < .9 else [1., 0, 0]); t /= np.linalg.norm(t) + 1e-9; b = np.cross(n, t)
        D = H[:, :1] * t + H[:, 1:2] * b + H[:, 2:] * n; o = Vector((P[l] + n * dist * .006).tolist()); acc = 0.
        for d in D.tolist():
            h = rc(o, Vector(d), dist)[3]
            acc += 1. if h is None else (h / dist) ** .7
        vals[k] = acc / rays
    a = vals[inv.reshape(-1)]
    at = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER') if 'Color' not in me.color_attributes else me.color_attributes['Color']
    C = np.ones(nl * 4, 'f'); at.data.foreach_get('color', C) if False else None
    C = C.reshape(-1, 4); C[:, 0] = a; C[:, 1] = a; C[:, 2] = a; at.data.foreach_set('color', C.ravel())
    me.color_attributes.render_color_index = 0

# ---------- scene helpers ----------
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name, col=(.5, .5, .5), rough=.4, metal=0., emit=None, es=1., coat=0., alpha=1., trans=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .03
    if trans: b.inputs['Transmission Weight'].default_value = trans
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    return m
def export(path, objs):
    for o in bpy.context.scene.objects: o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_yup=True,
        export_normals=True, export_texcoords=True, export_vertex_color='ACTIVE', export_all_vertex_colors=True, export_materials='EXPORT', export_animations=False)

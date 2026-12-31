"""Neon signs, screens, the title wordmark and the page icon, built in 3D and rendered with Cycles. python3 blender/signs.py [atlas|mark|icon] [--size N] [--out DIR]
Atlas, 16 x 16 units: rows 0-7 eight 4 x 4 screens, rows 8-11 sixteen 4 x 1 signs, rows 12-15 sixteen 1 x 4 signs. Row 0 is the top of the image."""
import re, sys, os, json, math, random, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.dirname(HERE)); sys.path.insert(0, HERE)
from lib import *
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SIZE, OUT = int(arg('--size', 4096)), arg('--out', 'public/assets'); WHAT = [a for a in sys.argv[1:2] if a in ('atlas', 'mark', 'icon')] or ['atlas', 'mark', 'icon']
R = random.Random(77)
ST = json.loads(subprocess.check_output(['node', '--input-type=module', '-e', "import { strokes } from './src/glyphs.js'; const o = {}; for (const c of 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-./:+%> ') o[c] = strokes(c); for (let i = 0; i < 20; i++) o['k' + i] = strokes(i); console.log(JSON.stringify(o))"]))

# ---------- materials ----------
def lin(h): c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)
CACHE = {}
def glow(col, cast=5., core=.16, seen=1.):
    """gas tube: the camera sees its colour with a paler core, the panel behind it receives `cast` times as much light"""
    k = ('g', col, cast, core, seen)
    if k in CACHE: return CACHE[k]
    m = bpy.data.materials.new('glow'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    lw, mix, em, lp, mr, o = N('ShaderNodeLayerWeight'), N('ShaderNodeMix'), N('ShaderNodeEmission'), N('ShaderNodeLightPath'), N('ShaderNodeMapRange'), N('ShaderNodeOutputMaterial'); mix.data_type = 'RGBA'; lw.inputs[0].default_value = .35
    c = lin(col); pale = tuple(v + (1 - v) * core for v in c); mix.inputs[6].default_value = (*pale, 1); mix.inputs[7].default_value = (*c, 1); L(lw.outputs['Facing'], mix.inputs[0]); L(mix.outputs[2], em.inputs[0])
    mr.inputs[3].default_value = cast; mr.inputs[4].default_value = seen; L(lp.outputs['Is Camera Ray'], mr.inputs[0]); L(mr.outputs[0], em.inputs[1]); L(em.outputs[0], o.inputs[0]); CACHE[k] = m; return m
def paint(col, rough=.45, metal=0., coat=0., trans=0.):
    k = ('p', col, rough, metal, coat, trans)
    if k not in CACHE: CACHE[k] = mat('paint', lin(col), rough, metal, coat=coat, trans=trans)
    return CACHE[k]
def grad(a, b, x0, y0, x1, y1, s=1.):
    """emissive screen, colour a at (x0, y0) running to b at (x1, y1)"""
    m = bpy.data.materials.new('grad'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; g, sp, d, r, e, o = N('ShaderNodeNewGeometry'), N('ShaderNodeVectorMath'), N('ShaderNodeVectorMath'), N('ShaderNodeValToRGB'), N('ShaderNodeEmission'), N('ShaderNodeOutputMaterial')
    v = np.array([x1 - x0, y1 - y0]); v = v / (v @ v); sp.operation = 'SUBTRACT'; sp.inputs[1].default_value = (x0, y0, 0); d.operation = 'DOT_PRODUCT'; d.inputs[1].default_value = (*v, 0); L(g.outputs['Position'], sp.inputs[0]); L(sp.outputs[0], d.inputs[0]); L(d.outputs['Value'], r.inputs[0]); r.color_ramp.elements[0].color = (*lin(a), 1); r.color_ramp.elements[1].color = (*lin(b), 1); L(r.outputs[0], e.inputs[0]); e.inputs[1].default_value = s; L(e.outputs[0], o.inputs[0]); return m

# ---------- geometry ----------
def mesh(V, F, m, smooth=30): return make_object('m', [(np.asarray(V, float), tri(F) if np.asarray(F).shape[1] == 4 else np.asarray(F), None, smooth, None)], m)
def box(x, y, z, w, h, d, m, bev=0., rot=0.): V, F = beveled_box((w, h, d), bev, 2); return mesh(V @ rotm(0, 0, rot).T + [x, y, z], F, m)
def ball(x, y, z, r, m, sx=1, sy=1, sz=1, n=24):
    a = np.linspace(0, 2 * math.pi, n * 2, endpoint=False); p = np.linspace(.0001, math.pi - .0001, n); V = [(x + math.sin(q) * math.cos(t) * r * sx, y + math.sin(q) * math.sin(t) * r * sy, z + math.cos(q) * r * sz) for q in p for t in a]; return mesh(V, grid_faces(n, len(a), wrap_v=True), m, 60)
def disc(x, y, z, r, d, m, n=96): a = np.linspace(0, 2 * math.pi, n, endpoint=False); V, F = sweep_mesh([(x, y, z), (x, y, z + d / 2), (x, y, z + d)], np.stack([np.cos(a) * r, np.sin(a) * r], 1), (0, 1, 0)); return mesh(V, F, m)
def tube(paths, r, m, res=5, closed=False):
    c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res; c.use_fill_caps = True
    for P in paths: s = c.splines.new('POLY'); s.points.add(len(P) - 1); s.points.foreach_set('co', np.c_[np.asarray(P, float), np.ones(len(P))].ravel()); s.use_cyclic_u = closed; s.use_smooth = True
    o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); return o
def soften(P, r):
    """round the corners of a polyline, as a glass bender would"""
    P = [np.array(p, float) for p in P]
    if len(P) > 3 and np.allclose(P[0], P[-1]): P = [(P[0] + P[1]) / 2] + P[1:-1] + [P[0], (P[0] + P[1]) / 2]   # closed letters join mid-stroke, not at a corner
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]): u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); k = min(r, lu * .45, lv * .45); p, q = b + u / lu * k, b + v / lv * k; out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q for t in np.linspace(0, 1, 6)]
    return out + [P[-1]]
def lay(s, x, y, h, w=.62, gap=.26, vertical=False, slant=0.):
    """stroke polylines for a centred string; s is text or a list of script indices"""
    ch = [f'k{c}' if isinstance(c, int) else c for c in s]; adv = h * 1.34 if vertical else h * (w + gap); L = len(ch) * adv - (h * .34 if vertical else h * gap); out = []
    for i, c in enumerate(ch):
        ox, oy = (x - h * w / 2, y + L / 2 - i * adv) if vertical else (x - L / 2 + i * adv, y + h / 2)
        out += [[(ox + p[0] * h * w + (1 - p[1]) * h * slant, oy - p[1] * h) for p in l] for l in ST[c]]
    return out
def fit(s, width, hmax, w=.62, gap=.26): return min(hmax, width / (len(s) * (w + gap) - gap))
def neon(s, x, y, h, col, z=.16, r=None, cast=5., **k): # double-ended tubes on stand-offs
    r = r or h * .055; L = lay(s, x, y, h, **k); tube([soften([(*p, z) for p in l], h * .10) for l in L], r, glow(col, cast))
    for l in L:
        for p in (l[0], l[-1]): tube([[(*p, 0), (*p, z)]], r * .8, paint('#30323a', .4), 2)
def slab(s, x, y, h, m, z=.0, d=.12, t=.15, **k): # built-up letters: bevelled bars, each a hair higher than the last so that no two faces coincide
    n = 0
    for l in lay(s, x, y, h, **k):
        for a, b in zip(l, l[1:]): a, b = np.array(a), np.array(b); c = (a + b) / 2; v = b - a; n += 1; box(*c, z + d / 2 + n * .0011, np.linalg.norm(v) + h * t, h * t, d, m, h * .018, math.atan2(v[1], v[0]))
def matrix(s, x, y, h, col, pitch, W, H): # LED dot matrix
    L = [(np.array(a), np.array(b)) for l in lay(s, x, y, h, w=.6, gap=.3) for a, b in zip(l, l[1:])]; on, off = [], []
    for i in range(int(W / pitch)):
        for j in range(int(H / pitch)):
            p = np.array([x - W / 2 + (i + .5) * pitch, y - H / 2 + (j + .5) * pitch]); d = min(np.linalg.norm(p - a - (b - a) * np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)) for a, b in L); (on if d < max(h * .07, pitch * .72) else off).append(p)
    for pts, m, r in ((on, glow(col, 3., .1), .47), (off, paint('#16181f', .3), .30)):
        a = np.linspace(0, 2 * math.pi, 10, endpoint=False); V = np.concatenate([[(*(p + np.array([math.cos(q), math.sin(q)]) * pitch * r), .05) for q in a] for p in pts]); F = np.array([(k * 10, k * 10 + i, k * 10 + i + 1) for k in range(len(pts)) for i in range(1, 9)]); mesh(V, F, m)
def panel(x, y, w, h, m, rim=None): # backing sheet in a tray whose walls keep each sign's light to itself
    box(x, y, -.05, w, h, .1, m); r = rim or paint('#15171d', .35, .8)
    for s in (-1, 1): box(x + s * (w / 2 - .015), y, .2, .03, h, .5, r); box(x, y + s * (h / 2 - .015), .2, w, .03, .5, r)
def border(x, y, w, h, col, r=.028, z=.14, inset=.1, c=.09):
    a, b = w / 2 - inset, h / 2 - inset; P = [(a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c), (-a + c, -b), (a - c, -b)]; tube([[(x + p, y + q, z) for p, q in P]], r, glow(col, 4.), 4, True)
def ribs(x, y, w, h, m, n, vertical=False): # corrugated backing catches the light in stripes
    for i in range(n): t = (i + .5) / n - .5; box(*((x, y + t * h) if vertical else (x + t * w, y)), .012, *((w - .06, h / n * .45) if vertical else (w / n * .45, h - .06)), .03, m, .008)

# ---------- the eight screens ----------
def neoterra(x, y):
    panel(x, y, 4, 4, grad('#ff2d6f', '#1b0038', x, y - 1.1, x, y + 2)); d = glow('#ffd08a', 2.5, .5)
    for i in range(9): # sun cut into slats
        t0, t1 = -1. + i * .222 + (.075 - i * .0085 if i < 8 else 0), -1. + (i + 1) * .222; a = np.linspace(t0, min(t1, .999), 8); P = [(math.sqrt(max(0, 1 - q * q)), q) for q in a] + [(-math.sqrt(max(0, 1 - q * q)), q) for q in a[::-1]]; V = [(x + p * 1.12, y + .42 + q * 1.12, .03) for p, q in P]; mesh(V, [(0, k, k + 1) for k in range(1, len(V) - 1)], d)
    for i in range(24): h = .25 + R.random() ** 2 * 1.15; w = .13 + R.random() * .12; X = x - 1.85 + i * .16; box(X, y - 1.0 + h / 2, .14 + (i % 3) * .04, w, h, .1, paint('#1a0626', .3), .01); [box(X + (R.random() - .5) * w * .6, y - .95 + R.random() * (h - .1), .2 + (i % 3) * .04, .02, .03, .01, glow(R.choice(['#ffd9a0', '#ff6fb0']), 1)) for _ in range(5)]
    box(x, y - 1.5, .06, 3.94, .98, .12, paint('#12021c', .15)); neon('NEOTERRA', x, y - 1.38, .42, '#ffffff', .22, r=.028); neon([R.randrange(20) for _ in range(9)], x, y - 1.77, .15, '#ff8fb8', .2, r=.010)
def helix(x, y):
    panel(x, y, 4, 4, grad('#0083a8', '#021e33', x - 1, y - 2, x + 1, y + 1.6, .8)); t = np.linspace(0, 1, 90); ca, sa = math.cos(-.35), math.sin(-.35); at_ = lambda q, ph: np.array([math.sin(q * 11 + ph) * .62, (q - .5) * 2.75, .75 + math.cos(q * 11 + ph) * .5]); ro = lambda p: (x + p[0] * ca - p[1] * sa, y + .36 + p[0] * sa + p[1] * ca, p[2])
    for ph, c in ((0, '#8ff4ff'), (math.pi, '#ffffff')): tube([[ro(at_(q, ph)) for q in t]], .085, paint(c, .12, 0, 1.)); tube([[ro(at_(q, ph) + np.array([0, 0, .09])) for q in t]], .022, glow('#7ff2ff', 6))
    for q in np.linspace(.03, .97, 22): a, b = at_(q, 0), at_(q, math.pi); tube([[ro(a), ro((a + b) / 2)]], .034, glow('#25d8ff', 3, .2)); tube([[ro((a + b) / 2), ro(b)]], .034, glow('#ff4fa0', 3, .2)); ball(*ro(a), .12, paint('#d8fbff', .1, 0, 1.), n=12); ball(*ro(b), .12, paint('#ffffff', .1, 0, 1.), n=12)
    neon('HELIX', x, y - 1.55, .56, '#ffffff', .7, r=.042)
def kaido(x, y):
    panel(x, y, 4, 4, grad('#ff4a00', '#ffb300', x - 2, y - 2, x + 2, y + 2, .85))
    for i in range(14): a = i / 14 * 2 * math.pi; V = [(x, y + .35, .02), (x + math.cos(a) * 4, y + .35 + math.sin(a) * 4, .02), (x + math.cos(a + .22) * 4, y + .35 + math.sin(a + .22) * 4, .02)]; V = [(min(max(p[0], x - 1.96), x + 1.96), min(max(p[1], y - 1.96), y + 1.96), p[2]) for p in V]; mesh(V, [(0, 1, 2)], glow('#ffd23d', 1, 0, .9))
    pr = [(0, -1.28), (.44, -1.28), (.50, -1.2), (.56, -1.12), (.56, 1.0), (.47, 1.16), (.46, 1.22), (.43, 1.2), (.41, 1.16), (0, 1.16)]; n = 64; a = np.linspace(0, 2 * math.pi, n, endpoint=False); T = rotm(.42, 0, 0) @ rotm(0, .0, 0); zr = rotm(0, 0, -.2)   # the can stands along y, tipped toward the viewer
    put = lambda P: (np.asarray(P, float) @ T.T) @ zr.T + [x, y + .42, .95]
    def lathe(pr, m): V = put([(r * math.cos(q), h, r * math.sin(q)) for r, h in pr for q in a]); f = tri(grid_faces(len(pr), n, wrap_v=True)); mesh(V, f[:, ::-1], m, 40)
    lathe(pr[:4], paint('#d9dde4', .18, 1.)); lathe(pr[3:5], paint('#14060a', .25, .3, 1.)); lathe(pr[4:], paint('#d9dde4', .18, 1.))
    for h in (-.98, .86): lathe([(.563, h - .05), (.566, h), (.563, h + .05)], glow('#ffcf2a', 2))
    for l in ST['k3']: # emblem wrapped round the can
        P = [((p[0] - .5) * 1.5, (.5 - p[1]) * 1.25 - .06) for p in l]; Q = [(np.array(p) * (1 - t) + np.array(q) * t) for p, q in zip(P, P[1:]) for t in np.linspace(0, 1, 12)]; tube([put([(math.sin(u) * .575, v, math.cos(u) * .575) for u, v in Q])], .062, glow('#ff7a14', 3, .3))
    for _ in range(90): q, h = R.uniform(-1.3, 1.3), R.uniform(-1.05, .95); p = put([(math.sin(q) * .565, h, math.cos(q) * .565)])[0]; ball(*p, R.uniform(.012, .034), paint('#ffffff', .02, 0, 1., .6), n=8)
    slab('KAIDO', x, y - 1.35, .44, paint('#1a0500', .7), .1, .14); slab('ENERGY', x, y - 1.8, .2, paint('#1a0500', .7), .1, .08)
def mirai(x, y):
    panel(x, y, 4, 4, glow('#dcd8cf', .8, 0, .82)); disc(x, y + .4, .1, 1.3, .16, paint('#ff1030', .18, 0, 1.)); disc(x, y + .4, .06, 1.38, .06, glow('#ff4058', 2, .1)); slab([7, 11], x, y + .4, 1.0, paint('#f6f3ec', .3, 0, 1.), .26, .2, .16); slab('MIRAI', x, y - 1.5, .5, paint('#0c0c0f', .7), .02, .14)
def orbital(x, y):
    panel(x, y, 4, 4, grad('#0b0020', '#4a10e0', x + 1, y + 2, x - .6, y - 2, .8)); ball(x, y + .45, .5, .82, paint('#8a4bff', .55)); ring = lambda r, t, z=.5: [(x + math.cos(a) * r * math.cos(.35) - math.sin(a) * r * .30 * math.sin(.35), y + .45 + math.cos(a) * r * math.sin(.35) + math.sin(a) * r * .30 * math.cos(.35), z - math.sin(a) * r * .9) for a in np.linspace(0, 2 * math.pi, 120, endpoint=False)]
    for r, c, w in ((1.12, '#d2b8ff', .022), (1.2, '#ff8be0', .034), (1.3, '#ffffff', .016), (1.4, '#a06bff', .040), (1.52, '#ff8be0', .014)): tube([ring(r, w)], w, glow(c, 2.4, .3), 3, True)
    for _ in range(170): px, py = R.uniform(-1.9, 1.9), R.uniform(-1, 1.9); ball(x + px, y + py, .03, .006 + R.random() ** 4 * .03, glow(R.choice(['#ffffff', '#d2b8ff', '#ffb8f0']), 1), n=6)
    o = bpy.data.objects.new('k', bpy.data.lights.new('k', 'AREA')); o.data.energy = 60; o.data.size = 1.; o.data.color = (1, .55, .95); o.location = (x - 1.3, y + 1.7, 2.); o.rotation_euler = (Vector((x, y + .45, .5)) - o.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o)
    neon('ORBITAL', x, y - 1.38, .46, '#ffffff', .22, r=.032); neon('NOW BOARDING', x, y - 1.77, .17, '#d2b8ff', .2, r=.011)
def synbank(x, y):
    panel(x, y, 4, 4, grad('#00a06a', '#00130d', x, y - 2, x, y + 1.9, .7))
    for i in range(11): h = .5 + 1.9 * (i / 10) ** 1.3 + R.uniform(-.12, .22); X = x - 1.65 + i * .33; box(X, y - 1. + h / 2, .22, .235, h, .3, paint('#0c8f63', .08, 0, 1., .55), .03); box(X, y - 1. + h, .34, .235, .05, .1, glow('#c8ffe8', 5, .2)); box(X, y - 1.0 + h / 2, .1, .07, h * .92, .06, glow('#2effa6', 2.5, .1))
    P = [(x - 1.75 + i * .35, y - .25 + 1.9 * (i / 10) ** 1.4 + [0, .16, -.05, .12][i % 4], .52) for i in range(11)]; tube([soften(P, .08)], .024, glow('#ffffff', 4)); neon('SYN BANK', x, y - 1.5, .42, '#ffffff', .22, r=.032)
def apex(x, y):
    panel(x, y, 4, 4, paint('#07080c', .28)); border(x, y, 4, 4, '#ff2348', .03, .12, .14, .3); before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath='public/assets/car.glb'); new = [o for o in bpy.data.objects if o not in before]   # the game's own car
    wb, tf, tr = [float(re.search(k + r': ([\d.]+)', open('src/vehicles.js').read())[1]) for k in ('wb', 'trackF', 'trackR')]; src = {o.name: o for o in new}   # the file holds one wheel per axle at the origin
    for ax, X, Y in (('F', wb, tf), ('R', -wb, tr)):
        for s in (1, -1):
            for part in ('wheel', 'caliper'):
                hub = bpy.data.objects.new('hub', None); bpy.context.scene.collection.objects.link(hub); hub.location = (X, s * Y, .36); hub.rotation_euler = (0, 0, 0 if s > 0 else math.pi); new.append(hub)
                for c in list(src[part + ax].children): d_ = c.copy(); d_.data = c.data.copy(); bpy.context.scene.collection.objects.link(d_); d_.parent = hub; d_.matrix_parent_inverse.identity(); new.append(d_)
    for k in ('wheelF', 'wheelR', 'caliperF', 'caliperR'): [setattr(c, 'hide_render', True) for c in src[k].children]
    root = bpy.data.objects.new('car', None); bpy.context.scene.collection.objects.link(root)
    # three-quarter front view: rotate so that a camera looking down -Z sees the car from its front left, slightly above
    d = Vector((1.0, .95, .38)).normalized(); q = d.to_track_quat('Z', 'Y').to_matrix().inverted().to_4x4(); from mathutils import Matrix
    for o in new:
        if o.parent is None: o.parent = root
    look = {'paint': ('#7a4dff', .22, .6, 1.), 'glass': ('#050507', .03, 0, 1.), 'carbon': ('#0b0b0d', .35, .2, .5), 'tire': ('#0a0a0a', .8, 0, 0), 'rim': ('#9a9aa4', .25, 1., 0)}
    for o in new:
        if o.type == 'MESH':
            n = o.name.lower(); k = next((k for k in look if k in n), None)
            if k: o.data.materials.clear(); o.data.materials.append(paint(*look[k]))
            elif 'head' in n or 'drl' in n: o.data.materials.clear(); o.data.materials.append(glow('#e8f6ff', 6, .5))
            elif 'tail' in n: o.data.materials.clear(); o.data.materials.append(glow('#ff2348', 5, .2))
    up = q @ Vector((0, 0, 1, 0)); roll = math.atan2(up[0], up[1]); s = .80; root.matrix_world = Matrix.Translation((x, y + .28, 2.1)) @ Matrix.Rotation(roll, 4, 'Z') @ q.to_3x3().to_4x4() @ Matrix.Scale(s, 4) @ Matrix.Translation((0, 0, -.55))
    for (a, b, c), col, e, sz in (((-1.6, 2.2, 3.2), (1, .16, .30), 60, 1.2), ((1.8, 1.9, 3.4), (.3, .75, 1), 55, 1.2), ((0, 2.0, 5.), (1, 1, 1), 55, 2.4)): o = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); o.data.energy = e; o.data.size = sz; o.data.color = col; o.location = (x + a, y + b, c); o.rotation_euler = (Vector((x, y + .25, 2.)) - o.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o); o.visible_camera = False
    neon('APEX NA-01', x, y - 1.2, .40, '#ffffff', .2, r=.028); neon('1020 KW', x, y - 1.65, .2, '#ff4a68', .2, r=.016)
def sakura(x, y):
    panel(x, y, 4, 4, grad('#ff2f92', '#ffc4de', x, y + 2, x, y - 2, .85)); br = paint('#4a1028', .6)
    tube([soften([(x - 2, y + 1.7, .15), (x - 1., y + 1.05, .3), (x + .1, y + .95, .25), (x + 1.9, y + .15, .3)], .5)], .045, br); tube([soften([(x - .9, y + 1.02, .3), (x - .6, y + .2, .25), (x - .9, y - .5, .2)], .3)], .028, br); tube([soften([(x + .2, y + .92, .25), (x + .9, y + 1.4, .3), (x + 1.5, y + 1.55, .2)], .3)], .026, br)
    pm = [paint('#ffe6f1', .5), paint('#ffd0e4', .5), paint('#fff6fa', .5)]
    def bloom(cx, cy, cz, s, r0):
        for i in range(5):
            a = r0 + i * 2 * math.pi / 5; nu, nv = 9, 9; V = []
            for u in np.linspace(0, 1, nu):
                w = .34 * math.sin(math.pi * min(1, u ** .75 * .93)) ** .8 + .02
                for v in np.linspace(-1, 1, nv): L = u - .10 * u ** 6 * max(0, 1 - abs(v) * 2.6); lx, ly, lz = L * .95 + .03, v * w, .26 * u ** 2 + .16 * v * v * u; V.append((cx + s * (lx * math.cos(a) - ly * math.sin(a)), cy + s * (lx * math.sin(a) + ly * math.cos(a)), cz + s * lz))
            mesh(V, grid_faces(nu, nv), pm[i % 3], 80)
        for i in range(9): a = i * 2.4; p = (cx + s * .22 * math.cos(a), cy + s * .22 * math.sin(a), cz + s * .24); tube([[(cx, cy, cz), p]], s * .012, paint('#ff5a92', .5), 2); ball(*p, s * .04, paint('#ffd34d', .5), n=6)
    for cx, cy, s in ((-1.2, 1.2, .62), (-.35, .72, .74), (.55, 1.0, .60), (1.25, .5, .66), (-.8, .0, .56), (1.3, 1.5, .46), (.1, 1.55, .42), (-1.6, .45, .40), (.55, .1, .34)): bloom(x + cx, y + cy, .42 + R.random() * .2, s, R.random() * 6)
    for _ in range(16): a, s = R.random() * 6.28, R.uniform(.07, .13); ball(x + R.uniform(-1.8, 1.8), y + R.uniform(-1.15, .6), .2, s, pm[0], 1, .6, .15, 8)
    slab('SAKURA', x, y - 1.5, .46, paint('#7a0040', .25, 0, 1.), .02, .14)
    o = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); o.data.energy = 70; o.data.size = 2; o.location = (x - 1.2, y + 1.5, 3.2); o.rotation_euler = (Vector((x, y + .3, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o)

PAL = [('#ff1f6b', '#2ce8ff', '#2a0a3a'), ('#ffb01f', '#ff3a1a', '#3a1204'), ('#25f0ff', '#ffffff', '#06303f'), ('#b04bff', '#ff4fc8', '#200a48'), ('#ff4326', '#ffe9c9', '#3a0a05'), ('#ffffff', '#ff2a55', '#1e1e2c'), ('#39ffd0', '#0a6bff', '#04342a'), ('#ffd34d', '#ffffff', '#332a06')]
WIDE = ['> FULL SEND >', 'SECTOR 04', 'APEX CIRCUIT', 'NO EXIT', 'KAIDO ENERGY', 'NEOTERRA', 'NEON APEX GP', 'NEON APEX GP', 'MIRAI', 'HELIX LABS', 'VOLTAIC', 'RAMEN 24H', 'HOTEL ZERO', 'SYNTH BAR', 'ORBITAL', 'PULSE']   # 0-7 belong to the track furniture
def wide(i, x, y):
    t = WIDE[i]
    if i < 4: panel(x, y, 4, 1, paint('#050609', .4)); matrix(t, x, y, fit(t, 3.6, .52, .6, .3), ['#38f0ff', '#ffb01f', '#ffffff', '#39ffa0'][i], .034, 3.9, .85); return
    if i < 6: a, b, c = [('#ffc04a', '#ff5a00', '#2a1004'), ('#ff9cc6', '#ff2f86', '#2c0620')][i - 4]; panel(x, y, 4, 1, paint(c, .35)); ribs(x, y, 4, 1, paint(c, .3, .5), 40); h = fit(t, 3.45, .56); slab(t, x, y, h, glow(b, 5, 0), .05, .05, .24); slab(t, x, y, h, glow(a, 2, .3), .12, .08, .13); return
    if i < 8: panel(x, y, 4, 1, paint('#10131c', .25, .6)); h = fit(t, 3.4, .5); neon(t, x, y + .04, h, '#ffffff', .2, r=h * .07); tube([[(x - 1.8, y - .38, .12), (x + 1.8, y - .38, .12)]], .025, glow('#ff2348', 7)); tube([[(x - 1.8, y + .40, .12), (x + 1.8, y + .40, .12)]], .025, glow('#ff2348', 7)); return
    a, b, c = PAL[i % 8]; m = paint(c, .4, .2); panel(x, y, 4, 1, m); ribs(x, y, 4, 1, m, [28, 9, 44, 16][i % 4], i % 4 == 1); neon(t, x, y + .11, fit(t, 3.2, .46), a); neon([R.randrange(20) for _ in range(9)], x, y - .30, .13, b, .12, r=.010); border(x, y, 4, 1, a, .022, .12, .085, .08)
def tall(i, x, y):
    a, b, c = PAL[(i * 3) % 8]; solid = i % 4 == 1; s = list(['HOTEL', 'SUSHI', 'CLUB', 'VOLT', 'NOVA', 'PULSE'][i // 3]) if i % 3 == 0 else [R.randrange(20) for _ in range(4 + i % 2)]; h = 3.1 / (len(s) * 1.34 - .34); h = min(h, .72)
    if solid: panel(x, y, 1, 4, glow(a, 1.2, 0, .85)); [box(x, y + q * 1.86, .1, .9, .06, .12, paint('#15171d', .3, .8), .01) for q in (-1, 1)]; slab(s, x, y, h, paint('#0a0410', .25, 0, 1.), .03, .12, .15, w=.72, vertical=True); return
    m = paint(c, .4, .2); panel(x, y, 1, 4, m); ribs(x, y, 1, 4, m, [56, 7, 30][i % 3], i % 3 != 1); neon(s, x, y, h, a, .18, w=.72, vertical=True); border(x, y, 1, 4, b, .026, .13, .1, .12)

# ---------- render ----------
def stage(w, h, px, py, samples, alpha=False, bg=.02):
    sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.samples = samples; c.use_denoising = True; c.max_bounces = 5; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; r.resolution_x, r.resolution_y = px, py; r.film_transparent = alpha; sc.view_settings.view_transform = 'Standard'
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (bg, bg, bg * 1.2, 1); cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = max(w, h); co = bpy.data.objects.new('c', cd); co.location = (w / 2, h / 2, 30); cd.clip_end = 60; sc.collection.objects.link(co); sc.camera = co; return sc
def save(path, fmt, q=88, alpha=False): i = bpy.context.scene.render.image_settings; i.file_format = fmt; i.color_mode = 'RGBA' if alpha else 'RGB'; i.quality = q; bpy.context.scene.render.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True); print('wrote', path, os.path.getsize(path))
def fresh(): reset(); CACHE.clear()
def atlas(screens, wide, tall, name):
    fresh(); stage(16, 16, SIZE, SIZE, int(arg('--samples', 24)))
    for i, f in enumerate(screens): f((i % 4) * 4 + 2, 14 - (i // 4) * 4)
    for i in range(16): wide(i, (i % 4) * 4 + 2, 7.5 - i // 4); tall(i, i + .5, 2)
    save(f'{OUT}/{name}.webp', 'WEBP', 86)
if __name__ != '__main__': WHAT = []
if 'atlas' in WHAT: atlas([neoterra, helix, kaido, mirai, orbital, synbank, apex, sakura], wide, tall, 'signs')
if 'mark' in WHAT: # title: white tubes on polished backing letters, lit red from behind
    fresh(); stage(15, 2.5, 1500, 250, 96, True, .30); k = dict(w=.622, gap=.233, slant=.16); L = [soften([(*p, 0) for p in l], .12) for l in lay('NEON APEX', 7.5, 1.26, 1.8, **k)]; sh = lambda dx, dy, z: [[(p[0] + dx, p[1] + dy, z) for p in l] for l in L]
    tube(sh(.06, -.06, .0), .125, glow('#ff1238', 6, 0)); tube(sh(0, 0, .30), .098, paint('#ffffff', .16, .0, 1.)); tube(sh(-.012, .018, .395), .026, glow('#ffffff', 3, 0))      # red halo tube, porcelain letter, white filament
    for x in (2, 7.5, 13): o = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); o.data.energy = 260; o.data.size = 3; o.location = (x, 5.5, 4); o.rotation_euler = (Vector((x, 1.2, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o)
    save(OUT + '/mark.webp', 'WEBP', 90, True)
if 'icon' in WHAT:
    fresh(); stage(1, 1, 128, 128, 96); panel(.5, .5, 1, 1, paint('#1a0612', .3, .4)); neon('A', .5, .5, .58, '#ffffff', .1, r=.05); border(.5, .5, 1, 1, '#ff1f45', .032, .1, .1, .12); save(OUT + '/icon.png', 'PNG')

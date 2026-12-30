"""Pieces shared by every vehicle: wheels, calipers, wings, materials, body shells, and the export, preview and thumbnail step."""
import sys, os, math, numpy as np
from lib import *

def airfoil(c, t, camber=.05, n=14):
    u = (1 - np.cos(np.linspace(0, math.pi, n))) / 2; th = 5 * t * (.2969 * np.sqrt(u) - .126 * u - .3516 * u ** 2 + .2843 * u ** 3 - .1015 * u ** 4); cm = -camber * 4 * u * (1 - u)
    return np.concatenate([np.stack([u - .5, cm + th], 1), np.stack([u - .5, cm - th], 1)[::-1][1:-1]]) * c

# ===================== WHEELS (own object, hub at origin, outer face +y) =====================
def wheel_base(R, W, rimR): # tyre, barrel and brake disc
    k = Kit(); h = W / 2
    tread = []
    gro = [-.62, -.24, .24, .62]; ts = np.linspace(-.80, .80, 41)
    for t in ts: tread.append((R - .006 * abs(t) ** 2.5 - (.007 if min(abs(t - g) for g in gro) < .045 else 0), t * h))
    prof = [(rimR + .004, -h * .80), (rimR + .02, -h * .93), (rimR + .05, -h * 1.0), (R - .035, -h * .985), (R - .012, -h * .91)] + tread + [(R - .012, h * .91), (R - .035, h * .985), (R - .045, h * 1.0), (rimR + .055, h * 1.0), (rimR + .05, h * 1.012), (rimR + .022, h * .97), (rimR + .012, h * .90), (rimR + .004, h * .80)]
    k.lathe('tire', prof, 96, angle=28, flip=False)
    k.lathe('rim', [(rimR - .01, -h * .8), (rimR + .008, -h * .86), (rimR + .008, -h * .80), (rimR - .012, -h * .72), (rimR - .02, 0), (rimR - .022, h * .55), (rimR - .012, h * .72), (rimR + .0, h * .80), (rimR + .008, h * .86), (rimR + .010, h * .92), (rimR + .004, h * .95), (rimR - .006, h * .93), (rimR - .014, h * .84), (rimR - .022, h * .60), (rimR - .024, 0), (rimR - .02, -h * .7), (rimR - .01, -h * .8)], 80)
    k.lathe('accent', [(rimR - .0065, h * .945), (rimR - .0045, h * .955), (rimR - .002, h * .948)], 80)
    # brake disc: ventilated, drilled
    rd = rimR - .045
    for y0, y1 in [(.012, .022), (-.012, -.002)]: k.lathe('disc', [(.085, y0), (.085, y1), (rd, y1), (rd, y0), (.085, y0)], 64, angle=30)
    k.lathe('metal', [(.085, .0), (.085, .03), (.07, .04), (.001, .04)], 40)
    for i in range(72):
        a = 2 * math.pi * i / 72 * 1.0; r_ = .105 + (i % 4) * (rd - .125) / 3.4; a += (i % 4) * .02
        k.lathe('black', [(.0045, .0224), (.001, .0224)], 7, center=(r_ * math.cos(a), 0, r_ * math.sin(a)))
    return k
def wheel(R, W, rimR, name): # the NA-01's
    k = wheel_base(R, W, rimR); h = W / 2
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
    return k
def caliper(R, rimR):
    k = Kit(); rd = rimR - .045; a = np.linspace(-.55, .55, 14); r_ = rd - .03
    path = np.stack([np.cos(a) * r_, a * 0 + .005, np.sin(a) * r_], 1)
    k.sweep('caliper', path, rrect(.10, .075, .014, 4), up=(1, 0, 0) if False else (0, 1, 0), angle=50, scale=np.stack([.75 + .25 * np.cos(a * 2.2) ** .5, np.ones(14)], 1) if False else None)
    for q in (-.35, 0, .35): k.lathe('metal', [(.001, .049), (.012, .049), (.014, .045), (.014, .03)][::-1], 14, center=(math.cos(q) * r_, 0, math.sin(q) * r_))
    return k

def materials():
    return dict(paint=mat('paint', (.012, .016, .028), .28, .75, coat=1), carbon=mat('carbon', (.02, .02, .022), .35, .2, coat=.6), glass=mat('glass', (.006, .008, .01), .03, 0, coat=1),
 lens=mat('lens', (.6, .7, .8), .02, 0, trans=.95), black=mat('black', (.006, .006, .007), .8), black_gloss=mat('black_gloss', (.01, .01, .012), .12, 0, coat=1), interior=mat('interior', (.03, .03, .035), .7),
 suit=mat('suit', (.02, .02, .024), .5), screen=mat('screen', (0, 0, 0), .2, emit=(.1, .6, 1), es=3), accent=mat('accent', (0, 0, 0), .3, emit=(0, .75, 1), es=10), accent_dim=mat('accent_dim', (0, 0, 0), .3, emit=(0, .6, 1), es=3),
 head=mat('head', (1, 1, 1), .2, emit=(.8, .9, 1), es=30), drl=mat('drl', (1, 1, 1), .2, emit=(.75, .9, 1), es=14), tail=mat('tail', (.2, 0, 0), .2, emit=(1, .015, .02), es=14), tail_dim=mat('tail_dim', (.2, 0, 0), .2, emit=(1, .015, .02), es=5),
 brake=mat('brake', (.25, 0, 0), .2, emit=(1, .02, .02), es=3), rain=mat('rain', (.2, 0, 0), .2, emit=(1, .02, .02), es=8), metal=mat('metal', (.6, .6, .62), .25, 1), mesh=mat('mesh', (.01, .01, .01), .6),
 tire=mat('tire', (.018, .018, .019), .75), rim=mat('rim', (.10, .10, .11), .22, 1), disc=mat('disc', (.32, .31, .30), .3, 1), caliper=mat('caliper', (0, .35, .55), .3, .2, coat=1))

def shell(net, nu, nv, push=None):
    """Half body from a spline net (row = station, column = centreline round to centreline), mirrored and welded. Returns the surface and a ray probe."""
    P = surface(net, nu, nv).reshape(-1, 3); F = tri(grid_faces(nu, nv)); a = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1); F = F[a > 1e-10]
    N = vnormals(P, F)
    if ((P - [P[:, 0].mean(), 0, P[:, 2].mean()]) * N).sum() < 0: F = F[:, ::-1]; N = -N
    if push is not None: P = P + [0, 1, 0] * push(P)[:, None]; N = vnormals(P, F)
    c = np.abs(P[:, 1]) < 1e-6; P[c, 1] = 0; N[c, 1] = 0; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    n = len(P); mp = np.arange(n) + n; mp[c] = np.flatnonzero(c); S = Surf(np.concatenate([P, P * [1, -1, 1]]), np.concatenate([F, mp[F][:, ::-1]]), np.concatenate([N, N * [1, -1, 1]]))
    bvh = BVHTree.FromPolygons(S.V.tolist(), S.F.tolist())
    def probe(o, d, lift=0.):
        h = bvh.ray_cast(Vector(o), Vector(d).normalized())
        if h[0] is None: raise ValueError(f'probe missed the shell: {o} {d}')
        n = np.array(h[1]); return np.array(h[0]) + (n if n @ np.array(d) < 0 else -n) * lift
    return S, probe

def finish(name, sets, M, hubs, paint):
    """hubs: F and R -> (x, z, half track); half track None means one wheel on the centreline."""
    if '--preview' not in sys.argv and '--thumb' not in sys.argv:
        ex = []
        for k, obs in sets.items():
            e = bpy.data.objects.new(k, None); bpy.context.scene.collection.objects.link(e); ex.append(e)
            for o in obs: o.parent = e; ex.append(o)
        export(f'public/assets/{name}.glb', ex); print('wrote', name, os.path.getsize(f'public/assets/{name}.glb'))
    b = next(n for n in M['paint'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*paint, 1); b.inputs['Metallic'].default_value = .5
    for m in ('accent', 'accent_dim', 'caliper'): # match src/vehicles.js
        b = next(n for n in M[m].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); c = (*dict(k4=(1, .50, .06), s9=(.55, .85, 1), vx1=(1, .06, .16), lr2=(.62, .20, 1)).get(name, (.03, .62, 1)), 1); b.inputs['Base Color' if m == 'caliper' else 'Emission Color'].default_value = c
    for nm, (ax, wz, y) in hubs.items():
        parts = [o for k in ('wheel', 'caliper', 'fork') for o in sets.get(k + nm, sets.get(k + 'F', []) if y is not None else [])]
        for s in ((1, -1) if y is not None else (1,)):
            for src in parts: d = src.copy(); d.hide_render = False; bpy.context.scene.collection.objects.link(d); d.location = (ax, s * (y or 0), wz); d.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
    for k, obs in sets.items():
        if k != 'body':
            for o in obs: o.hide_render = True
    thumb = '--preview' not in sys.argv; sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 96 if thumb else 16; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = (560, 260) if thumb else (900, 500); w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.05, .06, .08, 1); bg.inputs[1].default_value = 1.
    def area(loc, rot, sx, sy, e, col=(1, 1, 1)): bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot); l = bpy.context.object.data; l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = col
    area((0, 0, 4.2), (0, 0, 0), 5, 1.2, 260); area((0, 4.5, 2.4), (-1.15, 0, 0), 6, .8, 160, (.8, .9, 1)); area((0, -4.5, 2.4), (1.15, 0, 0), 6, .8, 160, (1, .85, .8)); area((-6, 0, 2.6), (0, -1.1, 0), .8, 4, 160); area((6, 0, 2.6), (0, 1.1, 0), .8, 4, 160)
    cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co; cd.lens = 58
    def shoot(loc, tgt, path): co.location = loc; co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    if thumb: # selection card
        sc.render.film_transparent = True; sc.view_settings.exposure = .9; sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.quality = 84
        bike = hubs['F'][2] is None; cd.lens = 66 if bike else 55; shoot(*(((4.1, 5.0, 1.5), (0, 0, .68)) if bike else ((5.0, 5.6, 1.7), (.12, 0, .62))), f'{os.getcwd()}/public/assets/{name}.webp'); return
    bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(mat('floor', (.03, .03, .035), .25))
    k = .62 if hubs['F'][2] is None else 1; i = sys.argv.index('--preview'); out = sys.argv[i + 1]
    views = dict(rear34=((-5.6, 3.2, 1.7), (-.3, 0, .55)), front34=((5.4, 3.4, 1.35), (.3, 0, .5)), side=((0, 8.2, .95), (0, 0, .58)), rear=((-7.2, 0, 1.5), (0, 0, .62)), front=((7.2, 0, 1.2), (0, 0, .62)), top=((-1.5, .1, 8.5), (-.05, 0, .5)))
    for nme in [a for a in sys.argv[i + 2:] if a in views] or list(views):
        loc, tgt = views[nme]; shoot((loc[0] * k, loc[1] * k, loc[2]), (tgt[0], tgt[1], .68 if k < 1 else tgt[2]), f'{out}/{name}_{nme}.png')

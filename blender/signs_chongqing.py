"""Chongqing's sign atlas: same layout and tools as signs.py, Chinese words. python3 blender/signs_chongqing.py [--size N] [--out DIR]"""
import signs
from signs import *
from hanzi import STROKES
wd = lambda c, w: 1. if c in STROKES else w
def lay(s, x, y, h, w=.62, gap=.26, vertical=False, slant=0.):
    """signs.lay for text that mixes square characters with narrow letters"""
    W = [wd(c, w) for c in s]; out = []; L = len(s) * h * 1.3 - h * .3 if vertical else h * (sum(W) + gap * (len(s) - 1)); ox, oy = x - L / 2, y + L / 2
    for c, cw in zip(s, W):
        X, Y = (x - h * cw / 2, oy) if vertical else (ox, y + h / 2); out += [[(X + p[0] * h * cw + (1 - p[1]) * h * slant, Y - p[1] * h) for p in l] for l in (STROKES.get(c) or ST[c])]; ox += h * (cw + gap); oy -= h * 1.3
    return out
def fit(s, width, hmax, w=.62, gap=.26): return min(hmax, width / (sum(wd(c, w) for c in s) + gap * (len(s) - 1)))
signs.lay = lay; signs.fit = fit      # neon(), slab() and matrix() look these up
GOLD, REDC, JADE, PALE = '#ffb52e', '#ff2a1c', '#2effa0', '#fff0d0'
def key(x, y, e=70, col=(1, .9, .75)): o = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); o.data.energy = e; o.data.size = 1.6; o.data.color = col; o.location = (x - 1.2, y + 1.5, 3.4); o.rotation_euler = (Vector((x, y + .3, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o)
def flat(P, z, m): V = [(np.mean([p[0] for p in P]), np.mean([p[1] for p in P]), z)] + [(*p, z) for p in P]; n = len(P); mesh(V, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], m)
def ringpts(x, y, r, n=64, z=0.): return [(x + math.cos(a) * r, y + math.sin(a) * r, z) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
def lathe(x, y, z, pr, m, tilt=1.15, n=56):
    """turned object standing on y, tipped toward the viewer"""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); V = np.array([(r * math.cos(q), h, r * math.sin(q)) for r, h in pr for q in a]) @ rotm(tilt - .85, 0, 0).T + [x, y, z]; mesh(V, tri(grid_faces(len(pr), n, wrap_v=True))[:, ::-1], m, 50)
# ---------- screens ----------
def hotpot(x, y): # the two-broth pot from above
    panel(x, y, 4, 4, grad('#5a0a04', '#ff5a10', x, y - 2, x, y + 2, .8)); cy = y + .42; disc(x, cy, .05, 1.42, .3, paint('#c98a2c', .22, 1.)); tube([ringpts(x, cy, 1.36, z=.38)], .07, paint('#ffcf6a', .15, 1.), 4, True)
    t = np.linspace(0, 1, 40); S = [(x + .62 * math.sin(q * 2 * math.pi), cy + 1.26 - q * 2.52) for q in t]; arc = lambda a0, a1: [(x + 1.26 * math.cos(q), cy + 1.26 * math.sin(q)) for q in np.linspace(a0, a1, 40)]
    for side, a1, m in ((1, .5, grad('#ff2408', '#c00a00', x, cy + 1, x, cy - 1, 1.1)), (-1, 1.5, grad('#fff0c4', '#f2c878', x, cy + 1, x, cy - 1, .85))):
        E = arc(-math.pi / 2, math.pi / 2) if side > 0 else arc(-math.pi / 2, -math.pi * 1.5); V = []; F = []
        for i, (p, q) in enumerate(zip(S[::-1], E)): V += [(*p, .372), (*q, .372)]
        for i in range(39): F += [(2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2)]
        mesh(V, F, m)
    tube([[(*p, .42) for p in S]], .05, paint('#ffcf6a', .15, 1.))
    for i in range(46):
        a, r = R.uniform(-1.4, 1.4), math.sqrt(R.random()) * 1.1; px, py = math.cos(a) * r, math.sin(a) * r
        if px < .62 * math.sin((1.26 - py) / 2.52 * 2 * math.pi) + .1: continue
        if i % 3 == 0: d = R.uniform(0, 6.28); tube([curve([(x + px + math.cos(d) * q, cy + py + math.sin(d) * q + .05 * math.sin(q * 12), .42) for q in (-.17, -.06, .06, .17)], 9)], .032, paint('#e80c04', .15, 0, 1.))      # chillies
        else: ball(x + px, cy + py, .41, R.uniform(.03, .06), paint(R.choice(['#7a1608', '#ffb020', '#3a7a18']), .3, 0, 1.), n=8)
    for px, py in ((-.7, .5), (-.85, -.2), (-.45, .1), (-.5, -.75)): disc(x + px, cy + py, .40, .15, .05, paint('#b98650', .5), 24); disc(x + px, cy + py, .45, .09, .03, paint('#f4e2c0', .5), 24)
    for px in (-1.62, 1.62): tube([curve([(x + px * .84, cy + .3, .25), (x + px * 1.06, cy + .3, .3), (x + px * 1.06, cy - .3, .3), (x + px * .84, cy - .3, .25)], 16)], .07, paint('#ffcf6a', .15, 1.))
    key(x, y, 60); neon('火锅', x, y - 1.42, .78, PALE, .3, r=.040, cast=7)
def mountain(x, y):
    panel(x, y, 4, 4, grad('#ff7a18', '#3a0410', x, y - .6, x, y + 2, .9)); disc(x + .55, y + .95, .04, .72, .04, glow('#ffdf94', 2.2, .4))
    for k, (b0, amp, col) in enumerate(((.35, .55, '#a02a14'), (-.05, .6, '#6a1410'), (-.5, .5, '#380a10'), (-.95, .3, '#16040a'))):
        q = np.linspace(-1.97, 1.97, 60); top = [y + b0 + amp * (math.sin(v * 2.1 + k * 2.2) * .5 + math.sin(v * 4.7 + k) * .28 + math.sin(v * 11 + k * 3) * .07) for v in q]; V = [(x + v, t, .08 + k * .09) for v, t in zip(q, top)] + [(x + v, y - 2, .08 + k * .09) for v in q]; mesh(V, [(i, i + 60, i + 61, i + 1) for i in range(59)], paint(col, .7))
        tube([[(x + v, t, .1 + k * .09) for v, t in zip(q, top)]], .012, glow(GOLD, 2.))
        for _ in range(26 * (k > 0)): i = R.randrange(60); box(x + q[i], top[i] - R.uniform(.05, .5), .1 + k * .09, .03, .05, .01, glow('#ffd070', 1))
    for i in range(5): w = .5 - i * .075; h = y + .38 + i * .17; tube([[(x - 1.1 - w / 2, h + .05, .4), (x - 1.1 - w / 2 + .09, h, .4), (x - 1.1 + w / 2 - .09, h, .4), (x - 1.1 + w / 2, h + .05, .4)]], .022, glow(GOLD, 4)); box(x - 1.1, h + .08, .36, w * .6, .15, .08, glow('#ff6a20', 1.5))
    neon('山城', x, y - 1.36, .8, '#ffffff', .5, r=.046)
def panda(x, y):
    panel(x, y, 4, 4, grad('#0c9a5c', '#b8ff9a', x - 1, y + 2, x + 1, y - 2, .8)); bl, wh = paint('#0b0b0e', .5), paint('#f8f6f0', .55)
    for i in range(7): X = x - 1.8 + i * .6; box(X, y + .3, .06, .16, 3.4, .1, paint('#0a6a34', .3), .03); [box(X, y - 1 + k * .62 + (i % 2) * .3, .1, .19, .04, .1, paint('#7ad86a', .3)) for k in range(5)]
    cy = y + .35; ball(x, cy, .55, 1.05, wh, 1.08, .94, .5, 32)
    for s in (-1, 1): ball(x + s * .84, cy + .82, .42, .36, bl, 1, 1, .6); ball(x + s * .44, cy + .08, 1.0, .29, bl, .86, 1.12, .32); ball(x + s * .40, cy + .13, 1.1, .105, wh, 1, 1, .5); ball(x + s * .39, cy + .13, 1.155, .062, bl, 1, 1, .5); ball(x + s * .7, cy - .32, .9, .14, paint('#ff9a9a', .6), 1, .7, .3)
    ball(x, cy - .26, 1.1, .13, bl, 1.2, .8, .6); tube([curve([(x - .26, cy - .46, 1.08), (x - .13, cy - .58, 1.09), (x, cy - .42, 1.12), (x + .13, cy - .58, 1.09), (x + .26, cy - .46, 1.08)], 20)], .026, bl); key(x, y, 80, (1, 1, .95)); neon('加油', x, y - 1.16, .62, '#ffffff', .5, r=.040); slab('PANDA COLA', x, y - 1.75, .21, paint('#04301c', .4), .3, .08)
def tea(x, y):
    panel(x, y, 4, 4, grad('#00382c', '#0fae86', x, y - 2, x, y + 2, .7)); por = paint('#eefcf4', .12, 0, 1.); lathe(x, y - .1, 1.1, [(0, -.62), (.42, -.62), (.40, -.52), (.62, -.38), (.92, .02), (1.02, .34), (.97, .34), (.86, .02), (0, -.2)], por); lathe(x, y - .1, 1.1, [(0, .16), (.95, .16)], paint('#c97a14', .08, 0, 1.)); lathe(x, y - .1, 1.1, [(0, -.80), (1.2, -.74), (1.34, -.62), (1.3, -.6), (.5, -.70), (0, -.70)], por)
    for h in (.30, -.05): lathe(x, y - .1, 1.1, [(.905 + h * .37, h - .02), (.925 + h * .37, h), (.905 + h * .37, h + .02)], glow(JADE, 1.5))
    for s in (-.5, 0, .5): tube([curve([(x + s, y + .55, .8), (x + s + .22, y + .85, .8), (x + s - .22, y + 1.2, .8), (x + s + .1, y + 1.62, .8)], 24)], .028, glow('#d8ffe8', 3))
    key(x, y, 70); neon('茶馆', x, y - 1.42, .74, '#ffffff', .3, r=.036)
def mahjong(x, y):
    panel(x, y, 4, 4, grad('#ffb21c', '#c01408', x - 1, y - 2, x + 1, y + 2, .85))
    def tile(px, py, rot, kind):
        M = rotm(0, 0, rot); T = lambda p, z=.52: (*((M @ np.array([p[0], p[1], 0]))[:2] + [x + px, y + py]), z); box(x + px, y + py, .18, 1.0, 1.36, .2, paint('#0c8a4c', .15, 0, 1.), .08, rot); box(x + px, y + py, .38, 1.0, 1.36, .28, paint('#fbf6e8', .15, 0, 1.), .08, rot); st = lambda c, col, w: tube([soften([T(((p[0] - .5) * .66, (.5 - p[1]) * .92)) for p in l], .04) for l in STROKES[c]], w, paint(col, .25, 0, 1.))
        if kind in STROKES: st(kind, '#d80c10' if kind == '中' else '#0a8a3a', .042)
        elif kind == 'dots': [disc(*T((a, b), .5), .13, .04, paint(c, .3), 24) for a, b, c in ((-.22, .4, '#1a4ad0'), (.22, .4, '#0a8a3a'), (0, 0, '#d80c10'), (-.22, -.4, '#0a8a3a'), (.22, -.4, '#1a4ad0'))]
        else: [tube([[T((a, b - .17)), T((a, b + .17))]], .055, paint(c, .3)) for a in (-.26, 0, .26) for b, c in ((.36, '#0a8a3a'), (-.06, '#d80c10' if a == 0 else '#0a8a3a'), (-.46, '#0a8a3a'))]
    tile(-1.12, .95, .16, '中'); tile(.02, 1.05, -.06, '发'); tile(1.15, .92, -.2, 'dots'); tile(-.6, -.45, -.1, 'bam'); tile(.62, -.42, .12, '中'); key(x, y, 90); slab('LUCKY 发', x, y - 1.58, .42, paint('#3a0204', .3, 0, 1.), .06, .14)
def coin(x, y):
    panel(x, y, 4, 4, grad('#14100a', '#7a3a04', x, y - 2, x, y + 2, .6)); cy = y + .42; g = paint('#e8a83a', .2, 1.); n = 96; a = np.linspace(0, 2 * math.pi, n, endpoint=False); sq = np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a)))
    pr = [(.36, .1), (.36, .36), (.43, .44), (.50, .44), (.53, .36), (1.10, .36), (1.13, .44), (1.24, .44), (1.28, .36), (1.28, .1)]; V = [(x + math.cos(q) * (r / k if i < 5 else r), cy + math.sin(q) * (r / k if i < 5 else r), z) for i, (r, z) in enumerate(pr) for q, k in zip(a, sq)]; mesh(V, tri(grid_faces(len(pr), n, wrap_v=True)), g, 40)
    for c, dx, dy in (('重', 0, .82), ('庆', 0, -.82), ('山', .82, 0), ('川', -.82, 0)): tube([soften([(x + dx + (p[0] - .5) * .44, cy + dy + (.5 - p[1]) * .44, .40) for p in l], .03) for l in STROKES[c]], .030, g)
    for i in range(28): q = i / 28 * 2 * math.pi; tube([[(x + math.cos(q) * 1.42, cy + math.sin(q) * 1.42, .1), (x + math.cos(q) * (1.52 + .1 * (i % 2)), cy + math.sin(q) * (1.52 + .1 * (i % 2)), .1)]], .02, glow(GOLD, 5))
    key(x, y, 130); neon('JIANG BANK', x, y - 1.5, fit('JIANG BANK', 3.3, .42), PALE, .2, r=.026)
def lotus(x, y):
    panel(x, y, 4, 4, grad('#2a0418', '#c01a50', x, y + 2, x, y - 2, .7)); by = y - .55
    for k, (n, L, w, col) in enumerate(((7, 1.95, .34, '#ff6a9a'), (5, 1.7, .36, '#ff9a5a'), (3, 1.4, .36, '#ffd88a'))):
        for i in range(n): a = (i / (n - 1) - .5) * (2.7 - k * .6); q = np.linspace(0, 1, 24); f = lambda s: [(x + (v * L) * math.sin(a) + s * w * math.sin(math.pi * v ** .8) ** .9 * math.cos(a), by + (v * L) * math.cos(a) - s * w * math.sin(math.pi * v ** .8) ** .9 * math.sin(a), .1 + k * .14) for v in q]; P = f(1) + f(-1)[::-1][1:-1]; flat([p[:2] for p in P], .08 + k * .14, paint('#6a0a2c' if k < 2 else '#a02a30', .35, 0, .6)); tube([P], .024, glow(col, 3.5), 4, True)
    for i in range(4): w = 1.7 - i * .3; tube([[(x - w, by - .12 - i * .1, .3), (x + w, by - .12 - i * .1, .3)]], .014, glow(JADE, 3))
    neon('月光', x, y - 1.42, .72, '#ffffff', .3, r=.042)
# ---------- signs ----------
PALC = [(REDC, GOLD, '#3a0603'), (GOLD, REDC, '#341003'), (JADE, PALE, '#03261a'), (PALE, REDC, '#2c0a06'), ('#ff6a1a', PALE, '#2e0a02'), (REDC, PALE, '#1a0a0a'), (GOLD, JADE, '#1c1406'), ('#ff3a5a', GOLD, '#30040e')]
WIDEC = ['> 加油 加油 >', '重庆 8D', '山城 GP', '出口 EXIT', '火锅 24H', '重庆小面', '重庆 GP', 'NEON APEX', '火锅', '茶馆 TEA', '小面 NOODLE', '山城酒店', '夜市', '串串 BAR', '龙门 KTV', '川味大面']
def widec(i, x, y):
    t = WIDEC[i]
    if i < 4: panel(x, y, 4, 1, paint('#050609', .4)); matrix(t, x, y, fit(t, 3.7, .74, .6, .3), [JADE, GOLD, '#ffffff', JADE][i], .030, 3.9, .88); return
    if i < 6: a, b, c = [(GOLD, '#ff4a00', '#2a0a04'), (PALE, REDC, '#2c0404')][i - 4]; panel(x, y, 4, 1, paint(c, .35)); ribs(x, y, 4, 1, paint(c, .3, .5), 40); h = fit(t, 3.45, .68); slab(t, x, y, h, glow(b, 5, 0), .05, .05, .17); slab(t, x, y, h, glow(a, 2, .3), .12, .08, .09); return
    if i < 8: panel(x, y, 4, 1, paint('#1c0503', .25, .5)); h = fit(t, 3.4, .60); neon(t, x, y, h, '#ffffff' if i == 7 else GOLD, .2, r=h * .055); [tube([[(x - 1.8, y + s * .41, .12), (x + 1.8, y + s * .41, .12)]], .025, glow(REDC, 7)) for s in (-1, 1)]; return
    a, b, c = PALC[i % 8]; m = paint(c, .4, .2); panel(x, y, 4, 1, m); ribs(x, y, 4, 1, m, [28, 9, 44, 16][i % 4], i % 4 == 1); h = fit(t, 3.3, .66); neon(t, x, y, h, a, r=h * .05); border(x, y, 4, 1, b, .022, .12, .085, .08)
TALLC = ['重庆火锅', '山城', '龙门酒店', '小面', '茶馆', '川味火锅', '夜市', '天上山城', '江山', '大串串', '月光茶馆', '火锅', '重庆', '中山酒店', '加油', '江上夜市']
def tallc(i, x, y):
    a, b, c = PALC[(i * 3) % 8]; s = TALLC[i]; h = min(.68, 3.2 / (len(s) * 1.3 - .3))
    if i % 4 == 1: panel(x, y, 1, 4, glow(a, 1.2, 0, .85)); [box(x, y + q * 1.86, .1, .9, .06, .12, paint('#1a0a06', .3, .8), .01) for q in (-1, 1)]; slab(s, x, y, h, paint('#180303', .25, 0, 1.), .03, .12, .11, vertical=True); return
    m = paint(c, .4, .2); panel(x, y, 1, 4, m); ribs(x, y, 1, 4, m, [56, 7, 30][i % 3], i % 3 != 1); neon(s, x, y, h, a, .18, r=h * .048, vertical=True); border(x, y, 1, 4, b, .026, .13, .1, .12)
if __name__ == '__main__': atlas([hotpot, mountain, panda, tea, mahjong, coin, apex, lotus], widec, tallc, 'signs-chongqing')

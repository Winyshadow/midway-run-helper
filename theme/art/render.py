"""Render the eldritch-carnival art: velvet curtain, valance with gold fringe, velvet tile,
tentacles, moon, iris and a stormy sky. All procedural (no outside images), saved as WebP."""
import math, sys
import numpy as np, cv2
from PIL import Image

OUT = 'theme/art/'  # run from the repo root
rng = np.random.default_rng(13)


def fbm(h, w, octaves=5, base=4, persist=.5, seed=0):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32); amp = 1; tot = 0
    for o in range(octaves):
        gh, gw = max(2, int(base * 2 ** o * h / max(h, w)) + 2), max(2, int(base * 2 ** o * w / max(h, w)) + 2)
        g = r.random((gh, gw)).astype(np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); tot += amp; amp *= persist
    out /= tot
    return (out - out.min()) / (out.max() - out.min() + 1e-6)


def save(name, rgb, alpha=None, q=78):
    rgb = np.clip(rgb * 255, 0, 255).astype(np.uint8)
    if alpha is not None:
        a = np.clip(alpha * 255, 0, 255).astype(np.uint8)
        im = Image.fromarray(np.dstack([rgb, a]), 'RGBA')
    else:
        im = Image.fromarray(rgb, 'RGB')
    im.save(OUT + name, 'WEBP', quality=q, method=6)
    import os
    print(name, im.size, os.path.getsize(OUT + name) // 1024, 'KB')


def norm(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-6)


def velvet_shade(h, dx, dy, light=(-.35, -.55, .76), base=(.13, .01, .03), lit=(.46, .04, .09), sheen=(.78, .2, .28)):
    n = norm(np.dstack([-dx, -dy, np.ones_like(h)]))
    L = np.array(light) / np.linalg.norm(light)
    diff = np.clip((n * L).sum(-1), 0, 1)
    rim = (1 - n[..., 2]) ** 1.6                       # velvet glows at grazing angles
    ao = .12 + .88 * h ** 1.25
    col = np.array(base) + (np.array(lit) - np.array(base)) * diff[..., None] ** 1.5
    col = col * ao[..., None] + np.array(sheen) * (rim * .42 * (.3 + .7 * diff) * h ** .5)[..., None]
    return col


# ---------- curtain (left side; mirrored in CSS for the right) ----------
def curtain(W=620, H=1300):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    yt = .6 * H                                            # tie-back height
    t = y / H
    # right edge of the fabric: full width at top, pinched at the tie-back, pooled at the bottom
    xr = np.where(y < yt, W * (1 - .56 * np.sin(np.clip(y / yt, 0, 1) * math.pi / 2) ** 1.6),
                  W * (.44 + .26 * ((y - yt) / (H - yt)) ** 1.4))
    u = np.clip(x / xr, 0, 1.2)
    wob = (fbm(H, W, 4, 3, seed=2) - .5) * 1.4
    uw = u + .035 * np.sin(u * 17 + 1.1) + .025 * np.sin(u * 41 + 2.3) + wob * .03
    th = 2 * math.pi * (8.0 * uw + wob * .25) + 1.3
    depth = .65 + .35 * np.sin(uw * 23 + .7) ** 2
    h = ((.5 + .5 * np.sin(th)) ** 1.6 * .8 + (.5 + .5 * np.sin(2.6 * th + 1.7 + wob)) * .2) * depth
    h = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.2)
    dx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) * 9
    dy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) * 9
    col = velvet_shade(h, dx, dy)
    micro = fbm(H, W, 3, 180, seed=5)
    col *= (.9 + .2 * micro)[..., None]
    # shadow under the valance, darker toward the inner edge and the floor
    shade = (np.clip(y / 140, 0, 1) ** .6) * (1 - .55 * np.clip(u, 0, 1) ** 3) * (1 - .35 * np.clip((y - H * .85) / (H * .15), 0, 1))
    col *= shade[..., None]
    # crush near the tie-back
    pinch = np.exp(-((y - yt) / 26) ** 2)
    col *= (1 - .45 * pinch)[..., None]
    alpha = np.clip((xr - x) / 2.0, 0, 1)
    bottom = H - 6 - 10 * (.5 + .5 * np.sin(x / 26))
    alpha *= np.clip((bottom - y) / 2, 0, 1)
    # gold rope tie-back
    rope_y = yt + (x / W) * 18 - 6
    d = np.abs(y - rope_y)
    rope = d < 11
    twist = .5 + .5 * np.sin((x + (y - rope_y) * 1.3) / 3.2)
    shadeR = np.sqrt(np.clip(1 - (d / 11) ** 2, 0, 1))
    gold = np.dstack([.95 * shadeR * (.55 + .45 * twist), .72 * shadeR * (.5 + .5 * twist), .30 * shadeR * (.5 + .5 * twist)])
    gold += (np.clip(1 - np.abs((y - rope_y) + 5) / 3, 0, 1) * .35)[..., None]
    m = rope & (x < xr - 2)
    col[m] = gold[m]; alpha[m] = 1
    # tassel at the rope's outer end
    tx, ty = W * .44 - 16, yt + 22
    tdy = y - ty; tdx = x - tx
    tw = 14 + np.clip(tdy, 0, 120) * .13
    tas = (tdy > 0) & (tdy < 120) & (np.abs(tdx) < tw)
    strand = .55 + .45 * np.sin(tdx * 1.6)
    tshade = np.sqrt(np.clip(1 - (tdx / np.maximum(tw, 1)) ** 2, 0, 1))
    tg = np.dstack([.9 * tshade * strand, .66 * tshade * strand, .26 * tshade * strand])
    col[tas] = tg[tas]; alpha[tas] = np.maximum(alpha[tas], np.clip((120 - tdy[tas]) / 6, 0, 1))
    knob = (tdx ** 2 + (tdy + 2) ** 2) < 15 ** 2
    kshade = np.sqrt(np.clip(1 - (tdx ** 2 + (tdy + 2) ** 2) / 225, 0, 1))
    kg = np.dstack([1.0 * kshade, .78 * kshade, .35 * kshade]) + (np.exp(-((tdx + 5) ** 2 + (tdy + 7) ** 2) / 18) * .5)[..., None]
    col[knob] = kg[knob]; alpha[knob] = 1
    save('curtain.webp', col, alpha, q=72)


# ---------- valance: velvet swags with a gold fringe (tiles horizontally) ----------
def valance(W=1200, H=150, swags=4):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    sw = W / swags
    fx = (x % sw) / sw
    top = 26
    yb = top + 78 * np.sin(math.pi * fx) ** .85
    v = np.clip((y - top) / np.maximum(yb - top, 1), 0, 1)
    th = 2 * math.pi * 4.2 * v ** .9
    h = (.5 + .5 * np.sin(th + 1.2)) ** 1.3
    h = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.0)
    dx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) * 8
    dy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) * 8
    col = velvet_shade(h, dx, dy, light=(0, -.7, .72))
    col *= (.9 + .2 * fbm(H, W, 3, 160, seed=8))[..., None]
    col *= (.55 + .45 * np.sin(math.pi * fx) ** .5)[..., None]          # darker where swags meet
    alpha = np.clip((yb - y) / 1.5, 0, 1)
    # pelmet band with gold braid
    band = y < top
    bh = np.sin(y / top * math.pi)
    bcol = np.dstack([.30 + .25 * bh, .03 + .04 * bh, .07 + .06 * bh]) * (.9 + .2 * fbm(H, W, 3, 160, seed=9))[..., None]
    col[band] = bcol[band]; alpha[band] = 1
    braid = np.abs(y - (top - 4)) < 4
    bt = .5 + .5 * np.sin((x - y * 1.2) / 2.2)
    bg = np.dstack([.95 * bt + .2, .72 * bt + .12, .28 * bt + .05])
    col[braid] = bg[braid]; alpha[braid] = 1
    # gold fringe hanging from the swag edge
    fy = y - yb
    fr = (fy > 0) & (fy < 22 + 6 * np.sin(x * .7))
    thread = (.5 + .5 * np.sin(x * 2.1)) ** 2
    fg = np.dstack([(.85 * thread + .15) * (1 - fy / 30), (.62 * thread + .1) * (1 - fy / 30), (.22 * thread + .04) * (1 - fy / 30)])
    col[fr] = fg[fr]; alpha[fr] = np.clip((thread[fr] * 1.6), 0, 1)
    # tassels where swags meet
    for k in range(swags + 1):
        cx = k * sw
        tdx, tdy = x - cx, y - (top + 6)
        tw = 7 + np.clip(tdy, 0, 70) * .12
        tas = (tdy > 0) & (tdy < 74) & (np.abs(tdx) < tw)
        st = .55 + .45 * np.sin(tdx * 1.7)
        ts = np.sqrt(np.clip(1 - (tdx / np.maximum(tw, 1)) ** 2, 0, 1))
        col[tas] = np.dstack([.92 * ts * st, .7 * ts * st, .28 * ts * st])[tas]; alpha[tas] = 1
        kn = (tdx ** 2 + (tdy - 2) ** 2) < 64
        col[kn] = np.array([1.0, .82, .4]); alpha[kn] = 1
    save('valance.webp', col, alpha, q=75)


# ---------- velvet tile for the top bar ----------
def velvet_tile(W=512, H=128):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    th = 2 * math.pi * x / W * 12 + (fbm(H, W, 3, 2, seed=3) - .5) * 1.2
    h = (.5 + .5 * np.sin(th)) ** 1.4
    dx = cv2.Sobel(h.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3) * 7
    col = velvet_shade(h, dx, np.zeros_like(h), light=(-.2, -.3, .93), base=(.18, .02, .05), lit=(.44, .05, .1))
    col *= (.9 + .2 * fbm(H, W, 3, 120, seed=4))[..., None]
    save('velvet.webp', col, q=72)


# ---------- tentacles ----------
def tentacles(W=560, H=820):
    acc = np.zeros((H, W, 4), np.float32)   # s, L, w, id
    filled = np.zeros((H, W), bool)
    def body(pts, w0, tid, seed):
        # Catmull-Rom through the control points
        P = np.array(pts, np.float32)
        samp = []
        for i in range(len(P) - 1):
            p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
            for k in range(260):
                t = k / 140
                samp.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        C = np.array(samp + [P[-1]]); n = len(C)
        seg = np.linalg.norm(np.diff(C, axis=0), axis=1); Ls = np.concatenate([[0], np.cumsum(seg)]); Lt = Ls[-1]
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-6
        N = np.stack([-T[:, 1], T[:, 0]], 1)
        w = w0 * (1 - Ls / Lt) ** .85 + 2.2
        S = np.linspace(-1, 1, 420)
        for i in range(n):
            px = C[i, 0] + N[i, 0] * S * w[i]; py = C[i, 1] + N[i, 1] * S * w[i]
            ix = np.round(px).astype(int); iy = np.round(py).astype(int)
            ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
            acc[iy[ok], ix[ok]] = np.stack([S[ok], np.full(ok.sum(), Ls[i] / Lt), np.full(ok.sum(), w[i]), np.full(ok.sum(), tid)], 1)
            filled[iy[ok], ix[ok]] = True
        return Lt
    body([(150, 860), (162, 700), (108, 560), (150, 430), (240, 330), (252, 226), (192, 154), (146, 186), (172, 228)], 82, 1, 1)
    body([(430, 860), (404, 720), (466, 610), (434, 500), (372, 440), (360, 376), (402, 346), (420, 370)], 52, 2, 2)
    m = filled.astype(np.uint8)
    for c in range(4):
        acc[..., c] = np.where(filled, acc[..., c], cv2.dilate(acc[..., c], np.ones((3, 3), np.float32)))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    s, Lp, w, tid = acc[..., 0], acc[..., 1], acc[..., 2], acc[..., 3]
    nz = np.sqrt(np.clip(1 - s ** 2, 0, 1))
    key = np.clip(.55 * nz + .45 * np.clip(-s, 0, 1), 0, 1)                   # moonlight from the left/front
    rim = np.clip(s, 0, 1) ** 5                                                 # violet rim on the right edge
    spec = np.clip(nz * .9 - np.abs(s + .35) * 1.6, 0, 1) ** 6                  # wet highlight
    base = np.stack([.07 + .2 * Lp, .025 + .08 * Lp, .12 + .26 * Lp], -1)
    skin = fbm(H, W, 5, 26, seed=11); spots = fbm(H, W, 3, 60, seed=12)
    under = np.clip((s - .1) * 1.6, 0, 1)[..., None] * np.array([.18, .07, .12])   # paler, fleshier underside
    col = (base + under) * (.3 + .95 * key)[..., None] * (.75 + .45 * skin)[..., None] * (1 - .35 * (spots > .62))[..., None]
    col += np.array([.42, .22, .75]) * (rim * .45)[..., None] + np.array([.85, .8, 1.0]) * (spec * .45)[..., None]
    # suckers along the inner side
    L_abs = Lp * np.where(tid == 1, 900, 640)
    ph = L_abs / np.maximum(w * .62, 4)
    du = (ph % 1 - .5) * .62 * w; dv = (s - .55) * w
    r = w * .26
    dd = np.sqrt(du ** 2 + dv ** 2) / np.maximum(r, 1)
    suck = (dd < 1) & (Lp < .88) & (s > .2)
    lip = np.clip(1 - np.abs(dd - .72) / .28, 0, 1) ** 1.5
    cup = np.clip(1 - dd / .55, 0, 1)
    lit_side = np.clip(.55 - (du / np.maximum(r, 1)) * .4 - (dv / np.maximum(r, 1)) * .4, 0, 1)
    sc = np.dstack([.55 * lip * lit_side + .16, .32 * lip * lit_side + .07, .5 * lip * lit_side + .14]) * (1 - .8 * cup[..., None])
    col = np.where(suck[..., None], col * .35 + sc, col)
    a = m.astype(np.float32)
    a = cv2.GaussianBlur(a, (0, 0), .7)
    a *= np.clip((H - np.arange(H)[:, None]) / 120, 0, 1) * .25 + .75            # fade into the fog at the base
    save('tentacles.webp', col, a, q=78)


# ---------- moon ----------
def moon(S=420):
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    cx = cy = S / 2; R = S / 2 - 6
    dx, dy = (x - cx) / R, (y - cy) / R
    rr = dx ** 2 + dy ** 2
    inside = rr < 1
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    alb = .78 + .22 * fbm(S, S, 6, 5, seed=21)
    maria = fbm(S, S, 5, 3, seed=22)
    alb *= 1 - .3 * np.clip((maria - .5) * 5, 0, 1)
    alb *= .9 + .1 * fbm(S, S, 4, 40, seed=23)
    shade = np.zeros_like(alb)
    r2 = np.random.default_rng(30)
    for _ in range(160):
        ccx, ccy = r2.uniform(-.9, .9, 2); cr = r2.uniform(.012, .06) * (2.0 if r2.random() > .93 else 1.0)
        if ccx ** 2 + ccy ** 2 > .8: continue
        d = np.sqrt((dx - ccx) ** 2 + (dy - ccy) ** 2) / cr
        bowl = np.clip(1 - d, 0, 1)
        rimc = np.exp(-((d - 1) / .18) ** 2)
        side = ((dx - ccx) * -.7 + (dy - ccy) * -.7) / cr
        shade += -.16 * bowl * np.clip(.5 - side * .6, 0, 1) + .07 * rimc * np.clip(.5 + side * .6, 0, 1)
    lam = .35 + .65 * nz ** .6
    v = np.clip(alb * lam + shade * nz, 0, 1.2)
    v = cv2.GaussianBlur(v.astype(np.float32), (0, 0), .6)
    col = np.dstack([v * .82, v * .9, v * 1.0])
    col += (np.clip(1 - nz, 0, 1) ** 3 * .25)[..., None] * np.array([.6, .5, 1.0])
    a = np.clip((1 - np.sqrt(rr)) * R / 1.5, 0, 1)
    save('moon.webp', col, a, q=80)


# ---------- iris ----------
def iris(S=160):
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    dx, dy = (x - S / 2) / (S / 2), (y - S / 2) / (S / 2)
    r = np.sqrt(dx ** 2 + dy ** 2); ang = np.arctan2(dy, dx)
    fib = fbm(1, 720, 4, 40, seed=40)[0]
    fibers = fib[((ang + math.pi) / (2 * math.pi) * 719).astype(int)]
    fibers2 = .5 + .5 * np.sin(ang * 90 + r * 9)
    t = np.clip(r, 0, 1)
    c0, c1, c2 = np.array([.98, .85, 1.0]), np.array([.72, .42, 1.0]), np.array([.25, .05, .45])
    col = np.where((t < .45)[..., None], c0 + (c1 - c0) * (t / .45)[..., None], c1 + (c2 - c1) * ((t - .45) / .55)[..., None])
    col *= (.45 + .75 * fibers ** 1.4 + .07 * fibers2 * (r > .3))[..., None] * .85
    col *= (1 - .85 * np.clip((r - .86) / .14, 0, 1))[..., None]                  # dark limbal ring
    col += (np.exp(-(r / .16) ** 2) * .22)[..., None] * np.array([1, .6, .3])     # hot amber core
    a = np.clip((1 - r) * S / 4, 0, 1)
    save('iris.webp', col, a, q=85)


# ---------- sky ----------
def sky(W=1800, H=900):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    c1 = fbm(H, W, 7, 3, .55, seed=50); c2 = fbm(H, W, 6, 6, .5, seed=51)
    cl = np.clip((c1 * .7 + c2 * .3 - .36) * 2.0, 0, 1) ** 1.1
    mx, my = W * .8, H * .12
    dm = np.sqrt(((x - mx) / W) ** 2 + ((y - my) / H) ** 2)
    moonlight = np.exp(-dm * 3.2)
    gy = cv2.Sobel(cl.astype(np.float32), cv2.CV_32F, 0, 1, ksize=5) * -0.06
    edge = np.clip(gy, 0, 1) * moonlight
    vert = y / H
    base = np.dstack([.045 + .02 * (1 - vert), .035 + .015 * (1 - vert), .10 + .06 * (1 - vert)])
    cloud = np.array([.15, .12, .29]) * (.55 + .75 * moonlight)[..., None] * (.7 + .5 * c2)[..., None]
    col = base * (1 - cl[..., None]) + cloud * cl[..., None]
    col += edge[..., None] * np.array([.6, .62, .9]) * .9
    col += (moonlight ** 2 * .12)[..., None] * np.array([.6, .7, .95])
    col += (np.exp(-((vert - 1.05) / .25) ** 2) * .16)[..., None] * np.array([.7, .05, .12])   # red glow rising from below
    st = (rng.random((H, W)) > .9993) * (1 - cl) * (1 - vert)
    col += cv2.GaussianBlur(st.astype(np.float32), (0, 0), .6)[..., None] * 1.6
    save('sky.webp', col, q=70)


if __name__ == '__main__':
    which = sys.argv[1:] or ['curtain', 'valance', 'velvet_tile', 'tentacles', 'moon', 'iris', 'sky']
    for w in which:
        globals()[w]()

"""Duel pedang stickman 30 detik dengan efek frame intens.

Render:  python3 sword_duel.py [out.mp4] [--preview T1,T2,...]
Semua visual (cairo) dan audio (numpy) dibuat dari kode; tidak ada aset luar.
"""
import math
import os
import subprocess
import sys
import tempfile

import cairo
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

W, H, FPS, DUR = 1280, 720, 30, 30.0
GROUND = 560.0
BAR = 54  # letterbox
WHITE = (0.95, 0.95, 0.97)
RED = (0.93, 0.2, 0.24)
STEEL = (0.92, 0.95, 1.0)

# ---------------------------------------------------------------- poses
# Sudut absolut dalam derajat untuk petarung menghadap kanan: 0=kanan, 90=atas.
# torso, fu/ff = lengan depan (atas/bawah), bu/bf = lengan belakang,
# sw = pedang, fl/bl = kaki depan/belakang (paha, betis)
P = {
    "guard":     dict(torso=82, fu=-35, ff=15, bu=-120, bf=-80, sw=50, flt=-65, fls=-95, blt=-115, bls=-90),
    "ready":     dict(torso=68, fu=-50, ff=-10, bu=-140, bf=-100, sw=20, flt=-40, fls=-100, blt=-140, bls=-100),
    "run1":      dict(torso=62, fu=-150, ff=-170, bu=-30, bf=0, sw=172, flt=-20, fls=-100, blt=-140, bls=-150),
    "run2":      dict(torso=62, fu=-150, ff=-170, bu=-60, bf=-20, sw=172, flt=-140, fls=-160, blt=-30, bls=-90),
    "wind_high": dict(torso=100, fu=110, ff=140, bu=-150, bf=-110, sw=150, flt=-60, fls=-95, blt=-125, bls=-95),
    "wind_low":  dict(torso=74, fu=-150, ff=-170, bu=-20, bf=10, sw=-160, flt=-55, fls=-100, blt=-130, bls=-95),
    "clash_mid": dict(torso=72, fu=-5, ff=5, bu=-140, bf=-100, sw=28, flt=-45, fls=-95, blt=-140, bls=-100),
    "clash_high":dict(torso=78, fu=35, ff=50, bu=-130, bf=-90, sw=12, flt=-50, fls=-95, blt=-135, bls=-100),
    "clash_low": dict(torso=62, fu=-30, ff=-20, bu=-150, bf=-120, sw=-8, flt=-35, fls=-100, blt=-145, bls=-100),
    "bind":      dict(torso=58, fu=5, ff=15, bu=-10, bf=20, sw=55, flt=-35, fls=-95, blt=-150, bls=-120),
    "skid":      dict(torso=100, fu=-60, ff=-30, bu=150, bf=170, sw=-30, flt=-45, fls=-110, blt=-100, bls=-80),
    "jump":      dict(torso=80, fu=60, ff=100, bu=-150, bf=-120, sw=140, flt=-10, fls=-120, blt=-60, bls=-150),
    "air_clash": dict(torso=75, fu=10, ff=20, bu=-160, bf=-130, sw=35, flt=-40, fls=-130, blt=-100, bls=-160),
    "iai":       dict(torso=58, fu=-120, ff=-160, bu=-60, bf=-40, sw=-170, flt=-30, fls=-100, blt=-150, bls=-160),
    "follow":    dict(torso=62, fu=5, ff=5, bu=-170, bf=-170, sw=8, flt=-30, fls=-95, blt=-150, bls=-175),
    "kneel":     dict(torso=60, fu=-70, ff=-80, bu=-110, bf=-100, sw=-75, flt=-10, fls=-90, blt=-92, bls=-178),
    "lunge":     dict(torso=55, fu=0, ff=0, bu=-170, bf=-160, sw=0, flt=-25, fls=-85, blt=-155, bls=-175),
    "dodge":     dict(torso=115, fu=60, ff=30, bu=-100, bf=-60, sw=80, flt=-80, fls=-90, blt=-120, bls=-110),
    "stand":     dict(torso=90, fu=-95, ff=-88, bu=-85, bf=-90, sw=-78, flt=-84, fls=-90, blt=-96, bls=-90),
}
L_TORSO, L_SH, L_UA, L_FA, L_TH, L_SHIN, R_HEAD, L_SWORD = 95, 82, 50, 46, 62, 62, 21, 125


def lerp(a, b, u):
    return a + (b - a) * u


def vec(s, a, l):
    r = math.radians(a)
    return (s * l * math.cos(r), -l * math.sin(r))


def add(p, q):
    return (p[0] + q[0], p[1] + q[1])


def skeleton(pose, x, yair, s, sword_len=L_SWORD):
    hip0 = (0.0, 0.0)
    kf = add(hip0, vec(s, pose["flt"], L_TH)); ff = add(kf, vec(s, pose["fls"], L_SHIN))
    kb = add(hip0, vec(s, pose["blt"], L_TH)); fb = add(kb, vec(s, pose["bls"], L_SHIN))
    low = max(kf[1], ff[1], kb[1], fb[1])
    hip = (x, GROUND - low - yair)
    o = lambda p: (p[0] + hip[0], p[1] + hip[1])
    kf, ff, kb, fb = o(kf), o(ff), o(kb), o(fb)
    neck = add(hip, vec(s, pose["torso"], L_TORSO))
    head = add(neck, vec(s, pose["torso"], R_HEAD + 5))
    sh = add(hip, vec(s, pose["torso"], L_SH))
    ef = add(sh, vec(s, pose["fu"], L_UA)); hf = add(ef, vec(s, pose["ff"], L_FA))
    eb = add(sh, vec(s, pose["bu"], L_UA)); hb = add(eb, vec(s, pose["bf"], L_FA))
    tip = add(hf, vec(s, pose["sw"], sword_len))
    pommel = add(hf, vec(s, pose["sw"], -14))
    guard_c = add(hf, vec(s, pose["sw"], 6))
    g1 = add(guard_c, vec(s, pose["sw"] + 90, 11)); g2 = add(guard_c, vec(s, pose["sw"] - 90, 11))
    return dict(hip=hip, kf=kf, ff=ff, kb=kb, fb=fb, neck=neck, head=head, sh=sh, ef=ef, hf=hf,
                eb=eb, hb=hb, tip=tip, pommel=pommel, g1=g1, g2=g2, sw=pose["sw"], s=s)


def clash_distance(name, f=0.72):
    sk = skeleton(P[name], 0.0, 0.0, 1)
    q = lerp(sk["hf"][0], sk["tip"][0], f)
    return 2 * q


# ---------------------------------------------------------------- timeline
EASE = {
    "io": lambda u: u * u * (3 - 2 * u),
    "out": lambda u: 1 - (1 - u) ** 3,
    "snap": lambda u: 1 - (1 - u) ** 5,
    "in": lambda u: u ** 2,
    "lin": lambda u: u,
}


class Track:
    def __init__(self):
        self.k = []  # (t, pose, x, yair, ease)

    def add(self, t, pose, x, y=0.0, ease="io"):
        self.k.append((t, pose, x, y, ease))

    def at(self, t):
        k = sorted(self.k, key=lambda e: e[0])
        if t <= k[0][0]:
            e = k[0]; return dict(P[e[1]]), e[2], e[3]
        for a, b in zip(k, k[1:]):
            if a[0] <= t < b[0]:
                u = EASE[b[4]]((t - a[0]) / max(1e-6, b[0] - a[0]))
                pa, pb = P[a[1]], P[b[1]]
                return {n: lerp(pa[n], pb[n], u) for n in pa}, lerp(a[2], b[2], u), lerp(a[3], b[3], u)
        e = k[-1]; return dict(P[e[1]]), e[2], e[3]


A, B = Track(), Track()  # A putih (kiri, hadap kanan), B merah (kanan, hadap kiri)
EVENTS = []  # (t, strength, kind)
SLOWMO = (17.0, 18.25)

A.add(0, "guard", 300); B.add(0, "guard", 980)
A.add(3.0, "guard", 300); B.add(3.0, "guard", 980)
A.add(3.5, "ready", 290); B.add(3.5, "ready", 990)
# lari
t, i = 3.6, 0
while t < 5.55:
    u = (t - 3.6) / 1.95
    A.add(t, "run1" if i % 2 == 0 else "run2", lerp(290, 545, u), 6 if i % 2 else 0, "lin")
    B.add(t, "run2" if i % 2 == 0 else "run1", lerp(990, 735, u), 6 if i % 2 else 0, "lin")
    t += 0.15; i += 1
STEPS = [3.6 + 0.15 * j for j in range(i)]


def clash(t, kind, strength=1, cx=640.0, wind=0.2, hold=0.07, recoil=True, cy=0.0):
    name = {"mid": "clash_mid", "high": "clash_high", "low": "clash_low", "air": "air_clash", "bind": "bind"}[kind]
    d = clash_distance(name)
    wa, wb = {"mid": ("wind_high", "wind_low"), "high": ("wind_high", "wind_high"),
              "low": ("wind_low", "wind_low"), "air": ("jump", "jump"), "bind": ("wind_high", "wind_low")}[kind]
    if wind:
        A.add(t - wind, wa, cx - d / 2 - 28, cy); B.add(t - wind, wb, cx + d / 2 + 28, cy)
    A.add(t, name, cx - d / 2, cy, "snap"); B.add(t, name, cx + d / 2, cy, "snap")
    if hold:
        A.add(t + hold, name, cx - d / 2 - 3, cy); B.add(t + hold, name, cx + d / 2 + 3, cy)
    if recoil:
        A.add(t + hold + 0.25, "guard", cx - d / 2 - 45, cy, "out"); B.add(t + hold + 0.25, "guard", cx + d / 2 + 45, cy, "out")
    EVENTS.append((t, strength, kind))


# pertukaran pertama
clash(5.9, "mid", 2, wind=0.3)
for tt, kd, cx in [(7.0, "high", 630), (7.8, "low", 650), (8.5, "mid", 640), (9.1, "high", 625), (9.65, "low", 615)]:
    clash(tt, kd, 1, cx)
# B menusuk, A menghindar
B.add(10.1, "ready", 760); A.add(10.1, "guard", 540)
B.add(10.35, "lunge", 690, 0, "snap"); A.add(10.35, "dodge", 345, 0, "snap")
B.add(10.8, "guard", 700); A.add(10.8, "guard", 520)
WHOOSH_EXTRA = [10.25]
clash(11.3, "high", 2, cx=630)
# adu kunci (bind)
d_b = clash_distance("bind")
A.add(11.75, "bind", 640 - d_b / 2); B.add(11.75, "bind", 640 + d_b / 2)
for j, tt in enumerate(np.arange(12.2, 14.9, 0.45)):
    sh = 10 * math.sin(j * 1.7)
    A.add(tt, "bind", 640 - d_b / 2 + sh); B.add(tt, "bind", 640 + d_b / 2 + sh)
A.add(14.95, "bind", 640 - d_b / 2 - 4); B.add(14.95, "bind", 640 + d_b / 2 + 4)
EVENTS.append((11.75, 1, "bind"))
EVENTS.append((15.0, 3, "burst"))
A.add(15.55, "skid", 380, 0, "snap"); B.add(15.55, "skid", 900, 0, "snap")
A.add(16.0, "ready", 395); B.add(16.0, "ready", 885)
A.add(16.4, "ready", 400); B.add(16.4, "ready", 880)
A.add(16.75, "jump", 520, 230, "out"); B.add(16.75, "jump", 760, 230, "out")
d_a = clash_distance("air_clash")
A.add(17.0, "air_clash", 640 - d_a / 2, 290, "snap"); B.add(17.0, "air_clash", 640 + d_a / 2, 290, "snap")
EVENTS.append((17.0, 3, "air"))
A.add(18.25, "air_clash", 640 - d_a / 2 - 12, 286); B.add(18.25, "air_clash", 640 + d_a / 2 + 12, 286)
A.add(18.85, "ready", 520, 0, "in"); B.add(18.85, "ready", 760, 0, "in")
A.add(19.0, "guard", 520); B.add(19.0, "guard", 760)
LANDING = 18.85
# rentetan (flurry), makin cepat
fl_t = [19.35, 19.85, 20.25, 20.6, 20.9, 21.15, 21.38, 21.58, 21.76, 21.93]
kinds = ["high", "low", "mid", "high", "low", "mid", "high", "low", "high", "mid"]
for j, (tt, kd) in enumerate(zip(fl_t, kinds)):
    nxt = fl_t[j + 1] if j + 1 < len(fl_t) else None
    gap = (nxt - tt) if nxt else 0.5
    clash(tt, kd, 2 if j in (4, 9) else 1, cx=640 + 12 * math.sin(j * 2.1),
          wind=min(0.2, 0.45 * (tt - (fl_t[j - 1] if j else 19.0))), hold=0.04, recoil=gap > 0.45)
clash(22.3, "mid", 3, wind=0.22)
A.add(22.9, "skid", 300, 0, "snap"); B.add(22.9, "skid", 980, 0, "snap")
A.add(23.4, "iai", 300); B.add(23.4, "iai", 980)
A.add(24.5, "iai", 302); B.add(24.5, "iai", 978)
# tebasan terakhir: saling melintas
T_DASH, T_PASS = 24.5, 24.64
A.add(T_PASS, "follow", 930, 0, "snap"); B.add(T_PASS, "follow", 350, 0, "snap")
A.add(26.6, "follow", 932); B.add(26.15, "follow", 348)
T_BREAK = 26.15
B.add(26.9, "kneel", 340); A.add(27.5, "stand", 935)
B.add(30, "kneel", 340); A.add(30, "stand", 935)

CAM = [  # t, cx, cy, zoom, rot(deg)
    (0, 640, 410, 1.18, 0), (3.0, 640, 400, 1.0, 0), (3.6, 640, 400, 1.0, 0), (5.7, 640, 430, 1.28, 0),
    (6.3, 640, 420, 1.2, 0), (11.5, 640, 420, 1.15, 0), (12.3, 640, 395, 2.0, -2), (14.9, 640, 395, 2.15, 2),
    (15.4, 640, 420, 1.0, 0), (16.4, 640, 410, 1.0, 0), (16.95, 640, 260, 1.25, 0), (18.2, 640, 255, 1.55, -3),
    (18.9, 640, 420, 1.15, 0), (19.3, 640, 420, 1.3, 0), (22.0, 640, 410, 1.45, 0), (22.9, 640, 410, 1.0, 0),
    (24.45, 640, 410, 1.12, 0), (24.65, 640, 410, 1.0, 0), (26.0, 640, 410, 1.0, 0), (28.5, 640, 420, 1.12, 0),
    (30, 640, 420, 1.14, 0),
]


def cam_at(t):
    for a, b in zip(CAM, CAM[1:]):
        if a[0] <= t <= b[0]:
            u = EASE["io"]((t - a[0]) / (b[0] - a[0]))
            return [lerp(a[i], b[i], u) for i in range(1, 5)]
    return list(CAM[-1][1:])


def fighters(t):
    pa, xa, ya = A.at(t); pb, xb, yb = B.at(t)
    sl = L_SWORD * 0.5 if t >= T_BREAK else L_SWORD
    return skeleton(pa, xa, ya, 1), skeleton(pb, xb, yb, -1, sl)


def seg_closest(p1, p2, q1, q2):
    best = None
    for i in range(21):
        a = (lerp(p1[0], p2[0], i / 20), lerp(p1[1], p2[1], i / 20))
        for j in range(21):
            b = (lerp(q1[0], q2[0], j / 20), lerp(q1[1], q2[1], j / 20))
            d = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
            if best is None or d < best[0]:
                best = (d, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    return best[1]


def impact_point(t):
    a, b = fighters(t)
    return seg_closest(a["hf"], a["tip"], b["hf"], b["tip"])


IMPACTS = [(t, s, k, impact_point(t)) for (t, s, k) in sorted(EVENTS)]
HEARTS = [12.25, 12.95, 13.6, 14.15, 14.6]
DRUMS = [3.0, 3.6, 4.1, 4.6, 5.0, 5.35] + list(np.arange(6.5, 11.0, 0.5)) + [15.0, 16.4] + list(np.arange(19.0, 22.3, 0.25))


# ---------------------------------------------------------------- drawing
def rng_for(seed):
    return np.random.default_rng(seed)


STARS = rng_for(1).random((140, 3))
EMBERS = rng_for(2).random((70, 4))


def draw_bg(cr, t, cam):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.02, 0.02, 0.06)
    g.add_color_stop_rgb(0.65, 0.07, 0.05, 0.13)
    g.add_color_stop_rgb(1, 0.02, 0.01, 0.03)
    cr.set_source(g); cr.paint()
    cx, cy, z, _ = cam
    for sx, sy, sb in STARS:  # parallax 0.1
        x = (sx * W * 1.4 - (cx - 640) * 0.1) % W; y = sy * H * 0.55
        cr.set_source_rgba(1, 1, 1, 0.25 + 0.5 * sb * (0.6 + 0.4 * math.sin(t * 3 + sx * 50)))
        cr.arc(x, y, 0.8 + sb, 0, 2 * math.pi); cr.fill()
    mx, my = 640 - (cx - 640) * 0.15, 205 - (cy - 410) * 0.15
    glow = cairo.RadialGradient(mx, my, 40, mx, my, 260)
    glow.add_color_stop_rgba(0, 0.9, 0.25, 0.2, 0.35); glow.add_color_stop_rgba(1, 0.9, 0.25, 0.2, 0)
    cr.set_source(glow); cr.paint()
    cr.set_source_rgb(0.93, 0.36, 0.28); cr.arc(mx, my, 92, 0, 2 * math.pi); cr.fill()


def world_bg(cr, t, cam):
    cx = cam[0]
    for layer, (col, base, amp, par) in enumerate([((0.06, 0.04, 0.1), 470, 80, 0.4), ((0.035, 0.025, 0.06), 515, 50, 0.7)]):
        cr.set_source_rgb(*col)
        cr.move_to(-800, 900)
        for x in range(-800, 2100, 40):
            xx = x + (cx - 640) * (1 - par)
            y = base - amp * (0.5 + 0.5 * math.sin(x * 0.007 + layer * 2)) * (0.6 + 0.4 * math.sin(x * 0.019 + 1))
            cr.line_to(xx, y)
        cr.line_to(2100, 900); cr.close_path(); cr.fill()
    cr.set_source_rgb(0.015, 0.01, 0.02); cr.rectangle(-1000, GROUND, 3300, 600); cr.fill()
    cr.set_source_rgba(0.9, 0.3, 0.25, 0.5); cr.set_line_width(2)
    cr.move_to(-1000, GROUND); cr.line_to(2300, GROUND); cr.stroke()
    # grass tufts
    cr.set_source_rgba(0.5, 0.15, 0.15, 0.6); cr.set_line_width(1.5)
    for x in range(-600, 1900, 23):
        sway = 6 * math.sin(t * 2.3 + x * 0.05)
        cr.move_to(x, GROUND); cr.line_to(x + sway, GROUND - 7 - (x * 7919) % 9); cr.stroke()


def draw_embers(cr, t):
    for ex, ey, sp, sz in EMBERS:
        x = (ex * 1600 - 160 - t * (40 + 90 * sp)) % 1600 - 160
        y = (ey * 700 + 50 * math.sin(t * (0.6 + sp) + ex * 20) - t * 15 * sp) % 620
        a = 0.35 + 0.4 * math.sin(t * 4 + ex * 40) ** 2
        cr.set_source_rgba(1, 0.45 + 0.3 * sp, 0.2, a)
        cr.arc(x, y, 1 + 2 * sz, 0, 2 * math.pi); cr.fill()


def stroke_line(cr, p, q):
    cr.move_to(*p); cr.line_to(*q); cr.stroke()


def draw_fighter(cr, sk, color, glow=True, mono=None):
    col = mono if mono else color
    parts = [("hip", "kf"), ("kf", "ff"), ("hip", "kb"), ("kb", "fb"), ("hip", "neck"),
             ("sh", "ef"), ("ef", "hf"), ("sh", "eb"), ("eb", "hb")]
    passes = [(24, 0.12), (15, 0.18), (8.5, 1.0)] if glow and not mono else [(9, 1.0)]
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in passes:
        cr.set_source_rgba(*col, a); cr.set_line_width(w)
        for p, q in parts:
            stroke_line(cr, sk[p], sk[q])
        cr.arc(*sk["head"], R_HEAD + (w - 8.5) / 2, 0, 2 * math.pi); cr.fill()
    # pedang
    blade = mono if mono else STEEL
    if not mono:
        cr.set_source_rgba(*color, 0.25); cr.set_line_width(12); stroke_line(cr, sk["hf"], sk["tip"])
    cr.set_source_rgb(*blade); cr.set_line_width(4); stroke_line(cr, sk["hf"], sk["tip"])
    cr.set_source_rgb(*(mono if mono else (0.75, 0.6, 0.3))); cr.set_line_width(5)
    stroke_line(cr, sk["g1"], sk["g2"]); stroke_line(cr, sk["hf"], sk["pommel"])


def draw_trail(cr, t, which, color):
    pts = []
    for k in range(5):
        tt = t - k * 0.01
        a, b = fighters(tt)
        sk = a if which == 0 else b
        pts.append((sk["tip"], (lerp(sk["hf"][0], sk["tip"][0], 0.62), lerp(sk["hf"][1], sk["tip"][1], 0.62))))
    speed = math.dist(pts[0][0], pts[-1][0])
    if speed < 60:
        return
    alpha = min(0.38, (speed - 60) / 500)
    for k in range(len(pts) - 1):
        (t0, m0), (t1, m1) = pts[k], pts[k + 1]
        cr.move_to(*t0); cr.line_to(*t1); cr.line_to(*m1); cr.line_to(*m0); cr.close_path()
        f = 1 - k / (len(pts) - 1)
        cr.set_source_rgba(lerp(1, color[0], 1 - f), lerp(1, color[1], 1 - f), lerp(1, color[2], 1 - f), alpha * f * f)
        cr.fill()


def draw_sparks(cr, t):
    for n, (te, st, kind, pt) in enumerate(IMPACTS):
        dt = t - te
        if kind == "bind":
            continue
        if SLOWMO[0] <= te <= SLOWMO[1]:
            dt = dt * 0.28 if t < SLOWMO[1] else (SLOWMO[1] - te) * 0.28 + (t - SLOWMO[1])
        if dt < 0 or dt > 0.9:
            continue
        r = rng_for(100 + n)
        cnt = 22 * st
        ang = r.random(cnt) * 2 * math.pi; spd = 250 + r.random(cnt) * 650 * (0.7 + 0.3 * st)
        life = 0.25 + r.random(cnt) * 0.45
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        for a, v, lf in zip(ang, spd, life):
            if dt > lf:
                continue
            k = dt / lf
            x = pt[0] + math.cos(a) * v * dt; y = pt[1] + math.sin(a) * v * dt + 900 * dt * dt
            vx, vy = math.cos(a) * v, math.sin(a) * v + 1800 * dt
            cr.set_source_rgba(1, 1 - 0.5 * k, 0.6 - 0.5 * k, 1 - k); cr.set_line_width(2.6 * (1 - k) + 0.6)
            cr.move_to(x, y); cr.line_to(x - vx * 0.03, y - vy * 0.03); cr.stroke()
        if dt < 0.3:  # gelombang kejut
            cr.set_source_rgba(1, 0.95, 0.85, 0.8 * (1 - dt / 0.3)); cr.set_line_width(5 * (1 - dt / 0.3) + 1)
            cr.arc(pt[0], pt[1], 15 + 700 * st * dt / 3 + 300 * dt, 0, 2 * math.pi); cr.stroke()
        if dt < 0.12:
            g = cairo.RadialGradient(pt[0], pt[1], 0, pt[0], pt[1], 120 * st)
            g.add_color_stop_rgba(0, 1, 1, 0.95, 1 - dt / 0.12); g.add_color_stop_rgba(1, 1, 0.8, 0.4, 0)
            cr.set_source(g); cr.arc(pt[0], pt[1], 120 * st, 0, 2 * math.pi); cr.fill()


def draw_grind(cr, t):
    if not (11.75 <= t <= 15.0):
        return
    pt = impact_point(t)
    r = rng_for(int(t * FPS) + 999)
    for _ in range(7):
        a = -math.pi / 2 + (r.random() - 0.5) * 2.4; v = 60 + r.random() * 160
        cr.set_source_rgba(1, 0.8, 0.4, 0.9); cr.set_line_width(1.6)
        cr.move_to(*pt); cr.line_to(pt[0] + math.cos(a) * v * 0.35, pt[1] + math.sin(a) * v * 0.35); cr.stroke()


def draw_speedlines(cr, t, strength):
    r = rng_for(int(t * FPS))
    cr.set_line_width(2)
    for _ in range(int(40 * strength)):
        y = r.random() * H; x = r.random() * W; ln = 80 + r.random() * 300
        cr.set_source_rgba(1, 1, 1, 0.08 + 0.25 * r.random() * strength)
        cr.move_to(x, y); cr.line_to(x + ln, y); cr.stroke()


def draw_radial(cr, pt, color, seed, n=48):
    r = rng_for(seed)
    cr.set_source_rgb(*color)
    for k in range(n):
        a = k / n * 2 * math.pi + r.random() * 0.08
        w = 0.01 + r.random() * 0.025; r0 = 90 + r.random() * 120
        cr.move_to(pt[0] + math.cos(a) * r0, pt[1] + math.sin(a) * r0)
        cr.line_to(pt[0] + math.cos(a - w) * 1600, pt[1] + math.sin(a - w) * 1600)
        cr.line_to(pt[0] + math.cos(a + w) * 1600, pt[1] + math.sin(a + w) * 1600)
        cr.close_path(); cr.fill()


def text_center(cr, s, size, y, alpha, spacing=0, color=(1, 1, 1), xoff=0):
    cr.select_font_face("DejaVu Serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(size)
    widths = [cr.text_extents(c).x_advance for c in s]
    tw = sum(widths) + spacing * (len(s) - 1)
    x = W / 2 - tw / 2 + xoff
    cr.set_source_rgba(*color, alpha)
    for c, w in zip(s, widths):
        cr.move_to(x, y); cr.show_text(c); x += w + spacing


def broken_piece(t):
    if t < T_BREAK:
        return None
    _, b = fighters(T_BREAK)
    hf, tip = b["hf"], b["tip"]
    d = (tip[0] - hf[0], tip[1] - hf[1]); ln = math.hypot(*d); u = (d[0] / ln, d[1] / ln)
    start = tip  # potongan sepanjang setengah bilah, mulai dari ujung patahan
    dt = t - T_BREAK
    x0, y0 = start[0] + u[0] * L_SWORD * 0.25, start[1] + u[1] * L_SWORD * 0.25
    vx, vy = 110, -460
    t_land = (-vy + math.sqrt(vy * vy + 2 * 1500 * (GROUND - 22 - y0))) / 1500
    if dt > t_land:
        dt2, stuck = t_land, True
    else:
        dt2, stuck = dt, False
    x = x0 + vx * dt2; y = y0 + vy * dt2 + 750 * dt2 * dt2
    ang = math.radians(-100 if stuck else (b["sw"] * -1 + 720 * dt2))
    half = L_SWORD * 0.25
    return (x - math.cos(ang) * half, y - math.sin(ang) * half), (x + math.cos(ang) * half, y + math.sin(ang) * half), dt


VIGNETTE = None
GRAIN = [rng_for(500 + k).normal(0, 4, (H, W, 1)).astype(np.int16) for k in range(6)]


def vignette():
    global VIGNETTE
    if VIGNETTE is None:
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        VIGNETTE = np.clip(1.15 - 0.55 * d ** 1.6, 0.25, 1)[..., None].astype(np.float32)
    return VIGNETTE


def render(t, fi):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    cam = cam_at(t)
    cx, cy, z, rot = cam
    shake = [0.0, 0.0]; flash = 0.0; ca = 0.0
    impact_mode = None
    for n, (te, st, kind, pt) in enumerate(IMPACTS):
        dt = t - te
        if kind == "bind" or dt < 0:
            continue
        sc = 0.28 if SLOWMO[0] <= te <= SLOWMO[1] and t < SLOWMO[1] else 1.0
        amp = 13 * st * math.exp(-dt * sc / 0.16)
        shake[0] += amp * math.sin(dt * 90 + n); shake[1] += amp * math.cos(dt * 77 + n * 2)
        flash = max(flash, 0.55 * math.exp(-dt * sc / 0.07))
        ca = max(ca, 4 * st * math.exp(-dt * sc / 0.12))
        nfr = 2 if st == 1 else 3
        if dt < nfr / FPS - 1e-6:
            impact_mode = (int(dt * FPS), pt, n, st)
    if 11.75 <= t <= 15.0:
        shake[0] += 2.5 * math.sin(t * 61); shake[1] += 2.5 * math.cos(t * 53)
    if LANDING <= t < LANDING + 0.3:
        shake[1] += 10 * math.exp(-(t - LANDING) / 0.08) * math.sin((t - LANDING) * 80)

    def world():
        cr.translate(W / 2 + shake[0], H / 2 + shake[1]); cr.rotate(math.radians(rot)); cr.scale(z, z); cr.translate(-cx, -cy)

    a, b = fighters(t)
    if impact_mode is not None:
        k, pt, n, st = impact_mode
        inv = (k % 2 == 1)
        bg, fg = ((0, 0, 0), (1, 1, 1)) if inv else ((1, 1, 1), (0, 0, 0))
        cr.set_source_rgb(*bg); cr.paint()
        cr.save(); world()
        draw_radial(cr, pt, fg, 300 + n * 7 + k, 40 + 16 * st)
        cr.set_source_rgb(*bg); cr.arc(pt[0], pt[1], 70, 0, 2 * math.pi); cr.fill()
        draw_fighter(cr, a, WHITE, mono=fg); draw_fighter(cr, b, RED, mono=fg)
        cr.set_source_rgb(*fg); cr.set_line_width(3); cr.move_to(-500, GROUND); cr.line_to(2000, GROUND); cr.stroke()
        cr.restore()
        ca = 2 + st
    elif T_DASH + 0.03 <= t < T_PASS + 0.02:
        # tebasan pamungkas: layar hitam + garis putih diagonal
        u = (t - T_DASH - 0.03) / (T_PASS + 0.02 - T_DASH - 0.03)
        cr.set_source_rgb(0, 0, 0); cr.paint()
        cr.set_source_rgb(1, 1, 1)
        x0, y0, x1, y1 = -100, 560, 1380, 200
        e = min(1, u * 1.6)
        cr.set_line_width(2 + 10 * u); cr.move_to(x0, y0); cr.line_to(lerp(x0, x1, e), lerp(y0, y1, e)); cr.stroke()
        flash = 0
    else:
        draw_bg(cr, t, cam)
        cr.save(); world()
        world_bg(cr, t, cam)
        piece = broken_piece(t)
        draw_trail(cr, t, 0, WHITE); draw_trail(cr, t, 1, RED)
        draw_fighter(cr, b, RED); draw_fighter(cr, a, WHITE)
        if piece:
            p, q, _ = piece
            cr.set_source_rgb(*STEEL); cr.set_line_width(4); stroke_line(cr, p, q)
            if t - T_BREAK < 0.15:
                pt = fighters(T_BREAK)[1]["tip"]
                g = cairo.RadialGradient(pt[0], pt[1], 0, pt[0], pt[1], 80)
                g.add_color_stop_rgba(0, 1, 1, 1, 1 - (t - T_BREAK) / 0.15); g.add_color_stop_rgba(1, 1, 1, 1, 0)
                cr.set_source(g); cr.paint()
        draw_sparks(cr, t); draw_grind(cr, t)
        cr.restore()
        draw_embers(cr, t)
        # bekas tebasan di udara setelah melintas
        if T_PASS <= t < T_PASS + 1.4:
            k = (t - T_PASS) / 1.4
            cr.set_source_rgba(1, 1, 1, 0.9 * (1 - k)); cr.set_line_width(6 * (1 - k) + 1)
            cr.move_to(-100, 560); cr.line_to(1380, 200); cr.stroke()
        if 3.6 <= t < 5.8:
            draw_speedlines(cr, t, 0.6 + 0.4 * (t - 3.6) / 2.2)
        if 16.4 <= t < 17.0 or 18.25 <= t < 18.8 or 19.3 <= t < 22.4:
            draw_speedlines(cr, t, 0.5)
    # judul & penutup
    if 0.7 <= t < 2.8:
        al = min(1, (t - 0.7) / 0.35) * (1 if t < 2.45 else max(0, 1 - (t - 2.45) / 0.3))
        text_center(cr, "DUEL", 140, H / 2 + 50, al, spacing=30, xoff=(t - 2.45) * 900 if t > 2.45 else 0)
        text_center(cr, "di bawah bulan merah", 26, H / 2 + 100, al * 0.8, spacing=4, color=(0.95, 0.45, 0.4))
    fade = 0.0
    if t >= 28.2:
        fade = min(1, (t - 28.2) / 0.8)
    if fade:
        cr.set_source_rgba(0, 0, 0, fade); cr.paint()
    if t >= 28.9:
        al = min(1, (t - 28.9) / 0.5)
        text_center(cr, "FIN", 96, H / 2 + 34, al, spacing=24)
    if flash > 0.01:
        cr.set_source_rgba(1, 1, 1, flash); cr.paint()

    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    img = buf[..., [2, 1, 0]].astype(np.float32)
    if not (impact_mode or (T_DASH + 0.03 <= t < T_PASS + 0.02)):
        img *= vignette()
        if 11.75 <= t <= 15.0:  # denyut merah saat adu kunci
            p = max(math.exp(-((t - h) / 0.12) ** 2) for h in HEARTS)
            img[..., 0] *= 1 + 0.35 * p; img[..., 1] *= 1 - 0.25 * p; img[..., 2] *= 1 - 0.25 * p
        if SLOWMO[0] <= t < SLOWMO[1]:  # slow-mo: sedikit desaturasi
            g = img.mean(axis=2, keepdims=True); img = img * 0.6 + g * 0.4
    if ca > 0.5:
        s = int(round(ca))
        img[..., 0] = np.roll(img[..., 0], s, axis=1); img[..., 2] = np.roll(img[..., 2], -s, axis=1)
    img = img.astype(np.int16) + GRAIN[fi % len(GRAIN)]
    img[:BAR] = 0; img[H - BAR:] = 0
    return np.clip(img, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- audio
SR = 44100


def build_audio(path):
    n = int(DUR * SR)
    out = np.zeros(n, np.float32)
    r = rng_for(7)

    def put(t, sig, gain=1.0):
        i = int(t * SR)
        if i >= n:
            return
        j = min(n, i + len(sig)); out[i:j] += gain * sig[: j - i]

    def env(len_s, attack, decay):
        tt = np.arange(int(len_s * SR)) / SR
        return np.minimum(1, tt / max(attack, 1e-4)) * np.exp(-tt / decay), tt

    def bp(x, lo, hi):
        return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)

    def clang(st):
        e, tt = env(1.6, 0.001, 0.35 + 0.2 * st)
        sig = np.zeros_like(tt)
        for f, a in [(1180, 1), (1873, 0.7), (2950, 0.5), (4120, 0.35), (5630, 0.25), (7300, 0.15)]:
            f *= 1 + r.normal(0, 0.02)
            sig += a * np.sin(2 * np.pi * f * tt + r.random() * 6) * np.exp(-tt / (0.2 + 0.3 * r.random()))
        noise = bp(r.standard_normal(len(tt)), 2000, 9000) * np.exp(-tt / 0.02)
        sig = sig * e * 0.35 + noise * 0.6
        if st >= 2:
            f = 45 + 50 * np.exp(-tt / 0.08)
            sig += (0.9 if st == 3 else 0.5) * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.5)
        return sig

    def whoosh(d=0.22):
        tt = np.arange(int(d * SR)) / SR
        e = np.sin(np.pi * tt / d) ** 2
        return bp(r.standard_normal(len(tt)), 500, 3500) * e * 0.5

    def taiko(a=1.0):
        e, tt = env(0.7, 0.002, 0.25)
        f = 48 + 40 * np.exp(-tt / 0.05)
        return a * (np.sin(2 * np.pi * np.cumsum(f) / SR) * e + 0.2 * bp(r.standard_normal(len(tt)), 200, 1200) * np.exp(-tt / 0.015))

    def thump(f0=55, d=0.25, a=1.0):
        e, tt = env(d * 2, 0.004, d / 2.5)
        return a * np.sin(2 * np.pi * f0 * tt) * e

    # angin & dengung
    wind = sosfilt(butter(2, 500, fs=SR, output="sos"), r.standard_normal(n)) * 0.6
    tt = np.arange(n) / SR
    wmod = 0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * tt) * np.sin(2 * np.pi * 0.05 * tt + 1)
    wgain = np.interp(tt, [0, 3, 3.6, 22.9, 23.3, 24.45, 24.5, 24.7, 26, 30], [1, 1, 0.4, 0.4, 1.3, 1.6, 0, 0, 1.1, 0.8])
    out += (wind * wmod * wgain * 0.5).astype(np.float32)
    drone = (np.sin(2 * np.pi * 41.2 * tt) + 0.5 * np.sin(2 * np.pi * 61.7 * tt)) * 0.12
    dgain = np.interp(tt, [0, 2, 3, 11.7, 12.2, 15, 15.1, 23, 24.4, 24.5, 26.5, 28, 30], [0.4, 1, 0.6, 0, 1.2, 1.4, 0, 0, 1.2, 0, 0, 1, 0])
    out += (drone * dgain).astype(np.float32)

    for d in DRUMS:
        put(d, taiko(0.75))
    for s in STEPS:
        put(s, thump(80, 0.12, 0.35))
    for te, st, kind, _ in IMPACTS:
        if kind == "bind":
            put(te, clang(1), 0.5); continue
        if kind != "burst":
            put(te - 0.17, whoosh(), 0.6)
        put(te, clang(st), 0.8 if st < 3 else 1.0)
    for w in WHOOSH_EXTRA + [16.45]:
        put(w, whoosh(0.3), 0.6)
    # gesekan logam saat adu kunci
    gl = int(3.2 * SR)
    grind = bp(r.standard_normal(gl), 3000, 7000) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * np.arange(gl) / SR) ** 2) * 0.12
    put(11.8, grind)
    for h in HEARTS:
        put(h, thump(50, 0.18, 0.9)); put(h + 0.16, thump(45, 0.15, 0.6))
    put(LANDING, thump(60, 0.3, 0.8))
    # tebasan pamungkas
    sd = int(0.25 * SR); st_ = np.arange(sd) / SR
    shing = np.sin(2 * np.pi * np.cumsum(2500 + 9000 * st_ / 0.25) / SR) * np.exp(-st_ / 0.08) * 0.35
    put(T_DASH + 0.02, shing + bp(r.standard_normal(sd), 3000, 10000) * np.exp(-st_ / 0.05) * 0.5)
    put(T_PASS, clang(3), 0.6)
    put(T_PASS, thump(38, 1.2, 1.2))
    # patah & jatuh
    put(T_BREAK, clang(1), 0.7)
    crk = bp(r.standard_normal(int(0.06 * SR)), 1500, 8000) * 0.8
    put(T_BREAK, crk)
    land = broken_piece(T_BREAK + 5)
    put(T_BREAK + 0.6, clang(1), 0.25)
    put(26.9, thump(70, 0.2, 0.6))

    rev_t = np.arange(int(1.4 * SR)) / SR
    ir = r.standard_normal(len(rev_t)) * np.exp(-rev_t / 0.35)
    wet = fftconvolve(out, ir)[:n]
    wet *= 0.25 * np.abs(out).max() / (np.abs(wet).max() + 1e-9)
    mix = out + wet
    mix = np.tanh(mix / (np.abs(mix).max() + 1e-9) * 1.6) * 0.89
    wavfile.write(path, SR, (np.stack([mix, mix], 1) * 32767).astype(np.int16))


# ---------------------------------------------------------------- main
def main():
    args = sys.argv[1:]
    if args and args[0] == "--preview":
        outdir = args[2] if len(args) > 2 else "."
        for ts in args[1].split(","):
            t = float(ts)
            img = render(t, int(t * FPS))
            p = os.path.join(outdir, f"prev_{t:05.2f}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-i", "-", p], input=img.tobytes(), check=True)
        return
    out = args[0] if args else "stickman_sword_duel.mp4"
    tmp = tempfile.mkdtemp()
    wav = os.path.join(tmp, "a.wav")
    build_audio(wav)
    nfr = int(DUR * FPS)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "23",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    for fi in range(nfr):
        ff.stdin.write(render(fi / FPS, fi).tobytes())
        if fi % 150 == 0:
            print(f"frame {fi}/{nfr}", flush=True)
    ff.stdin.close(); ff.wait()
    print("selesai:", out)


if __name__ == "__main__":
    main()

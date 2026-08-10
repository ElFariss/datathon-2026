from manimlib import *
import numpy as np

BG = "#F8FAFC"
WHITE = "#FFFFFF"
INK = "#0F172A"
MUTED = "#64748B"
BORDER = "#E2E8F0"
SOFT = "#F1F5F9"
BLUE = "#2563EB"
CYAN = "#0891B2"
GREEN = "#16A34A"
AMBER = "#D97706"
ORANGE = "#EA580C"
RED = "#DC2626"
ROSE = "#E11D48"
VIOLET = "#7C3AED"

FONT = "DejaVu Sans"

# Some scene layouts intentionally use an illustrative product-state mockup when the
# exact replay row is not checked into the repository. Never let those placeholders
# render as if they were validated model outputs.
_ILLUSTRATIVE_COPY = {
    "Jawa Timur": "Illustrative Province",
    "Rp 51.4k": "Rp —",
    "Rp 60.3k": "Rp —",
    "Rp51.4k": "Rp —",
    "Rp60.3k": "Rp —",
    "Rp 60.3k/kg": "Rp — / kg",
    "+17.3%": "↑",
    "+17.3% projected": "illustrative movement",
    "Cabai Rawit • +17.3% projected": "Cabai Rawit • illustrative movement",
    "Why is Jawa Timur elevated?": "Why is this region elevated?",
    "Projected price rises ~17% over 7 days.": "Illustrative 7-day movement is elevated.",
    "Target 05 Aug 2026 • evidence available": "Illustrative target • evidence available",
    "Sumatera Barat": "Example Province B",
    "+13.1%": "↑",
    "Sulawesi Selatan": "Example Province C",
    "+9.6%": "↑",
}


def text(s, size=32, color=INK, weight=NORMAL):
    raw = str(s)
    safe = _ILLUSTRATIVE_COPY.get(raw, raw)
    # ManimGL 1.7.2's Text path can preserve the default base color when only
    # the constructor kwarg is supplied. Force the vectorized glyph color after
    # construction so light-mode typography is deterministic in CI.
    t = Text(safe, font=FONT, font_size=size, weight=weight)
    t.set_color(color)
    return t


def label(s, size=20, color=MUTED):
    return text(s, size=size, color=color, weight=BOLD)


def card(width, height, radius=0.18, fill=WHITE, stroke=BORDER, sw=1.5):
    r = RoundedRectangle(width=width, height=height, corner_radius=radius)
    r.set_fill(fill, opacity=1)
    r.set_stroke(stroke, width=sw, opacity=1)
    return r


def pill(s, fg=INK, bg=SOFT, size=18, pad=0.16):
    t = text(s, size=size, color=fg, weight=BOLD)
    r = RoundedRectangle(width=t.get_width() + 2 * pad, height=t.get_height() + 2 * pad,
                         corner_radius=0.18)
    r.set_fill(bg, 1).set_stroke(bg, width=0)
    return VGroup(r, t.move_to(r))


def risk_badge(level):
    palette = {
        "WATCH": (AMBER, "#FEF3C7"),
        "ELEVATED": (ORANGE, "#FFEDD5"),
        "HIGH": (RED, "#FEE2E2"),
        "LOW": (GREEN, "#DCFCE7"),
    }
    fg, bg = palette.get(level, (MUTED, SOFT))
    return pill(level, fg=fg, bg=bg, size=16, pad=0.13)


def icon_circle(symbol, color=BLUE, bg="#EFF6FF", size=26):
    c = Circle(radius=0.32).set_fill(bg, 1).set_stroke(bg, width=0)
    t = text(symbol, size=size, color=color, weight=BOLD).move_to(c)
    return VGroup(c, t)


def browser_frame(title="PasarPulse", width=12.2, height=6.5):
    outer = card(width, height, radius=0.22, fill=WHITE, stroke="#CBD5E1", sw=1.4)
    bar = Rectangle(width=width - 0.06, height=0.55).set_fill("#F8FAFC", 1).set_stroke(BORDER, width=0.8)
    bar.move_to(outer.get_top() + 0.29 * DOWN)
    dots = VGroup(*[
        Circle(radius=0.055).set_fill(c, 1).set_stroke(c, 0)
        for c in ("#FB7185", "#FBBF24", "#4ADE80")
    ]).arrange(RIGHT, buff=0.11).move_to(bar.get_left() + 0.42 * RIGHT)
    title_t = text(title, size=17, color=MUTED, weight=BOLD).move_to(bar)
    return VGroup(outer, bar, dots, title_t)


def indonesia_map(scale=1.0, base="#DBEAFE", selected=None):
    s = Polygon([-5.4, 0.9, 0], [-4.9, 1.55, 0], [-3.8, 0.65, 0], [-3.45, -0.2, 0], [-4.0, -0.55, 0], [-4.65, 0.15, 0])
    j = RoundedRectangle(width=3.65, height=0.32, corner_radius=0.12).rotate(-0.04).move_to([-2.0, -1.1, 0])
    k = Polygon([-1.7, 0.85, 0], [-0.4, 1.45, 0], [0.65, 0.8, 0], [0.45, -0.05, 0], [-0.65, -0.4, 0], [-1.5, 0.0, 0])
    su = Polygon([0.75, 0.55, 0], [1.25, 1.15, 0], [1.0, 0.2, 0], [1.7, 0.65, 0], [1.45, 0.1, 0], [1.8, -0.5, 0], [1.1, -0.2, 0], [0.75, -0.95, 0], [0.55, -0.25, 0])
    pa = Polygon([3.1, 0.55, 0], [4.35, 0.95, 0], [5.35, 0.5, 0], [5.15, -0.35, 0], [3.85, -0.55, 0], [3.2, -0.1, 0])
    bali = VGroup(*[Circle(radius=0.07).shift([x, -1.13, 0]) for x in np.linspace(0.15, 2.2, 7)])
    mal = VGroup(*[Circle(radius=r).shift([x, y, 0]) for x, y, r in [(2.2,0.65,0.08),(2.55,0.35,0.06),(2.8,0.85,0.07)]])
    shapes = VGroup(s, j, k, su, pa, bali, mal)
    for m in shapes:
        m.set_fill(base, opacity=1).set_stroke("#93C5FD", width=1)
    shapes.scale(scale)
    return shapes


def map_risk_dots(scale=1.0):
    specs = [
        (-4.15, 0.15, RED, 0.13), (-2.3, -1.02, ORANGE, 0.14), (-1.15, 0.25, AMBER, 0.12),
        (0.95, -0.1, RED, 0.14), (3.9, 0.15, AMBER, 0.12), (1.65, 0.35, ORANGE, 0.11),
    ]
    dots = VGroup()
    for x,y,c,r in specs:
        halo = Circle(radius=r*1.75).set_fill(c, 0.10).set_stroke(c, width=0)
        dot = Circle(radius=r).set_fill(c, 1).set_stroke(WHITE, width=1.5)
        dots.add(VGroup(halo, dot).move_to([x,y,0]))
    return dots.scale(scale)


def sparkline(values, width=3.4, height=1.2, color=BLUE, fill=False):
    vals = np.array(values, dtype=float)
    if np.ptp(vals) == 0:
        vals = vals * 0
    else:
        vals = (vals - vals.min()) / np.ptp(vals)
    xs = np.linspace(-width/2, width/2, len(vals))
    ys = -height/2 + vals * height
    pts = [np.array([x,y,0.0]) for x,y in zip(xs,ys)]
    lines = VGroup(*[Line(a,b).set_stroke(color,width=3.2) for a,b in zip(pts[:-1],pts[1:])])
    end = Circle(radius=0.07).set_fill(color,1).set_stroke(WHITE,width=1).move_to(pts[-1])
    return VGroup(lines,end)


def metric_card(kicker, value, foot, accent=BLUE, width=3.1):
    box = card(width, 1.45)
    stripe = RoundedRectangle(width=0.08, height=1.05, corner_radius=0.04).set_fill(accent,1).set_stroke(accent,0)
    stripe.move_to(box.get_left()+0.18*RIGHT)
    small = width < 1.5
    k = label(kicker.upper(), size=11 if small else 15, color=MUTED)
    v = text(value, size=20 if small else 32, color=INK, weight=BOLD)
    f = text(foot, size=11 if small else 15, color=MUTED)
    g = VGroup(k,v,f).arrange(DOWN, aligned_edge=LEFT, buff=0.06 if small else 0.08)
    g.move_to(box).shift((0.08 if small else 0.15)*RIGHT)
    return VGroup(box,stripe,g)


def button(s, width=1.9, primary=False):
    bg = INK if primary else WHITE
    fg = WHITE if primary else INK
    stroke = INK if primary else BORDER
    r = RoundedRectangle(width=width, height=0.58, corner_radius=0.16).set_fill(bg,1).set_stroke(stroke,width=1.2)
    t = text(s,size=17,color=fg,weight=BOLD).move_to(r)
    return VGroup(r,t)


def cursor():
    p = Polygon([0,0.34,0],[0,-0.33,0],[0.16,-0.14,0],[0.30,-0.34,0],[0.39,-0.27,0],[0.25,-0.08,0],[0.48,-0.04,0])
    p.set_fill(WHITE,1).set_stroke(INK,width=2)
    return p.scale(0.8)


def click_ring(point, color=BLUE):
    return Circle(radius=0.25).set_stroke(color,width=3,opacity=0.8).set_fill(color,0).move_to(point)


def scene_header(kicker, title, subtitle=None, accent=BLUE):
    k = label(kicker.upper(), size=17, color=accent)
    t = text(title, size=46, color=INK, weight=BOLD)
    items = [k,t]
    if subtitle:
        items.append(text(subtitle,size=22,color=MUTED))
    g = VGroup(*items).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
    return g


def divider(width=12.0):
    return Line(width/2*LEFT,width/2*RIGHT).set_stroke(BORDER,width=1)


def fade_out_group(scene, group, run_time=0.35):
    scene.play(*[FadeOut(m) for m in group], run_time=run_time)

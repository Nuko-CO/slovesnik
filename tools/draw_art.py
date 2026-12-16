"""Векторные иллюстрации к фразеологизмам (p_*) и речевым ситуациям (s_*): герой каждой сцены — Көпір.

Сцены описаны SVG-кодом, рендер — через Chrome (playwright). Результат: assets/art/<ключ>.jpg.
Запуск: python tools/draw_art.py [ключ ...]
"""
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "art"
W, H = 800, 600

INK = "#1E293B"
PRI = "#4F46E5"
EYE = "#A5F3FC"


# ---------- примитивы ----------

def bg(top, bottom, blobs="#FFFFFF", ground=None):
    g = (f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/>'
         f'<stop offset="1" stop-color="{bottom}"/></linearGradient></defs><rect width="{W}" height="{H}" fill="url(#sky)"/>'
         f'<g fill="{blobs}" opacity=".35"><circle cx="90" cy="120" r="90"/><circle cx="720" cy="90" r="70"/>'
         f'<circle cx="680" cy="420" r="120"/><circle cx="140" cy="470" r="110"/></g>')
    if ground:
        g += f'<path d="M0 470 Q200 440 400 462 T800 455 V600 H0Z" fill="{ground}"/>'
    return g


def shadow(x, y, w=70):
    return f'<ellipse cx="{x}" cy="{y}" rx="{w}" ry="10" fill="#0F172A" opacity=".10"/>'


def arm(sx, sy, angle, length=30, hand="#7C3AED", color="#C7D2FE"):
    a = math.radians(angle)
    ex, ey = sx + math.sin(a) * length, sy + math.cos(a) * length
    return (f'<line x1="{sx}" y1="{sy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{color}" stroke-width="7" stroke-linecap="round"/>'
            f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="6.5" fill="{hand}"/>'), (ex, ey)


FACES = {
    "happy": '<circle cx="48" cy="52" r="6" fill="{e}"/><circle cx="72" cy="52" r="6" fill="{e}"/>'
             '<path d="M50 61 Q60 68 70 61" stroke="{e}" stroke-width="3" fill="none" stroke-linecap="round"/>',
    "joy": '<path d="M42 54 Q48 46 54 54" stroke="{e}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
           '<path d="M66 54 Q72 46 78 54" stroke="{e}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
           '<path d="M49 60 Q60 70 71 60 Z" fill="{e}"/>',
    "sad": '<circle cx="48" cy="56" r="5" fill="{e}"/><circle cx="72" cy="56" r="5" fill="{e}"/>'
           '<path d="M41 48 L53 44 M79 48 L67 44" stroke="{e}" stroke-width="3" stroke-linecap="round"/>'
           '<path d="M51 66 Q60 60 69 66" stroke="{e}" stroke-width="3" fill="none" stroke-linecap="round"/>',
    "sleepy": '<path d="M42 54 Q48 58 54 54" stroke="{e}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
              '<path d="M66 54 Q72 58 78 54" stroke="{e}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
              '<ellipse cx="60" cy="64" rx="4" ry="3" fill="{e}"/>',
    "wow": '<circle cx="48" cy="52" r="7.5" fill="{e}"/><circle cx="72" cy="52" r="7.5" fill="{e}"/>'
           '<circle cx="48" cy="52" r="3" fill="#312E81"/><circle cx="72" cy="52" r="3" fill="#312E81"/>'
           '<ellipse cx="60" cy="64" rx="4.5" ry="4" fill="{e}"/>',
    "wink": '<path d="M42 53 Q48 47 54 53" stroke="{e}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
            '<circle cx="72" cy="52" r="6" fill="{e}"/>'
            '<path d="M50 61 Q60 68 70 61" stroke="{e}" stroke-width="3" fill="none" stroke-linecap="round"/>',
    "think": '<circle cx="48" cy="52" r="6" fill="{e}"/><circle cx="72" cy="52" r="6" fill="{e}"/>'
             '<circle cx="50" cy="49" r="2.6" fill="#312E81"/><circle cx="74" cy="49" r="2.6" fill="#312E81"/>'
             '<path d="M52 64 Q57 61 68 64" stroke="{e}" stroke-width="3" fill="none" stroke-linecap="round"/>',
    "bored": '<path d="M42 53 H54 M66 53 H78" stroke="{e}" stroke-width="3.5" stroke-linecap="round"/>'
             '<circle cx="48" cy="56" r="3" fill="{e}"/><circle cx="72" cy="56" r="3" fill="{e}"/>'
             '<path d="M52 64 H68" stroke="{e}" stroke-width="3" stroke-linecap="round"/>',
    "blank": '<circle cx="48" cy="53" r="6.5" fill="{e}"/><circle cx="72" cy="53" r="6.5" fill="{e}"/>'
             '<circle cx="46" cy="55" r="2" fill="#312E81"/><circle cx="70" cy="55" r="2" fill="#312E81"/>'
             '<ellipse cx="60" cy="65" rx="6" ry="2.5" fill="{e}"/>',
    "shh": '<circle cx="48" cy="52" r="6" fill="{e}"/><path d="M66 53 Q72 47 78 53" stroke="{e}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
           '<path d="M53 64 H67" stroke="{e}" stroke-width="3" stroke-linecap="round"/>',
}


def robot(x, y, s=1.0, face="happy", la=20, ra=-20, screen=PRI, hand="#7C3AED", body="#FFFFFF", flip=False,
          antenna=0, extra="", hold_l="", hold_r="", legs=True, run=False):
    """Көпір: (x, y) — середина между ступнями. la/ra — угол рук наружу (0 — вниз, 90 — в сторону, 180 — вверх),
    отрицательный la заводит левую руку за спину.
    hold_l/hold_r — SVG предмета, который рисуется в кисти (координаты относительно кисти)."""
    a = math.radians(antenna)
    tip = (60 + math.sin(a) * 14, 26 - math.cos(a) * 14)
    parts = []
    if legs:
        if run:
            parts.append('<path d="M50 108 L38 124 L28 122" stroke="#C7D2FE" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
                         '<path d="M70 108 L80 118 L92 128" stroke="#C7D2FE" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
        else:
            parts.append('<rect x="44" y="106" width="10" height="20" rx="5" fill="#C7D2FE"/><rect x="66" y="106" width="10" height="20" rx="5" fill="#C7D2FE"/>'
                         '<rect x="38" y="122" width="18" height="8" rx="4" fill="#6366F1"/><rect x="64" y="122" width="18" height="8" rx="4" fill="#6366F1"/>')
    parts.append(f'<line x1="60" y1="26" x2="{tip[0]:.1f}" y2="{tip[1]:.1f}" stroke="{PRI}" stroke-width="4" stroke-linecap="round"/>'
                 f'<circle cx="{tip[0]:.1f}" cy="{tip[1]:.1f}" r="6" fill="#F59E0B"/>')
    parts.append(f'<rect x="34" y="82" width="52" height="30" rx="14" fill="{body}" stroke="#C7D2FE" stroke-width="3"/>'
                 '<path d="M46 95 H74" stroke="#F59E0B" stroke-width="4" stroke-linecap="round"/>')
    l, (lx, ly) = arm(36, 90, -la, hand=hand)
    r, (rx, ry) = arm(84, 90, abs(ra), hand=hand)
    parts.append(l + r)
    parts.append(f'<rect x="22" y="26" width="76" height="56" rx="26" fill="{body}" stroke="#C7D2FE" stroke-width="3"/>'
                 f'<rect x="32" y="38" width="56" height="32" rx="16" fill="{screen}"/>'
                 '<rect x="14" y="46" width="10" height="18" rx="5" fill="#7C3AED"/><rect x="96" y="46" width="10" height="18" rx="5" fill="#7C3AED"/>')
    parts.append(FACES[face].format(e=EYE))
    parts.append(extra)
    if hold_l:
        parts.append(f'<g transform="translate({lx:.1f} {ly:.1f})">{hold_l}</g>')
    if hold_r:
        parts.append(f'<g transform="translate({rx:.1f} {ry:.1f})">{hold_r}</g>')
    sx = -s if flip else s
    tx = x + 60 * s if flip else x - 60 * s
    return f'<g transform="translate({tx:.1f} {y - 130 * s:.1f}) scale({sx} {s})">{"".join(parts)}</g>'


def cloud(x, y, s=1.0, fill="#FFFFFF", op=1):
    return (f'<g transform="translate({x} {y}) scale({s})" fill="{fill}" opacity="{op}"><circle cx="0" cy="0" r="30"/>'
            f'<circle cx="34" cy="-12" r="36"/><circle cx="70" cy="2" r="28"/><rect x="-10" y="0" width="90" height="28" rx="14"/></g>')


def star(x, y, r=12, fill="#FBBF24"):
    pts = []
    for i in range(10):
        rad = r if i % 2 == 0 else r * 0.45
        a = math.pi / 5 * i - math.pi / 2
        pts.append(f"{x + rad * math.cos(a):.1f},{y + rad * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}"/>'


def heart(x, y, s=1.0, fill="#F43F5E"):
    return (f'<path transform="translate({x} {y}) scale({s})" d="M0 8 C-14 -6 -26 8 0 28 C26 8 14 -6 0 8Z" fill="{fill}"/>')


def bubble(x, y, w, h, text="", fill="#FFFFFF", tail="left", size=30, color=INK):
    t = (f'<path d="M{x + 30} {y + h - 2} L{x + 14} {y + h + 22} L{x + 52} {y + h - 2}Z" fill="{fill}"/>' if tail == "left" else
         f'<path d="M{x + w - 30} {y + h - 2} L{x + w - 14} {y + h + 22} L{x + w - 52} {y + h - 2}Z" fill="{fill}"/>' if tail == "right" else "")
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{min(h / 2, 26)}" fill="{fill}"/>{t}'
            f'<text x="{x + w / 2}" y="{y + h / 2 + size * 0.36}" font-size="{size}" font-weight="800" text-anchor="middle" '
            f'fill="{color}" font-family="Inter, Arial">{text}</text>')


def lines(x1, y1, x2, y2, n=3, gap=14, color="#FFFFFF", w=5, op=.8):
    return "".join(f'<line x1="{x1}" y1="{y1 + i * gap}" x2="{x2}" y2="{y2 + i * gap}" stroke="{color}" stroke-width="{w}" '
                   f'stroke-linecap="round" opacity="{op}"/>' for i in range(n))


def book(x, y, w=60, h=44, color="#F59E0B", rot=0):
    return (f'<g transform="translate({x} {y}) rotate({rot})"><rect x="0" y="0" width="{w}" height="{h}" rx="5" fill="{color}"/>'
            f'<rect x="6" y="6" width="{w - 12}" height="{h - 12}" rx="3" fill="#FFFFFF" opacity=".55"/>'
            f'<line x1="{w / 2}" y1="2" x2="{w / 2}" y2="{h - 2}" stroke="#FFFFFF" stroke-width="3"/></g>')


def table(x, y, w=260, color="#B45309", top="#F59E0B"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="18" rx="6" fill="{top}"/>'
            f'<rect x="{x + 18}" y="{y + 18}" width="14" height="70" rx="4" fill="{color}"/>'
            f'<rect x="{x + w - 32}" y="{y + 18}" width="14" height="70" rx="4" fill="{color}"/>')


def board(x, y, w=300, h=170, text="", size=34):
    return (f'<rect x="{x - 10}" y="{y - 10}" width="{w + 20}" height="{h + 20}" rx="14" fill="#92400E"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#166534"/>'
            f'<text x="{x + w / 2}" y="{y + h / 2 + size * .35}" font-size="{size}" font-weight="700" fill="#F0FDF4" '
            f'text-anchor="middle" font-family="Inter, Arial">{text}</text>')


def window(x, y, w=150, h=130, sky="#BAE6FD"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#FFFFFF"/>'
            f'<rect x="{x + 8}" y="{y + 8}" width="{w - 16}" height="{h - 16}" rx="6" fill="{sky}"/>'
            f'<line x1="{x + w / 2}" y1="{y + 8}" x2="{x + w / 2}" y2="{y + h - 8}" stroke="#FFFFFF" stroke-width="6"/>'
            f'<line x1="{x + 8}" y1="{y + h / 2}" x2="{x + w - 8}" y2="{y + h / 2}" stroke="#FFFFFF" stroke-width="6"/>')


def box(x, y, w=70, h=56, color="#D97706"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{color}"/>'
            f'<rect x="{x}" y="{y + h / 2 - 5}" width="{w}" height="10" fill="#FDE68A" opacity=".8"/>')


def bag(color="#10B981", items=""):
    return (f'<g transform="translate(-22 -4)">{items}<path d="M4 10 H40 L36 50 H8Z" fill="{color}"/>'
            f'<path d="M14 10 Q22 -6 30 10" stroke="{color}" stroke-width="4" fill="none"/></g>')


def tree(x, y, s=1.0, leaf="#34D399"):
    return (f'<g transform="translate({x} {y}) scale({s})"><rect x="-8" y="-10" width="16" height="60" rx="4" fill="#92400E"/>'
            f'<circle cx="0" cy="-40" r="44" fill="{leaf}"/><circle cx="-30" cy="-16" r="28" fill="{leaf}"/>'
            f'<circle cx="30" cy="-16" r="28" fill="{leaf}"/></g>')


def house(x, y, w=150, color="#FDE68A", roof="#EF4444", label=""):
    h = w * .75
    return (f'<rect x="{x}" y="{y - h}" width="{w}" height="{h}" fill="{color}"/>'
            f'<path d="M{x - 16} {y - h + 4} L{x + w / 2} {y - h - w * .45} L{x + w + 16} {y - h + 4}Z" fill="{roof}"/>'
            f'<rect x="{x + w * .4}" y="{y - h * .5}" width="{w * .22}" height="{h * .5}" rx="4" fill="#92400E"/>'
            f'<rect x="{x + w * .1}" y="{y - h * .75}" width="{w * .22}" height="{w * .2}" rx="3" fill="#BAE6FD"/>'
            + (f'<text x="{x + w / 2}" y="{y - h - 4}" font-size="20" font-weight="800" fill="#fff" text-anchor="middle" '
               f'font-family="Inter, Arial">{label}</text>' if label else ""))


def kitten(x, y, s=1.0, color="#FB923C"):
    return (f'<g transform="translate({x} {y}) scale({s})"><ellipse cx="0" cy="0" rx="30" ry="22" fill="{color}"/>'
            f'<circle cx="-26" cy="-22" r="20" fill="{color}"/><path d="M-42 -34 L-40 -56 L-28 -40Z M-22 -40 L-10 -56 L-10 -34Z" fill="{color}"/>'
            f'<circle cx="-32" cy="-24" r="3" fill="{INK}"/><circle cx="-20" cy="-24" r="3" fill="{INK}"/>'
            f'<path d="M-29 -16 Q-26 -13 -23 -16" stroke="{INK}" stroke-width="2" fill="none"/>'
            f'<path d="M28 -6 Q52 -20 44 -42" stroke="{color}" stroke-width="8" fill="none" stroke-linecap="round"/></g>')


def rain(x0=0, x1=W, y0=0, y1=420, n=26, seed=3):
    import random
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        x, y = rnd.randint(x0, x1), rnd.randint(y0, y1)
        out.append(f'<line x1="{x}" y1="{y}" x2="{x - 6}" y2="{y + 18}" stroke="#60A5FA" stroke-width="4" stroke-linecap="round" opacity=".7"/>')
    return "".join(out)


def umbrella(color="#F43F5E"):
    return (f'<line x1="0" y1="0" x2="0" y2="-110" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M-90 -100 Q0 -190 90 -100 Q68 -116 45 -100 Q22 -116 0 -100 Q-22 -116 -45 -100 Q-68 -116 -90 -100Z" fill="{color}"/>')


def scarf(color="#F43F5E"):
    """Платок бабушки — накладывается на голову робота."""
    return (f'<path d="M18 52 Q16 14 60 12 Q104 14 102 52 Q96 30 60 28 Q24 30 18 52Z" fill="{color}"/>'
            f'<circle cx="60" cy="16" r="3" fill="#FDE68A"/><circle cx="44" cy="20" r="3" fill="#FDE68A"/><circle cx="76" cy="20" r="3" fill="#FDE68A"/>')


def glasses():
    return ('<circle cx="48" cy="53" r="10" fill="none" stroke="#F8FAFC" stroke-width="3"/>'
            '<circle cx="72" cy="53" r="10" fill="none" stroke="#F8FAFC" stroke-width="3"/><path d="M58 53 H62" stroke="#F8FAFC" stroke-width="3"/>')


def backpack(color="#F59E0B"):
    return f'<rect x="26" y="80" width="18" height="30" rx="6" fill="{color}"/>'


def bubble_q(x, y, s=1.0, color=PRI):
    return (f'<text x="{x}" y="{y}" font-size="{64 * s}" font-weight="900" fill="{color}" font-family="Inter, Arial">?</text>')


def text(x, y, t, size=28, color=INK, anchor="middle", weight=800):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}" '
            f'font-family="Inter, Arial">{t}</text>')


def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{body}</svg>'


# ---------- фразеологизмы ----------

def p_0():  # бить баклуши
    hammock = ('<line x1="170" y1="250" x2="230" y2="330" stroke="#92400E" stroke-width="6"/>'
               '<line x1="630" y1="250" x2="570" y2="330" stroke="#92400E" stroke-width="6"/>'
               '<path d="M220 320 Q400 430 580 320" stroke="#F43F5E" stroke-width="26" fill="none" stroke-linecap="round"/>')
    lazy = f'<g transform="rotate(-62 400 330)">{robot(400, 410, 1.15, "sleepy", la=70, ra=-170)}</g>'
    return svg(bg("#FEF3C7", "#FDE68A", ground="#A7F3D0") + tree(130, 300, 1.2) + tree(670, 300, 1.2)
               + hammock + lazy + text(520, 200, "Z", 54, PRI) + text(570, 150, "Z", 40, PRI) + text(605, 112, "z", 30, PRI)
               + book(240, 470, 70, 46, "#6366F1", -12) + book(510, 480, 70, 46, "#10B981", 10))


def p_1():  # засучив рукава
    leaves = "".join(f'<ellipse cx="{x}" cy="{y}" rx="16" ry="9" fill="{c}" transform="rotate({r} {x} {y})"/>'
                     for x, y, c, r in [(560, 470, "#F59E0B", 20), (590, 460, "#EF4444", -30), (620, 472, "#F97316", 10),
                                        (575, 448, "#FBBF24", 40), (605, 445, "#F59E0B", -10), (640, 458, "#EF4444", 25)])
    rake = '<line x1="0" y1="0" x2="80" y2="120" stroke="#92400E" stroke-width="7" stroke-linecap="round"/><path d="M60 120 H110" stroke="#64748B" stroke-width="8" stroke-linecap="round"/>'
    sleeves = '<rect x="24" y="84" width="14" height="10" rx="4" fill="#F43F5E"/><rect x="82" y="84" width="14" height="10" rx="4" fill="#F43F5E"/>'
    return svg(bg("#DBEAFE", "#E0F2FE", ground="#86EFAC") + tree(140, 330, 1.1, "#F59E0B") + leaves
               + robot(400, 470, 1.6, "joy", la=35, ra=60, hold_r=rake, extra=sleeves)
               + '<path d="M300 210 q-6 12 0 18 q6 -6 0 -18Z M520 190 q-6 12 0 18 q6 -6 0 -18Z" fill="#38BDF8"/>'
               + bubble(560, 90, 190, 70, "За дело!", "#FFFFFF", "left", 28))


def p_2():  # спустя рукава
    dust = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#A8A29E" opacity=".55"/>'
                   for x, y, r in [(540, 300, 10), (580, 320, 14), (620, 295, 9), (560, 350, 8), (650, 340, 12), (600, 360, 7)])
    duster = '<line x1="0" y1="0" x2="34" y2="-40" stroke="#92400E" stroke-width="6"/><circle cx="40" cy="-50" r="16" fill="#FDE68A"/>'
    long_sleeves = '<path d="M30 88 L18 124 L34 126Z M90 88 L102 124 L86 126Z" fill="#94A3B8"/>'
    return svg(bg("#F1F5F9", "#E2E8F0", ground="#CBD5E1") + table(470, 370, 260, "#78716C", "#A8A29E") + dust
               + '<rect x="560" y="140" width="110" height="80" rx="6" fill="#FFFFFF" transform="rotate(14 615 180)" stroke="#A8A29E" stroke-width="6"/>'
               + robot(300, 480, 1.5, "bored", la=10, ra=40, hold_r=duster, extra=long_sleeves)
               + bubble(110, 110, 210, 70, "И так сойдёт", "#FFFFFF", "right", 24))


def p_3():  # вешать нос
    return svg(bg("#CBD5E1", "#E2E8F0", ground="#94A3B8") + cloud(330, 120, 1.4, "#64748B") + rain(300, 520, 170, 330, 12)
               + shadow(400, 485, 80)
               + f'<g transform="rotate(10 400 480)">{robot(400, 480, 1.6, "sad", la=8, ra=-8, antenna=60)}</g>'
               + '<circle cx="610" cy="455" r="34" fill="#FFFFFF" stroke="#334155" stroke-width="4"/>'
               + '<path d="M590 440 L610 455 L630 440 M610 455 V488" stroke="#334155" stroke-width="4" fill="none"/>')


def p_4():  # держать язык за зубами
    gift = ('<rect x="560" y="360" width="120" height="100" rx="8" fill="#F43F5E"/><rect x="608" y="360" width="24" height="100" fill="#FDE68A"/>'
            '<rect x="550" y="340" width="140" height="30" rx="6" fill="#E11D48"/><rect x="608" y="340" width="24" height="30" fill="#FDE68A"/>'
            '<path d="M620 340 Q590 300 600 330 M620 340 Q650 300 640 330" stroke="#FDE68A" stroke-width="8" fill="none"/>')
    finger = '<rect x="-5" y="-40" width="10" height="34" rx="5" fill="#7C3AED"/>'
    return svg(bg("#FCE7F3", "#FDF2F8", ground="#FBCFE8") + gift
               + robot(360, 480, 1.7, "shh", la=20, ra=-150, hold_r=finger)
               + bubble(110, 100, 150, 76, "Тсс!", "#FFFFFF", "right", 36, PRI) + text(620, 300, "секрет", 26, "#BE185D"))


def p_5():  # водить за нос
    ball = '<circle cx="12" cy="0" r="18" fill="#F59E0B"/><path d="M-4 -6 Q12 4 28 -6" stroke="#FFFFFF" stroke-width="3" fill="none"/>'
    arrow = '<path d="M700 200 l-40 -24 v14 h-60 v20 h60 v14Z" fill="#F43F5E"/>'
    return svg(bg("#E0E7FF", "#EEF2FF", ground="#C7D2FE") + arrow
               + robot(300, 470, 1.4, "wink", la=-10, ra=-110, hold_l=ball)
               + robot(560, 470, 1.2, "blank", la=10, ra=-10, screen="#0EA5E9", flip=True)
               + bubble_q(600, 260, 1.0, "#0EA5E9") + bubble_q(640, 230, .7, "#0EA5E9")
               + bubble(70, 100, 230, 70, "Мяч там!", "#FFFFFF", "right", 28))


def p_6():  # как две капли воды
    drop = lambda x, y: (f'<path transform="translate({x} {y})" d="M0 -40 Q30 0 22 20 A24 24 0 0 1 -22 20 Q-30 0 0 -40Z" fill="#38BDF8"/>'
                         f'<circle cx="{x - 8}" cy="{y + 10}" r="6" fill="#E0F2FE"/>')
    return svg(bg("#E0F2FE", "#F0F9FF", ground="#BAE6FD") + drop(360, 120) + drop(440, 120)
               + text(400, 128, "=", 40, PRI) + robot(290, 480, 1.4, "happy", la=20, ra=-60) + robot(510, 480, 1.4, "happy", la=60, ra=-20))


def p_7():  # зарубить на носу
    note = ('<rect x="-50" y="-70" width="70" height="86" rx="6" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="3"/>'
            '<path d="M-40 -50 H10 M-40 -36 H10 M-40 -22 H0" stroke="#94A3B8" stroke-width="4"/>')
    pencil = '<rect x="-4" y="-50" width="10" height="50" rx="2" fill="#F59E0B" transform="rotate(30)"/>'
    bulb = ('<circle cx="610" cy="160" r="40" fill="#FDE047"/><rect x="595" y="196" width="30" height="24" rx="4" fill="#94A3B8"/>'
            '<path d="M560 110 l-18 -18 M660 110 l18 -18 M610 100 v-26" stroke="#FACC15" stroke-width="6" stroke-linecap="round"/>')
    return svg(bg("#FEF9C3", "#FEFCE8", ground="#FDE68A") + bulb
               + robot(380, 480, 1.6, "think", la=40, ra=-50, hold_l=note, hold_r=pencil)
               + bubble(80, 100, 260, 70, "Запомню навсегда!", "#FFFFFF", "right", 22))


def p_8():  # сломя голову
    return svg(bg("#DCFCE7", "#F0FDF4", ground="#86EFAC")
               + lines(110, 260, 230, 260, 4, 34, "#FFFFFF", 7, .9)
               + f'<g transform="rotate(14 420 470)">{robot(420, 470, 1.6, "wow", la=-60, ra=120, run=True, extra=backpack())}</g>'
               + '<circle cx="660" cy="440" r="12" fill="#A3A3A3"/><circle cx="700" cy="450" r="8" fill="#A3A3A3"/>'
               + text(620, 180, "!", 70, "#F43F5E"))


def p_9():  # на седьмом небе
    stars = "".join(star(x, y, 16) for x, y in [(130, 110), (240, 70), (370, 50), (500, 70), (620, 100), (700, 170), (90, 210)])
    return svg(bg("#C7D2FE", "#E0E7FF") + stars + text(400, 145, "7", 56, "#4338CA")
               + cloud(230, 430, 2.4) + robot(400, 440, 1.5, "joy", la=150, ra=-150)
               + heart(250, 250, 1.2) + heart(560, 230, 1.0, "#EC4899"))


def p_10():  # рукой подать
    return svg(bg("#E0F2FE", "#F0F9FF", ground="#BBF7D0") + house(120, 440, 160, "#FDE68A", "#EF4444")
               + house(500, 440, 200, "#C7D2FE", "#4F46E5", "ШКОЛА")
               + robot(380, 470, 1.25, "happy", la=20, ra=-95)
               + '<path d="M300 520 Q390 500 470 520" stroke="#F59E0B" stroke-width="5" stroke-dasharray="10 8" fill="none"/>'
               + text(390, 560, "2 шага", 26, "#B45309"))


def p_11():  # яблоку негде упасть
    crowd = ""
    for row, (y, s) in enumerate([(380, .55), (450, .6), (525, .65)]):
        for i in range(8):
            x = 70 + i * 95 + (row % 2) * 40
            crowd += robot(x, y, s, "happy", la=10, ra=-10, screen=["#4F46E5", "#0EA5E9", "#10B981", "#F43F5E"][(i + row) % 4], legs=False)
    apple = ('<circle cx="400" cy="120" r="34" fill="#EF4444"/><path d="M400 88 q4 -16 14 -20" stroke="#92400E" stroke-width="5" fill="none"/>'
             '<ellipse cx="420" cy="80" rx="12" ry="6" fill="#22C55E"/>')
    return svg(bg("#FFE4E6", "#FFF1F2") + '<rect x="0" y="0" width="800" height="60" fill="#F43F5E"/>'
               + "".join(f'<rect x="{x}" y="60" width="40" height="40" fill="#FDA4AF"/>' for x in range(0, 800, 80))
               + apple + bubble_q(450, 130, .8, "#E11D48") + crowd)


def p_12():  # ломать голову
    piece = lambda x, y, c, r: (f'<g transform="translate({x} {y}) rotate({r})"><rect x="-26" y="-26" width="52" height="52" rx="6" fill="{c}"/>'
                                f'<circle cx="0" cy="-26" r="11" fill="{c}"/><circle cx="26" cy="0" r="11" fill="{c}"/></g>')
    return svg(bg("#EDE9FE", "#F5F3FF", ground="#DDD6FE") + table(470, 400, 260, "#7C3AED", "#A78BFA")
               + piece(540, 380, "#22C55E", 10) + piece(630, 375, "#F59E0B", -20) + piece(600, 330, "#38BDF8", 35)
               + robot(330, 480, 1.6, "think", la=15, ra=-165)
               + bubble_q(170, 170, 1.2) + bubble_q(470, 140, .9, "#7C3AED") + bubble_q(230, 110, .7, "#A78BFA"))


def p_13():  # палец о палец не ударить
    carry = '<g transform="translate(-40 -30)"><rect x="0" y="0" width="80" height="56" rx="6" fill="#D97706"/><rect x="0" y="22" width="80" height="10" fill="#FDE68A"/></g>'
    return svg(bg("#FFEDD5", "#FFF7ED", ground="#FED7AA")
               + robot(160, 480, 1.1, "happy", la=150, ra=-150, screen="#10B981", extra='', hold_l="", hold_r="")
               + carry.replace('translate(-40 -30)', 'translate(120 270)')
               + robot(340, 480, 1.1, "happy", la=150, ra=-150, screen="#0EA5E9") + carry.replace('translate(-40 -30)', 'translate(300 270)')
               + '<rect x="560" y="150" width="200" height="330" fill="#FED7AA"/>'
               + f'<g transform="rotate(-6 620 480)">{robot(620, 480, 1.3, "bored", la=-40, ra=40)}</g>'
               + bubble(520, 90, 220, 66, "Мне лень…", "#FFFFFF", "left", 26))


def p_14():  # с гулькин нос
    jug = ('<path d="M470 210 H630 L650 470 H450Z" fill="#E0F2FE" stroke="#7DD3FC" stroke-width="6"/>'
           '<path d="M630 250 Q700 260 680 330 Q670 360 640 360" stroke="#7DD3FC" stroke-width="10" fill="none"/>'
           '<ellipse cx="550" cy="462" rx="22" ry="6" fill="#F97316"/>')
    pigeon = ('<g transform="translate(680 150)"><ellipse cx="0" cy="0" rx="40" ry="28" fill="#94A3B8"/><circle cx="-34" cy="-20" r="18" fill="#94A3B8"/>'
              '<circle cx="-38" cy="-24" r="3.5" fill="#1E293B"/><path d="M-52 -20 l-6 3 l6 2Z" fill="#F59E0B"/>'
              '<path d="M10 -10 Q40 -40 50 -6Z" fill="#64748B"/></g>')
    return svg(bg("#FEF3C7", "#FFFBEB", ground="#FDE68A") + jug + pigeon
               + robot(300, 480, 1.5, "sad", la=20, ra=-70) + bubble(80, 100, 220, 66, "Так мало?", "#FFFFFF", "right", 28))


def p_15():  # как рыба в воде
    water = '<path d="M0 330 Q100 310 200 330 T400 330 T600 330 T800 330 V600 H0Z" fill="#38BDF8"/>'
    fish = lambda x, y, c, f=1: (f'<g transform="translate({x} {y}) scale({f} 1)"><ellipse cx="0" cy="0" rx="34" ry="18" fill="{c}"/>'
                                 f'<path d="M30 0 L56 -18 L56 18Z" fill="{c}"/><circle cx="-16" cy="-4" r="4" fill="#1E293B"/></g>')
    return svg(bg("#E0F2FE", "#F0F9FF") + water
               + robot(400, 450, 1.5, "joy", la=110, ra=-110)
               + '<path d="M0 360 Q100 340 200 360 T400 360 T600 360 T800 360 V600 H0Z" fill="#0EA5E9" opacity=".75"/>'
               + fish(160, 470, "#F59E0B") + fish(640, 450, "#F43F5E", -1) + fish(560, 540, "#22C55E")
               + '<circle cx="250" cy="420" r="8" fill="#E0F2FE"/><circle cx="270" cy="395" r="5" fill="#E0F2FE"/>')


def p_16():  # мастер на все руки
    hammer = '<rect x="-4" y="-56" width="8" height="56" rx="3" fill="#92400E"/><rect x="-20" y="-70" width="40" height="18" rx="4" fill="#64748B"/>'
    wrench = '<rect x="-4" y="-56" width="8" height="52" rx="3" fill="#94A3B8"/><circle cx="0" cy="-60" r="14" fill="#94A3B8"/><rect x="-5" y="-78" width="10" height="16" fill="#FFF7ED"/>'
    tools = (f'<g transform="translate(130 170) rotate(-20)">{hammer}</g>'
             '<g transform="translate(660 160) rotate(25)"><rect x="-6" y="-30" width="12" height="60" rx="4" fill="#F59E0B"/><path d="M-10 -30 h20 l-4 -40 h-12Z" fill="#7C3AED"/></g>'
             '<g transform="translate(150 390)"><rect x="0" y="0" width="90" height="18" rx="3" fill="#CBD5E1"/><path d="M0 18 l8 10 l8 -10 l8 10 l8 -10 l8 10 l8 -10 l8 10 l8 -10 l8 10 l8 -10" stroke="#94A3B8" stroke-width="3" fill="none"/><rect x="88" y="-6" width="30" height="30" rx="6" fill="#B45309"/></g>'
             '<g transform="translate(610 360)"><circle cx="0" cy="0" r="46" fill="none" stroke="#334155" stroke-width="8"/><circle cx="0" cy="0" r="6" fill="#334155"/>'
             '<path d="M0 -46 V46 M-46 0 H46 M-32 -32 L32 32 M32 -32 L-32 32" stroke="#64748B" stroke-width="3"/></g>')
    return svg(bg("#FFEDD5", "#FFF7ED", ground="#FED7AA") + tools
               + robot(390, 480, 1.6, "joy", la=110, ra=-110, hold_l=wrench, hold_r=hammer)
               + star(250, 110, 14) + star(560, 90, 18))


def p_17():  # ни свет ни заря
    stars = "".join(star(x, y, 7, "#FDE68A") for x, y in [(90, 80), (200, 140), (330, 60), (520, 120), (690, 70), (740, 190)])
    clock = ('<g transform="translate(640 330)"><circle cx="0" cy="0" r="56" fill="#FFFFFF" stroke="#F59E0B" stroke-width="8"/>'
             '<path d="M0 0 V-38 M0 0 L28 16" stroke="#1E293B" stroke-width="6" stroke-linecap="round"/><circle cx="0" cy="0" r="5" fill="#1E293B"/>'
             '<path d="M-44 -50 l-14 -14 M44 -50 l14 -14" stroke="#F59E0B" stroke-width="8" stroke-linecap="round"/></g>')
    return svg(bg("#1E1B4B", "#F97316", blobs="#1E1B4B") + stars
               + '<circle cx="170" cy="150" r="46" fill="#FDE68A"/><circle cx="192" cy="136" r="44" fill="#312E81"/>'
               + '<path d="M0 470 Q200 440 400 462 T800 455 V600 H0Z" fill="#312E81"/>'
               + clock
               + robot(360, 500, 1.5, "sleepy", la=30, ra=-30, extra=backpack())
               + text(200, 330, "5:00", 40, "#FDE68A") + text(470, 260, "ааах…", 30, "#E0E7FF", weight=700))


def p_18():  # хлопать ушами
    ears = ('<ellipse cx="8" cy="54" rx="10" ry="22" fill="#7C3AED" transform="rotate(-25 8 54)"/>'
            '<ellipse cx="112" cy="54" rx="10" ry="22" fill="#7C3AED" transform="rotate(25 112 54)"/>')
    bird = lambda x, y: f'<path d="M{x} {y} q12 -14 24 0 q12 -14 24 0" stroke="#334155" stroke-width="4" fill="none"/>'
    return svg(bg("#ECFCCB", "#F7FEE7", ground="#D9F99D") + board(70, 90, 300, 170, "2 + 2 = ?", 40)
               + window(520, 90, 200, 170) + bird(560, 150) + bird(630, 180)
               + robot(450, 490, 1.6, "blank", la=10, ra=-10, extra=ears)
               + lines(372, 330, 392, 316, 1, 0, "#7C3AED", 5) + lines(528, 316, 548, 330, 1, 0, "#7C3AED", 5))


def p_19():  # вставлять палки в колёса
    wheel = lambda x: (f'<circle cx="{x}" cy="430" r="58" fill="none" stroke="#1E293B" stroke-width="10"/>'
                       f'<path d="M{x} 372 V488 M{x - 58} 430 H{x + 58}" stroke="#94A3B8" stroke-width="3"/>')
    bike = (wheel(260) + wheel(470) + '<path d="M260 430 L340 340 L470 430 M340 340 L440 340 L470 430 M330 320 H360" stroke="#4F46E5" stroke-width="10" fill="none" stroke-linejoin="round"/>')
    stick = '<line x1="440" y1="330" x2="510" y2="520" stroke="#92400E" stroke-width="12" stroke-linecap="round"/>'
    return svg(bg("#FEE2E2", "#FEF2F2", ground="#FECACA") + bike
               + f'<g transform="rotate(-14 360 330)">{robot(360, 345, 1.05, "wow", la=60, ra=-80, legs=False)}</g>'
               + stick + robot(640, 480, 1.3, "wink", la=10, ra=-60, screen="#E11D48") + text(380, 160, "Стоп!", 34, "#E11D48"))


def p_20():  # душа в душу
    cup = '<path d="M-18 -10 h36 l-4 34 h-28Z" fill="#FFFFFF" stroke="#F59E0B" stroke-width="3"/><path d="M-6 -20 q6 -10 0 -18" stroke="#CBD5E1" stroke-width="3" fill="none"/>'
    bench = '<rect x="150" y="400" width="500" height="22" rx="8" fill="#B45309"/><rect x="180" y="420" width="16" height="60" fill="#92400E"/><rect x="604" y="420" width="16" height="60" fill="#92400E"/>'
    return svg(bg("#FFE4E6", "#FFF1F2", ground="#FECDD3") + bench
               + robot(310, 470, 1.4, "joy", la=20, ra=-70, hold_r=cup)
               + robot(490, 470, 1.4, "joy", la=70, ra=-20, screen="#EC4899", hold_l=cup)
               + heart(400, 120, 2.2) + heart(330, 200, .9, "#FB7185") + heart(470, 190, .8, "#FB7185"))


def p_21():  # бить ключом
    jets = "".join(f'<path d="M400 420 Q{400 + dx} {200 + abs(dx) // 2} {400 + dx * 2} 420" stroke="#38BDF8" stroke-width="10" fill="none" opacity=".85"/>'
                   for dx in (-140, -80, -30, 30, 80, 140))
    drops = "".join(f'<circle cx="{x}" cy="{y}" r="9" fill="#7DD3FC"/>' for x, y in [(250, 250), (560, 240), (330, 180), (470, 170), (400, 130)])
    return svg(bg("#E0F2FE", "#F0F9FF", ground="#A7F3D0")
               + '<ellipse cx="400" cy="440" rx="180" ry="36" fill="#0EA5E9"/>' + jets + drops
               + '<rect x="380" y="300" width="40" height="140" rx="10" fill="#38BDF8"/>'
               + robot(150, 500, 1.15, "joy", la=150, ra=-150) + robot(650, 500, 1.15, "joy", la=150, ra=-150, screen="#10B981")
               + star(130, 110, 16) + star(680, 120, 18) + star(560, 80, 10))


# ---------- речевые ситуации ----------

def s_0():  # котёнок на улице
    return svg(bg("#CBD5E1", "#E2E8F0", ground="#94A3B8") + rain(0, 800, 0, 440, 36)
               + '<path d="M80 470 Q200 455 300 470" stroke="#60A5FA" stroke-width="16" opacity=".5" fill="none"/>'
               + robot(330, 480, 1.5, "happy", la=20, ra=-100, hold_r=umbrella())
               + shadow(530, 478, 46) + kitten(540, 455, 1.15) + heart(600, 330, .9))


def s_1():  # новый одноклассник
    desks = table(60, 400, 170, "#64748B", "#94A3B8") + table(590, 400, 170, "#64748B", "#94A3B8")
    return svg(bg("#E0E7FF", "#EEF2FF", ground="#C7D2FE") + board(250, 70, 300, 120, "Сәлем! Привет!", 30) + desks
               + robot(300, 490, 1.35, "joy", la=10, ra=-80)
               + robot(510, 490, 1.2, "shh", la=10, ra=-10, screen="#0EA5E9", flip=True, extra=backpack("#22C55E"))
               + bubble(80, 230, 240, 66, "Давай дружить!", "#FFFFFF", "right", 24))


def s_2():  # день рождения друга
    cake = ('<rect x="320" y="340" width="160" height="80" rx="12" fill="#F9A8D4"/><rect x="310" y="410" width="180" height="20" rx="8" fill="#F472B6"/>'
            '<path d="M320 360 Q340 378 360 360 T400 360 T440 360 T480 360" stroke="#FFFFFF" stroke-width="8" fill="none"/>'
            + "".join(f'<rect x="{x}" y="300" width="10" height="40" rx="3" fill="#60A5FA"/><path d="M{x + 5} 282 q8 10 0 18 q-8 -8 0 -18Z" fill="#F59E0B"/>' for x in (350, 395, 440)))
    balloon = lambda x, y, c: (f'<ellipse cx="{x}" cy="{y}" rx="34" ry="42" fill="{c}"/><path d="M{x} {y + 42} q-8 40 6 80" stroke="#64748B" stroke-width="2" fill="none"/>')
    gift = '<g transform="translate(-30 -30)"><rect x="0" y="10" width="60" height="50" rx="6" fill="#22C55E"/><rect x="24" y="10" width="12" height="50" fill="#FDE68A"/><rect x="-4" y="0" width="68" height="16" rx="4" fill="#16A34A"/></g>'
    return svg(bg("#FCE7F3", "#FDF2F8", ground="#FBCFE8") + balloon(110, 140, "#F43F5E") + balloon(690, 130, "#38BDF8") + balloon(620, 190, "#FBBF24")
               + table(290, 430, 220, "#B45309", "#F59E0B") + cake
               + robot(170, 490, 1.25, "joy", la=20, ra=-100, hold_r=gift) + robot(630, 490, 1.25, "joy", la=150, ra=-150, screen="#EC4899"))


def s_3():  # в магазине
    shelf = lambda y: f'<rect x="450" y="{y}" width="320" height="12" rx="4" fill="#94A3B8"/>'
    goods = "".join(f'<rect x="{x}" y="{y - h}" width="34" height="{h}" rx="5" fill="{c}"/>' for x, y, h, c in
                    [(470, 200, 60, "#F43F5E"), (515, 200, 48, "#22C55E"), (560, 200, 66, "#F59E0B"), (610, 200, 50, "#38BDF8"), (660, 200, 60, "#A78BFA"), (710, 200, 44, "#F43F5E"),
                     (470, 330, 50, "#FDE68A"), (520, 330, 64, "#FFFFFF"), (570, 330, 54, "#FB923C"), (620, 330, 60, "#34D399"), (670, 330, 46, "#60A5FA"), (715, 330, 58, "#FBBF24")])
    basket = ('<g transform="translate(-40 -10)"><rect x="12" y="-30" width="22" height="42" rx="4" fill="#FFFFFF" stroke="#38BDF8" stroke-width="3"/>'
              '<text x="23" y="-4" font-size="12" font-weight="800" fill="#0284C7" text-anchor="middle" font-family="Inter">молоко</text>'
              '<ellipse cx="56" cy="-10" rx="26" ry="16" fill="#D97706"/><path d="M40 -16 l8 8 M52 -20 l8 8 M64 -18 l6 6" stroke="#FDE68A" stroke-width="3"/>'
              '<path d="M0 0 H90 L80 50 H10Z" fill="#EF4444"/><path d="M14 0 Q45 -40 76 0" stroke="#B91C1C" stroke-width="5" fill="none"/></g>')
    return svg(bg("#F1F5F9", "#F8FAFC", ground="#E2E8F0") + '<rect x="440" y="60" width="340" height="420" rx="10" fill="#E2E8F0"/>'
               + shelf(200) + shelf(330) + shelf(460) + goods
               + robot(260, 490, 1.55, "happy", la=20, ra=-40, hold_r=basket) + text(230, 120, "Хлеб и молоко", 30, PRI))


def s_4():  # поход в горы
    mountains = ('<path d="M-40 470 L200 150 L440 470Z" fill="#818CF8"/><path d="M200 150 L250 216 L220 206 L200 230 L176 206 L150 216Z" fill="#FFFFFF"/>'
                 '<path d="M300 470 L560 110 L840 470Z" fill="#6366F1"/><path d="M560 110 L612 182 L584 170 L560 196 L536 170 L508 182Z" fill="#FFFFFF"/>')
    stick = '<line x1="0" y1="-20" x2="10" y2="70" stroke="#92400E" stroke-width="5" stroke-linecap="round"/>'
    flag = '<line x1="0" y1="0" x2="0" y2="-90" stroke="#1E293B" stroke-width="5"/><path d="M0 -90 L50 -76 L0 -62Z" fill="#F43F5E"/>'
    return svg(bg("#BAE6FD", "#E0F2FE") + '<circle cx="680" cy="90" r="44" fill="#FDE047"/>' + mountains
               + '<path d="M0 470 Q200 440 400 462 T800 455 V600 H0Z" fill="#4ADE80"/>' + tree(90, 460, .7, "#16A34A") + tree(740, 470, .8, "#16A34A")
               + robot(300, 520, 1.2, "joy", la=20, ra=-40, hold_r=stick, extra=backpack("#F59E0B"))
               + robot(480, 520, 1.2, "happy", la=150, ra=-30, hold_l=flag, screen="#10B981", extra=backpack("#F43F5E")))


def s_5():  # потерянная вещь
    case = ('<g transform="translate(-10 -60)"><rect x="0" y="0" width="90" height="34" rx="14" fill="#F43F5E"/>'
            '<path d="M8 17 H82" stroke="#FDE68A" stroke-width="4" stroke-dasharray="6 5"/><circle cx="84" cy="17" r="5" fill="#FDE68A"/></g>')
    doors = "".join(f'<rect x="{x}" y="160" width="90" height="300" rx="6" fill="#C4B5FD"/><circle cx="{x + 74}" cy="320" r="6" fill="#7C3AED"/>' for x in (60, 650))
    return svg(bg("#F5F3FF", "#EDE9FE", ground="#DDD6FE") + doors
               + '<rect x="220" y="160" width="360" height="90" rx="10" fill="#FFFFFF" opacity=".6"/>' + text(400, 218, "Чей пенал?", 36, "#6D28D9")
               + robot(400, 500, 1.6, "think", la=20, ra=-150, hold_r=case)
               + bubble_q(200, 330, .9, "#7C3AED"))


def s_6():  # помощь бабушке
    cane = '<line x1="0" y1="0" x2="6" y2="70" stroke="#92400E" stroke-width="6" stroke-linecap="round"/><path d="M0 0 q-14 -10 -18 6" stroke="#92400E" stroke-width="6" fill="none"/>'
    groceries = bag("#22C55E", '<circle cx="14" cy="6" r="10" fill="#EF4444"/><rect x="22" y="-14" width="12" height="26" rx="3" fill="#FFFFFF"/>')
    return svg(bg("#FEF3C7", "#FFFBEB", ground="#BBF7D0") + house(560, 450, 170, "#FED7AA", "#B45309") + tree(110, 450, .9)
               + robot(260, 500, 1.4, "joy", la=10, ra=-10, hold_l=groceries, hold_r=bag("#38BDF8"))
               + robot(450, 500, 1.3, "happy", la=10, ra=-30, screen="#B45309", body="#FFF7ED", hold_r=cane, extra=scarf() + glasses())
               + heart(360, 200, 1.1) + bubble(470, 100, 190, 66, "Рахмет!", "#FFFFFF", "left", 28))


def s_7():  # праздник Наурыз
    yurt = ('<path d="M520 450 V330 Q620 230 720 330 V450Z" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="4"/>'
            '<path d="M520 330 Q620 230 720 330" stroke="#DC2626" stroke-width="12" fill="none"/>'
            '<path d="M520 360 H720" stroke="#DC2626" stroke-width="6" stroke-dasharray="14 10"/><rect x="595" y="380" width="50" height="70" rx="6" fill="#B45309"/>')
    tray = ('<ellipse cx="300" cy="420" rx="170" ry="30" fill="#DC2626"/><ellipse cx="300" cy="414" rx="150" ry="22" fill="#FCD34D"/>'
            + "".join(f'<circle cx="{x}" cy="{y}" r="13" fill="#D97706"/>' for x, y in [(210, 404), (236, 412), (222, 396), (380, 404), (360, 412), (370, 396)])
            + '<path d="M260 370 H340 L330 410 H270Z" fill="#FFFFFF" stroke="#0EA5E9" stroke-width="4"/><path d="M290 360 q6 -12 0 -22 M310 360 q6 -12 0 -22" stroke="#CBD5E1" stroke-width="4" fill="none"/>')
    return svg(bg("#FEF9C3", "#ECFCCB", ground="#86EFAC") + '<circle cx="130" cy="110" r="56" fill="#FDE047"/>'
               + "".join(f'<path d="M{130 + 80 * math.cos(a):.0f} {110 + 80 * math.sin(a):.0f} L{130 + 100 * math.cos(a):.0f} {110 + 100 * math.sin(a):.0f}" stroke="#FACC15" stroke-width="7" stroke-linecap="round"/>'
                         for a in [i * math.pi / 4 for i in range(8)])
               + yurt + tray + robot(420, 540, 1.1, "joy", la=150, ra=-150, screen="#DC2626")
               + text(330, 110, "Наурыз мейрамы!", 40, "#B45309"))


def s_8():  # трудная задача
    return svg(bg("#E0F2FE", "#F0F9FF", ground="#BAE6FD") + board(420, 70, 320, 180, "48 : 6 = ?", 44)
               + table(120, 400, 300, "#475569", "#64748B") + book(170, 368, 80, 30, "#F59E0B") + book(300, 370, 70, 28, "#22C55E", -6)
               + robot(270, 400, 1.3, "think", la=10, ra=-160, legs=False)
               + bubble(560, 330, 200, 66, "Подумаю…", "#FFFFFF", "left", 28) + bubble_q(130, 180, .9))


def s_9():  # в библиотеке
    shelves = ""
    for row, y in enumerate((170, 290, 410)):
        shelves += f'<rect x="420" y="{y}" width="340" height="12" rx="3" fill="#92400E"/>'
        x = 430
        for i in range(10):
            w, h = 22 + (i * 7 + row * 5) % 12, 70 + (i * 13 + row * 9) % 30
            c = ["#F43F5E", "#38BDF8", "#22C55E", "#F59E0B", "#A78BFA", "#FB923C"][(i + row) % 6]
            shelves += f'<rect x="{x}" y="{y - h}" width="{w}" height="{h}" rx="3" fill="{c}"/>'
            x += w + 6
    open_book = ('<g transform="translate(-36 -50)"><path d="M0 0 Q20 -8 36 4 V50 Q20 40 0 46Z" fill="#FFFFFF" stroke="#4F46E5" stroke-width="3"/>'
                 '<path d="M72 0 Q52 -8 36 4 V50 Q52 40 72 46Z" fill="#FFFFFF" stroke="#4F46E5" stroke-width="3"/></g>')
    return svg(bg("#FEF3C7", "#FFFBEB", ground="#FDE68A") + '<rect x="410" y="50" width="360" height="430" rx="10" fill="#B45309"/>'
               + '<rect x="420" y="60" width="340" height="410" fill="#FEF3C7"/>' + shelves
               + robot(250, 490, 1.6, "happy", la=20, ra=-120, hold_r=open_book) + text(220, 110, "Тише, читаем", 30, "#B45309"))


SCENES = {k: v for k, v in globals().items() if k[:2] in ("p_", "s_") and callable(v)}


def render(keys):
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1.25)
        for key in keys:
            page.set_content('<html><head><link href="https://fonts.googleapis.com/css2?family=Inter:wght@700;800;900&display=swap" '
                             f'rel="stylesheet"></head><body style="margin:0">{SCENES[key]()}</body></html>')
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT / f"{key}.jpg"), type="jpeg", quality=88,
                            clip={"x": 0, "y": 0, "width": W, "height": H})
            print(key)
        browser.close()


if __name__ == "__main__":
    render(sys.argv[1:] or sorted(SCENES, key=lambda k: (k[0], int(k[2:]))))

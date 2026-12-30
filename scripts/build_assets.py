"""Draws every animated SVG used in README.md.

    pip install fonttools brotli
    python scripts/build_assets.py

Each picture is plain SVG and CSS with a subset font embedded, because GitHub
does not run scripts or load outside fonts in README images. Colours: purple
leads, with turquoise, yellow and dark blue in support.
"""
import re
import base64, io, math
from pathlib import Path
from html import escape
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FD = Path(__file__).resolve().parent / "fonts"
FONTS = {
    "serif": ("stix-two-text-latin-600-normal.woff2", 600, "normal"),
    "ital": ("stix-two-text-latin-400-italic.woff2", 400, "italic"),
    "sans": ("ibm-plex-sans-latin-400-normal.woff2", 400, "normal"),
    "bold": ("ibm-plex-sans-latin-600-normal.woff2", 600, "normal"),
}
TT = {k: TTFont(FD / v[0]) for k, v in FONTS.items()}
THEMES = {
    "light": dict(ink="#1f2328", mute="#59636e", line="#d1d9e0", bg="#ffffff", soft="#f6f8fa",
                  old="#237c79", new="#8e2a7c", sun="#e0a100", sunt="#8a6100", deep="#1b4a75"),
    "dark": dict(ink="#f0f6fc", mute="#9da7b3", line="#3d444d", bg="#0d1117", soft="#151b23",
                 old="#6cc7c3", new="#df8fd0", sun="#ffc53d", sunt="#ffc53d", deep="#8fb8e0"),
}


def width(s, font, size):
    f = TT[font]; cm, hm = f.getBestCmap(), f["hmtx"]
    return sum(hm[cm[ord(c)]][0] for c in s) * size / f["head"].unitsPerEm


def wrap(s, font, size, maxw):
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if width(t, font, size) > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    return lines + [cur]


class Svg:
    def __init__(self, w, h, theme):
        self.w, self.h, self.c = w, h, THEMES[theme]
        self.body, self.css, self.used = [], [], {}

    def add(self, s): self.body.append(s)

    def style(self, s): self.css.append(s)

    def text(self, x, y, s, font="sans", size=14, fill="ink", anchor="start", cls="", extra=""):
        self.used.setdefault(font, set()).update(s)
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="fz-{font}" font-size="{size}" '
                 f'fill="{self.c.get(fill, fill)}" text-anchor="{anchor}" class="{cls}" {extra}>{escape(s)}</text>')

    def path(self, d, stroke="line", w=1.5, fill="none", cls="", extra=""):
        self.add(f'<path d="{d}" stroke="{self.c.get(stroke, stroke)}" stroke-width="{w}" '
                 f'fill="{self.c.get(fill, fill)}" stroke-linecap="round" stroke-linejoin="round" class="{cls}" {extra}/>')

    def rect(self, x, y, w, h, fill="soft", stroke="none", r=6, cls="", extra=""):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
                 f'fill="{self.c.get(fill, fill)}" stroke="{self.c.get(stroke, stroke)}" class="{cls}" {extra}/>')

    def dot(self, x, y, r=4, fill="new", cls="", extra=""):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{self.c.get(fill, fill)}" class="{cls}" {extra}/>')

    def save(self, name):
        faces = ""
        for k, chars in self.used.items():
            f = TTFont(FD / FONTS[k][0])
            o = subset.Options(); o.flavor = "woff2"; o.layout_features = ["kern"]
            sb = subset.Subsetter(o); sb.populate(text="".join(chars) + " "); sb.subset(f)
            b = io.BytesIO(); f.flavor = "woff2"; f.save(b)
            faces += (f'@font-face{{font-family:fz-{k};src:url(data:font/woff2;base64,'
                      f'{base64.b64encode(b.getvalue()).decode()}) format("woff2")}}')
        css = faces + "".join(self.css) + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        (OUT / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}"><style>{css}</style>{"".join(self.body)}</svg>', encoding="utf-8")


def sig(t, mid, k): return 1 / (1 + math.exp(-k * (t - mid)))


def curve(fn, x0, y0, w, h, n=80):
    return [(x0 + w * i / n, y0 + h - h * fn(i / n)) for i in range(n + 1)]


def d_of(pts): return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


# ---------------------------------------------------------------- header
TOPICS = ["Digital transformation of SMEs", "Technology startups and incubation",
          "Succession in family firms", "SME internationalisation"]


def header(theme, mobile):
    W, H = (400, 540) if mobile else (840, 340)
    s = Svg(W, H, theme)
    x = 8 if mobile else 12
    ny = 54 if mobile else 88
    s.text(x, ny, "Farzad Zandi", "serif", 50 if mobile else 54)
    s.text(x, ny + 34, "Entrepreneurship, digital transformation,", "sans", 17)
    s.text(x, ny + 58, "technology startups and family firms", "sans", 17)
    s.text(x, ny + 92, "TUM School of Management", "sans", 15, "mute")
    s.text(x, ny + 112, "Campus Heilbronn", "sans", 15, "mute")
    n, T = len(TOPICS), 16
    s.path(f"M{x} {ny+132}V{ny+156}", "new", 2.5)
    for i, tx in enumerate(TOPICS):
        s.text(x + 12, ny + 150, tx, "ital", 19, "new", cls=f"tp t{i}")
    s.style(f".tp{{opacity:0;animation:tp {T}s infinite}}.t0{{opacity:1}}"
            "@keyframes tp{0%{opacity:0}2%,23%{opacity:1}25%,100%{opacity:0}}" +
            "".join(f".t{i}{{animation-delay:{i*T/n - (0.4 if i == 0 else 0)}s}}" for i in range(n)))
    # chart: a firm grows as a startup, changes hands, then renews itself or fades
    cx, cy, cw, ch = (14, 262, 372, 210) if mobile else (424, 50, 398, 226)
    A, B = .32, .52
    path = lambda t: .03 + .45 * sig(t, .19, 20) + .48 * sig(t, .76, 16)
    fade = lambda t: path(t) if t < B else path(B) - .20 * ((t - B) / (1 - B)) ** 1.5
    part = lambda fn, a, b, n=40: [(cx + cw * (a + (b - a) * i / n), cy + ch - ch * fn(a + (b - a) * i / n)) for i in range(n + 1)]
    s.path(f"M{cx} {cy+ch}H{cx+cw}", "line", 1)
    up, dn = part(path, B, 1), part(fade, B, 1)
    s.add(f'<path d="{d_of(up)}L{d_of(dn[::-1])[1:]}Z" fill="{s.c["new"]}" class="gap"/>')
    s.path(d_of(dn), "mute", 2, cls="gapl", extra='stroke-dasharray="3 6"')
    s.path(d_of(part(path, 0, A)), "sun", 4, cls="dr", extra='pathLength="100"')
    s.path(d_of(part(path, A, B)), "old", 4, cls="dr r2", extra='pathLength="100"')
    s.path(d_of(up), "new", 4, cls="dr r3", extra='pathLength="100"')
    s.style(".gap{opacity:.13;animation:gap 3.4s ease-out}.gapl{animation:gap 3.4s ease-out}@keyframes gap{0%,75%{opacity:0}}"
            ".dr{stroke-dasharray:100;animation:dr .9s ease-in both}.r2{animation-duration:.6s;animation-timing-function:linear;animation-delay:.9s}"
            ".r3{animation-duration:1.2s;animation-timing-function:ease-out;animation-delay:1.5s}"
            "@keyframes dr{0%{stroke-dashoffset:100;opacity:0}1%{opacity:1}100%{stroke-dashoffset:0}}")
    hx, hy = cx + cw * B, cy + ch - ch * path(B)
    s.path(f"M{hx:.1f} {hy+9:.1f}V{cy+ch}", "old", 1.2, extra='stroke-dasharray="2 5"')
    s.add(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="7" fill="{s.c["bg"]}" stroke="{s.c["old"]}" stroke-width="3"/>')
    k = "".join(f"{6+84*i/40:.1f}%{{transform:translate({cw*i/40:.1f}px,{-ch*path(i/40):.1f}px)}}" for i in range(41))
    s.style(f"@keyframes run{{0%{{transform:translate(0,{-ch*path(0):.1f}px);opacity:0}}5%{{opacity:1}}{k}"
            f"94%{{opacity:1}}100%{{transform:translate({cw}px,{-ch*path(1):.1f}px);opacity:0}}}}.run{{animation:run 11s linear 3s infinite both}}")
    s.dot(cx, cy + ch, 6.5, "ink", "run", f'stroke="{s.c["bg"]}" stroke-width="2"')
    Y = lambda v: cy + ch - ch * v
    s.text(cx + cw * .25, Y(.17), "Technology", "bold", 14, "sunt")
    s.text(cx + cw * .25, Y(.17) + 17, "startup", "bold", 14, "sunt")
    s.text(hx, Y(path(B)) - 18, "Succession", "bold", 14, "old", "middle")
    s.text(cx + cw * .71, Y(.90), "Digital", "bold", 14, "new", "end")
    s.text(cx + cw * .71, Y(.90) + 17, "transformation", "bold", 14, "new", "end")
    s.text(cx + cw, Y(fade(1)) + 22, "without renewal", "ital", 15, "mute", "end")
    s.text(cx, cy - 12, "A firm's growth (stylised)", "sans", 13, "mute")
    s.text(cx, cy + ch + 22, "Founding", "sans", 13, "mute")
    s.text(cx + cw, cy + ch + 22, "Next generation", "sans", 13, "mute", "end")
    s.save(f"header-{'mobile-' if mobile else ''}{theme}.svg")


# ------------------------------------------------------------------ tree
ROOT_T = ["How firms start,", "transform", "and grow"]
TREE = [
    ("Technology startups", "sun", [("Which startups incubators accept", "Incubation study"),
                                    ("How evaluators challenge founders", "Incubation study"),
                                    ("Born globals and new ventures", "JRME 2022")]),
    ("Digital transformation", "new", [("Platform capability and resilience", "JEIM 2024"),
                                       ("Digital leadership and maturity", "JEIM 2024"),
                                       ("Successors' digital competence", "MSc thesis")]),
    ("SME internationalisation", "old", [("32 internationalisation patterns", "JRME 2022"),
                                         ("Spotting opportunities abroad", "JEEE 2021"),
                                         ("Branding advantage in exports", "BFJ 2022")]),
    ("Family firm succession", "deep", [("Management and ownership transfer", "Succession data"),
                                        ("Renewal and growth after succession", "MSc thesis")]),
    ("Change and learning", "mute", [("Company culture in a crisis", "JCCM 2023"),
                                     ("Absorptive capacity and performance", "Meta-analysis")]),
]


def tree(theme, mobile):
    s = Svg(400 if mobile else 840, 778 if mobile else 516, theme)
    s.style(".ln{stroke-dasharray:100;animation:ln .7s ease-out both}@keyframes ln{0%{stroke-dashoffset:100;opacity:0}1%{opacity:1}100%{stroke-dashoffset:0}}"
            ".lf{animation:lf .5s ease-out both}@keyframes lf{from{opacity:0}}"
            ".sap{stroke-dasharray:3 97;animation:sap 10s linear infinite both}@keyframes sap{0%{stroke-dashoffset:3;opacity:0}2%{opacity:1}18%{opacity:1}20%,100%{stroke-dashoffset:-97;opacity:0}}")
    pl = 'pathLength="100"'
    if mobile:
        s.rect(4, 4, 392, 48, "new", r=8)
        s.text(200, 35, " ".join(ROOT_T), "serif", 19, "bg", "middle")
        y, last, n = 74, 0, 0
        ys = []
        for name, col, leaves in TREE:
            ys.append(y); y += 40 + len(leaves) * 38 + 14
        s.path(f"M20 52V{ys[-1]+16}", "line", 2, cls="ln", extra=pl)
        for b, (name, col, leaves) in enumerate(TREE):
            y0 = ys[b]; d = .5 + b * .35
            s.path(f"M20 {y0+16}H40", col, 2.5, cls="ln", extra=f'{pl} style="animation-delay:{d}s"')
            s.rect(40, y0, 230, 32, "soft", col, 7, "lf", f'stroke-width="2" style="animation-delay:{d}s"')
            s.text(54, y0 + 22, name, "serif", 17.5, cls="lf", extra=f'style="animation-delay:{d}s"')
            for i, (l, tag) in enumerate(leaves):
                ly = y0 + 52 + i * 38
                g = f'style="animation-delay:{d+.3+i*.12:.2f}s"'
                s.path(f"M58 {y0+32}V{ly-6}Q58 {ly} 64 {ly}H78", col, 2, cls="ln", extra=f"{pl} {g}")
                s.dot(82, ly, 4.5, col, "lf", g)
                s.text(94, ly + 5, l, "sans", 14.5, cls="lf", extra=g)
                s.text(94, ly + 21, tag, "sans", 12.5, "mute", cls="lf", extra=g)
    else:
        lh, gap, y = 32, 17, 20
        n = sum(len(l) for *_, l in TREE)
        mid = (n * lh + gap * (len(TREE) - 1)) / 2 + y - 6
        k = 0
        for b, (name, col, leaves) in enumerate(TREE):
            c = y + (len(leaves) - 1) * lh / 2 + 2
            d = .2 + b * .35
            g0 = f'{pl} style="animation-delay:{d:.2f}s"'
            limb = f"M150 {mid:.1f}C190 {mid:.1f} 170 {c:.1f} 212 {c:.1f}"
            s.path(limb, col, 3.5, cls="ln", extra=g0)
            s.path(limb, "ink", 3.5, cls="sap", extra=f'{pl} style="animation-delay:{4+b*2}s"')
            bw = 208
            s.rect(212, c - 19, bw, 38, "soft", col, 8, "lf", f'stroke-width="2" style="animation-delay:{d+.4:.2f}s"')
            s.text(212 + bw / 2, c + 6, name, "serif", 16.5, anchor="middle", cls="lf", extra=f'style="animation-delay:{d+.4:.2f}s"')
            for i, (l, tag) in enumerate(leaves):
                ly = y + i * lh + 2
                g = f'style="animation-delay:{d+.7+i*.12:.2f}s"'
                s.path(f"M{212+bw} {c:.1f}C446 {c:.1f} 436 {ly} 466 {ly}", col, 2, cls="ln", extra=f"{pl} {g}")
                s.dot(470, ly, 4.5, col, "lf", g)
                s.text(484, ly + 5, l, "sans", 14.5, cls="lf", extra=g)
                s.text(834, ly + 5, tag, "sans", 13, "mute", "end", "lf", g)
            y += len(leaves) * lh + gap
        s.rect(4, mid - 48, 146, 96, "new", r=10)
        for i, l in enumerate(ROOT_T):
            s.text(77, mid - 18 + i * 24, l, "serif", 16.5, "bg", "middle")
    s.save(f"tree-{'mobile-' if mobile else ''}{theme}.svg")


# -------------------------------------------------------------- pipeline
STAGES = [("Collect", ["Python, Selenium", "Orbis/BvD, WRDS", "Interviews, Delphi"]),
          ("Link", ["Entity matching", "Firm-year panels", "Checked dates"]),
          ("Code", ["NVivo, codebooks", "BERTopic, SetFit", "Intercoder kappa"]),
          ("Model", ["fs-QCA", "Panel FE, DiD", "SEM, meta-analysis"]),
          ("Check", ["Robustness runs", "Sensitivity tests", "Open pipelines"])]


def pipeline(theme, mobile):
    n = len(STAGES)
    W, H = (400, 620) if mobile else (840, 212)
    s = Svg(W, H, theme)
    s.style("@keyframes hl{0%,18%{opacity:1}26%,100%{opacity:0}}.hl{opacity:0;animation:hl 10s infinite both}"
            "@keyframes go{from{stroke-dashoffset:18}to{stroke-dashoffset:0}}.go{stroke-dasharray:4 5;animation:go 1s linear infinite}")
    bw, gap = (330, 26) if mobile else (148, 24.5)
    bh = 92 if mobile else 142
    for i, (t, items) in enumerate(STAGES):
        x, y = (4, 6 + i * (bh + gap)) if mobile else (1 + i * (bw + gap), 8)
        s.rect(x, y, bw, bh, "soft", "line", 8)
        s.rect(x, y, bw, bh, "none", "new", 8, "hl", f'stroke-width="2.5" style="animation-delay:{i*2}s"')
        if mobile:
            s.text(x + 16, y + 53, t, "serif", 23)
            for j, it in enumerate(items):
                s.text(x + 130, y + 29 + j * 23, it, "sans", 15, "mute")
        else:
            s.text(x + 14, y + 36, t, "serif", 22)
            for j, it in enumerate(items):
                s.text(x + 14, y + 68 + j * 24, it, "sans", 14, "mute")
        if i < n - 1:
            if mobile: s.path(f"M{x+bw/2} {y+bh+3}v{gap-7}", "new", 2.5, cls="go")
            else: s.path(f"M{x+bw+3} {y+bh/2}h{gap-6}", "new", 2.5, cls="go")
    if mobile:
        a, b = 6 + 2 * (bh + gap) + bh / 2, 6 + 4 * (bh + gap) + bh / 2
        s.path(f"M338 {b}H352Q362 {b} 362 {b-10}V{a+10}Q362 {a} 352 {a}H340", "old", 2.5, cls="go")
        s.path(f"M346 {a-6}L339 {a}L346 {a+6}", "old", 2.5)
        m = (a + b) / 2
        s.text(382, m, "recode and rerun", "ital", 16, "old", "middle", extra=f'transform="rotate(90 382 {m})"')
    else:
        a, b = 1 + 2 * (bw + gap) + bw / 2, 1 + 4 * (bw + gap) + bw / 2
        s.path(f"M{b} 153V168Q{b} 178 {b-10} 178H{a+10}Q{a} 178 {a} 168V155", "old", 2.5, cls="go")
        s.path(f"M{a-6} 160L{a} 153L{a+6} 160", "old", 2.5)
        s.text((a + b) / 2, 200, "recode and rerun when a check fails", "ital", 16, "old", "middle")
    s.save(f"pipeline-{'mobile-' if mobile else ''}{theme}.svg")


# ----------------------------------------------------------------- cards
def m_succession(s):
    x0, x1 = 24, 386
    for i, yr in enumerate(range(2018, 2023)):
        x = x0 + 60 + i * 62
        s.path(f"M{x} 22V96", "line", 1, extra='stroke-dasharray="2 5"')
        s.text(x, 114, str(yr), "sans", 12, "mute", "middle")
    for j, ev in enumerate((150, 262, 208)):
        y = 34 + j * 25
        s.path(f"M{x0} {y}H{ev-7}", "old", 6)
        s.path(f"M{ev+7} {y}H{x1}", "new", 6, cls="grow", extra=f'pathLength="100" style="animation-delay:{j*.5}s"')
        s.add(f'<circle cx="{ev}" cy="{y}" r="5" fill="{s.c["bg"]}" stroke="{s.c["ink"]}" stroke-width="2"/>')
    s.style(".grow{stroke-dasharray:100;animation:grow 7s ease-in-out infinite both}"
            "@keyframes grow{0%,8%{stroke-dashoffset:100}40%,100%{stroke-dashoffset:0}}")


def m_match(s):
    L = [28, 46, 64, 82, 100]; R = [64, 28, 100, 46, 82]
    for i, (a, b) in enumerate(zip(L, R)):
        rev = i == 3
        s.path(f"M136 {a}C190 {a} 220 {b} 274 {b}", "old" if rev else "new", 2.5, cls="fd" if rev else "lk",
               extra=('stroke-dasharray="4 5"' if rev else 'pathLength="100"') + f' style="animation-delay:{i*.45}s"')
        s.rect(28, a - 5, 70 + (i * 17) % 30, 10, "line", r=3)
        s.rect(284, b - 5, 66 + (i * 23) % 34, 10, "line", r=3)
        s.dot(132, a, 4, "ink"); s.dot(278, b, 4, "ink")
    s.text(205, 118, "dashed: sent to manual review", "ital", 13.5, "mute", "middle")
    s.style(".lk{stroke-dasharray:100;animation:lk 8s ease-in-out infinite both}@keyframes lk{0%,4%{stroke-dashoffset:100}22%,100%{stroke-dashoffset:0}}"
            ".fd{animation:fd 8s infinite both}@keyframes fd{0%,8%{opacity:0}22%,100%{opacity:1}}")


def m_qca(s):
    fn = lambda t: sig(t, .5, 11)
    x, y, w, h = 60, 20, 320, 78
    s.path(f"M{x} {y+h}H{x+w}M{x} {y}H{x+w}", "line", 1)
    s.path(f"M{x} {y+h/2}H{x+w}", "line", 1, extra='stroke-dasharray="2 5"')
    for v, l in ((0, "1"), (.5, "0.5"), (1, "0")): s.text(x - 10, y + h * v + 4, l, "sans", 12, "mute", "end")
    s.path(d_of(curve(fn, x, y, w, h)), "mute", 1.5)
    for i, t in enumerate((.08, .2, .31, .40, .47, .56, .64, .73, .84, .95)):
        s.dot(x + w * t, y + h - h * fn(t), 5.5, "new" if t > .5 else "old", "cal",
              f'style="--dy:{-(h/2 - h*fn(t)):.1f}px;animation-delay:{i*.12}s"')
    s.text(x + w / 2, 118, "raw codes calibrated to set membership", "ital", 13.5, "mute", "middle")
    s.style(".cal{animation:cal 7s ease-in-out infinite both}@keyframes cal{0%,12%{transform:translateY(var(--dy))}35%,92%{transform:none}100%{transform:translateY(var(--dy))}}")


def m_venn(s):
    r = 46
    # centre distance at which the overlap is 22 % of one circle
    lo, hi = 0, 2 * r
    for _ in range(50):
        d = (lo + hi) / 2
        a = (2 * r * r * math.acos(d / 2 / r) - d / 2 * math.sqrt(4 * r * r - d * d)) / (math.pi * r * r)
        lo, hi = (d, hi) if a > .22 else (lo, d)
    cx, cy = 205, 62
    for sg, col, cl in ((-1, "old", "vl"), (1, "new", "vr")):
        s.add(f'<circle cx="{cx+sg*d/2:.1f}" cy="{cy}" r="{r}" fill="{s.c[col]}" fill-opacity=".22" stroke="{s.c[col]}" stroke-width="2.5" class="{cl}"/>')
    s.text(cx, cy + 6, "22", "bold", 19, "ink", "middle", "vt")
    s.text(cx - d / 2 - r - 20, cy - 2, "Top 100", "bold", 13, "old", "end")
    s.text(cx - d / 2 - r - 20, cy + 15, "vulnerability", "sans", 13, "mute", "end")
    s.text(cx + d / 2 + r + 20, cy - 2, "Top 100", "bold", 13, "new")
    s.text(cx + d / 2 + r + 20, cy + 15, "PM2.5", "sans", 13, "mute")
    s.style(".vl,.vr{animation:vl 8s ease-in-out infinite both}.vr{animation-name:vr}.vt{animation:vt 8s infinite both}"
            "@keyframes vl{0%{transform:translateX(-9px)}25%,90%{transform:none}100%{transform:translateX(-9px)}}"
            "@keyframes vr{0%{transform:translateX(9px)}25%,90%{transform:none}100%{transform:translateX(9px)}}"
            "@keyframes vt{0%,18%{opacity:0}28%,90%{opacity:1}100%{opacity:0}}")


def m_forest(s):
    rows = [("Primary model", .386, .310, .458), ("Stricter sample", .373, .272, .466),
            ("Correlations only", .211, .080, .335), ("Reliability-corrected", .500, .401, .587)]
    X = lambda r: 172 + (r + .05) * 310
    s.path(f"M{X(0):.1f} 16V98", "mute", 1.2)
    for i, (l, r, a, b) in enumerate(rows):
        y = 26 + i * 22
        s.text(24, y + 4.5, l, "sans", 13, "mute")
        s.path(f"M{X(a):.1f} {y}H{X(b):.1f}", "new", 2.5, cls="ci", extra=f'style="transform-origin:{X(r):.1f}px {y}px;animation-delay:{i*.3}s"')
        s.rect(X(r) - 5, y - 5, 10, 10, "new" if i else "old", r=1)
    for v in (0, .2, .4, .6): s.text(X(v), 116, f"{v:.1f}" if v else "r = 0", "sans", 12, "mute", "middle")
    s.style(".ci{animation:ci 7s ease-out infinite both}@keyframes ci{0%,5%{transform:scaleX(.05)}25%,100%{transform:none}}")


def m_kappa(s):
    lab = ["digital", "not digital", "ambiguous"]
    for i in range(3):
        s.text(150, 38 + i * 29, lab[i], "sans", 13, "mute", "end")
        for j in range(3):
            x, y = 160 + j * 62, 20 + i * 29
            s.rect(x, y, 56, 24, "soft", "line", 4)
            if i == j:
                s.rect(x, y, 56, 24, "old" if i == 0 else "new", r=4, cls="kp", extra=f'style="animation-delay:{i*.5}s"')
    s.text(188, 37, "lock", "bold", 13, "bg", "middle", "kp")
    s.text(251, 120, "both coders agree on the diagonal", "ital", 13.5, "mute", "middle")
    s.style(".kp{animation:kp 7s infinite both}@keyframes kp{0%,4%{opacity:0}14%,94%{opacity:1}100%{opacity:0}}")


def m_apply(s):
    steps = [("Find", 52), ("Tailor", 154), ("Fill", 256)]
    for i, (l, x) in enumerate(steps):
        s.rect(x - 28, 26, 56, 62, "soft", "line", 5)
        for j in range(4):
            s.path(f"M{x-17} {40+j*11}h{(34, 26, 34, 20)[j]}", "new", 3.5, cls="wr",
                   extra=f'pathLength="100" style="animation-delay:{i*1.2+j*.2:.1f}s"')
        s.text(x, 112, l, "sans", 13, "mute", "middle")
        s.path(f"M{x+34} 57h{34 if i < 2 else 28}", "line", 2.5)
    s.add(f'<circle cx="350" cy="57" r="27" fill="{s.c["bg"]}" stroke="{s.c["old"]}" stroke-width="3"/>')
    s.path("M338 58l8 9 17 -19", "old", 4, cls="tick", extra='pathLength="100"')
    s.text(350, 112, "you submit", "bold", 13, "old", "middle")
    s.style(".wr{stroke-dasharray:100;animation:wr 8s infinite both}@keyframes wr{0%{stroke-dashoffset:100;opacity:0}1%{opacity:1}8%,94%{stroke-dashoffset:0;opacity:1}100%{stroke-dashoffset:0;opacity:0}}"
            ".tick{stroke-dasharray:100;animation:tick 8s infinite both}@keyframes tick{0%,52%{stroke-dashoffset:100;opacity:0}53%{opacity:1}60%,94%{stroke-dashoffset:0;opacity:1}100%{opacity:0}}")


def m_filter(s):
    lanes = [("Priority", "new"), ("Review", "old"), ("German required", "sun"), ("Dropped", "mute")]
    s.path("M150 20V104", "ink", 3)
    s.text(140, 118, "score", "ital", 13.5, "mute", "middle")
    for i, (l, c) in enumerate(lanes):
        y = 28 + i * 23
        s.path(f"M158 {y}H270", "line", 1.5)
        s.text(282, y + 4.5, l, "sans", 13, "ink")
        for j in range(2):
            y0 = 62 + (-1) ** (i + j) * (6 + 9 * ((i * 2 + j) % 3))
            s.style(f"@keyframes q{i}{j}{{0%{{transform:translate(0,{y0-y}px);opacity:0}}6%{{opacity:1}}45%{{transform:translate(120px,{(y0-y)*.4:.0f}px)}}"
                    f"55%{{transform:translate(136px,0)}}90%{{opacity:1}}100%{{transform:translate(236px,0);opacity:0}}}}")
            s.dot(28, y, 5, c, extra=f'style="animation:q{i}{j} 6s linear {(i*1.5+j*3+.4*i)%6-6:.1f}s infinite both"')


def m_sales(s):
    rows = [("Random forest", 7.34), ("Seasonal naive", 10.46), ("LSTM", 15.52), ("AutoETS", 16.31)]
    for i, (l, v) in enumerate(rows):
        y = 20 + i * 22
        s.text(128, y + 12, l, "sans", 13, "mute", "end")
        s.rect(138, y, v * 12.5, 15, "new" if i == 0 else "old", r=3, cls="gb", extra=f'style="transform-origin:138px 0;animation-delay:{i*.25}s"')
        s.text(138 + v * 12.5 + 8, y + 12, f"{v:.1f}%", "bold" if i == 0 else "sans", 13, "ink")
    s.text(205, 122, "forecast error, weeks 1 to 8 (lower is better)", "ital", 13.5, "mute", "middle")
    s.style(".gb{animation:gb 7s ease-out infinite both}@keyframes gb{0%{transform:scaleX(0)}18%,100%{transform:none}}")


def m_retail(s):
    f = lambda i: 62 - 17 * math.sin(i * math.pi / 6) - i * .55 + 3 * math.sin(i * 2.1)
    X = lambda i: 24 + i * 7.6
    s.path(d_of([(X(i), f(i)) for i in range(37)]), "old", 2.5)
    s.path(f"M{X(36):.1f} 14V96", "line", 1.5, extra='stroke-dasharray="2 5"')
    band = [(X(i), f(i) - 3 - (i - 36) * .9) for i in range(36, 49)] + [(X(i), f(i) + 3 + (i - 36) * .9) for i in range(48, 35, -1)]
    s.add(f'<path d="{d_of(band)}Z" fill="{s.c["new"]}" fill-opacity=".16" class="bd"/>')
    s.path(d_of([(X(i), f(i)) for i in range(36, 49)]), "new", 3, cls="fc", extra='pathLength="100"')
    s.text(X(18), 118, "monthly sales", "sans", 13, "mute", "middle")
    s.text(X(42.3), 118, "next 12 months", "sans", 13, "new", "middle")
    s.style(".fc{stroke-dasharray:100;animation:fc 7s infinite both}@keyframes fc{0%,8%{stroke-dashoffset:100}40%,100%{stroke-dashoffset:0}}"
            ".bd{animation:bd 7s infinite both}@keyframes bd{0%,30%{opacity:0}45%,100%{opacity:1}}")


def m_weather(s):
    kinds = ["sun", "sun", "cloud", "cloud", "rain", "rain"]
    for i, k in enumerate(kinds):
        x = 50 + i * 62; y = 44
        g = f'style="animation-delay:{i*.8}s"'
        s.add(f'<g class="hr" {g}>')
        if k == "sun":
            s.dot(x, y, 10, "sun")
            for a in range(8):
                q = a * math.pi / 4
                s.path(f"M{x+14*math.cos(q):.1f} {y+14*math.sin(q):.1f}L{x+18*math.cos(q):.1f} {y+18*math.sin(q):.1f}", "sun", 2.5)
        else:
            c = "mute" if k == "cloud" else "deep"
            yy = y if k == "cloud" else y - 5
            s.path(f"M{x-13} {yy+8}h25a8 8 0 0 0 1 -16a11 11 0 0 0 -21 -3a9.500 9.500 0 0 0 -5 19z", c, 1, c)
            if k == "rain":
                for q in (-8, 1, 10): s.path(f"M{x+q} {y+10}l-3 8", c, 2.5)
        s.add("</g>")
        if i < 5: s.path(f"M{x+25} {y}h10", "line", 2)
    s.text(205, 92, "Next hour = this hour: 0.542", "bold", 14, "new", "middle")
    s.text(205, 112, "Best trained model: 0.530 (macro-F1)", "sans", 13, "mute", "middle")
    s.style(".hr{animation:hr 6s infinite both}@keyframes hr{0%{opacity:.3}8%,22%{opacity:1}34%,100%{opacity:.3}}")


def m_abtest(s):
    # lift of average over maximum bidding in percent of the control mean, with Welch 95 % intervals
    rows = [("Total earnings", 31.8, 24.9, 38.6), ("Per 1,000 impressions", 9.9, -.5, 20.3)]
    X = lambda v: 186 + (v + 5) * 4.4
    s.path(f"M{X(0):.1f} 14V92", "mute", 1.5, extra='stroke-dasharray="3 4"')
    for i, (l, m, a, b) in enumerate(rows):
        y, c = 34 + i * 38, "new" if i == 0 else "old"
        s.text(24, y + 4.5, l, "sans", 13, "mute")
        s.path(f"M{X(a):.1f} {y}H{X(b):.1f}M{X(a):.1f} {y-6}v12M{X(b):.1f} {y-6}v12", c, 2.5, cls="ab",
               extra=f'style="transform-origin:{X(m):.1f}px {y}px;animation-delay:{i*.9}s"')
        s.dot(X(m), y, 5.5, c)
        s.text(X(m), y - 11, f"+{m:.0f}%", "bold", 13, c, "middle")
    s.text(X(0), 108, "0", "sans", 12, "mute", "middle")
    s.text(205, 124, "95% intervals: the fair comparison reaches zero", "ital", 13.5, "mute", "middle")
    s.style(".ab{animation:ab 8s ease-out infinite both}@keyframes ab{0%,5%{transform:scaleX(.03)}28%,100%{transform:none}}")


def m_meals(s):
    for i, l in enumerate(("risk taking", "future focus", "putting off")):
        y = 26 + i * 30
        s.text(106, y + 4.5, l, "sans", 13, "mute", "end")
        s.path(f"M118 {y}H222", "line", 4)
        s.dot(170, y, 7, "old", "kn", f'style="animation-delay:{-i*2.3:.1f}s;animation-duration:{7+i}s"')
    s.path("M238 56h24m-7 -6l7 6l-7 6", "mute", 2)
    for i in range(12):
        x, y = 288 + i % 4 * 28, 26 + i // 4 * 30
        s.add(f'<circle cx="{x}" cy="{y}" r="10" fill="none" stroke="{s.c["line"]}" stroke-width="2"/>')
        if i < 11: s.dot(x, y, 6.5, "new", "ml", f'style="animation-delay:{i*.35:.2f}s"')
    s.text(170, 118, "scales from 0 to 10", "sans", 13, "mute", "middle")
    s.text(330, 118, "meals in two days", "sans", 13, "new", "middle")
    s.style(".kn{animation:kn 7s ease-in-out infinite both}@keyframes kn{0%,100%{transform:translateX(-38px)}50%{transform:translateX(38px)}}"
            ".ml{animation:ml 8s infinite both}@keyframes ml{0%{opacity:0}5%,90%{opacity:1}100%{opacity:0}}")


def m_scraper(s):
    # researchers in a field are scanned, then the closest ones form a ranked list
    hits = {(1, 1): 0, (4, 0): 1, (2, 3): 2, (5, 2): 3}
    for i in range(7):
        for j in range(4):
            x, y = 28 + i * 24, 26 + j * 24
            s.dot(x, y, 4.5, "line")
            if (i, j) in hits:
                s.dot(x, y, 6, "new", "ht", f'style="animation-delay:{.6+i*.35:.2f}s"')
    s.path("M16 16V108", "old", 2.5, cls="sw")
    s.path("M196 61h24m-7 -6l7 6l-7 6", "mute", 2)
    for k, w in enumerate((132, 112, 90, 68)):
        y = 20 + k * 22
        s.text(244, y + 12, str(k + 1), "bold", 13, "mute", "end")
        s.rect(254, y, w, 14, "new" if k < 2 else "old", r=3, cls="rk",
               extra=f'style="transform-origin:254px 0;animation-delay:{k*.35:.2f}s"')
    s.text(100, 124, "researchers in your field", "sans", 13, "mute", "middle")
    s.text(320, 124, "ranked shortlist", "sans", 13, "new", "middle")
    s.style(".sw{animation:sw 8s ease-in-out infinite both}@keyframes sw{0%{transform:none;opacity:0}5%{opacity:1}35%{transform:translateX(172px);opacity:1}40%,100%{transform:translateX(172px);opacity:0}}"
            ".ht{animation:ht 8s infinite both}@keyframes ht{0%{opacity:0}5%,92%{opacity:1}100%{opacity:0}}"
            ".rk{animation:rk 8s ease-out infinite both}@keyframes rk{0%,30%{transform:scaleX(0)}48%,94%{transform:none;opacity:1}100%{opacity:0}}")


def m_wallet(s):
    ch = [70, -22, -14, 30, -26, 18]
    x, bal = 28, 0
    base = 100
    s.path(f"M24 {base}H386", "line", 1.5)
    for i, v in enumerate(ch):
        top = max(bal, bal + v)
        s.rect(x, base - top, 40, abs(v), "new" if v > 0 else "old", r=3, cls="wl", extra=f'style="animation-delay:{i*.45}s"')
        s.text(x + 20, base - top - 5, "+" if v > 0 else "\u2212", "bold", 14, "new" if v > 0 else "old", "middle", "wl", f'style="animation-delay:{i*.45}s"')
        bal += v
        s.path(f"M{x+40} {base-bal}h14", "mute", 1.2)
        x += 54
    s.rect(x, base - bal, 40, bal, "sun", r=3, cls="wl", extra='style="animation-delay:2.7s"')
    s.text(x + 20, 119, "balance", "sans", 13, "mute", "middle")
    s.style(".wl{animation:wl 8s infinite both}@keyframes wl{0%{opacity:0;transform:translateY(8px)}6%,94%{opacity:1;transform:none}100%{opacity:0;transform:none}}")


CARDS = [
    ("succession", "Succession event recognizer", "Turns four Orbis exports into a reviewable dataset of family and professional successions.", "Python, Streamlit", m_succession),
    ("orbismatch", "OrbisMatch", "Matches company names to Orbis legal entities and sends unclear cases to a person.", "Python, Playwright", m_match),
    ("incubation", "Startup incubation patterns", "Which combinations of founder conditions go with acceptance into an incubator?", "BERTopic, SetFit, fs-QCA in R", m_qca),
    ("justice", "Environmental justice in Germany", "Where high vulnerability meets high air pollution across all 400 German Kreise.", "Python, spatial statistics", m_venn),
    ("meta", "Absorptive capacity meta-analysis", "Audits and re-estimates 39 studies of absorptive capacity and SME performance.", "R, random-effects models", m_forest),
    ("kappa", "Intercoder reliability calculator", "Compares two coders, reports kappa and AC1, and locks the agreed dictionary.", "Python, Excel reports", m_kappa),
    ("apply", "Job application assistant", "Finds jobs, tailors a CV from verified facts and fills forms. The person always submits.", "Python, Claude, browser extension", m_apply),
    ("filter", "German Job Filter", "Finds jobs in Germany and matches each to your own CV or CV families.", "Python, SQLite, Excel output", m_filter),
    ("sales", "Store sales forecast", "Eight-week forecasts for 100 stores, with the best validated model per store.", "Python, random forest, LSTM", m_sales),
    ("retail", "Retail demand forecasting", "Sorts each product series by its pattern, then picks the model that fits it.", "Python, StatsForecast", m_retail),
    ("weather", "Weather forecasting test", "Can machine learning beat a simple rule for the next hour in Cluj-Napoca?", "Python, scikit-learn, XGBoost", m_weather),
    ("abtest", "Facebook ad A/B test", "Does average bidding earn more than maximum bidding, once impressions are equal?", "R, Welch tests, Holm correction", m_abtest),
    ("meals", "Household meal preparation", "Do risk taking, future focus and procrastination go with how often people cook?", "R, targets, count models", m_meals),
    ("scraper", "Scientific Scraper", "Finds likely PhD supervisors and open PhD positions in your field across Europe.", "Python, OpenAlex, Excel output", m_scraper),
    ("wallet", "Personal wallet", "A small desktop app for income and expenses that keeps all data on your computer.", "Python, Tkinter", m_wallet),
]


def card(theme, c):
    key, title, desc, tools, motif = c
    s = Svg(410, 252, theme)
    s.rect(1, 1, 408, 250, "bg", "line", 10)
    motif(s)
    s.path("M1 134H409", "line", 1)
    s.text(20, 165, title, "serif", 21)
    for i, l in enumerate(wrap(desc, "sans", 14.5, 370)):
        s.text(20, 189 + i * 20, l, "sans", 14.5, "ink")
    s.text(20, 236, tools, "sans", 13, "mute")
    s.save(f"card-{key}-{theme}.svg")


# -------------------------------------------------------------- timeline
def ym(y, m): return y + (m - 1) / 12


NOW = ym(2026, 12.9)
LANES = [
    ("Education", "old", [(ym(2008, 12), ym(2012, 9), ("BSc Business Administration", "BSc Business")),
                          (ym(2013, 9), ym(2016, 9), ("MSc Marketing, Tehran", "MSc Marketing")),
                          (ym(2024, 4), NOW, ("MSc, TUM", "MSc, TUM"))]),
    ("Research", "new", [(ym(2016, 9), ym(2017, 1), ("Science and Technology Park", "Tech park")),
                         (ym(2019, 5), ym(2024, 3), ("University of Tehran", "Univ. of Tehran")),
                         (ym(2024, 11), NOW, ("TUM", "TUM"))]),
    ("Teaching", "new", [(ym(2010, 9), ym(2011, 6), ("Econometrics tutor", "Econ. tutor")),
                         (ym(2015, 9), ym(2016, 1), ("TA, Marketing", "TA")),
                         (ym(2019, 11), ym(2024, 3), ("Analysis and marketing", "Marketing, analysis"))]),
]
PUBS = [(2021.66, "JEEE"), (2022.2, ""), (2022.54, ""), (2023.76, "JCCM"), (2024.4, "JEIM")]


def timeline(theme, mobile):
    W = 400 if mobile else 840
    fs = 12.5 if mobile else 14
    s = Svg(W, 330, theme)
    x0, x1 = 6, W - 8
    X = lambda t: x0 + (t - 2008.5) / (2027.1 - 2008.5) * (x1 - x0)
    for yr in range(2010, 2027, 4 if mobile else 2):
        s.path(f"M{X(yr):.1f} 8V302", "line", 1, extra='stroke-dasharray="2 5"')
        s.text(X(yr), 322, str(yr), "sans", 13, "mute", "middle")
    y = 24
    for li, (name, col, items) in enumerate(LANES):
        s.text(x0, y, name, "serif", 18)
        for i, (a, b, l) in enumerate(items):
            l = l[mobile]
            w = width(l, "sans", fs)
            lx = min(X(a), x1 - w)
            if i + 1 < len(items) and lx + w > X(items[i + 1][0]) - 6:
                lx = X(b) - w  # no room to the right, so end the label at the bar
            s.rect(X(a), y + 32, max(X(b) - X(a), 5), 12, col, r=3, cls="bar",
                   extra=f'style="transform-origin:{X(a):.1f}px 0;animation-delay:{(a-2008)*.11:.2f}s"')
            s.text(lx, y + 26, l, "sans", fs, "ink")
        y += 76
    s.text(x0, y, "Papers", "serif", 18)
    for i, (t, l) in enumerate(PUBS):
        s.dot(X(t), y + 18, 6.5, "old", "pub", f'style="animation-delay:{i*.35}s;transform-origin:{X(t):.1f}px {y+18}px"')
    s.text(X(2021.3) - 8, y + 23, "five journal articles", "sans", fs, "ink", "end")
    s.style(".bar{animation:bar 1s ease-out both}@keyframes bar{from{transform:scaleX(0)}}"
            ".pub{animation:pub 4s ease-in-out infinite}@keyframes pub{0%,30%,100%{transform:none}12%{transform:scale(1.35)}}")
    s.save(f"timeline-{'mobile-' if mobile else ''}{theme}.svg")


# --------------------------------------------------------------- buttons
def button(key, label, logo, colors, theme):
    # logo on top, name below; the icon paths come unchanged from Simple Icons (scripts/logos)
    s = Svg(116, 92, theme)
    s.rect(1, 1, 114, 90, "bg", "line", 10)
    d = re.search(r'<path d="([^"]+)"', (LOGOS / f"{logo}.svg").read_text()).group(1)
    s.add(f'<path transform="translate(40,13) scale(1.5)" fill="{colors[theme == "dark"]}" d="{d}"/>')
    s.text(58, 74, label, "bold", 14, "ink", "middle")
    s.save(f"link-{key}-{theme}.svg")


LOGOS = Path(__file__).parent / "logos"
BUTTONS = (  # key, label, logo file, colour on light, colour on dark
    ("scholar", "Google Scholar", "googlescholar", ("#4285f4", "#4285f4")),
    ("linkedin", "LinkedIn", "linkedin", ("#0a66c2", "#4a9ae0")),
    ("researchgate", "ResearchGate", "researchgate", ("#00a896", "#00ccbb")),
    ("orcid", "ORCID", "orcid", ("#a6ce39", "#a6ce39")),
    ("scopus", "Scopus", "scopus", ("#e9711c", "#e9711c")),
    ("wos", "Web of Science", "clarivate", ("#000000", "#ffffff")),
)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for th in THEMES:
        for mob in (False, True):
            header(th, mob); pipeline(th, mob); tree(th, mob); timeline(th, mob)
        for c in CARDS: card(th, c)
        for b in BUTTONS: button(*b, th)

"""Draws every animated SVG used in README.md.

    pip install fonttools brotli
    python scripts/build_assets.py

Each picture is plain SVG and CSS with a subset font embedded, because GitHub
does not run scripts or load outside fonts in README images. Colours: plum is
the incumbent generation, blue is the successor generation.
"""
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
                  old="#8a3b6b", new="#1667a8"),
    "dark": dict(ink="#f0f6fc", mute="#9da7b3", line="#3d444d", bg="#0d1117", soft="#151b23",
                 old="#dc8fbe", new="#6fb4ea"),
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
TOPICS = ["Succession and ownership transitions", "SME digital transformation",
          "SME internationalisation", "Family firm renewal and growth"]


def header(theme, mobile):
    W, H = (400, 520) if mobile else (840, 340)
    s = Svg(W, H, theme)
    x = 8 if mobile else 12
    ny = 54 if mobile else 96
    s.text(x, ny, "Farzad Zandi", "serif", 50 if mobile else 54)
    s.text(x, ny + 34, "Entrepreneurship and family business", "sans", 17)
    s.text(x, ny + 58, "researcher", "sans", 17)
    s.text(x, ny + 92, "TUM School of Management", "sans", 15, "mute")
    s.text(x, ny + 112, "Campus Heilbronn", "sans", 15, "mute")
    n, T = len(TOPICS), 16
    s.path(f"M{x} {ny+132}V{ny+156}", "new", 2.5)
    for i, t in enumerate(TOPICS):
        s.text(x + 12, ny + 150, t, "ital", 19, "new", cls=f"tp t{i}")
    s.style(f".tp{{opacity:0;animation:tp {T}s infinite}}.t0{{opacity:1}}"
            "@keyframes tp{0%{opacity:0}2%,23%{opacity:1}25%,100%{opacity:0}}" +
            "".join(f".t{i}{{animation-delay:{i*T/n - (0.4 if i == 0 else 0)}s}}" for i in range(n)))
    # chart: share held by the successor over time
    cx, cy, cw, ch = (14, 262, 372, 186) if mobile else (404, 52, 416, 216)
    mg = lambda t: sig(t, .30, 17)
    ow = lambda t: sig(t, .70, 13)
    M, O = curve(mg, cx, cy, cw, ch), curve(ow, cx, cy, cw, ch)
    for g in (0, .5, 1):
        s.path(f"M{cx} {cy+ch*g}H{cx+cw}", "line", 1, extra='stroke-dasharray="2 5"' if g == .5 else "")
    s.add(f'<path d="{d_of(M)}L{d_of(O[::-1])[1:]}Z" fill="{s.c["new"]}" class="gap"/>')
    s.path(d_of(M), "new", 3.5, cls="draw")
    s.path(d_of(O), "old", 3.5, cls="draw d2")
    s.style('.gap{opacity:.13;animation:gap 2.6s ease-out}@keyframes gap{0%,60%{opacity:0}}'
            '.draw{stroke-dasharray:900;animation:draw 2.2s ease-out}.d2{animation-duration:2.8s}'
            '@keyframes draw{from{stroke-dashoffset:900}to{stroke-dashoffset:0}}')
    # sweep: one time cursor, one dot on each curve
    def move(name, fn):
        k = "".join(f"{8+80*i/24:.1f}%{{transform:translate({cw*i/24:.1f}px,{-ch*fn(i/24):.1f}px)}}" for i in range(25))
        s.style(f"@keyframes {name}{{0%{{transform:translate(0,{-ch*fn(0):.1f}px)}}{k}100%{{transform:translate({cw}px,{-ch*fn(1):.1f}px)}}}}"
                f".{name}{{animation:{name} 11s linear 2.8s infinite both}}")
    move("ma", mg); move("oa", ow); move("cu", lambda t: 0)
    s.style(".sw{animation:sw 11s linear 2.8s infinite both}@keyframes sw{0%{opacity:0}6%,90%{opacity:1}98%,100%{opacity:0}}")
    base = cy + ch
    s.add('<g class="sw">')
    s.path(f"M{cx} {cy}V{base}", "mute", 1, cls="cu")
    s.dot(cx, base, 6.5, "new", "ma", f'stroke="{s.c["bg"]}" stroke-width="2"')
    s.dot(cx, base, 6.5, "old", "oa", f'stroke="{s.c["bg"]}" stroke-width="2"')
    s.add('</g>')
    s.text(cx + cw * .30 - 14, cy + ch * .30, "Management", "bold", 14, "new", "end")
    s.text(cx + cw * .72 + 14, cy + ch * .60, "Ownership", "bold", 14, "old")
    mix = "#" + "".join(f"{round(int(s.c['bg'][i:i+2], 16)*.87 + int(s.c['new'][i:i+2], 16)*.13):02x}" for i in (1, 3, 5))
    halo = f'stroke="{mix}" stroke-width="7" stroke-linejoin="round" paint-order="stroke"'
    s.text(cx + cw * .5, cy + ch * .44, "the interval", "ital", 17, "ink", "middle", extra=halo)
    s.text(cx + cw * .5, cy + ch * .44 + 19, "I study", "ital", 17, "ink", "middle", extra=halo)
    s.text(cx, cy - 12, "Held by the successor (stylised)", "sans", 13, "mute")
    s.text(cx, base + 22, "Incumbent leads", "sans", 13, "mute")
    s.text(cx + cw, base + 22, "Transfer complete", "sans", 13, "mute", "end")
    s.save(f"header-{'mobile-' if mobile else ''}{theme}.svg")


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


CARDS = [
    ("succession", "Succession event recognizer", "Turns four Orbis exports into a reviewable dataset of family and professional successions.", "Python, Streamlit", m_succession),
    ("orbismatch", "OrbisMatch", "Matches company names to Orbis legal entities and sends unclear cases to a person.", "Python, Playwright", m_match),
    ("incubation", "Startup incubation patterns", "Which combinations of founder conditions go with acceptance into an incubator?", "BERTopic, SetFit, fs-QCA in R", m_qca),
    ("justice", "Environmental justice in Germany", "Where high vulnerability meets high air pollution across all 400 German Kreise.", "Python, spatial statistics", m_venn),
    ("meta", "Absorptive capacity meta-analysis", "Audits and re-estimates 39 studies of absorptive capacity and SME performance.", "R, random-effects models", m_forest),
    ("kappa", "Intercoder reliability calculator", "Compares two coders, reports kappa and AC1, and locks the agreed dictionary.", "Python, Excel reports", m_kappa),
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
    s.text(X(2021.3) - 8, y + 23, "five peer-reviewed articles", "sans", fs, "ink", "end")
    s.style(".bar{animation:bar 1s ease-out both}@keyframes bar{from{transform:scaleX(0)}}"
            ".pub{animation:pub 4s ease-in-out infinite}@keyframes pub{0%,30%,100%{transform:none}12%{transform:scale(1.35)}}")
    s.save(f"timeline-{'mobile-' if mobile else ''}{theme}.svg")


# --------------------------------------------------------------- buttons
def button(key, label, fill):
    w = round(width(label, "bold", 15)) + 32
    s = Svg(w, 36, "light")
    s.rect(0, 0, w, 36, fill, r=6)
    s.text(w / 2, 23.5, label, "bold", 15, "#ffffff", "middle")
    s.save(f"link-{key}.svg")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for th in THEMES:
        for mob in (False, True):
            header(th, mob); pipeline(th, mob); timeline(th, mob)
        for c in CARDS: card(th, c)
    for k, l in (("scholar", "Google Scholar"), ("linkedin", "LinkedIn"), ("researchgate", "ResearchGate")):
        button(k, l, "#1667a8")
    for k, l in (("orcid", "ORCID"), ("scopus", "Scopus"), ("wos", "Web of Science")):
        button(k, l, "#57606a")

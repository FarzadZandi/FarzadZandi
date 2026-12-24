"""Reads citation counts from Crossref and redraws the citation chart.

Run weekly by .github/workflows/citations.yml. Google Scholar has no public
API and blocks automated reading, so the live numbers come from Crossref. If
Crossref cannot be read, the script stops and the last chart stays in place.
"""
import datetime as dt, json, urllib.request
from build_assets import ROOT, THEMES, Svg

PAPERS = [("10.1108/jeim-02-2023-0092", "Digital transformation", "JEIM 2024"),
          ("10.1108/bfj-08-2021-0952", "Branding advantage", "BFJ 2022"),
          ("10.1108/jeee-02-2021-0051", "International growth", "JEEE 2021"),
          ("10.1108/jrme-02-2021-0019", "Internationalisation patterns", "JRME 2022"),
          ("10.1111/1468-5973.12507", "Culture in a crisis", "JCCM 2023")]


def fetch():
    q = ",".join("doi:" + p[0] for p in PAPERS)
    req = urllib.request.Request(
        f"https://api.crossref.org/works?filter={q}&select=DOI,is-referenced-by-count&rows=20",
        headers={"User-Agent": "profile-citations/1.0 (https://github.com/FarzadZandi/FarzadZandi)"})
    items = json.load(urllib.request.urlopen(req, timeout=60))["message"]["items"]
    got = {i["DOI"].lower(): i["is-referenced-by-count"] for i in items}
    return {p[0]: got[p[0]] for p in PAPERS}  # a missing paper raises, on purpose


def draw(counts, day, theme, mobile):
    W, H = (400, 392) if mobile else (840, 226)
    s = Svg(W, H, theme)
    total, top = sum(counts.values()), max(counts.values())
    stamp = f"Updated {day.day} {day:%B %Y}"
    if mobile:
        s.text(6, 56, str(total), "serif", 58, "new")
        s.text(130, 34, "citations in Crossref", "bold", 15)
        s.text(130, 55, stamp, "sans", 13, "mute")
        x, y, full, step = 6, 88, 340, 60
    else:
        s.text(6, 96, str(total), "serif", 84, "new")
        s.text(8, 130, "citations in Crossref", "bold", 16)
        s.text(8, 153, stamp, "sans", 13.5, "mute")
        x, y, full, step = 470, 14, 320, 42
    for i, (doi, name, tag) in enumerate(sorted(PAPERS, key=lambda p: -counts[p[0]])):
        n = counts[doi]; w = max(full * n / top, 4); yy = y + i * step
        if mobile:
            s.text(x, yy + 14, name, "sans", 14.5); s.text(394, yy + 14, tag, "sans", 13, "mute", "end")
            by = yy + 22
        else:
            s.text(x - 14, yy + 13, name, "sans", 14.5, anchor="end"); s.text(x - 14, yy + 29, tag, "sans", 12.5, "mute", "end")
            by = yy + 5
        s.rect(x, by, w, 18, "new" if i == 0 else "old", r=3, cls="b", extra=f'style="transform-origin:{x}px 0;animation-delay:{i*.18:.2f}s"')
        s.text(x + w + 8, by + 14, str(n), "bold", 14)
    s.style(".b{animation:b 1.1s ease-out both}@keyframes b{from{transform:scaleX(0)}}")
    s.save(f"citations-{'mobile-' if mobile else ''}{theme}.svg")


if __name__ == "__main__":
    counts, day = fetch(), dt.date.today()
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "citations.json").write_text(
        json.dumps({"source": "Crossref", "date": day.isoformat(), "counts": counts}, indent=2) + "\n")
    for th in THEMES:
        for mob in (False, True):
            draw(counts, day, th, mob)
    print(sum(counts.values()), "citations")

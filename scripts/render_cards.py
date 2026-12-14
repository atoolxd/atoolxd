"""Render the profile README cards (cards/*.svg) from data/contributions.json and data/portrait.txt.

Each card is a standalone SVG shown through <img> on GitHub, so it can only use what GitHub
allows there: inline CSS animation and fonts embedded as data URIs (no JS, no external requests).
Stdlib only, so the daily Action needs no extra installs.
Palette = atulkharel.com.np tokens. Fonts = Geist / Geist Mono (SIL OFL), subset in fonts/.
"""
import base64
import datetime
import json
import os
import sys
import textwrap
from html import escape

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

BG, BORDER, TEXT, ACCENT = "#160f12", "#4e3c44", "#f4ecef", "#d67ea9"
LEVELS = ["#2e2328", "#603e4f", "#8a556f", "#b46c8f", ACCENT]  # empty -> accent
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
# hero portrait glyphs, sorted by measured Geist Mono ink coverage; each glyph gets its own tone (dim mauve -> rose white).
# make_portrait.py picks the glyph whose coverage x tone brightness matches the photo, so change both lists together.
PORTRAIT = ".:~!+*coa#%B$@"
PORTRAIT_TONES = ["#6a5660", "#77636d", "#846f7a", "#917c86", "#9e8893", "#ab95a0", "#b8a2ad",
                  "#c3acb7", "#cab5bf", "#d1bec7", "#d8c6cf", "#e0cfd7", "#e7d7df", "#eee0e7"]
FONTS = {
    "sans": ("Geist", 400, "geist-400.woff"),
    "sans-b": ("Geist", 600, "geist-600.woff"),
    "mono": ("Geist Mono", 400, "geistmono-400.woff"),
}
BASE_CSS = (
    "text{font-family:Geist,system-ui,sans-serif;fill:#f4ecef}"
    ".mono{font-family:'Geist Mono',ui-monospace,monospace}"
    ".b{font-weight:600}.m{fill-opacity:.62}.a{fill:#d67ea9}"
    "@keyframes in{from{opacity:0}to{opacity:1}}"
    "@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}"
    "@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)


def font_css(*keys):
    css = []
    for key in keys:
        family, weight, name = FONTS[key]
        with open(os.path.join(ROOT, "fonts", name), "rb") as f:
            data = base64.b64encode(f.read()).decode()
        css.append(f"@font-face{{font-family:'{family}';font-weight:{weight};"
                   f"src:url(data:font/woff;base64,{data}) format('woff')}}")
    return "".join(css)


def svg(w, h, title, body, fonts, css=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>'
        f"<style>{font_css(*fonts)}{BASE_CSS}{css}</style>"
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="14" fill="{BG}" stroke="{BORDER}"/>'
        f"{body}</svg>\n"
    )


def text(x, y, s, size, cls="", attrs=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" class="{cls}"{attrs}>{escape(s)}</text>'


def wrap(s, size, width):
    # shortcut: ~0.5em per char (measured Geist prose ≈ 0.45em) instead of real glyph widths; fine for short card copy
    per = max(1, int(width / (size * 0.5)))
    lines = []
    for segment in s.split(" · "):  # prefer breaking at the separators, never leave one dangling at a line end
        parts = textwrap.wrap(segment, per, break_on_hyphens=False)
        if lines and parts and len(lines[-1]) + 3 + len(parts[0]) <= per:
            lines[-1] += " · " + parts.pop(0)
        lines += parts
    return lines


def hero(portrait):
    w, h = 880, 400
    box = h  # portrait bleeds to the card's top, left and bottom edges; make_portrait fades the shoulders out
    rows, cols = len(portrait), max((len(r) for r in portrait), default=1)
    fs = min(box / (cols * 0.6), box / rows) if rows else 10  # Geist Mono advance = 0.6em; 1em rows leave no gaps
    art = []
    for i, row in enumerate(portrait):
        layers = []
        for k, ch in enumerate(PORTRAIT):
            line = "".join(c if c == ch else " " for c in row).rstrip()
            run = line.lstrip()
            if run:  # skip the leading spaces via x: keeps the SVG small
                # textLength pins the run to exact cells: browsers round tiny glyph advances, so layers would drift apart
                layers.append(text(f"{(len(line) - len(run)) * 0.6 * fs:.2f}", f"{(i + 0.8) * fs:.2f}", run,
                                   f"{fs:.2f}", f"mono p t{k}", f' xml:space="preserve" textLength="'
                                   f'{len(run) * 0.6 * fs:.2f}" lengthAdjust="spacing"'))
        art.append(f'<g class="r" style="animation-delay:{i * 14}ms">{"".join(layers)}</g>')

    x, tw = box + 16, w - (box + 16) - 32
    summary = wrap("3 years taking projects from proposal to delivery in Python, Django and Next.js. "
                   "Now owning a live threat-intelligence platform and moving into applied AI/ML.", 15, tw)
    info = [
        text(x, 120, "Atul Ballav Kharel", 40, "b"),
        text(x, 154, "Technical Project Manager · AI/ML Engineer", 19, "a"),
        text(x, 194, "Tech Lead of a task marketplace: post a task, hire a neighbour", 15),
        text(x, 216, "Lead Dev & PM @ Rocketeers", 15),
        text(x, 238, "M.Sc. AI/ML · from Nepal", 15, "m"),
    ] + [text(x, 276 + i * 22, line, 15, "m") for i, line in enumerate(summary)]
    # Geist Mono ligates %% ### ... ~~ into single glyphs, which would knock the portrait off its character grid
    css = (".p{white-space:pre;font-variant-ligatures:none}" + "".join(f".t{k}{{fill:{c}}}" for k, c in enumerate(PORTRAIT_TONES))
           + ".r{animation:in .35s ease-out both}.info{animation:rise .7s .3s ease-out both}")
    return svg(w, h, "Atul Ballav Kharel, Technical Project Manager and AI/ML Engineer",
               "".join(art) + f'<g class="info">{"".join(info)}</g>', ("sans", "sans-b", "mono"), css)


def heatmap(data):
    w, h, cell, step, gy = 880, 224, 12, 15, 72
    days = data["days"]
    start = datetime.date.fromisoformat(days[0]["date"]) if days else datetime.date.today()
    offset = (start.weekday() + 1) % 7  # GitHub columns start on Sunday
    cols, months = {}, {}
    for d in days:
        date = datetime.date.fromisoformat(d["date"])
        col = ((date - start).days + offset) // 7
        row = (date.weekday() + 1) % 7
        cols.setdefault(col, []).append(
            f'<rect x="{col * step}" y="{row * step}" width="{cell}" height="{cell}" rx="2.5" '
            f'fill="{LEVELS[max(0, min(4, d["level"]))]}"/>')
        if date.day == 1:
            months[col] = MONTHS[date.month - 1]
    ncols = max(cols, default=52) + 1
    gx = (w - (ncols * step - (step - cell))) / 2

    grid = "".join(f'<g class="c" style="animation-delay:{c * 14}ms">{"".join(r)}</g>' for c, r in sorted(cols.items()))
    labels = "".join(text(c * step, -10, m, 11, "mono m") for c, m in months.items())
    stamp = f"refreshed {data['updated']}"
    stats = [f"{data['current_streak']}-day streak", f"longest {data['longest_streak']}"]
    if data["busiest"]["count"]:
        stats.append(f"best day {data['busiest']['count']} on {data['busiest']['date']}")
    body = (
        text(gx, 40, "Contributions", 17, "b")
        + f'<circle class="live" cx="{w - gx - len(stamp) * 7.2 - 12}" cy="35.5" r="3.5" fill="{ACCENT}"/>'
        + text(w - gx, 40, stamp, 12, "mono m", ' text-anchor="end"')
        + f'<g transform="translate({gx:.1f},{gy})">{labels}{grid}</g>'
        + f'<text x="{gx}" y="{h - 26}" font-size="14"><tspan class="b">{data["total"]}</tspan>'
        + f'<tspan class="m"> contributions in the last year · {escape(" · ".join(stats))}</tspan></text>'
    )
    css = ".c{animation:rise .4s ease-out both}.live{animation:pulse 2s ease-in-out infinite}"
    return svg(w, h, f"{data['total']} GitHub contributions in the last year", body, ("sans", "sans-b", "mono"), css)


def tile(label, value, caption):
    w, h = 284, 160
    lines = wrap(caption, 13.5, w - 48)
    body = text(24, 40, label, 15, "b a") + text(24, 96, value, 44, "b") + "".join(
        text(24, 124 + i * 18, line, 13.5, "m") for i, line in enumerate(lines))
    return svg(w, h, f"{label}: {value} {caption}", body, ("sans", "sans-b"))


def title(s):
    return svg(880, 56, s, text(24, 36, s, 20, "b"), ("sans-b",))


def project(name, role, blurb, link):
    w, h = 434, 176
    lines = wrap(blurb, 14, w - 48)
    body = (text(24, 44, name, 20, "b") + text(24, 68, role, 14, "a")
            + "".join(text(24, 100 + i * 20, line, 14, "m") for i, line in enumerate(lines))
            + text(24, h - 24, f"{link} ↗", 12.5, "mono m"))
    return svg(w, h, f"{name}, {role}: {blurb}", body, ("sans", "sans-b", "mono"))


def render_all(data, portrait, out_dir):
    cards = {
        "hero.svg": hero(portrait),
        "heatmap.svg": heatmap(data),
        "tile-ship.svg": tile("Ship", "15+", "live sites shipped for clients"),
        "tile-code.svg": tile("Code", str(data["total"]), "contributions in the last year"),
        "tile-research.svg": tile("Research", "Edge LLMs", "WASM inference benchmark · M.Sc. AI/ML"),
        "title-building.svg": title("What I'm building"),
        "project-zubbla.svg": project("Zubbla", "Tech Lead",
                                      "Post a task, hire a neighbour. Task marketplace on web, iOS and Android.",
                                      "zubbla.com"),
        "project-rocketeers.svg": project("Rocketeers Consultation Group", "Lead Dev & PM",
                                          "Rebuilt rocketeers.com.au; run delivery for Wavense and Zubbla.",
                                          "rocketeers.com.au"),
        "project-wavense.svg": project("Wavense", "Technical owner",
                                       "Threat-intel platform: CVE pipeline from NIST NVD via n8n into Django REST + PostgreSQL.",
                                       "wavense.com"),
        "project-wasm.svg": project("wasm-slm-edge-cloud-bench", "Research",
                                    "Quantized small-LLM inference via WasmEdge / WASI-NN, edge vs cloud.",
                                    "github.com/atoolxd/wasm-slm-edge-cloud-bench"),
    }
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for name, content in cards.items():
        path = os.path.join(out_dir, name)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        paths.append(path)
    return paths


def main():
    with open(os.path.join(ROOT, "data", "contributions.json"), encoding="utf-8") as f:
        data = json.load(f)
    with open(os.path.join(ROOT, "data", "portrait.txt"), encoding="utf-8") as f:
        portrait = f.read().splitlines()
    paths = render_all(data, portrait, os.path.join(ROOT, "cards"))
    print(f"rendered {len(paths)} cards")
    return 0


if __name__ == "__main__":
    sys.exit(main())

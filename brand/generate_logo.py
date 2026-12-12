"""
Generate the GOVERN.AI logo family as clean SVG files.

The mark is a vector redraw of the original raster logo (shield: Anthera "A"
on the upper left, silver bands on the lower left, circuit traces on the
right). The "A" reuses the exact geometry and gradient of the official Anthera
mark (antherasystems-site: client/public/anthera-mark.svg), so the product
logo stays in the Anthera family, like the other product logos.

The wordmark is set in Space Grotesk Bold and converted to outlines, so the
SVGs render identically everywhere without loading any font.

Usage (from the repository root):
    pip install fonttools brotli
    python brand/generate_logo.py
Requires frontend/node_modules (yarn install) for the Space Grotesk font file.
Writes to frontend/public/brand/ and frontend/public/favicon.svg.
"""
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "frontend" / "public" / "brand"
FONT_DIR = ROOT / "frontend" / "node_modules" / "@fontsource"
FONT_BOLD = FONT_DIR / "space-grotesk" / "files" / "space-grotesk-latin-700-normal.woff2"
FONT_MED = FONT_DIR / "space-grotesk" / "files" / "space-grotesk-latin-500-normal.woff2"

# Anthera brand gradient (official): #D6F3FC -> #6FC3F6 -> #2F82E0 -> #0E48B8
ANTHERA_STOPS = [(0, "#D6F3FC"), (0.28, "#6FC3F6"), (0.62, "#2F82E0"), (1, "#0E48B8")]


def stops(items):
    return "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in items)


# ── Mark (coordinates are those of the official Anthera mark) ───────────────
# Shield axis: x = 770 (apex of the "A"). Shield tip at (770, 700).
AXIS = 770
GAP = 9  # half width of the dark gap along the axis

ANTHERA_LEFT = ("M742,185 C715,245 680,310 637,375 C612,412 588,445 563,478 "
                "C552,493 575,513 598,502 C660,468 740,440 805,440 C830,441 850,447 867,455 "
                "L822,395 C760,392 690,405 638,435 C680,370 740,280 787,178 "
                "C796,158 772,152 758,158 C750,163 746,172 742,185 Z M641,433 L586,477 L637,441 Z")
ANTHERA_ARC = ("M563,478 C552,493 575,513 598,502 C660,468 740,440 805,440 C830,441 850,447 867,455 "
               "L822,395 C760,392 690,405 638,435 L586,477 Z")
ANTHERA_SHEEN = "M645,446 C695,420 760,408 818,410 L814,397 C760,394 690,406 638,435 Z"
ANTHERA_RIGHT = ("M796,205 L781,247 C800,300 830,370 880,450 C897,475 910,492 920,502 "
                 "C935,516 963,512 967,495 C970,485 964,477 956,466 C918,412 876,352 846,305 "
                 "C828,272 810,238 796,205 Z")
ANTHERA_CORE = "M769,284 C755,315 735,355 710,387 C740,378 780,372 812,374 C795,345 780,315 769,284 Z"

# Shield outline (outer edge), left and right halves meeting at the tip.
SHIELD_LEFT_EDGE = "M582,500 C590,585 660,655 770,700"
SHIELD_RIGHT_EDGE = "M968,300 C972,470 905,615 770,700"

# Area of the silver bands: lower-left quarter, under the arc of the "A".
SILVER_CLIP = (f"M576,505 C620,478 700,452 {AXIS - GAP},449 L{AXIS - GAP},700 "
               "L760,700 C650,655 585,590 576,505 Z")

# Circuit traces (right half): polylines starting at the axis, ending in a node.
TRACES = [
    # (points, node)
    ([(AXIS + GAP + 6, 405), (898, 342), (898, 292)], (898, 274)),
    ([(AXIS + GAP + 6, 468), (926, 384)], (942, 375)),
    ([(AXIS + GAP + 6, 532), (880, 478), (918, 478)], (935, 478)),
    ([(AXIS + GAP + 6, 597), (850, 560), (850, 542)], (850, 525)),
]


def mark_defs(prefix: str, silver_dark: bool) -> str:
    silver = ([(0, "#F2F5F9"), (0.55, "#D5DCE5"), (1, "#A9B4C3")] if silver_dark
              else [(0, "#64748B"), (1, "#334155")])
    return f"""
    <linearGradient id="{prefix}gLeft" x1="770" y1="158" x2="600" y2="505" gradientUnits="userSpaceOnUse">{stops(ANTHERA_STOPS)}</linearGradient>
    <linearGradient id="{prefix}gArc" x1="598" y1="470" x2="867" y2="420" gradientUnits="userSpaceOnUse">{stops([(0, "#0F4BBA"), (0.55, "#2E86E2"), (1, "#0A3DA8")])}</linearGradient>
    <linearGradient id="{prefix}gRight" x1="800" y1="205" x2="950" y2="510" gradientUnits="userSpaceOnUse">{stops([(0, "#3A8DE2"), (0.45, "#58B6F3"), (0.8, "#1F68D0"), (1, "#0D44B4")])}</linearGradient>
    <linearGradient id="{prefix}gCore" x1="769" y1="284" x2="735" y2="390" gradientUnits="userSpaceOnUse">{stops([(0, "#7CCBF8"), (0.5, "#3C95E6"), (1, "#1552C4")])}</linearGradient>
    <linearGradient id="{prefix}gSheen" x1="0" y1="396" x2="0" y2="420" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#A8DCFB" stop-opacity="0.45"/><stop offset="1" stop-color="#A8DCFB" stop-opacity="0"/></linearGradient>
    <linearGradient id="{prefix}gCircuit" x1="790" y1="210" x2="900" y2="700" gradientUnits="userSpaceOnUse">{stops([(0, "#6FC3F6"), (0.45, "#2F82E0"), (1, "#0E48B8")])}</linearGradient>
    <linearGradient id="{prefix}gSilver" x1="600" y1="450" x2="760" y2="700" gradientUnits="userSpaceOnUse">{stops(silver)}</linearGradient>
    <clipPath id="{prefix}cLeft"><rect x="500" y="100" width="{AXIS - GAP - 500}" height="700"/></clipPath>
    <clipPath id="{prefix}cRightLeg"><path d="M{AXIS + GAP},150 L900,150 L900,330 C860,345 820,372 {AXIS + GAP},392 Z"/></clipPath>
    <clipPath id="{prefix}cSilver"><path d="{SILVER_CLIP}"/></clipPath>"""


def mark_body(prefix: str) -> str:
    p = prefix
    traces = []
    for pts, (nx, ny) in TRACES:
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        traces.append(f'<path d="{d}"/>')
        traces.append(f'<circle cx="{nx}" cy="{ny}" r="17" fill="url(#{p}gCircuit)" stroke="none"/>')
    bands = "".join(
        f'<rect x="560" y="{y}" width="220" height="24" transform="rotate(-8 {AXIS} {y})"/>'
        for y in (486, 540, 594, 648)
    )
    return f"""
    <g clip-path="url(#{p}cLeft)">
      <path d="{ANTHERA_LEFT}" fill="url(#{p}gLeft)" fill-rule="evenodd"/>
      <path d="{ANTHERA_ARC}" fill="url(#{p}gArc)"/>
      <path d="{ANTHERA_SHEEN}" fill="url(#{p}gSheen)"/>
      <path d="{ANTHERA_CORE}" fill="url(#{p}gCore)"/>
    </g>
    <g clip-path="url(#{p}cRightLeg)">
      <path d="{ANTHERA_RIGHT}" fill="url(#{p}gRight)"/>
      <path d="{ANTHERA_LEFT}" fill="url(#{p}gLeft)" fill-rule="evenodd"/>
      <path d="{ANTHERA_CORE}" fill="url(#{p}gCore)"/>
    </g>
    <g fill="url(#{p}gSilver)" clip-path="url(#{p}cSilver)">{bands}</g>
    <path d="{SHIELD_LEFT_EDGE}" fill="none" stroke="url(#{p}gSilver)" stroke-width="22" stroke-linecap="round"/>
    <path d="{SHIELD_RIGHT_EDGE}" fill="none" stroke="url(#{p}gCircuit)" stroke-width="22" stroke-linecap="round"/>
    <g fill="none" stroke="url(#{p}gCircuit)" stroke-width="14" stroke-linecap="round" stroke-linejoin="round">{"".join(traces)}</g>
    <circle cx="968" cy="284" r="17" fill="url(#{p}gCircuit)"/>"""


MARK_BOX = (540, 140, 450, 580)  # x, y, w, h of the mark in its own coordinates


# ── Text to outlines ─────────────────────────────────────────────────────────
def text_path(font_file: Path, text: str, size: float, x: float, baseline: float, tracking: float = 0.0):
    font = TTFont(str(font_file))
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    scale = size / upm
    hmtx = font["hmtx"]
    paths, cursor = [], x
    for ch in text:
        if ch == " ":
            cursor += hmtx["space"][0] * scale + tracking
            continue
        name = cmap[ord(ch)]
        pen = SVGPathPen(glyphs)
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, cursor, baseline)))
        paths.append(pen.getCommands())
        cursor += hmtx[name][0] * scale + tracking
    return " ".join(paths), cursor - tracking


def fmt(d: str) -> str:
    # Round numbers to 1 decimal to keep files small.
    import re
    return re.sub(r"-?\d+\.\d+", lambda m: f"{float(m.group()):.1f}".rstrip("0").rstrip("."), d)


def svg(view_box, body, title, width=None, height=None):
    vb = " ".join(str(round(v, 1)) for v in view_box)
    size = f' width="{width}" height="{height}"' if width else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}"{size} role="img" aria-label="{title}">'
            f"<title>{title}</title>{body}</svg>\n")


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    mx, my, mw, mh = MARK_BOX

    # Mark only (dark bg / light bg)
    for name, dark in (("governai-mark.svg", True), ("governai-mark-light.svg", False)):
        body = f"<defs>{mark_defs('m', dark)}</defs>{mark_body('m')}"
        (OUT / name).write_text(svg((mx, my, mw, mh), body, "GOVERN.AI"))

    # Favicon: mark on a navy rounded square, readable on any tab colour.
    pad = 70
    side = max(mw, mh) + 2 * pad
    fx, fy = mx + mw / 2 - side / 2, my + mh / 2 - side / 2
    fav = (f"<defs>{mark_defs('f', True)}"
           f'<radialGradient id="fBg" cx="{fx + side / 2}" cy="{fy + side * 0.4}" r="{side * 0.75}" gradientUnits="userSpaceOnUse">'
           f'<stop offset="0" stop-color="#0E1428"/><stop offset="1" stop-color="#070A16"/></radialGradient></defs>'
           f'<rect x="{fx}" y="{fy}" width="{side}" height="{side}" rx="{side * 0.22}" fill="url(#fBg)"/>'
           f"{mark_body('f')}")
    favicon = svg((fx, fy, side, side), fav, "GOVERN.AI")
    (OUT / "governai-favicon.svg").write_text(favicon)
    (ROOT / "frontend" / "public" / "favicon.svg").write_text(favicon)

    # Lockup: mark + wordmark "GOVERN.AI" + signature "by ANTHERA"
    size = 300
    tx = mx + mw + 70
    base = my + mh / 2 + size * 0.36
    d_gov, end_gov = text_path(FONT_BOLD, "GOVERN", size, tx, base, tracking=-4)
    d_ai, end_ai = text_path(FONT_BOLD, ".AI", size, end_gov - 4, base, tracking=-4)
    sig_size = 74
    sig_base = base + 150
    d_by, end_by = text_path(FONT_MED, "by", sig_size, tx + 4, sig_base)
    d_anth, end_anth = text_path(FONT_MED, "ANTHERA", sig_size, end_by + 34, sig_base, tracking=18)
    width = max(end_ai, end_anth) - mx + 40
    view = (mx, my, width, mh)

    for name, dark in (("governai-logo.svg", True), ("governai-logo-light.svg", False)):
        text_main = "#F2F5F9" if dark else "#0E1428"
        text_sig = "#9FB0C8" if dark else "#475569"
        ai_grad = ([(0, "#6FC3F6"), (1, "#2F82E0")] if dark else [(0, "#2F82E0"), (1, "#0E48B8")])
        body = (f"<defs>{mark_defs('l', dark)}"
                f'<linearGradient id="lAI" x1="{end_gov}" y1="{base - size}" x2="{end_ai}" y2="{base}" gradientUnits="userSpaceOnUse">{stops(ai_grad)}</linearGradient>'
                f'<linearGradient id="lSig" x1="{end_by}" y1="0" x2="{end_anth}" y2="0" gradientUnits="userSpaceOnUse">{stops(ANTHERA_STOPS[1:] if dark else ANTHERA_STOPS[2:])}</linearGradient>'
                f"</defs>{mark_body('l')}"
                f'<path d="{fmt(d_gov)}" fill="{text_main}"/>'
                f'<path d="{fmt(d_ai)}" fill="url(#lAI)"/>'
                f'<path d="{fmt(d_by)}" fill="{text_sig}"/>'
                f'<path d="{fmt(d_anth)}" fill="url(#lSig)"/>')
        (OUT / name).write_text(svg(view, body, "GOVERN.AI by ANTHERA"))

    # Compact lockup: mark + "GOVERN.AI" without the signature (headers, sidebars).
    compact_h = mh
    for name, dark in (("governai-logo-compact.svg", True), ("governai-logo-compact-light.svg", False)):
        text_main = "#F2F5F9" if dark else "#0E1428"
        ai_grad = ([(0, "#6FC3F6"), (1, "#2F82E0")] if dark else [(0, "#2F82E0"), (1, "#0E48B8")])
        cbase = my + mh / 2 + size * 0.36 - 10
        d_gov_c, end_gov_c = text_path(FONT_BOLD, "GOVERN", size, tx, cbase, tracking=-4)
        d_ai_c, end_ai_c = text_path(FONT_BOLD, ".AI", size, end_gov_c - 4, cbase, tracking=-4)
        body = (f"<defs>{mark_defs('c', dark)}"
                f'<linearGradient id="cAI" x1="{end_gov_c}" y1="{cbase - size}" x2="{end_ai_c}" y2="{cbase}" gradientUnits="userSpaceOnUse">{stops(ai_grad)}</linearGradient>'
                f"</defs>{mark_body('c')}"
                f'<path d="{fmt(d_gov_c)}" fill="{text_main}"/><path d="{fmt(d_ai_c)}" fill="url(#cAI)"/>')
        (OUT / name).write_text(svg((mx, my, end_ai_c - mx + 30, compact_h), body, "GOVERN.AI"))

    # Wordmark only (no mark), for tight spaces.
    for name, dark in (("governai-wordmark.svg", True), ("governai-wordmark-light.svg", False)):
        text_main = "#F2F5F9" if dark else "#0E1428"
        ai_grad = ([(0, "#6FC3F6"), (1, "#2F82E0")] if dark else [(0, "#2F82E0"), (1, "#0E48B8")])
        body = (f'<defs><linearGradient id="wAI" x1="{end_gov}" y1="{base - size}" x2="{end_ai}" y2="{base}" gradientUnits="userSpaceOnUse">{stops(ai_grad)}</linearGradient></defs>'
                f'<path d="{fmt(d_gov)}" fill="{text_main}"/><path d="{fmt(d_ai)}" fill="url(#wAI)"/>')
        (OUT / name).write_text(svg((tx - 10, base - size * 0.78, end_ai - tx + 20, size * 0.82), body, "GOVERN.AI"))

    # Tile: full lockup on the Anthera navy background. Same file name that the
    # antherasystems.com repo expects in client/public/products/ (govern-ai.svg).
    pad_x, pad_y = 120, 110
    tile_view = (mx - pad_x, my - pad_y, width + 2 * pad_x, mh + 2 * pad_y)
    tx0, ty0, tw, th = tile_view
    tile_body = (f"<defs>{mark_defs('t', True)}"
                 f'<radialGradient id="tBg" cx="{tx0 + tw * 0.35}" cy="{ty0 + th * 0.4}" r="{tw * 0.8}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#0E1428"/><stop offset="1" stop-color="#070A16"/></radialGradient>'
                 f'<linearGradient id="tAI" x1="{end_gov}" y1="{base - size}" x2="{end_ai}" y2="{base}" gradientUnits="userSpaceOnUse">{stops([(0, "#6FC3F6"), (1, "#2F82E0")])}</linearGradient>'
                 f'<linearGradient id="tSig" x1="{end_by}" y1="0" x2="{end_anth}" y2="0" gradientUnits="userSpaceOnUse">{stops(ANTHERA_STOPS[1:])}</linearGradient></defs>'
                 f'<rect x="{tx0}" y="{ty0}" width="{tw}" height="{th}" rx="64" fill="url(#tBg)"/>'
                 f"{mark_body('t')}"
                 f'<path d="{fmt(d_gov)}" fill="#F2F5F9"/><path d="{fmt(d_ai)}" fill="url(#tAI)"/>'
                 f'<path d="{fmt(d_by)}" fill="#9FB0C8"/><path d="{fmt(d_anth)}" fill="url(#tSig)"/>')
    tile = svg(tile_view, tile_body, "GOVERN.AI by ANTHERA")
    (OUT / "governai-logo-tile.svg").write_text(tile)
    site = ROOT / "brand" / "antherasystems-site"
    site.mkdir(exist_ok=True)
    (site / "govern-ai.svg").write_text(tile)

    for f in sorted(OUT.glob("*.svg")):
        print(f"{f.relative_to(ROOT)}  {f.stat().st_size:,} bytes")


if __name__ == "__main__":
    build()

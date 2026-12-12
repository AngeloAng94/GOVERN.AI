# GOVERN.AI — brand assets

Vector redraw of the original GOVERN.AI logo (`source/governai-logo-original.png`,
raster), aligned with the ANTHERA family:

- **Mark**: a shield. Upper left is the ANTHERA "A", drawn with the exact
  geometry and gradient of the official ANTHERA mark
  (`#D6F3FC → #6FC3F6 → #2F82E0 → #0E48B8`, diagonal from the top left), cut
  along the shield axis. Lower left: silver bands. Right: circuit traces and
  nodes in the ANTHERA blue gradient.
- **Wordmark**: "GOVERN" + ".AI" (blue gradient) in Space Grotesk Bold,
  converted to outlines (no font is needed to display the SVG).
- **Signature**: "by ANTHERA" under the wordmark in the full lockup.

## Files

Served by the app from `frontend/public/brand/` (no external CDN):

| File | Use |
|------|-----|
| `governai-logo.svg` / `-light.svg` | Full lockup with "by ANTHERA" — dark / light backgrounds |
| `governai-logo-compact.svg` / `-light.svg` | Mark + wordmark, for small sizes (header, sidebar) |
| `governai-mark.svg` / `-light.svg` | Mark only |
| `governai-wordmark.svg` / `-light.svg` | Wordmark only |
| `governai-logo-tile.svg` | Full lockup on the ANTHERA navy tile |
| `governai-favicon.svg` (= `/favicon.svg`) | Favicon: mark on a navy rounded square |
| `governai-icon-192.png`, `-512.png` | PNG icons |
| `anthera-mark.svg` | Official ANTHERA mark, copied from the antherasystems-site repo |

Also generated: `/favicon-16.png`, `/favicon-32.png`, `/apple-touch-icon.png`,
`backend/assets/governai-logo.png` (PDF exports, dark header) and
`backend/assets/governai-logo-light.png` (manuals, white pages).

`antherasystems-site/govern-ai.svg` is the product logo for the ANTHERA website
repository: copy it to `client/public/products/govern-ai.svg` there (the site
picks it up automatically through `ProductLogo`).

## Regenerating

From the repository root, after `yarn install` in `frontend/` (for the Space
Grotesk font files):

```bash
pip install fonttools brotli
```

```bash
python brand/generate_logo.py
```

```bash
node brand/render_png.js
```

The second script needs Playwright with Chromium.

## Palette and type (from antherasystems.com)

| Token | Value |
|-------|-------|
| Navy background | `#070A16` → `#0E1428` |
| Blue | `oklch(0.63 0.19 260)` ≈ `#3B82F6` |
| Indigo | `oklch(0.55 0.22 280)` ≈ `#6366F1` |
| Cyan | `oklch(0.72 0.15 200)` |
| Logo gradient | `#D6F3FC → #6FC3F6 → #2F82E0 → #0E48B8` |
| Fonts | Space Grotesk (titles), Inter (text), JetBrains Mono (technical labels) — self-hosted via `@fontsource` |

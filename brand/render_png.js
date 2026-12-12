/*
 * Render the PNG fallbacks from the SVG sources (run after generate_logo.py).
 *
 *   node brand/render_png.js      (from the repository root; needs `playwright`)
 *
 * Outputs:
 *   frontend/public/favicon-32.png, favicon-16.png, apple-touch-icon.png (180),
 *   frontend/public/brand/governai-icon-192.png, governai-icon-512.png
 *   backend/assets/governai-logo.png        (lockup for dark PDF headers: exports)
 *   backend/assets/governai-logo-light.png  (lockup for white pages: manuals)
 */
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
const pub = (p) => path.join(ROOT, "frontend", "public", p);

const jobs = [
  { src: pub("favicon.svg"), out: pub("favicon-16.png"), w: 16, h: 16 },
  { src: pub("favicon.svg"), out: pub("favicon-32.png"), w: 32, h: 32 },
  { src: pub("favicon.svg"), out: pub("apple-touch-icon.png"), w: 180, h: 180 },
  { src: pub("favicon.svg"), out: pub("brand/governai-icon-192.png"), w: 192, h: 192 },
  { src: pub("favicon.svg"), out: pub("brand/governai-icon-512.png"), w: 512, h: 512 },
  { src: pub("brand/governai-logo.svg"), out: path.join(ROOT, "backend", "assets", "governai-logo.png"), h: 160 },
  { src: pub("brand/governai-logo-light.svg"), out: path.join(ROOT, "backend", "assets", "governai-logo-light.png"), h: 240 },
];

(async () => {
  const browser = await chromium.launch();
  for (const job of jobs) {
    const svg = fs.readFileSync(job.src, "utf8");
    const [, , vw, vh] = svg.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);
    const h = job.h;
    const w = job.w || Math.round((vw / vh) * h);
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    const inner = svg.replace("<svg ", `<svg width="${w}" height="${h}" `);
    await page.setContent(`<html><body style="margin:0;background:transparent">${inner}</body></html>`);
    fs.mkdirSync(path.dirname(job.out), { recursive: true });
    await page.screenshot({ path: job.out, omitBackground: true, clip: { x: 0, y: 0, width: w, height: h } });
    await page.close();
    console.log(`${path.relative(ROOT, job.out)}  ${w}x${h}`);
  }
  await browser.close();
})();

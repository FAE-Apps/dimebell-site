// Makes assets/share.png (link previews) and assets/ring.png (home page phone).
// Usage: node tools/make_images.mjs [screenshot.png]   (needs playwright)
// The screenshot is the fees-on ringing screen, by default store frame 02 in the app repo at ../dimebell.
// Use the frame from the version the site describes: it shows the late-fee time.
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const root = path.resolve(import.meta.dirname, '..');
const shot = path.resolve(process.argv[2] ?? path.join(root, '../dimebell/store_metadata/screenshots/en-US/02.png'));
const shotUrl = `data:image/png;base64,${readFileSync(shot, 'base64')}`;

// Where the phone sits in the 1320x2868 store screenshot, and its corner radius.
const phone = { x: 175, y: 676, w: 970, h: 2046, r: 118 };
const crop = (w) => {
  const k = w / phone.w;
  return `width:${w}px;height:${Math.round(phone.h * k)}px;border-radius:${phone.r * k}px;` +
    `background:url(${shotUrl}) ${-phone.x * k}px ${-phone.y * k}px/${1320 * k}px auto no-repeat`;
};

// A coin crosses the phone's left edge in the store screenshot; cover it with the mirrored right edge.
const phoneHtml = (w, pos = 'position:relative') => `<div id="p" style="${pos};${crop(w)}">
  <div style="position:absolute;inset:0;${crop(w)};transform:scaleX(-1);clip-path:inset(8% 0 40% 88%)"></div></div>`;

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });

await page.setContent(`<body style="margin:0">${phoneHtml(560)}`);
await page.locator('#p').screenshot({ path: `${root}/assets/ring.png`, omitBackground: true });

await page.setContent(`<body style="margin:0;width:1200px;height:630px;overflow:hidden;position:relative;
  background:linear-gradient(100deg,#13111b 0%,#2a2280 70%,#3b2f9e 100%);font-family:Inter,sans-serif;color:#fff">
  <div style="position:absolute;left:80px;top:170px;font-size:104px;line-height:108px;font-weight:800;letter-spacing:-3px">
    Snooze costs<br><span style="color:#f2c14e">a dime.</span></div>
  <div style="position:absolute;left:84px;top:430px;font-size:36px;font-weight:500;color:#d9d3ee">Dimebell, an alarm clock for iPhone</div>
  ${phoneHtml(330, 'position:absolute;left:790px;top:-34px')}`);
await page.screenshot({ path: `${root}/assets/share.png` });
await browser.close();

// Fewer colors keep both files small enough for link previews.
for (const f of ['ring.png', 'share.png']) execFileSync('convert', [`${root}/assets/${f}`, '-colors', '256', `PNG8:${root}/assets/${f}`]);

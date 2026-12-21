// Render an animation page to MP4 (or PNG stills) with Playwright + ffmpeg.
//   node render.js                                   -> index.html + music.wav -> birthday.mp4
//   node render.js --page index26.html --audio music26.wav --out private/birthday26.mp4
//   node render.js --page index26.html --stills 1,5,12      -> still_<t>.png
//   --name "..." adds a name (index.html only)
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');

const opt = { page: 'index.html', audio: 'music.wav', out: 'birthday.mp4', name: '', stills: null };
const a = process.argv.slice(2);
for (let i = 0; i < a.length; i += 2) opt[a[i].replace(/^--/, '')] = a[i + 1];
const stills = opt.stills ? opt.stills.split(',').map(Number) : null;

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.resolve(__dirname, opt.page) + '?render=1&name=' + encodeURIComponent(opt.name));
  await page.addStyleTag({ content: 'canvas{height:1920px!important;width:1080px!important}' });
  await page.evaluate(async () => {
    await document.fonts.load('800 64px Cairo');
    await document.fonts.load('330px Lalezar');
    await document.fonts.ready;
    if (window.photoReady) await window.photoReady;
  });
  const canvas = await page.$('canvas');

  if (stills) {
    for (const t of stills) {
      await page.evaluate((t) => window.draw(t), t);
      await canvas.screenshot({ path: path.resolve(__dirname, `still_${t}.png`) });
    }
    await browser.close();
    return;
  }

  const fps = 30, total = await page.evaluate(() => window.TOTAL), N = Math.round(fps * total);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    '-i', path.resolve(__dirname, opt.audio), '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', path.resolve(__dirname, opt.out)],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = 0; f < N; f++) {
    await page.evaluate((t) => window.draw(t), f / fps);
    const buf = await canvas.screenshot({ type: 'jpeg', quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (f % 90 === 0) console.log(`frame ${f}/${N}`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await browser.close();
  console.log('done ->', opt.out);
})();

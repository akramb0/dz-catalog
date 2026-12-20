// Usage:
//   node render.js [name] [out.mp4]            -> renders the full video
//   node render.js --stills "1,6,11,15,19,23" [name]  -> PNG stills for checking
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');

(async () => {
  const args = process.argv.slice(2);
  const stills = args[0] === '--stills' ? args[1].split(',').map(Number) : null;
  const name = (stills ? args[2] : args[0]) || '';
  const out = (stills ? null : args[1]) || 'birthday.mp4';

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.resolve(__dirname, 'index.html') + '?render=1&name=' + encodeURIComponent(name));
  await page.addStyleTag({ content: 'canvas{height:1920px!important;width:1080px!important}' });
  await page.evaluate(async () => {
    await document.fonts.load('800 64px Cairo');
    await document.fonts.load('100px Lalezar');
    await document.fonts.ready;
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
    '-i', path.resolve(__dirname, 'music.wav'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = 0; f < N; f++) {
    await page.evaluate((t) => window.draw(t), f / fps);
    const buf = await canvas.screenshot({ type: 'jpeg', quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (f % 90 === 0) console.log(`frame ${f}/${N}`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await browser.close();
  console.log('done ->', out);
})();

// 2D 차트 장면을 MP4로 렌더링한다.
// 사용법: node modules/motion.js projects/2026-12-housing [장면id ...]
// 필요: Node 18+, playwright (npm i playwright && npx playwright install chromium), ffmpeg
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const FPS = 30;
const SECONDS = 6; // 애니메이션은 4.5초 안에 끝난다. 음성이 더 길면 render.py가 마지막 프레임을 늘린다.

async function main() {
  const projectDir = path.resolve(process.argv[2] || '.');
  const only = new Set(process.argv.slice(3));
  const { scenes } = JSON.parse(fs.readFileSync(path.join(projectDir, 'scenes.json'), 'utf8'));
  const outDir = path.join(projectDir, 'assets', 'charts');
  fs.mkdirSync(outDir, { recursive: true });
  const page_url = 'file://' + path.resolve(__dirname, '..', 'templates', 'charts', 'chart.html');

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.goto(page_url);
  await page.evaluate(() => document.fonts.ready);

  for (const s of scenes) {
    if (s.visual !== 'chart' || (only.size && !only.has(s.id))) continue;
    const chart = { ...s.chart, example: /예시/.test((s.chart.label || '') + (s.chart.heading || '')) };
    const out = path.join(outDir, `${s.id}.mp4`);
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-',
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'veryfast', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = 0; i < FPS * SECONDS; i++) {
      await page.evaluate(([c, t]) => window.renderScene(c, t), [chart, i / FPS]);
      const buf = await page.screenshot({ type: 'png' });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    }
    ff.stdin.end();
    await new Promise((res, rej) => ff.on('close', code => (code === 0 ? res() : rej(new Error(`ffmpeg ${code}`)))));
    // 미리보기용 썸네일(마지막 프레임)
    await page.screenshot({ path: path.join(outDir, `${s.id}.png`) });
    console.log('rendered', s.id);
  }
  // 이미지 장면: assets/images/<id>.png 가 아직 없으면 자리표시 PNG를 만든다
  const imgDir = path.join(projectDir, 'assets', 'images');
  const phDir = path.join(imgDir, '_placeholder');
  fs.mkdirSync(phDir, { recursive: true });
  for (const s of scenes) {
    if (s.visual !== 'image' || (only.size && !only.has(s.id))) continue;
    await page.evaluate(c => window.renderScene(c, 0), { template: 'placeholder', id: s.id, prompt: s.image_prompt });
    await page.screenshot({ path: path.join(phDir, `${s.id}.png`) });
  }

  await browser.close();
}

main().catch(e => { console.error(e); process.exit(1); });

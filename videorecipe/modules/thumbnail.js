// 썸네일 3안(A·B·C)을 1280x720 PNG로 만든다.
// 사용법: node modules/thumbnail.js projects/2026-12-housing
// 배경 이미지: assets/images/thumb-bg.png 가 있으면 깔고, 없으면 도시 실루엣을 그린다.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

async function main() {
  const project = path.resolve(process.argv[2] || '.');
  const outDir = path.join(project, 'output', 'meta');
  fs.mkdirSync(outDir, { recursive: true });
  const bgPath = path.join(project, 'assets', 'images', 'thumb-bg.png');
  const bg = fs.existsSync(bgPath) ? 'data:image/png;base64,' + fs.readFileSync(bgPath).toString('base64') : null;

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await page.goto('file://' + path.resolve(__dirname, '..', 'templates', 'thumbnail', 'thumbnail.html'));
  for (const layout of ['A', 'B', 'C']) {
    await page.evaluate(([l, b]) => window.renderThumb(l, b), [layout, bg]);
    // 폰트가 늦게 불러와지면 배지 폭이 틀리므로 로딩 후 한 번 더 그린다
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(([l, b]) => window.renderThumb(l, b), [layout, bg]);
    await page.screenshot({ path: path.join(outDir, `thumbnail-${layout}.png`) });
    console.log('thumbnail', layout);
  }
  await browser.close();
}

main().catch(e => { console.error(e); process.exit(1); });

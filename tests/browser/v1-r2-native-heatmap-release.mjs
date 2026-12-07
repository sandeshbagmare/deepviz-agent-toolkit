import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';

const [request, output] = process.argv.slice(2);
const {chromium} = createRequire(import.meta.url)('playwright');
const cases = JSON.parse(await fs.readFile(request, 'utf8'));
const browser = await chromium.launch({headless: true});
const results = [];
try {
  for (const item of cases) {
    const page = await browser.newPage({viewport: {width: item.width + 40, height: 800}});
    const errors = [], unexpected = [];
    page.on('pageerror', e => errors.push(String(e)));
    page.on('console', m => {if (m.type() === 'error') errors.push(m.text());});
    page.on('requestfailed', r => errors.push(r.failure()?.errorText));
    await page.route('**/*', async route => {
      if (route.request().url() === pathToFileURL(item.html).href) await route.continue();
      else {unexpected.push(route.request().url()); await route.abort();}
    });
    await page.goto(pathToFileURL(item.html).href);
    await page.evaluate(() => window.deepvizReady);
    const observed = await page.evaluate(async () => {
      const root = document.getElementById('chart-0'), full = root._fullLayout;
      const box = root.getBoundingClientRect(), xa = full.xaxis, ya = full.yaxis;
      const z = root.calcdata[0]?.[0]?.z;
      const cells = [];
      if (z) z.forEach((row, j) => row.forEach((v, i) => {
        if (Number.isFinite(v)) cells.push([i, j, v]);
      }));
      const image = root.querySelector('.heatmaplayer image');
      const edge_errors = [], value_alpha = [], empty_alpha = [], value_rgb = [];
      let raster = null;
      if (image) {
        const bounds = image.getBoundingClientRect(), decoded = new Image();
        decoded.src = image.getAttribute('href') || image.getAttributeNS('http://www.w3.org/1999/xlink', 'href');
        await decoded.decode();
        raster = [decoded.naturalWidth, decoded.naturalHeight];
        const canvas = document.createElement('canvas');
        [canvas.width, canvas.height] = raster;
        const ctx = canvas.getContext('2d', {willReadFrequently: true});
        ctx.drawImage(decoded, 0, 0);
        if (z.length <= 3) {
          const left = box.left + xa._offset + xa.l2p(-.5);
          const right = box.left + xa._offset + xa.l2p(xa._categories.length - .5);
          const top = box.top + ya._offset + ya.l2p(ya._categories.length - .5);
          const bottom = box.top + ya._offset + ya.l2p(-.5);
          edge_errors.push(Math.abs(bounds.left - left), Math.abs(bounds.right - right),
            Math.abs(bounds.top - top), Math.abs(bounds.bottom - bottom));
          z.forEach((row, j) => {
            for (let i = 0; i < xa._categories.length; i++) {
              const x = box.left + xa._offset + xa.l2p(i), y = box.top + ya._offset + ya.l2p(j);
              const px = Math.min(canvas.width - 1, Math.max(0, Math.floor((x - bounds.left) / bounds.width * canvas.width)));
              const py = Math.min(canvas.height - 1, Math.max(0, Math.floor((y - bounds.top) / bounds.height * canvas.height)));
              const pixel = [...ctx.getImageData(px, py, 1, 1).data];
              (Number.isFinite(row[i]) ? value_alpha : empty_alpha).push(pixel[3]);
              if (Number.isFinite(row[i])) value_rgb.push(pixel.slice(0, 3));
            }
          });
        }
      }
      const clipped = [...root.querySelectorAll('svg text')].filter(n => {
        const b = n.getBoundingClientRect();
        return n.textContent.trim() && b.width && b.height && (b.left < box.left - 1
          || b.right > box.right + 1 || b.top < box.top - 1 || b.bottom > box.bottom + 1);
      }).map(n => n.textContent);
      return {type: root._fullData[0].type, axis_types: [xa.type, ya.type], xs: xa._categories,
        ys: ya._categories, grid: z ? [z.length, Math.max(...z.map(r => r.length))] : null,
        cells, raster, edge_errors, value_alpha, value_rgb, empty_alpha, clipped, runtime: window.Plotly.version,
        domain: [root._fullData[0].zmin, root._fullData[0].zmax],
        colorbar: root.querySelector('.cbtitle')?.textContent,
        points: root.querySelectorAll('.scatterlayer path.point').length};
    });
    const runtime = await page.evaluate(() => [...document.scripts]
      .reduce((a, b) => a.length > b.textContent.length ? a : b.textContent, ''));
    observed.runtime_sha256 = createHash('sha256').update(runtime).digest('hex');
    await page.screenshot({path: path.join(output, `${item.id}.png`), fullPage: true});
    results.push({...observed, id: item.id, pid: process.pid, errors, unexpected});
    await page.close();
  }
  await fs.writeFile(path.join(output, 'observations.json'), JSON.stringify(results, null, 2));
} finally {
  await browser.close();
}

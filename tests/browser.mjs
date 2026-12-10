import assert from 'node:assert/strict';
import { execFileSync, spawn } from 'node:child_process';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const website = fileURLToPath(new URL('../website/', import.meta.url));
const { chromium, firefox, webkit } = createRequire(new URL('../website/package.json', import.meta.url))('playwright');
const browserType = { chromium, firefox, webkit }[process.env.AZIMUTH_BROWSER ?? 'chromium'];
const origin = process.env.AZIMUTH_TEST_ORIGIN ?? `http://127.0.0.1:${process.env.AZIMUTH_TEST_PORT ?? 4397}`;
const site = `${origin}/astronomical-azimuth/`;
const python = process.env.AZIMUTH_PYTHON ?? 'python';
const caseArgs = ['-m', 'tests.cases'];
if (process.env.AZIMUTH_INDEPENDENT_STARS === '1') caseArgs.push('--independent-stars');
const cases = JSON.parse(process.env.AZIMUTH_CASE_BASELINE
  ? (await readFile(process.env.AZIMUTH_CASE_BASELINE, 'utf8')).replace(/^\uFEFF/, '')
  : execFileSync(python, caseArgs, { cwd: root, encoding: 'utf8' }));
const preview = process.env.AZIMUTH_TEST_ORIGIN ? null : spawn(process.execPath, ['node_modules/astro/bin/astro.mjs', 'preview', '--host', '127.0.0.1', '--port', new URL(origin).port],
  { cwd: website, stdio: 'inherit', env: { ...process.env, ASTRO_TELEMETRY_DISABLED: '1' } });

async function waitForPreview() {
  for (let attempt = 0; attempt < 60 && (!preview || preview.exitCode === null); attempt++) {
    try { if ((await fetch(site)).ok) return; } catch { /* preview is starting */ }
    await new Promise((resolve) => setTimeout(resolve, 200));
  }
  throw new Error('Production preview failed to start. Run the website build first.');
}

const pages = ['', 'calculators/stars/', 'calculators/planets/', 'calculators/moon/', 'lunar-limb-correction/', 'references/'];

async function checkPages(context) {
  const inspection = await context.newPage();
  const links = new Set();
  await inspection.emulateMedia({ colorScheme: 'dark' });
  const visit = async (url) => {
    await inspection.goto(url);
    if (new URL(url).pathname === new URL(`${site}calculators/stars/`).pathname) {
      // The test owns this tab. Let automatic startup finish before leaving or closing it.
      await waitForStars(inspection);
    }
  };
  for (const route of pages) {
    await visit(site + route);
    assert.deepEqual(await inspection.locator('.brand').allTextContents(),
      ['Astronomical Azimuth Determination', 'Astronomical Azimuth Determination']);
    for (const url of await inspection.locator('a[href], img[src]').evaluateAll((elements) =>
      elements.map((element) => element.href || element.src))) {
      if (new URL(url).origin === origin) links.add(url);
    }
    const backgrounds = await inspection.locator('html, body, .top, .foot, .hero, .calc-hero, .form-panel, .result-panel, .tool-card').evaluateAll((elements) =>
      elements.map((element) => getComputedStyle(element).backgroundColor));
    assert.equal(backgrounds[0], 'rgb(255, 255, 255)');
    assert.ok(backgrounds.every((color) => ['rgb(255, 255, 255)', 'rgba(0, 0, 0, 0)'].includes(color)), `${route} has nonwhite backgrounds`);
    for (const width of [320, 650, 1440]) {
      await inspection.setViewportSize({ width, height: 900 });
      assert.ok(await inspection.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${route} overflows at ${width}px`);
      if (!route) {
        const [title, figure] = await Promise.all(['.hero h1', '.hero-figure'].map((selector) => inspection.locator(selector).boundingBox()));
        assert.ok(width === 1440 ? figure.x >= title.x + title.width : figure.y >= title.y + title.height);
        for (const selector of ['[aria-labelledby="about"]', '#research', '#downloads']) {
          const section = inspection.locator(selector);
          const text = await section.locator('.reading').boundingBox();
          const container = await section.boundingBox();
          assert.ok(Math.abs(text.x - container.x) < 1, `${selector} is misaligned`);
          assert.ok(width === 1440 ? text.width >= 900 && text.width <= 1000 : text.width === container.width,
            `${selector} has unexpected reading width at ${width}px`);
        }
      }
    }
    if (route === 'lunar-limb-correction/') {
      assert.deepEqual(await inspection.locator('article h2').allTextContents(), [
        'Original calculation', 'Revised calculation', 'Potential implications for the published results',
      ]);
      assert.equal(await inspection.locator('article table').count(), 0);
      assert.match(await inspection.locator('.plot figcaption').textContent(), /between 0° and 20° and an assumed topocentric distance of 404,000 km/);
      assert.deepEqual(await inspection.locator('.case-values dt').allTextContents(),
        ['Estimated mean additional correction', 'Published lunar discrepancy', 'Illustrative adjusted discrepancy']);
      assert.deepEqual(await inspection.locator('.case-values dd').allTextContents(), ['≈ +12.4″', '−28.4″', '≈ −16.0″']);
      assert.equal(await inspection.locator('#sondrio > p').count(), 0);
      const equations = inspection.locator('.equation math');
      assert.equal(await equations.count(), 3);
      const notation = await equations.evaluateAll((elements) => elements.map((node) =>
        node.textContent.replace(/[\s\u2061]+/g, '')));
      assert.deepEqual(notation.slice(0, 2), ['Alimb=Ac±ρ', 'Alimb=Ac±ΔA']);
      const fraction = equations.last().locator('mfrac');
      assert.equal(notation[2], 'ΔA=arcsinsinρcosh');
      assert.equal((await fraction.locator(':scope > :first-child').textContent()).replace(/\u2061/g, ''), 'sinρ');
      assert.equal((await fraction.locator(':scope > :last-child').textContent()).replace(/\u2061/g, ''), 'cosh');
    }
    if (route === 'references/') {
      assert.equal(await inspection.locator('#hipparcos-credit').getByRole('link', { name: 'CC BY-NC 3.0 IGO' })
        .getAttribute('href'), 'https://creativecommons.org/licenses/by-nc/3.0/igo/');
    }
    for (const image of await inspection.locator('main img').all()) {
      await image.scrollIntoViewIfNeeded();
      await image.evaluate((img) => img.decode());
      assert.ok(await image.evaluate((img) => img.naturalWidth > 0));
    }
  }
  for (const url of links) {
    assert.ok(url.startsWith(site), `${url} escapes the Pages subpath`);
    assert.ok((await context.request.get(url)).ok(), `${url} did not return HTTP success`);
    const { hash } = new URL(url);
    if (hash) {
      await visit(url);
      assert.ok(await inspection.locator(hash).count(), `${url} has no fragment target`);
    }
  }
  await inspection.close();
  return links.size;
}

async function fill(page, request) {
  const field = (name) => page.locator(`[name="${name}"]`);
  for (const [prefix, coordinate] of [['lat', request.latitude], ['lon', request.longitude]]) {
    for (const [index, unit] of ['d', 'm', 's'].entries()) await field(`${prefix}-${unit}`).fill(String(coordinate[index]));
    await field(`${prefix}-h`).selectOption(coordinate[3]);
  }
  const [date, time] = request.utc.split('T');
  await field('date').fill(date);
  await field('time').fill(time);
  assert.equal(await field('elevation').count(), request.mode === 'moon' ? 1 : 0);
  if (request.mode === 'moon') {
    await field('elevation').fill(String(request.elevation));
    assert.equal(await field('model').count(), 0);
  }
  else {
    if (request.mode === 'stars') {
      await field('star').selectOption(request.use_preset ? request.target : 'custom');
      if (!request.use_preset) await field('hip').fill(request.target);
    } else {
      assert.deepEqual(await field('target').locator('option').allTextContents(), ['Venus', 'Mars', 'Jupiter', 'Saturn']);
      await field('target').selectOption(request.target);
    }
    await field('temperature').fill(String(request.temperature));
    await field('pressure').fill(String(request.pressure));
  }
}

const profileRoot = resolve(tmpdir());
let profile;
let context;
let maxDifference = 0;
const referenceDifferences = {};
let kernels = 0;
let catalogueRequests = 0;
let catalogueManifestRequests = 0;
let nasaRequests = 0;
let vizierRequests = 0;
const observationsRecorded = [];
const pageErrors = [];

async function openProfile() {
  const session = await browserType.launchPersistentContext(profile, {
    channel: process.env.AZIMUTH_BROWSER_CHANNEL,
    viewport: { width: 1440, height: 1000 },
    acceptDownloads: true,
  });
  session.on('request', (request) => {
    const url = new URL(request.url());
    if (url.pathname.endsWith('/de421.bsp')) kernels++;
    if (url.pathname.endsWith('/hipparcos.bin')) catalogueRequests++;
    if (url.pathname.endsWith('/hipparcos.sha256')) catalogueManifestRequests++;
    if (url.hostname.endsWith('.nasa.gov')) nasaRequests++;
    if (url.hostname.includes('vizier.')) vizierRequests++;
  });
  session.on('weberror', (error) => pageErrors.push(error.error().message));
  session.on('console', (message) => {
    if (message.type() === 'error') pageErrors.push(`${message.location().url}: ${message.text()}`);
  });
  session.on('requestfailed', (request) => {
    const failure = request.failure()?.errorText;
    // Navigating away from a form can cancel in-flight runtime downloads.
    if (!['net::ERR_ABORTED', 'NS_BINDING_ABORTED'].includes(failure)) {
      pageErrors.push(`${request.url()} ${failure}`);
    }
  });
  session.on('response', (response) => {
    if (response.status() >= 400) pageErrors.push(`${response.status()} ${response.url()}`);
  });
  return session;
}

async function waitForStars(page) {
  await page.waitForFunction(() => document.querySelector('#status').textContent.startsWith('Stars calculator ready.'), null, { timeout: 125000 });
}

try {
  await waitForPreview();
  profile = await mkdtemp(join(profileRoot, 'azimuth-browser-'));
  context = await openProfile();
  let page = await context.newPage();
  await page.goto(site);
  assert.match(await page.locator('h1').innerText(), /Revitalizing Astronomical Azimuth Determination:/);
  assert.equal(await page.getByRole('link', { name: 'Read the Paper' }).getAttribute('href'), 'https://doi.org/10.3390/s25061871');
  assert.match(await page.locator('#bibtex').textContent(), /doi\s*=\s*\{10\.3390\/s25061871\}/);
  if (browserType === chromium) {
    await context.grantPermissions(['clipboard-read', 'clipboard-write']);
    await page.getByRole('button', { name: 'Copy BibTeX' }).click();
    assert.match(await page.evaluate(() => navigator.clipboard.readText()), /@article\{barazzetti2025astronomical/);
  }
  assert.equal(await page.locator('img[src$="/schema.png"]').count(), 1);
  assert.equal(await page.locator('.hero-figure img[src$="/schema.png"]').count(), 1);
  assert.equal(await page.locator('.hero-figure figcaption a').count(), 1);
  assert.equal(await page.locator('.hero-figure figcaption a').getAttribute('href'), 'https://doi.org/10.3390/s25061871');
  assert.equal(await page.locator('#downloads').getByRole('link', { name: 'Scientific Validation' }).count(), 0);
  assert.equal(await page.locator('#research h2').textContent(), 'Abstract of the Published Paper');
  assert.match(await page.locator('#research').innerText(), /It is not widely recognized today.*astronomical methods/);
  assert.match(await page.locator('#research').innerText(), /accuracy of ±1–2 arcseconds/);
  assert.equal(await page.locator('.hero').getByText(/Luigi Barazzetti|Politecnico|Department of/).count(), 0);
  const figure = await context.request.get(`${site}figures/schema.png`);
  assert.equal(createHash('sha256').update(await figure.body()).digest('hex'), 'e327142c89cae39070af65ceaa85203e654a0f363adc21febc0cf3ffd762fba3');
  const downloadWait = page.waitForEvent('download');
  await page.getByRole('link', { name: /Download Python Applications/ }).last().click();
  assert.equal((await downloadWait).suggestedFilename(), 'astronomical-azimuth-desktop.zip');
  await mkdir(new URL('../test-results/', import.meta.url), { recursive: true });
  if (process.env.AZIMUTH_SCREENSHOTS) await page.screenshot({ path: `${root}test-results/home-desktop.png`, fullPage: true });

  const cold = ['planets', 'moon'].map((mode) => cases.find(({ request }) => request.mode === mode));
  const observations = [...cold, ...cases.filter((entry) => !cold.includes(entry))];
  let mode;
  for (const { id, request, expected, reference } of observations) {
    if (request.mode !== mode) {
      await page.goto(`${site}calculators/${request.mode}/`);
      if (request.mode === 'stars') {
        await waitForStars(page);
        assert.equal(catalogueRequests, 1, 'Opening Stars automatically loads the catalogue before Calculate');
        assert.equal(catalogueManifestRequests, 1);
      }
    }
    mode = request.mode;
    await fill(page, request);
    await page.locator('#calculate').click();
    await page.waitForFunction(() => !document.querySelector('#calculate').disabled, null, { timeout: 125000 });
    const utc = `${await page.locator('[name="date"]').inputValue()} ${await page.locator('[name="time"]').inputValue()}`;
    assert.equal(await page.locator('#status').textContent(), `Result for ${utc} UTC.`);
    assert.doesNotMatch(await page.locator('main').innerText(), /airless/i);
    assert.equal(await page.locator('[data-angle="altitude"] th').textContent(), 'Altitude — without atmospheric refraction');
    assert.equal(await page.locator('[data-angle="zenith"] th').textContent(), 'Zenith angle — without atmospheric refraction');
    assert.deepEqual(await page.locator('#angle-rows tr').evaluateAll((rows) => rows.map((row) => row.dataset.angle)),
      Object.keys(expected.angles));
    if (cold.some((entry) => entry.request === request)) {
      assert.equal(catalogueRequests, 0, 'Non-stellar calculations do not load Hipparcos');
      assert.equal(catalogueManifestRequests, 0, 'Non-stellar calculations do not fetch the Hipparcos version');
    }
    for (const [angle, value] of Object.entries(expected.angles)) {
      const row = page.locator(`[data-angle="${angle}"]`);
      const actual = await row.getAttribute('data-degrees');
      if (value === null) assert.equal(actual, null);
      else {
        assert.ok(actual !== null);
        const difference = Math.abs(Number(actual) - value.degrees) * 3600;
        maxDifference = Math.max(maxDifference, difference);
        assert.ok(difference < 0.00001, `${mode}/${angle} ${difference} arcsec`);
        const displayed = await row.locator('td').allTextContents();
        assert.deepEqual(displayed, [`${value.display_degrees}°`, value.dms, value.display_gon]);
        if (reference && angle in reference) {
          const degrees = Number.parseFloat(displayed[0].replace('−', '-'));
          const error = Math.abs(((degrees - reference[angle] + 540) % 360) - 180) * 3600;
          referenceDifferences[mode] = Math.max(referenceDifferences[mode] ?? 0, error);
          assert.ok(error < 1.5, `${mode}/${angle} independent residual: ${error} arcsec`);
        }
      }
    }
    if (mode === 'moon') {
      assert.equal(await page.locator('[data-angle="semidiameter"] th').textContent(), 'Apparent lunar semidiameter');
      assert.equal(await page.locator('[data-angle="diameter"] th').textContent(), 'Lunar angular diameter');
      assert.ok(Math.abs(Number(await page.locator('#phase').getAttribute('data-phase')) - expected.phase) < 1e-8);
      assert.ok(Math.abs(Number(await page.locator('#phase').getAttribute('data-illumination')) - expected.illumination) < 1e-8);
      const actual = Number(await page.locator('#lunar-distance').getAttribute('data-km'));
      assert.ok(Math.abs(actual - expected.distance_km) < 1e-6);
      assert.equal(await page.locator('#lunar-distance').textContent(), `Topocentric distance ${expected.distance_km.toFixed(3)} km.`);
      assert.match(await page.locator('#phase').textContent(), new RegExp(expected.phase_direction));
    } else {
      assert.equal(await page.locator('[data-angle="refracted_altitude"] th').textContent(), 'Altitude — with atmospheric refraction');
      assert.equal(await page.locator('[data-angle="refracted_zenith"] th').textContent(), 'Zenith angle — with atmospheric refraction');
    }
    if (id && process.env.AZIMUTH_BROWSER_RESULTS) {
      observationsRecorded.push(await page.locator('#results').evaluate((node, id) => ({
        id,
        angles: Object.fromEntries([...node.querySelectorAll('tr[data-angle]')].map((row) => [
          row.dataset.angle, { degrees: row.hasAttribute('data-degrees') ? Number(row.dataset.degrees) : null,
            display: [...row.querySelectorAll('td')].map((cell) => cell.textContent) },
        ])),
        distance_km: Number(node.querySelector('#lunar-distance')?.dataset.km) || null,
        phase: Number(node.querySelector('#phase')?.dataset.phase ?? NaN),
        phase_direction: node.querySelector('#phase')?.textContent?.match(/Waxing|Waning/)?.[0],
        illumination: Number(node.querySelector('#phase')?.dataset.illumination ?? NaN),
        phase_display: node.querySelector('#phase')?.textContent || null,
        distance_display: node.querySelector('#lunar-distance')?.textContent || null,
        warnings: [...node.querySelectorAll('#warnings li')].map((item) => item.textContent),
      }), id));
    }
  }
  assert.equal(kernels, 1, 'Kernel downloaded once across calculations and page navigation');
  assert.equal(catalogueRequests, 1, 'Catalogue downloaded once for three stellar calculations');
  assert.equal(nasaRequests, 0, 'No calculator requests to NASA');
  assert.equal(vizierRequests, 0, 'No calculator requests to VizieR');

  for (const width of [320, 360]) {
    await page.setViewportSize({ width, height: 800 });
    const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
    assert.ok(scrollWidth <= width, `Moon results overflow at ${width}px (page width ${scrollWidth}px)`);
  }
  if (process.env.AZIMUTH_SCREENSHOTS) await page.screenshot({ path: `${root}test-results/moon-mobile.png`, fullPage: true });
  await page.locator('[name="lat-d"]').fill('90');
  await page.locator('[name="lat-s"]').fill('1');
  await page.locator('#calculate').click();
  await page.waitForFunction(() => document.querySelector('#status').textContent.includes('unsigned DMS'));
  assert.ok(await page.locator('#results').isHidden());

  const stars = cases.find(({ request }) => request.mode === 'stars');
  const calculateStar = async () => {
    await fill(page, stars.request);
    await page.locator('#calculate').click();
    await page.waitForFunction(() => !document.querySelector('#calculate').disabled, null, { timeout: 125000 });
    assert.match(await page.locator('#status').textContent(), /^Result for/);
    const azimuth = await page.locator('[data-angle="azimuth"]').getAttribute('data-degrees');
    assert.ok(Math.abs(Number(azimuth) - stars.expected.angles.azimuth.degrees) < 1e-8);
  };
  await context.close();
  context = await openProfile();
  page = await context.newPage();
  await page.goto(`${site}calculators/stars/`);
  await waitForStars(page);
  assert.equal(catalogueRequests, 1, 'A restarted browser reuses the catalogue from disk');
  assert.equal(catalogueManifestRequests, 2);
  await context.setOffline(true);
  await calculateStar();
  assert.equal(catalogueRequests, 1, 'Offline stellar calculation uses the preloaded catalogue');
  await context.setOffline(false);

  const checksum = (await (await context.request.get(`${site}runtime/hipparcos.sha256`)).text()).trim();
  const cachedUrl = await page.evaluate(async () => {
    const cache = await caches.open('astronomical-azimuth-hipparcos-v1');
    const [entry] = await cache.keys();
    await cache.put(entry, new Response('corrupt catalogue'));
    return entry.url;
  });
  assert.equal(new URL(cachedUrl).searchParams.get('sha256'), checksum);
  await page.reload();
  await waitForStars(page);
  await calculateStar();
  assert.equal(catalogueRequests, 2, 'Corrupted cached bytes cause one verified re-download');
  assert.equal(nasaRequests + vizierRequests, 0);

  await page.goto(site);
  await page.setViewportSize({ width: 360, height: 800 });
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  if (process.env.AZIMUTH_SCREENSHOTS) await page.screenshot({ path: `${root}test-results/home-mobile.png`, fullPage: true });
  const linksChecked = await checkPages(context);
  assert.deepEqual(pageErrors, []);
  if (process.env.AZIMUTH_BROWSER_RESULTS) {
    await writeFile(process.env.AZIMUTH_BROWSER_RESULTS, JSON.stringify({
      site, browser: context.browser()?.version() ?? browserType.name(), observations: observationsRecorded,
    }));
  }
  console.log('Largest independent displayed azimuth/altitude residual (arcsec):', referenceDifferences);
  console.log(`${browserType.name()} ${context.browser()?.version() ?? process.env.AZIMUTH_BROWSER_CHANNEL ?? ''}: ${cases.length} observations, ${linksChecked} internal links/assets, worst angle difference ${maxDifference.toExponential(3)} arcsec, automatic Hipparcos load, browser restart, offline calculation and corruption recovery passed.`);
} finally {
  await context?.close();
  preview?.kill();
  if (profile && dirname(profile) === profileRoot) await rm(profile, { recursive: true, force: true, maxRetries: 4 });
}

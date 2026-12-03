/* Real Chromium layout/interaction checks. Local disposable data; no paid APIs. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {spawn, spawnSync} = require('node:child_process');
const {chromium} = require('playwright');

const repo = path.resolve(__dirname, '../..');
const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'budgetbites-mobile-'));
const results = path.join(repo, 'test-results/mobile');
const port = Number(process.env.E2E_MOBILE_PORT || 8145);
const baseURL = `http://127.0.0.1:${port}`;
const localPython = process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python';
const python = process.env.PYTHON || (fs.existsSync(path.join(repo, localPython)) ? path.join(repo, localPython) : 'python');
const server = spawn(python, ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', String(port)], {
  cwd: repo, env: {...process.env, DATABASE_URL: 'sqlite:///' + path.join(temp, 'mobile.db'),
    OPENAI_API_KEY: '', ANTHROPIC_API_KEY: '', APP_ENV: 'development', RATE_LIMIT_ENABLED: '0',
    BEST_EFFORT_PLANNING: '1', SECRET_KEY: 'disposable-mobile-test-secret',
    HARVEST_OPERATOR_EMAILS: 'mobile@example.test', LOCAL_MAIL_DIR: path.join(temp, 'mail')}
});
let serverLog = '', browser, page, context;
const errors = [], checks = [];
const startedAt = new Date().toISOString();
server.stdout.on('data', data => {serverLog += data;});
server.stderr.on('data', data => {serverLog += data;});
server.on('error', error => {serverLog += String(error);});
fs.mkdirSync(results, {recursive: true});

async function fits(label) {
  const geometry = await page.evaluate(() => ({viewport: innerWidth, width: document.documentElement.scrollWidth,
    offenders: [...document.querySelectorAll('main *, header *')].filter(el => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && (r.right > innerWidth + 1 || r.left < -1);
    }).slice(0, 8).map(el => ({tag: el.tagName, class: el.className}))}));
  assert.ok(geometry.width <= geometry.viewport + 1, `${label}: ${JSON.stringify(geometry)}`);
  checks.push({label, viewport: geometry.viewport, document_width: geometry.width, passed: true});
}

async function post(url, form = {}) {
  const csrf = (await context.cookies()).find(cookie => cookie.name === 'csrf_token');
  assert.ok(csrf, 'CSRF cookie should exist');
  return context.request.post(url, {form, headers: {'X-CSRF-Token': csrf.value}, maxRedirects: 0});
}

async function landingFits(label) {
  await fits(label);
  // The hero intentionally clips decoration, so document.scrollWidth alone
  // misses oversized grid children and text hidden by that clipping boundary.
  const clipped = await page.locator('.lp-hero-in, .lp-hero-in > div, .lp-sub, .lp-badge, .lp-trust, .mock, .mock-day, .mock-ev')
    .evaluateAll(elements => elements.filter(element => {
      const r = element.getBoundingClientRect();
      const textClips = element.matches('.lp-sub, .lp-badge, .mock-ev') && element.scrollWidth > element.clientWidth + 1;
      return r.width && (r.left < -1 || r.right > innerWidth + 1 || textClips);
    }).map(element => ({class: element.className, width: element.getBoundingClientRect().width})));
  assert.deepEqual(clipped, [], label + ': clipped landing content');
  assert.equal(await page.locator('.mock-day').count(), 7, 'Every sample day must remain present');
}

function writeReport() {
  fs.writeFileSync(path.join(results, 'report.json'), JSON.stringify({started_at: startedAt,
    finished_at: new Date().toISOString(), browser: browser.version(), checks, page_errors: errors}, null, 2));
}

(async () => {
  let healthy = false;
  for (let attempt = 0; attempt < 150; attempt++) {
    if (server.exitCode !== null) throw new Error(serverLog);
    try {healthy = (await fetch(baseURL + '/health')).ok;} catch {}
    if (healthy) break;
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  assert.ok(healthy, serverLog);
  browser = await chromium.launch({headless: true,
    ...(process.env.PLAYWRIGHT_EXECUTABLE_PATH ? {executablePath: process.env.PLAYWRIGHT_EXECUTABLE_PATH} : {}),
    args: JSON.parse(process.env.PLAYWRIGHT_CHROMIUM_ARGS || '[]')});
  context = await browser.newContext({baseURL, viewport: {width: 375, height: 812},
    isMobile: true, hasTouch: true, reducedMotion: 'reduce'});
  await context.route('**/*', route => new URL(route.request().url()).origin === baseURL ? route.continue() : route.abort());
  page = await context.newPage();
  page.on('pageerror', error => errors.push(error.message));
  for (const width of [320, 375, 390, 430, 768, 1024, 1440]) {
    await page.setViewportSize({width, height: 844});
    await page.goto('/');
    for (const theme of ['light', 'dark']) {
      await page.evaluate(theme => document.documentElement.setAttribute('data-theme', theme), theme);
      await landingFits(`landing ${theme} ${width}px`);
      if (width === 375) {
        await page.screenshot({path: path.join(results, `landing-375-${theme}.png`), fullPage: true});
        await page.screenshot({path: path.join(results, `landing-375-${theme}-viewport.png`)});
      }
    }
    await page.evaluate(() => document.documentElement.style.fontSize = '20px');
    await landingFits(`landing enlarged text ${width}px`);
    await page.evaluate(() => document.documentElement.style.fontSize = '');
  }
  console.log('PASS landing hero text and all seven preview days at 320–1440px, both themes and enlarged text');
  if (process.argv.includes('--landing-only')) { assert.deepEqual(errors, []); writeReport(); return; }
  await page.setViewportSize({width: 375, height: 812});
  for (const url of ['/', '/login', '/register']) {
    await page.goto(url); await fits('public ' + url);
  }
  await page.locator('[name=email]').fill('mobile@example.test');
  await page.locator('[name=password]').fill('MobileTest123!');
  await page.locator('form button[type=submit], form button:not([type])').last().click();
  await page.waitForURL('**/survey');
  await page.locator('[name=budget]').fill('200');
  for (const goal of ['high_protein', 'calorie_target']) {
    await page.locator(`[data-nutrition-card=${goal}] .goal-toggle`).click();
  }
  await page.locator('[name=protein_target]').fill('75');
  await page.locator('[name=calorie_target]').fill('2000');
  await fits('both nutrition goals');
  await page.locator('[data-next]').click(); await fits('food restrictions');
  await page.locator('[data-next]').click();
  const elsewhere = page.locator('label.meal-toggle').filter({has: page.locator('[name=external_0_lunch]')});
  await elsewhere.click(); assert.ok(await page.locator('[name=external_0_lunch]').isChecked());
  await elsewhere.click(); assert.equal(await page.locator('[name=external_0_lunch]').isChecked(), false);
  for (let day = 0; day < 7; day++) await page.locator(`[name=minutes_${day}]`).fill('120');
  await fits('weekly cooking and meal controls');
  await page.locator('[data-next]').click();
  await page.locator('#pantry > summary').click();
  await page.locator('.pantry-add [name=name]').fill('rice');
  await page.locator('.pantry-add [name=quantity]').fill('2');
  await page.locator('.pantry-add [name=unit]').fill('cup');
  await page.locator('.pantry-add button').click();
  await page.waitForFunction(() => document.querySelector('[data-pantry-status]').textContent.includes('Added rice'));
  assert.equal(await page.locator('[name=budget]').inputValue(), '200');
  await fits('pantry and save actions');
  await page.locator('[data-save]').click();
  await page.waitForSelector('#meals-data', {state: 'attached', timeout: 90000});
  assert.equal(await page.locator('a[data-meal]').count(), 21);
  const mealId = await page.locator('a[data-meal]').first().getAttribute('data-meal');
  console.log('PASS phone signup, simultaneous goals, schedule toggles, pantry draft and generation');

  const routes = ['/', '/survey', '/grocery', '/checkin', '/local-food', '/local-food/review',
    '/local-food/fulfillment', '/integrations', '/plans', '/prices', '/feedback', '/grocery/kroger', '/meals/' + mealId];
  for (const width of [320, 375, 390, 430, 768, 1024, 1440]) {
    await page.setViewportSize({width, height: 900});
    for (const url of routes) {
      const response = await page.goto(url);
      assert.equal(response.status(), 200, `${url} at ${width}`);
      await fits(url);
      if (url === '/survey') {
        for (let step = 0; step < 4; step++) {
          await page.locator(`[data-goto="${step}"]`).click();
          await fits('preferences step ' + step);
        }
      }
      if (url === '/local-food') {
        assert.equal(await page.locator('.share-card').count(), 10);
        assert.ok(await page.locator('.share-card').evaluateAll(cards => cards.every(card =>
          card.querySelector('.share-photo').getBoundingClientRect().bottom <= card.querySelector('.share-body').getBoundingClientRect().top + 1)), 'Photos must not overlap share text');
      }
    }
    await page.goto('/');
    if (width <= 600) {
      const buttons = await page.locator('.cal-top > .row .btn').evaluateAll(items => items.map(item => {
        const r = item.getBoundingClientRect(); return {top: r.top, height: r.height};
      }));
      for (let index = 1; index < buttons.length; index += 2) {
        assert.ok(Math.abs(buttons[index].top - buttons[index - 1].top) < 1, 'Paired actions must align');
        assert.ok(Math.abs(buttons[index].height - buttons[index - 1].height) < 1, 'Paired actions must have equal height');
      }
    }
    if (width <= 768) {
      assert.equal(await page.locator('.mainnav a:visible').count(), 5);
      const nav = await page.locator('.mainnav').boundingBox();
      assert.ok(nav.x >= 0 && nav.width <= width + 1 && nav.y + nav.height <= 901);
      await page.locator('a[data-meal]').first().click();
      assert.ok(await page.locator('#meal-dialog').evaluate(dialog => dialog.open));
      await fits('meal quick view');
      await page.locator('[data-close]').click();
    }
    await page.evaluate(() => window.scrollTo(0, 0));
    if ([375, 768, 1440].includes(width)) {
      await page.screenshot({path: path.join(results, `plan-${width}.png`), fullPage: true});
      await page.screenshot({path: path.join(results, `plan-${width}-viewport.png`)});
    }
  }
  console.log('PASS 320–1440px route matrix, all wizard steps, navigation, dialogs and harvest image boundaries');

  await page.setViewportSize({width: 390, height: 844});
  await page.goto('/grocery');
  const box = page.locator('ul.grocery input[type=checkbox]').first();
  await Promise.all([page.waitForResponse(response => response.url().endsWith('/grocery/toggle') && response.status() === 204), box.check()]);
  await page.reload(); assert.ok(await page.locator('ul.grocery input[type=checkbox]').first().isChecked());
  await page.goto('/local-food');
  await page.locator('#harvest-filter').selectOption('protein');
  const visible = await page.locator('.share-card:visible').count();
  assert.ok(visible > 0 && visible < 10);
  await page.locator('#harvest-filter').selectOption('all');
  await page.locator('.share-card').filter({has: page.locator('[name=bundle_id][value=plant]')}).getByRole('button', {name: 'Add to bag', exact: true}).click();
  await page.locator('a[href="/local-food/review"]').first().click();
  await page.getByRole('button', {name: 'Confirm pickup order', exact: true}).click();
  const order = page.locator('article[id^=order-]').first();
  await order.waitFor();
  const id = (await order.getAttribute('id')).replace('order-', '');
  const code = (await order.innerText()).match(/Pickup code:\s*([A-Z0-9]{8})/)[1];
  await fits('reserved pickup order');
  assert.equal((await post(`/local-food/orders/${id}/packing`)).status(), 303);
  assert.equal((await post(`/local-food/orders/${id}/ready`)).status(), 303);
  await page.reload();
  await order.locator('[name=code]').fill(code);
  await order.getByRole('button', {name: 'Confirm collection', exact: true}).click();
  await page.getByRole('button', {name: 'I have these ingredients · add to pantry', exact: true}).waitFor();
  await fits('collected pickup order');
  console.log('PASS phone grocery persistence, share filtering, reservation and pickup collection');

  await page.goto('/survey#schedule-windows');
  await page.locator('[name=windows_0]').fill('07:00-08:00,17:00-19:00');
  const saveOnly = page.getByRole('button', {name: 'Save only', exact: true});
  await saveOnly.evaluate(button => button.scrollIntoView({block: 'center'}));
  await saveOnly.click();
  await page.waitForFunction(() => document.querySelector('[name=windows_0]')?.value === '07:00-08:00, 17:00-19:00');
  assert.equal(await page.locator('[name=windows_0]').inputValue(), '07:00-08:00, 17:00-19:00');
  await fits('save-only cooking windows');
  console.log('PASS phone save-only action persists advanced cooking settings');

  // Test real shopping markup with synthetic listings. Never authenticate to or
  // mutate a retailer account just to check mobile layout and quantity controls.
  const rendered = spawnSync(python, ['tests/ui/render-shopping.py'], {cwd: repo, encoding: 'utf8'});
  assert.equal(rendered.status, 0, rendered.stderr);
  await context.route('**/mobile-shopping-fixture', route => route.fulfill({contentType: 'text/html', body: rendered.stdout}));
  for (const width of [320, 390, 768]) {
    await page.setViewportSize({width, height: 844});
    await page.goto('/mobile-shopping-fixture');
    await fits('synthetic shopping component');
    const nav = await page.locator('.mainnav').boundingBox();
    const review = await page.locator('.kroger-mobile-review').boundingBox();
    assert.ok(review.y + review.height <= nav.y + 1, 'Review bar must sit above navigation');
    const quantity = page.locator('.kroger-quantity').first();
    await quantity.locator('[data-quantity-step="1"]').click();
    assert.equal(await quantity.locator('input').inputValue(), '2');
    if (width === 390) await page.screenshot({path: path.join(results, 'shopping-390.png'), fullPage: true});
  }
  console.log('PASS production shopping template fixture: product cards, quantity controls and non-overlapping fixed bars');

  await page.setViewportSize({width: 390, height: 844});
  await page.goto('/');
  await page.getByRole('button', {name: 'Toggle dark mode'}).click();
  await page.reload();
  assert.equal(await page.locator('html').getAttribute('data-theme'), 'dark');
  await fits('dark mode');
  await page.screenshot({path: path.join(results, 'plan-390-dark.png'), fullPage: true});
  assert.deepEqual(errors, []);
  writeReport();
  console.log(`PASS ${checks.length} layout checks, dark-mode persistence and no browser exceptions`);
})().catch(async error => {
  console.error(error); console.error(serverLog.slice(-2500)); process.exitCode = 1;
  if (page && !page.isClosed()) await page.screenshot({path: path.join(results, 'failure.png'), fullPage: true}).catch(() => {});
}).finally(async () => {
  if (browser) await browser.close();
  if (server.exitCode === null) {
    const stopped = new Promise(resolve => server.once('exit', resolve)); server.kill('SIGTERM'); await stopped;
  }
  fs.rmSync(temp, {recursive: true, force: true});
});

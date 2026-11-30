import {test, expect} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.beforeEach(async ({page}) => {
  await page.addInitScript(() => {
    localStorage.setItem('cq_onboarding_complete', '1');
    sessionStorage.setItem('cq_splash_seen', '1');
  });
});

test('ward and constituency pages count their own geography and preserve Explore filters', async ({page,browserName}) => {
  test.setTimeout(90000);
  await page.goto('/');
  await page.getByRole('button', {name:'List view'}).click();
  await page.getByLabel('Map issue type').selectOption('waste');
  const explore=await page.request.get('/api/v1/explore?radius_m=60000&family=waste').then(r=>r.json());
  const target=explore.reports[0];
  await expect(page.locator('.map-list')).toContainText(target.title);
  const lookup=await page.request.get(`/api/v1/administrative-areas/lookup?lat=${target.lat}&lng=${target.lng}`).then(r=>r.json());
  const ward=lookup.areas.find((area:any)=>area.type==='ward');
  const coveringConstituency=lookup.areas.find((area:any)=>area.type==='assembly_constituency');
  expect(ward).toBeTruthy();
  await page.goto(`/areas/${ward.id}`);
  await expect(page.getByRole('heading',{name:ward.name,exact:true})).toBeVisible();
  const ownership=page.locator('section').filter({has:page.getByRole('heading',{name:'Who handles what?'})});
  await expect(ownership).toContainText('Solid Waste Management');
  await expect(ownership).toContainText('Assistant Engineer (Water Works)');
  await expect(ownership).not.toContainText(/Roads Department|Streetlight owner|Drainage owner/);
  const constituency=page.locator('section').filter({has:page.getByRole('heading',{name:'Constituency context'})}).getByRole('link',{name:new RegExp(coveringConstituency.name,'i')});
  await constituency.click();
  await expect(page.locator('.area-mobile-head .kicker')).toContainText('Assembly Constituency');
  await expect(page.getByRole('heading',{name:'Overlapping wards'})).toBeVisible();
  await expect(page.locator('.elected-row').filter({hasText:'MLA'}).first()).toBeVisible();
  const id=page.url().split('/').pop();
  const data=await page.request.get(`/api/v1/areas/${id}`).then(r=>r.json());
  expect(data.statistics.total_reports).toBeGreaterThan(0);
  expect(data.synthetic).toBe(false);
  expect(data.representatives.some((person:any)=>person.role==='MLA'&&person.source_name.includes('Maharashtra CEO'))).toBe(true);
  await expect(page.locator('.area-mobile-stats span').nth(2).locator('strong')).toHaveText(String(data.statistics.total_reports));
  expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
  // axe-core can deadlock inside Playwright's macOS 14 WebKit bundle. The same
  // DOM is scanned in Chromium; WebKit continues through interaction coverage.
  if(browserName!=='webkit'){
    const result=await new AxeBuilder({page}).include('main').analyze();
    expect(result.violations.filter(v=>['critical','serious'].includes(v.impact||''))).toEqual([]);
  }
  await page.getByRole('link',{name:'Back to Explore'}).click();
  await expect(page.getByLabel('Map issue type')).toHaveValue('waste');
  await expect(page.locator('.map-list')).toBeVisible();
});

test('cluster zoom survives a map/list round trip', async ({page}) => {
  await page.goto('/');
  await page.locator('.map-cluster-count').first().click();
  await expect.poll(async()=>page.evaluate(()=>JSON.parse(sessionStorage.getItem('civicquest-explore-v2')||'{}').viewport?.zoom||0)).toBeGreaterThan(10.5);
  const before=await page.evaluate(()=>JSON.parse(sessionStorage.getItem('civicquest-explore-v2')!).viewport);
  await page.getByRole('button',{name:'List view'}).click();
  await page.getByRole('button',{name:'Map view'}).click();
  await expect(page.locator('.maplibregl-canvas')).toBeVisible();
  const after=await page.evaluate(()=>JSON.parse(sessionStorage.getItem('civicquest-explore-v2')!).viewport);
  expect(after.zoom).toBeCloseTo(before.zoom,1);
  expect(after.lng).toBeCloseTo(before.lng,3);
});

test('report drill-down restores its sheet, filters and scroll position on browser back', async ({page}) => {
  await page.goto('/');
  await page.getByRole('button', {name:'List view'}).click();
  await page.getByLabel('Map issue type').selectOption('all');
  await page.getByLabel('Map report status').selectOption('all');
  const target = page.locator('.map-list button').last();
  await target.scrollIntoViewIfNeeded();
  const listScroll=await page.locator('.map-list').evaluate((element)=>element.scrollTop);
  expect(listScroll).toBeGreaterThan(0);
  await target.click();
  const preview = page.getByRole('dialog', {name:/preview$/});
  await expect(preview).toBeVisible();
  const expectedScroll = await page.evaluate(() => JSON.parse(sessionStorage.getItem('civicquest-explore-v2') || '{}').scrollY);
  expect(expectedScroll).toBeGreaterThan(0);
  await preview.getByRole('link', {name:/Open report/}).click();
  await expect(page.locator('.mobile-report-detail')).toBeVisible();
  await page.goBack();
  await expect(preview).toBeVisible();
  await expect(page.getByLabel('Map issue type')).toHaveValue('all');
  await expect(page.getByLabel('Map report status')).toHaveValue('all');
  await expect(page.getByRole('button', {name:'List view'})).toHaveClass(/selected/);
  const restored = await page.evaluate(() => ({
    saved: JSON.parse(sessionStorage.getItem('civicquest-explore-v2') || '{}').scrollY,
  }));
  expect(restored.saved).toBe(expectedScroll);
  await expect.poll(() => page.locator('.map-list').evaluate((element)=>element.scrollTop)).toBeCloseTo(expectedScroll, -1);
  await preview.getByRole('button', {name:'Close report preview'}).click();
  await expect(preview).toHaveCount(0);
  expect(new URL(page.url()).hash).toBe('');
});

test('pincode search presents sourced post-office choices without assigning a ward', async ({page}) => {
  await page.goto('/');
  const search=page.getByLabel('Search Mumbai area');
  await search.fill('400001');
  const choices=page.locator('.search-results button');
  await expect(choices).toHaveCount(6);
  await expect(choices.filter({hasText:'400001 · Mumbai GPO'})).toBeVisible();
  await choices.filter({hasText:'400001 · Mumbai GPO'}).click();
  await expect(search).toHaveValue('400001 · Mumbai GPO');
  await expect(page.locator('.postal-context')).toContainText('Resolved from this India Post office point.');
  await expect(page.locator('.postal-context')).toContainText(/Ward/);
  await expect(page.locator('.postal-context').getByRole('link',{name:'Department of Posts source'})).toBeVisible();
  const selected=await page.request.get('/api/v1/places/search?q=400001').then(r=>r.json());
  expect(selected.items.every((item:any)=>item.area_type==='postal_place'&&item.demo===false)).toBe(true);
});

test('partial locality search autocompletes and zooms without inventing BMC coverage', async ({page}) => {
  await page.goto('/');
  await page.getByRole('button',{name:'List view'}).click();
  const search=page.getByLabel('Search Mumbai area');
  await search.fill('dom');
  const results=page.getByLabel('Area search results');
  await expect(results.getByRole('option',{name:/Dombivli East/})).toBeVisible();
  await expect(results.getByRole('option',{name:/Dombivli West/})).toBeVisible();
  await results.getByRole('option',{name:/Dombivli East/}).click();
  await expect(search).toHaveValue('Dombivli East');
  await expect(page.locator('.coverage-context')).toContainText('Outside current BMC coverage');
  await expect(page.locator('.coverage-context')).toContainText('currently cover Greater Mumbai within BMC only');
  await expect.poll(async()=>page.evaluate(()=>JSON.parse(sessionStorage.getItem('civicquest-explore-v2')||'{}').viewport)).toMatchObject({lat:19.2111814,lng:73.091129,zoom:13.5});
  await expect(page.locator('.maplibregl-canvas')).toBeVisible();
  await page.reload();
  await expect(search).toHaveValue('Dombivli East');
  const restored=await page.evaluate(()=>JSON.parse(sessionStorage.getItem('civicquest-explore-v2')||'{}').viewport);
  expect(restored.lat).toBeCloseTo(19.2111814,3);
  expect(restored.lng).toBeCloseTo(73.091129,3);
  expect(restored.zoom).toBeGreaterThan(13);
});

test('map rendering distinguishes resolved and mixed clusters with textual status', async ({page}) => {
  // Rendering fixture only: real resolution moderation is tested separately.
  await page.goto('/profile');
  const original=await page.request.get('/api/v1/explore?radius_m=60000').then(r=>r.json());
  const records=original.reports.slice(0,2).map((r:any,i:number)=>({...r,lat:19.076+i*0.00001,lng:72.878,status:i?'resolved':'open'}));
  expect(records).toHaveLength(2);
  await page.route(/\/api\/v1\/explore(?:\?|$)/,async route=>{
    const status=new URL(route.request().url()).searchParams.get('status');
    const reports=status==='resolved'?records.map((r:any)=>({...r,status:'resolved'})):records;
    const resolved=reports.filter((r:any)=>r.status==='resolved').length;
    await route.fulfill({json:{reports,hotspots:[],summary:{total:2,active:2-resolved,resolved,limit:200,truncated:false}}});
  });
  await page.goto('/');
  await page.getByLabel('Map report status').selectOption('all');
  await expect(page.locator('.map-cluster-count[data-status="mixed"]')).toHaveAttribute('aria-label',/1 unresolved, 1 resolved/);
  await page.getByLabel('Map report status').selectOption('resolved');
  await expect(page.locator('.map-cluster-count[data-status="resolved"]')).toHaveAttribute('aria-label',/0 unresolved, 2 resolved/);
  await expect(page.locator('.map-top-counts')).toContainText('2resolved');
});


test('city autocomplete ranks Mumbai first and supports keyboard navigation', async ({page}) => {
  await page.goto('/');
  const search = page.getByRole('combobox', {name:'Search Mumbai area'});
  await search.fill('mum');
  const suggestions = page.getByRole('listbox', {name:'Suggested places'});
  await expect(suggestions.getByRole('option').first()).toContainText('Mumbai');
  const response = await page.request.get('/api/v1/places/search?q=mum').then(r=>r.json());
  expect(response.items[0]).toMatchObject({name:'Mumbai',area_type:'city'});
  await search.press('ArrowDown');
  await search.press('Enter');
  await expect(search).toHaveValue('Mumbai');
  await expect(search).toHaveAttribute('aria-expanded','false');
  await expect.poll(async()=>page.evaluate(()=>JSON.parse(sessionStorage.getItem('civicquest-explore-v2')||'{}').radius)).toBe(60000);
  await expect(page.getByRole('button',{name:'Wards',exact:true})).toBeVisible();
  await expect(page.getByRole('button',{name:/^(Street|2D|3D)$/})).toHaveCount(0);
  await page.getByRole('button',{name:'Wards',exact:true}).click();
  await expect(page.getByRole('button',{name:'Wards',exact:true})).toHaveAttribute('aria-pressed','false');
  await page.getByRole('button',{name:'Clear search'}).click();
  await expect(search).toHaveValue('');
  await search.fill('zzzznomatchingplace');
  await expect(page.getByRole('status')).toContainText('No matching places');
});

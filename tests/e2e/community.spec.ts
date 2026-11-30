import {expect,test} from '@playwright/test';

test.beforeEach(async({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem('cq_onboarding_complete','1');
    sessionStorage.setItem('cq_splash_seen','1');
  });
});

test('Community has two tabs, filters local groups and changes ward standings',async({page})=>{
  // Browser-only fixture: no NGO records are published or invented in the database.
  await page.route('**/api/v1/community-groups',route=>route.fulfill({json:{items:[
    {id:'test-one',name:'Test cleanup group',coverage:'Bandra · H West',area:{name:'Ward H West'},contact_url:'https://example.org/join',provenance:{source_name:'Browser fixture'}},
    {id:'test-two',name:'Test neighbourhood group',coverage:'Colaba · Ward A',contact_url:'https://example.org/community',provenance:{source_name:'Browser fixture'}},
  ]}}));
  await page.goto('/community');
  await expect(page.getByRole('heading',{name:'Community',exact:true})).toBeVisible();
  await expect(page.getByRole('tab')).toHaveCount(2);
  const search=page.getByRole('searchbox',{name:'Search communities by ward or area'});
  await search.fill('bandra');
  await expect(page.getByRole('heading',{name:'Test cleanup group'})).toBeVisible();
  await expect(page.getByRole('heading',{name:'Test neighbourhood group'})).toHaveCount(0);
  await expect(page.getByRole('link',{name:/Join Test cleanup group/})).toHaveAttribute('href','https://example.org/join');
  await search.fill('Ward A');
  await expect(page.getByRole('heading',{name:'Test neighbourhood group'})).toBeVisible();
  await search.fill('no-such-area');
  await expect(page.getByText('No communities found for this ward or area.')).toBeVisible();
  await page.getByRole('tab',{name:'Ward leaderboard'}).click();
  const picker=page.getByRole('combobox',{name:'Leaderboard ward'});
  await expect(picker.locator('option')).toHaveCount(24);
  const values=await picker.locator('option').evaluateAll(options=>options.map(option=>(option as HTMLOptionElement).value));
  const response=page.waitForResponse(r=>r.url().includes(`area_id=${values[1]}`)&&r.url().includes('/leaderboards/local')&&r.ok());
  await picker.selectOption(values[1]);
  await response;
  await expect(page.getByText('Verified XP',{exact:true})).toBeVisible();
  await expect(page.getByRole('tab',{name:/Missions|My reports|Actions|Groups/})).toHaveCount(0);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
  await page.getByRole('tab',{name:'Nearby communities'}).click();
  await expect(search).toHaveValue('no-such-area');
});

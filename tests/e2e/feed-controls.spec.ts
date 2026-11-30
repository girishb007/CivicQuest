import {expect,test} from '@playwright/test';

test.beforeEach(async ({page}) => {
  await page.addInitScript(() => {
    localStorage.setItem('cq_onboarding_complete', '1');
    sessionStorage.setItem('cq_splash_seen', '1');
  });
});

test('feed range controls and report attention actions are clear', async ({page}) => {
  await page.goto('/feed');
  await expect(page.getByRole('heading',{name:'Your community pulse'})).toBeVisible();
  const filters=page.getByLabel('Report filters');
  await expect(filters.getByRole('button',{name:'All',exact:true})).toBeVisible();
  await expect(filters.getByRole('button',{name:'Active',exact:true})).toBeVisible();
  await expect(filters.getByRole('button',{name:'Resolved',exact:true})).toBeVisible();
  const rangeFilter=page.getByLabel('Filter feed by range, currently 50 kilometres');
  await expect(rangeFilter).toBeVisible();
  await rangeFilter.click();
  for(const range of ['15 km','50 km','100 km']) await expect(page.getByRole('button',{name:range,exact:true})).toBeVisible();
  await page.getByRole('button',{name:'15 km',exact:true}).click();
  await expect(page.getByLabel('Filter feed by range, currently 15 kilometres')).toBeVisible();
  await page.getByLabel('Filter feed by range, currently 15 kilometres').click();
  await expect(page.getByText('From Mumbai centre')).toBeVisible();
  await page.getByRole('button',{name:'100 km',exact:true}).click();
  await expect(page.getByLabel('Filter feed by range, currently 100 kilometres')).toBeVisible();
  await page.locator('.mobile-feed article').first().getByRole('link').first().click();
  await expect(page.getByRole('button',{name:/I've Seen This/})).toBeVisible();
  await expect(page.getByRole('button',{name:/Follow this issue/})).toBeVisible();
  await expect(page.locator('.seen-action')).toHaveCSS('background-color','rgb(231, 241, 220)');
});

test('Google account action remains visible and explains missing credentials', async ({page}) => {
  await page.goto('/profile');
  await expect(page.getByRole('button',{name:/Continue with Google|Connect Google/})).toBeVisible();
  await expect(page.getByText('Verification, comments, Actions and public profiles require a linked account.')).toBeVisible();
  const config=await page.request.get('/api/v1/config').then(response=>response.json());
  if(!config.google.enabled){
    await page.getByRole('button',{name:/Continue with Google|Connect Google/}).click();
    await expect(page.getByRole('status')).toContainText('Google sign-in needs OAuth credentials');
  }
});

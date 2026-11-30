import {expect,test} from '@playwright/test';

test('leaderboard switches between stored Mumbai and BMC ward snapshots',async({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem('cq_onboarding_complete','1');
    sessionStorage.setItem('cq_splash_seen','1');
  });
  await page.goto('/leaderboard');
  await expect(page.getByText(/Stored standings generated/)).toBeVisible();
  const localResponse=page.waitForResponse(response=>response.url().includes('/leaderboards/local?')&&response.ok());
  await page.getByRole('button',{name:'By BMC ward'}).click();
  const result=await localResponse;
  expect((await result.json()).source).toBe('snapshot');
  const wards=page.getByRole('combobox',{name:'BMC administrative ward'});
  await expect(wards).toBeVisible();
  expect(await wards.locator('option').count()).toBe(24);
  const values=await wards.locator('option').evaluateAll(options=>options.map(option=>(option as HTMLOptionElement).value));
  const changed=page.waitForResponse(response=>response.url().includes(`/leaderboards/local?period=month&area_id=${values[1]}`)&&response.ok());
  await wards.selectOption(values[1]);
  expect((await changed).ok()).toBeTruthy();
  await page.getByRole('button',{name:'All time'}).click();
  await expect(page.getByText(/Stored standings generated/)).toBeVisible();
});

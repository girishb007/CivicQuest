import {expect,test} from '@playwright/test';
import {useDemoIdentity} from './support/demo-session';

test('PWA exposes PNG install icons and push falls back to the inbox when unavailable',async({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem('cq_onboarding_complete','1');
    sessionStorage.setItem('cq_splash_seen','1');
  });
  const manifest=await page.request.get('/manifest.webmanifest');
  expect(manifest.ok()).toBeTruthy();
  const data=await manifest.json();
  expect(data.icons).toEqual(expect.arrayContaining([
    expect.objectContaining({src:'/icons/icon-192.png',sizes:'192x192',type:'image/png'}),
    expect.objectContaining({src:'/icons/icon-512.png',sizes:'512x512',type:'image/png'}),
  ]));
  for(const icon of ['/icons/icon-192.png','/icons/icon-512.png','/apple-touch-icon.png']){
    const response=await page.request.get(icon);
    expect(response.ok()).toBeTruthy();
    expect(response.headers()['content-type']).toContain('image/png');
  }
  const worker=await page.request.get('/sw.js').then(response=>response.text());
  expect(worker).toContain("civicquest-shell-v2");
  expect(worker).not.toContain('/api/v1');

  await page.goto('/profile');
  await useDemoIdentity(page,'maya');
  await page.goto('/notifications');
  await page.getByRole('checkbox',{name:/Browser push/}).click();
  await expect(page.getByRole('status')).toContainText('unavailable in this local configuration');
  await expect(page.getByText(/Inbox preferences still work/)).toBeVisible();
});

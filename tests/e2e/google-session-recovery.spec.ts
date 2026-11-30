import {expect,test} from '@playwright/test';

test.beforeEach(async ({page}) => {
  await page.addInitScript(() => {
    localStorage.setItem('cq_onboarding_complete','1');
    sessionStorage.setItem('cq_splash_seen','1');
  });
});

test('Google connection repairs a stale CSRF-only browser session',async ({page,context}) => {
  await page.goto('/profile');
  const config=await page.request.get('/api/v1/config').then(response=>response.json());
  test.skip(!config.google.enabled,'Requires configured local Google credentials');
  await expect.poll(async()=>Boolean((await context.cookies()).find(cookie=>cookie.name==='cq_session'))).toBe(true);
  await expect.poll(async()=>Boolean((await context.cookies()).find(cookie=>cookie.name==='cq_csrf'))).toBe(true);

  // Reproduce an interrupted/expired session while leaving the readable CSRF
  // cookie behind. The shared API client must recover before linking Google.
  await context.clearCookies({name:'cq_session'});
  await page.route('https://accounts.google.com/**',route=>route.fulfill({
    status:200,
    contentType:'text/html',
    body:'<h1>Google authorization reached</h1>',
  }));
  await page.reload();
  await page.getByRole('button',{name:/Continue with Google|Connect Google/}).click();
  await expect(page).toHaveURL(/accounts\.google\.com\/o\/oauth2\/v2\/auth/);
  await expect(page.getByRole('heading',{name:'Google authorization reached'})).toBeVisible();
});

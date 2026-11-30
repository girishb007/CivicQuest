import {expect,test} from '@playwright/test';

test.beforeEach(async ({page}) => {
  await page.addInitScript(() => {
    localStorage.setItem('cq_onboarding_complete', '1');
    sessionStorage.setItem('cq_splash_seen', '1');
  });
});

test('Google callback results are explained in-app and removed from the URL', async ({page}) => {
  await page.goto('/profile?google_auth=invalid_state');
  await expect(page.getByRole('status')).toContainText('expired or was already used');
  await expect(page).toHaveURL(/\/profile$/);

  await page.goto('/profile?google_auth=provider_unavailable');
  await expect(page.getByRole('status')).toContainText('temporarily unavailable');
  await expect(page).toHaveURL(/\/profile$/);
});

test('Google account connection remains visible when local credentials are absent', async ({page}) => {
  await page.goto('/profile');
  const action=page.getByRole('button',{name:/Continue with Google|Connect Google/});
  await expect(action).toBeVisible();
  const config=await page.request.get('/api/v1/config').then(response=>response.json());
  if(!config.google.enabled){
    await action.click();
    await expect(page.getByRole('status')).toContainText('Google sign-in needs OAuth credentials');
    await expect(page.getByText('Google OAuth is not configured on this local server.')).toBeVisible();
  }
});

import {expect, test, type Browser, type BrowserContext, type Page} from '@playwright/test';
import path from 'node:path';
import {useDemoIdentity} from './support/demo-session';

async function openRole(browser:Browser, role:'Maya'|'Admin', geolocation=false):Promise<{context:BrowserContext,page:Page}> {
  const context=await browser.newContext({
    baseURL:'http://localhost:3000',
    geolocation:geolocation?{latitude:19.076,longitude:72.8777}:undefined,
    permissions:geolocation?['geolocation']:[],
  });
  await context.addInitScript(()=>{
    localStorage.setItem('cq_onboarding_complete','1');
    sessionStorage.setItem('cq_splash_seen','1');
  });
  const page=await context.newPage();
  await page.goto('/profile');
  await useDemoIdentity(page,role.toLowerCase() as 'maya'|'admin');
  return {context,page};
}

async function csrf(page:Page){
  return (await page.context().cookies()).find(cookie=>cookie.name==='cq_csrf')?.value||'';
}

test('citizen Action proof is approved once and an invalidation reverses its XP',async({browser})=>{
  test.setTimeout(120000);
  const administrator=await openRole(browser,'Admin');
  const now=Date.now();
  const title=`Action acceptance ${now.toString(36)}`;
  const created=await administrator.page.request.post('/api/v1/admin/actions',{
    headers:{'X-CSRF-Token':await csrf(administrator.page),'Idempotency-Key':crypto.randomUUID()},
    data:{title,description:'Synthetic browser acceptance cleanup.',organizer:'CivicQuest Test',location_name:'Mumbai test point',lat:19.076,lng:72.8777,starts_at:new Date(now-5*60_000).toISOString(),ends_at:new Date(now+2*60*60_000).toISOString(),capacity:10,status:'published'},
  });
  expect(created.ok()).toBeTruthy();
  const actionId=(await created.json()).id;

  const citizen=await openRole(browser,'Maya',true);
  const startingXp=(await citizen.page.request.get('/api/v1/me').then(response=>response.json())).xp;
  await citizen.page.goto(`/actions/${actionId}`);
  await citizen.page.getByRole('button',{name:'Count me in'}).click();
  await expect(citizen.page.getByText('Joined',{exact:true})).toBeVisible();
  await citizen.page.getByRole('button',{name:'Check in at the event'}).click();
  await expect(citizen.page.getByLabel('Live before photo')).toBeVisible();
  const evidence=path.resolve('data/samples/garbage_dump.jpg');
  await citizen.page.getByLabel('Live before photo').setInputFiles(evidence);
  await citizen.page.getByLabel('Live after photo').setInputFiles(evidence);
  const submitted=citizen.page.waitForResponse(response=>response.url().endsWith(`/civic-actions/${actionId}/complete`)&&response.request().method()==='POST');
  await citizen.page.getByRole('button',{name:/Submit your impact proof/}).click();
  expect((await submitted).ok()).toBeTruthy();
  await expect(citizen.page.getByText(/waiting for admin verification/)).toBeVisible();

  await administrator.page.goto('/admin');
  await administrator.page.getByRole('tab',{name:'Actions',exact:true}).click();
  const action=administrator.page.locator('.review-card',{hasText:title});
  await action.getByRole('button',{name:'Review participants (1)'}).click();
  await expect(action.locator('.status-pill',{hasText:'Pending'})).toBeVisible();
  await action.getByRole('button',{name:'Verify impact'}).click();
  await expect(action.locator('.status-pill',{hasText:'Verified'})).toBeVisible();

  await citizen.page.reload();
  await expect(citizen.page.getByText(/impact is verified/)).toBeVisible();
  await expect.poll(async()=>(await citizen.page.request.get('/api/v1/me').then(response=>response.json())).xp).toBe(startingXp+120);

  await action.getByRole('button',{name:'Reverse approval'}).click();
  await expect(action.locator('.status-pill',{hasText:'Rejected'})).toBeVisible();
  await citizen.page.reload();
  await expect(citizen.page.getByText(/proof was not accepted/)).toBeVisible();
  await expect.poll(async()=>(await citizen.page.request.get('/api/v1/me').then(response=>response.json())).xp).toBe(startingXp);
  await citizen.context.close();
  await administrator.context.close();
});

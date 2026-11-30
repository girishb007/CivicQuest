import type {Page} from '@playwright/test';

export type DemoPersona='maya'|'arjun'|'moderator'|'admin';

export async function useDemoIdentity(page:Page,persona:DemoPersona){
  const csrf=(await page.context().cookies()).find(cookie=>cookie.name==='cq_csrf')?.value;
  if(!csrf)throw new Error('Guest session was not initialized before selecting a test identity');
  const response=await page.request.post(`/api/v1/auth/demo/${persona}`,{
    headers:{'X-CSRF-Token':csrf},
  });
  if(!response.ok())throw new Error(`Could not select ${persona} test identity: ${response.status()} ${await response.text()}`);
  await page.reload();
}

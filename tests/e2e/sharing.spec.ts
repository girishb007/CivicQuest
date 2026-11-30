import {expect,test} from '@playwright/test';
import {useDemoIdentity} from './support/demo-session';

declare global { interface Window {__sharedFile?:string;__copiedUrl?:string} }

test('Civic Card supports file share, WhatsApp, copy, download and revocation fallback',async({page})=>{
  test.setTimeout(90000);
  await page.addInitScript(()=>{
    localStorage.setItem('cq_onboarding_complete','1');
    sessionStorage.setItem('cq_splash_seen','1');
    Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>true});
    Object.defineProperty(navigator,'share',{configurable:true,value:async(data:ShareData)=>{window.__sharedFile=data.files?.[0]?.name}});
    Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async(value:string)=>{window.__copiedUrl=value}}});
  });
  await page.goto('/profile');
  await useDemoIdentity(page,'maya');
  await page.getByRole('button',{name:'Create Civic Card'}).click();
  const preview=page.getByAltText('Generated Civic Card');
  await expect(preview).toBeVisible({timeout:30000});
  const cardUrl=await preview.getAttribute('src');
  expect(cardUrl).toMatch(/\/api\/v1\/share-cards\/.+\/image/);

  await page.getByRole('button',{name:'Share',exact:true}).click();
  await expect.poll(()=>page.evaluate(()=>window.__sharedFile)).toBe('civicquest-card.png');
  await page.getByRole('button',{name:'Copy link'}).click();
  await expect.poll(()=>page.evaluate(()=>window.__copiedUrl)).toContain('/api/v1/share-cards/');
  const whatsapp=page.getByRole('link',{name:'WhatsApp'});
  await expect(whatsapp).toHaveAttribute('href',/https:\/\/wa\.me\/\?text=/);
  const download=page.waitForEvent('download');
  await page.getByRole('button',{name:'Download'}).click();
  expect((await download).suggestedFilename()).toBe('civicquest-card.png');

  const cardId=cardUrl!.split('/').at(-2);
  await page.route(new RegExp(`/api/v1/share-cards/${cardId}/image(?:\\?|$)`),route=>route.fulfill({status:404,contentType:'application/json',body:'{"error":{"message":"revoked"}}'}));
  await page.getByRole('button',{name:'Copy link'}).click();
  await expect(page.locator('p.error[role="alert"]')).toContainText('revoked');
});

import type {UploadAttempt} from './api';

export type PlaceAttempt = {
  signature:string;
  file:File;
  key:string;
  finalizeKey:string;
  id?:string;
  upload:UploadAttempt;
};

type Stored = {
  version:1;
  savedAt:number;
  file?:Blob;
  bytes?:ArrayBuffer;
  inlineData?:string;
  name:string;
  type:string;
  lastModified:number;
  attempt?:Omit<PlaceAttempt,'file'|'upload'>&{upload:UploadAttempt};
};

const database='civicquest-local-v1';
const store='draft-evidence';
const key='place';
const maxAge=24*60*60*1000;
const cacheName='civicquest-private-drafts-v1';
const cacheKey='/__civicquest_private_draft/place';
const metadataKey='cq_place_evidence_v1';

function openDatabase():Promise<IDBDatabase>{
  return new Promise((resolve,reject)=>{
    const request=indexedDB.open(database,1);
    request.onupgradeneeded=()=>request.result.createObjectStore(store);
    request.onsuccess=()=>resolve(request.result);
    request.onerror=()=>reject(request.error);
  });
}

async function transaction(mode:IDBTransactionMode,run:(bucket:IDBObjectStore)=>IDBRequest){
  if(typeof indexedDB==='undefined')return undefined;
  const db=await openDatabase();
  try{return await new Promise<any>((resolve,reject)=>{
    const tx=db.transaction(store,mode);const request=run(tx.objectStore(store));
    request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(request.error);
  });}finally{db.close();}
}

export async function savePlaceRecovery(file:File,attempt?:PlaceAttempt){
  const safeAttempt=attempt?{
    signature:attempt.signature,key:attempt.key,finalizeKey:attempt.finalizeKey,id:attempt.id,
    upload:{mediaId:attempt.upload.mediaId,uploaded:attempt.upload.uploaded,completed:attempt.upload.completed},
  }:undefined;
  const metadata:Omit<Stored,'file'|'bytes'|'inlineData'>={version:1,savedAt:Date.now(),name:file.name,type:file.type,lastModified:file.lastModified,attempt:safeAttempt};
  try{
    const stored=await Promise.race([
      (async()=>{
        const cache=await caches.open(cacheName);
        await cache.put(cacheKey,new Response(file,{headers:{'content-type':file.type||'application/octet-stream'}}));
        return true;
      })(),
      new Promise<false>(resolve=>setTimeout(()=>resolve(false),750)),
    ]);
    if(!stored)throw new Error('Browser binary storage timed out');
    localStorage.setItem(metadataKey,JSON.stringify(metadata));
  }catch{
    // Playwright's macOS 14 WebKit and older private-mode Safari builds can
    // reject binary Cache Storage. Preserve small evidence inline as a bounded
    // fallback; large photos still retain their text draft and can be re-picked.
    if(file.size<=2_500_000){
      const inlineData=await new Promise<string>((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result));reader.onerror=()=>reject(reader.error);reader.readAsDataURL(file)});
      localStorage.setItem(metadataKey,JSON.stringify({...metadata,inlineData}));
    }
  }
}

export async function loadPlaceRecovery():Promise<{file:File;attempt?:PlaceAttempt}|undefined>{
  try{
    const raw=localStorage.getItem(metadataKey);
    if(raw){
      const value=JSON.parse(raw) as Omit<Stored,'file'|'bytes'>;
      if(value.version===1&&Date.now()-value.savedAt<=maxAge){
        if(value.inlineData){
          const blob=await fetch(value.inlineData).then(response=>response.blob());
          const file=new File([blob],value.name,{type:value.type,lastModified:value.lastModified});
          return {file,attempt:value.attempt?{...value.attempt,file,upload:{...value.attempt.upload}}:undefined};
        }
        const response=await (await caches.open(cacheName)).match(cacheKey);
        if(response){
          const file=new File([await response.blob()],value.name,{type:value.type,lastModified:value.lastModified});
          return {file,attempt:value.attempt?{...value.attempt,file,upload:{...value.attempt.upload}}:undefined};
        }
      }
      await clearPlaceRecovery();
    }
    // Read legacy IndexedDB evidence once so existing drafts survive upgrade.
    const value=await transaction('readonly',bucket=>bucket.get(key)) as Stored|undefined;
    if(!value||value.version!==1||Date.now()-value.savedAt>maxAge){await clearPlaceRecovery();return undefined;}
    const evidence=value.bytes??value.file;
    if(!evidence)return undefined;
    const file=value.file instanceof File?value.file:new File([evidence],value.name,{type:value.type,lastModified:value.lastModified});
    return {file,attempt:value.attempt?{...value.attempt,file,upload:{...value.attempt.upload}}:undefined};
  }catch{return undefined;}
}

export async function clearPlaceRecovery(){
  localStorage.removeItem(metadataKey);
  try{await (await caches.open(cacheName)).delete(cacheKey);}catch{}
  try{await transaction('readwrite',bucket=>bucket.delete(key));}catch{}
}

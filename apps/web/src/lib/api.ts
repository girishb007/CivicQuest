export class ApiError extends Error { constructor(message:string, public code:string, public status:number) { super(message); } }
export function csrf() { return typeof document === 'undefined' ? '' : decodeURIComponent(document.cookie.split('; ').find(c=>c.startsWith('cq_csrf='))?.split('=').slice(1).join('=') || ''); }
let starting:Promise<unknown>|undefined;
export async function ensureSession(force=false){
  if (force || !csrf()) { starting ||= fetch('/api/v1/sessions/guest',{method:'POST',credentials:'include'}).then(r=>{if(!r.ok)throw new Error('Could not start your guest session');}).finally(()=>{starting=undefined;}); await starting; }
}
export async function api<T=any>(path:string, options:RequestInit={}):Promise<T>{
  await ensureSession();
  const request=()=>fetch('/api/v1'+path,{...options,credentials:'include',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf(),...(options.headers||{})}});
  let response=await request();
  let result=await response.json();
  // cq_session is HTTP-only, so the browser cannot directly distinguish a
  // valid session from a stale visible CSRF cookie. A SESSION_REQUIRED reply
  // means the mutation did not run; establish a fresh guest session and retry
  // it once with the replacement CSRF token.
  if(response.status===401&&result.error?.code==='SESSION_REQUIRED'&&path!=='/sessions/guest'){
    await ensureSession(true);
    response=await request();
    result=await response.json();
  }
  if(!response.ok) throw new ApiError(result.error?.message || 'Please try again.',result.error?.code || 'REQUEST_FAILED',response.status);
  return result;
}
export function post<T=any>(path:string,body:unknown={},key?:string){return api<T>(path,{method:'POST',body:JSON.stringify(body),headers:key?{'Idempotency-Key':key}:{}});}
export type UploadAttempt = {
  authorization?: {id:string;upload_url:string;headers:Record<string,string>;expires_in?:number};
  mediaId?: string;
  uploaded?: boolean;
  completed?: boolean;
};
const recoverableUpload = (error:unknown) => error instanceof ApiError
  && ['UPLOAD_EXPIRED','UPLOAD_MISSING','NOT_FOUND','FORBIDDEN'].includes(error.code);
export async function uploadPhoto(path:string,file:File,role='evidence',attempt:UploadAttempt={},onProgress?:(state:UploadAttempt)=>void) {
  const type=file.type || (file.name.toLowerCase().endsWith('.heic')?'image/heic':'image/jpeg');
  let renewed=false;
  const changed=()=>onProgress?.(attempt);
  const reset=()=>{delete attempt.authorization;delete attempt.mediaId;delete attempt.uploaded;delete attempt.completed;changed();};
  if(attempt.authorization&&!attempt.mediaId)attempt.mediaId=attempt.authorization.id;
  while(true){
    if(attempt.completed&&attempt.mediaId)return attempt.mediaId;
    if(attempt.uploaded&&attempt.mediaId){
      try{
        await post(`/media/${attempt.mediaId}/complete`);
        attempt.completed=true;changed();return attempt.mediaId;
      }catch(error){
        if(renewed||!recoverableUpload(error))throw error;
        renewed=true;reset();continue;
      }
    }
    let signed=attempt.authorization;
    if(!signed){
      signed=await post<NonNullable<UploadAttempt['authorization']>>(path,{content_type:type,size:file.size,role});
      attempt.authorization=signed;
      attempt.mediaId=signed.id;changed();
    }
    const local=signed.upload_url.startsWith('/');
    const response=await fetch(signed.upload_url,{method:'PUT',body:file,credentials:local?'include':'omit',headers:{...signed.headers,...(local?{'X-CSRF-Token':csrf()}:{})}});
    if(!response.ok){
      if(!renewed&&[401,403,404,410].includes(response.status)){renewed=true;reset();continue;}
      throw new Error('Photo upload failed. Please retry.');
    }
    attempt.uploaded=true;changed();
  }
}
export function locate():Promise<{lat:number;lng:number;accuracy_m:number}>{return new Promise((resolve,reject)=>{if(!navigator.geolocation)return reject(new Error('Choose your location manually.'));navigator.geolocation.getCurrentPosition(p=>resolve({lat:p.coords.latitude,lng:p.coords.longitude,accuracy_m:p.coords.accuracy}),()=>reject(new Error('Location is unavailable. You can choose an area manually.')),{enableHighAccuracy:true,timeout:15000,maximumAge:15000});});}
export function pretty(value:string){return value?.replace(/[_-]/g,' ').replace(/\b\w/g,c=>c.toUpperCase()) || '';}

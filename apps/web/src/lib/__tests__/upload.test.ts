import {afterEach, expect, test, vi} from 'vitest';
import {uploadPhoto, type UploadAttempt} from '../api';

afterEach(()=>vi.unstubAllGlobals());

test('a lost completion response retries the same media without another upload', async()=>{
 vi.stubGlobal('document',{cookie:'cq_csrf=test'});
 const fetcher=vi.fn()
   .mockResolvedValueOnce(Response.json({id:'media-1',upload_url:'/upload',headers:{}}))
   .mockResolvedValueOnce(new Response('',{status:200}))
   .mockRejectedValueOnce(new TypeError('Network interrupted'))
   .mockResolvedValueOnce(Response.json({state:'processed'}));
 vi.stubGlobal('fetch',fetcher);
 const attempt:UploadAttempt={};const file=new File(['synthetic'],'photo.jpg',{type:'image/jpeg'});
 await expect(uploadPhoto('/reports/one/media/presign',file,'evidence',attempt)).rejects.toThrow('Network interrupted');
 await expect(uploadPhoto('/reports/one/media/presign',file,'evidence',attempt)).resolves.toBe('media-1');
 expect(fetcher.mock.calls.map(call=>call[0])).toEqual([
  '/api/v1/reports/one/media/presign','/upload','/api/v1/media/media-1/complete','/api/v1/media/media-1/complete']);
 await uploadPhoto('/reports/one/media/presign',file,'evidence',attempt);
 expect(fetcher).toHaveBeenCalledTimes(4);
});

test('an expired completion authorization is replaced and the photo is uploaded once more',async()=>{
 vi.stubGlobal('document',{cookie:'cq_csrf=test'});
 const fetcher=vi.fn()
   .mockResolvedValueOnce(Response.json({id:'media-old',upload_url:'/old-upload',headers:{}}))
   .mockResolvedValueOnce(new Response('',{status:200}))
   .mockResolvedValueOnce(Response.json({error:{code:'UPLOAD_EXPIRED',message:'Request a new upload'}},{status:410}))
   .mockResolvedValueOnce(Response.json({id:'media-new',upload_url:'/new-upload',headers:{}}))
   .mockResolvedValueOnce(new Response('',{status:200}))
   .mockResolvedValueOnce(Response.json({id:'media-new',state:'processed'}));
 vi.stubGlobal('fetch',fetcher);
 const attempt:UploadAttempt={};const file=new File(['synthetic'],'photo.heic',{type:'image/heic'});
 await expect(uploadPhoto('/reports/one/media/presign',file,'evidence',attempt)).resolves.toBe('media-new');
 expect(attempt).toMatchObject({mediaId:'media-new',uploaded:true,completed:true});
 expect(fetcher.mock.calls.map(call=>call[0])).toEqual([
  '/api/v1/reports/one/media/presign','/old-upload','/api/v1/media/media-old/complete',
  '/api/v1/reports/one/media/presign','/new-upload','/api/v1/media/media-new/complete']);
});

test('an expired storage PUT obtains a fresh authorization',async()=>{
 vi.stubGlobal('document',{cookie:'cq_csrf=test'});
 const fetcher=vi.fn()
   .mockResolvedValueOnce(Response.json({id:'media-old',upload_url:'/old-upload',headers:{}}))
   .mockResolvedValueOnce(new Response('',{status:403}))
   .mockResolvedValueOnce(Response.json({id:'media-new',upload_url:'/new-upload',headers:{}}))
   .mockResolvedValueOnce(new Response('',{status:200}))
   .mockResolvedValueOnce(Response.json({id:'media-new',state:'processed'}));
 vi.stubGlobal('fetch',fetcher);
 const attempt:UploadAttempt={};const file=new File(['synthetic'],'photo.jpg',{type:'image/jpeg'});
 await expect(uploadPhoto('/reports/one/media/presign',file,'evidence',attempt)).resolves.toBe('media-new');
 expect(fetcher.mock.calls.map(call=>call[0])).toEqual([
  '/api/v1/reports/one/media/presign','/old-upload','/api/v1/reports/one/media/presign',
  '/new-upload','/api/v1/media/media-new/complete']);
});

'use client';

import {Copy, Download, MessageCircle, Share2} from 'lucide-react';
import {useState} from 'react';

type Props={url:string;filename:string;title:string;notify:(message:string)=>void};

export function ShareCardActions({url,filename,title,notify}:Props){
 const [unavailable,setUnavailable]=useState(false);
 const absolute=()=>new URL(url,location.origin).href;
 async function file(){const response=await fetch(url,{cache:'no-store'});if(!response.ok){setUnavailable(true);throw new Error('This card is no longer available because its source visibility changed.')}return new File([await response.blob()],filename,{type:'image/png'})}
 async function share(){try{const image=await file();if(navigator.share&&(!navigator.canShare||navigator.canShare({files:[image]}))){await navigator.share({title,files:[image]});notify('Share sheet opened');return}await navigator.clipboard.writeText(absolute());notify('Share link copied')}catch(error:any){notify(error.message||'Sharing was cancelled')}}
 async function download(){try{const image=await file();const object=URL.createObjectURL(image);const anchor=document.createElement('a');anchor.href=object;anchor.download=filename;anchor.click();setTimeout(()=>URL.revokeObjectURL(object),1000)}catch(error:any){notify(error.message)}}
 async function copy(){try{await file();await navigator.clipboard.writeText(absolute());notify('Share link copied')}catch(error:any){notify(error.message)}}
 if(unavailable)return <p className="error" role="alert">This share card was revoked after its source visibility changed.</p>;
 return <div className="share-actions"><button className="button dark" onClick={share}><Share2/>Share</button><a className="button outline" href={`https://wa.me/?text=${encodeURIComponent(`${title} ${absolute()}`)}`} target="_blank" rel="noreferrer"><MessageCircle/>WhatsApp</a><button className="button outline" onClick={copy}><Copy/>Copy link</button><button className="button outline" onClick={download}><Download/>Download</button></div>
}

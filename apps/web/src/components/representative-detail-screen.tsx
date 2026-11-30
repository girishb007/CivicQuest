'use client';

import {useQuery} from '@tanstack/react-query';
import {ArrowLeft,ArrowRight,Building2,CheckCircle2,ExternalLink,Flag,MapPin,ShieldCheck} from 'lucide-react';
import Link from 'next/link';
import {api,pretty} from '@/lib/api';

export function RepresentativeDetailScreen({id}:{id:string}){
 const query=useQuery({queryKey:['representative',id],queryFn:()=>api(`/representatives/${id}`)});
 if(query.isPending)return <div className="state"><Building2/><p>Opening representative context…</p></div>;
 if(query.isError)return <div className="error">This representative record is unavailable.</div>;
 const item=query.data,stats=item.statistics;
 return <><Link className="back-link" href={`/areas/${item.area.id}`}><ArrowLeft/>Back to {item.area.name}</Link>
  <header className="representative-hero">{item.photo_url?<img src={item.photo_url} alt=""/>:<span>{item.name.charAt(0)}</span>}<div><span className="kicker">{item.role} · CURRENT REVIEWED RECORD</span><h1>{item.name}</h1><p>{item.party}</p><Link href={`/areas/${item.area.id}`}><MapPin/>{item.area.name} · {pretty(item.area.area_type)}</Link></div></header>
  <section className="representative-note"><ShieldCheck/><p>This page shows reports located inside the represented constituency. The representative is civic context; BMC operational ownership depends on issue category and location.</p></section>
  <div className="representative-stats"><span><strong>{stats.active}</strong>Active</span><span><strong>{stats.resolved}</strong>Resolved</span><span><strong>{stats.total_reports}</strong>Total</span><span><strong>{stats.resolution_rate===null?'—':`${Math.round(stats.resolution_rate*100)}%`}</strong>Resolved</span></div>
  <section className="report-section"><h2><Flag/>Reports in {item.area.name}</h2><p className="field-note">{stats.counting_method}.</p>{item.reports.map((report:any)=><Link className="representative-report" href={`/i/${report.public_code}`} key={report.id}>{report.image_url?<img src={report.image_url} alt=""/>:<span className="report-thumb"><Flag/></span>}<span><strong>{report.title}</strong><small>{report.address}</small><small>{report.public_code} · {pretty(report.status)} · {report.severity} severity</small></span><ArrowRight/></Link>)}{!item.reports.length&&<p>No public reports are currently recorded in this constituency.</p>}</section>
  <section className="report-section"><h2><CheckCircle2/>Issue summary</h2>{Object.entries(stats.by_category).map(([name,count])=><div className="accountability-line" key={name}><span>{name}</span><strong>{String(count)}</strong></div>)}{!Object.keys(stats.by_category).length&&<p>No report categories to summarize.</p>}</section>
  <section className="report-section"><h2><MapPin/>Geographic coverage</h2><p className="field-note">{item.context_note}</p><h3>Overlapping BMC wards</h3><div className="coverage-links">{item.wards.map((ward:any)=><Link href={`/areas/${ward.id}`} key={ward.id}>{ward.name}<ArrowRight/></Link>)}</div>{!item.wards.length&&<p>No reviewed ward overlap is available.</p>}{item.constituencies.length>0&&<><h3>Related electoral boundaries</h3><div className="coverage-links">{item.constituencies.map((area:any)=><Link href={`/areas/${area.id}`} key={area.id}>{area.name}<small>{pretty(area.area_type)}</small><ArrowRight/></Link>)}</div></>}</section>
  <section className="representative-source"><ShieldCheck/><div><strong>Officeholder source</strong><p>{item.source_name} · effective from {item.effective_from}</p><a href={item.source_url} target="_blank" rel="noreferrer">View reviewed source <ExternalLink/></a>{item.photo_source_url&&<a href={item.photo_source_url} target="_blank" rel="noreferrer">Portrait source <ExternalLink/></a>}</div></section>
 </>;
}

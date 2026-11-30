'use client';

import {useQuery} from '@tanstack/react-query';
import {ArrowUpRight, MapPin, Search, UsersRound} from 'lucide-react';
import {useState} from 'react';
import {api} from '@/lib/api';

export function ActionsHub({me}:{me:any}) {
  const [tab, setTab] = useState<'communities'|'leaderboard'>('communities');
  const [search, setSearch] = useState('');
  const [areaId, setAreaId] = useState('');
  const groups = useQuery({queryKey:['community-groups'], queryFn:()=>api('/community-groups'), enabled:tab==='communities'});
  const geography = useQuery({queryKey:['geography'], queryFn:()=>api('/geography')});
  const wards = (geography.data?.features || []).filter((feature:any)=>feature.properties.type==='ward').sort((a:any,b:any)=>a.properties.name.localeCompare(b.properties.name));
  const selectedWard = areaId || (wards.some((ward:any)=>ward.properties.id===me?.home_area_id) ? me.home_area_id : wards[0]?.properties.id) || '';
  const standings = useQuery({queryKey:['community-ward-leaderboard',selectedWard], queryFn:()=>api(`/leaderboards/local?period=month&area_id=${encodeURIComponent(selectedWard)}`), enabled:tab==='leaderboard' && Boolean(selectedWard)});
  const needle = search.trim().toLocaleLowerCase();
  const items = (groups.data?.items || []).filter((group:any)=> {
    // Fixture contacts are not real communities that citizens can join.
    if (group.provenance?.source_name==='CivicQuest synthetic fixture') return false;
    const areaName = wards.find((ward:any)=>ward.properties.id===group.area?.id)?.properties.name || '';
    return `${group.name} ${group.coverage} ${group.area?.name || ''} ${areaName}`.toLocaleLowerCase().includes(needle);
  });

  return <section className="community-hub">
    <header className="community-heading"><h1>Community</h1></header>
    <div className="hub-tabs community-tabs" role="tablist" aria-label="Community sections">
      {([['communities','Nearby communities'],['leaderboard','Ward leaderboard']] as const).map(([value,label])=><button id={`community-tab-${value}`} key={value} role="tab" aria-selected={tab===value} aria-controls={`community-panel-${value}`} tabIndex={tab===value?0:-1} className={tab===value?'selected':''} onClick={()=>setTab(value)} onKeyDown={event=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(event.key)){event.preventDefault();const next=event.key==='Home'?'communities':event.key==='End'?'leaderboard':tab==='communities'?'leaderboard':'communities';setTab(next);document.getElementById(`community-tab-${next}`)?.focus();}}}>{label}</button>)}
    </div>
    {tab==='communities' ? <div id="community-panel-communities" role="tabpanel" aria-labelledby="community-tab-communities">
      <div className="community-search"><Search size={18}/><input type="search" aria-label="Search communities by ward or area" placeholder="Search ward or area" value={search} onChange={event=>setSearch(event.target.value)}/></div>
      {groups.isPending ? <p className="community-state" role="status">Loading communities…</p> : groups.isError ? <div className="community-state" role="alert">Communities could not load. <button onClick={()=>groups.refetch()}>Try again</button></div> : <div className="community-directory">
        {items.map((group:any)=><article className="community-card" key={group.id}><span className="community-symbol"><UsersRound size={22}/></span><div><h2>{group.name}</h2><p><MapPin size={12}/>{group.coverage || group.area?.name}</p></div><a href={group.contact_url} target="_blank" rel="noopener noreferrer" aria-label={`Join ${group.name} via their website or contact page`}>Join <ArrowUpRight size={14}/></a></article>)}
        {!items.length && <p className="community-state">{needle?'No communities found for this ward or area.':'No local NGOs or communities listed yet.'}</p>}
      </div>}
    </div> : <div id="community-panel-leaderboard" role="tabpanel" aria-labelledby="community-tab-leaderboard">
      <label className="community-ward-picker">Ward<select aria-label="Leaderboard ward" value={selectedWard} onChange={event=>setAreaId(event.target.value)}>{wards.map((ward:any)=><option key={ward.properties.id} value={ward.properties.id}>{ward.properties.name}</option>)}</select></label>
      {geography.isError || standings.isError ? <div className="community-state" role="alert">Leaderboard could not load. <button onClick={()=>{geography.refetch();standings.refetch();}}>Try again</button></div> : geography.isPending || (selectedWard && standings.isPending) ? <p className="community-state" role="status">Loading leaderboard…</p> : <div className="community-standings"><div className="community-standings-label"><span>This month</span><span>Verified XP</span></div>
        {standings.data?.items?.map((person:any)=><div className="community-standing" key={person.handle}><span>{person.rank}</span><strong>{person.display_name}</strong><span>{person.xp.toLocaleString('en-IN')}</span></div>)}
        {!standings.data?.items?.length && <p className="community-state">No standings for this ward yet.</p>}
      </div>}
    </div>}
  </section>;
}

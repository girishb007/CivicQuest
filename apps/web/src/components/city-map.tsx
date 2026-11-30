'use client';
import {useEffect,useRef,useState} from 'react';
import maplibregl,{Map as MapInstance,GeoJSONSource} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import {Layers} from 'lucide-react';
import type {Viewport} from '@/lib/explore-state';

type Location={lat:number;lng:number};
export type ReportMarker={id:string;title:string;category:string;status:string;severity?:string;lat:number;lng:number};
const points=(items:ReportMarker[])=>({type:'FeatureCollection' as const,features:items.map(item=>({type:'Feature' as const,geometry:{type:'Point' as const,coordinates:[item.lng,item.lat]},properties:{id:item.id,title:item.title,category:item.category,status:item.status,severity:item.severity||'medium'}}))});

export default function CityMap({items,geo,providerKey,onLocation,onReportSelect,onAreaSelect,center,viewport,onViewport}:{items:ReportMarker[];geo:any;providerKey?:string;center?:Location;onLocation?:(p:Location)=>void;onReportSelect?:(id:string)=>void;onAreaSelect?:(id:string)=>void;viewport?:Viewport;onViewport?:(v:Viewport)=>void}){
 const root=useRef<HTMLDivElement>(null);const map=useRef<MapInstance|null>(null);
 const latest=useRef({items,geo,onLocation,onReportSelect,onAreaSelect,center,viewport,onViewport});latest.current={items,geo,onLocation,onReportSelect,onAreaSelect,center,viewport,onViewport};
 const [failed,setFailed]=useState(false);
 const [wards,setWards]=useState(true);
 const [notice,setNotice]=useState('');
 const display=useRef({wards});display.current={wards};
 useEffect(()=>{
  if(!root.current)return;
  let instance:MapInstance;
  try{instance=new maplibregl.Map({container:root.current,style:providerKey?`https://api.maptiler.com/maps/streets-v2-light/style.json?key=${encodeURIComponent(providerKey)}`:'https://tiles.openfreemap.org/styles/positron',center:[latest.current.viewport?.lng??latest.current.center?.lng??72.851,latest.current.viewport?.lat??latest.current.center?.lat??19.033],zoom:latest.current.viewport?.zoom??10.5,attributionControl:{compact:true}});}catch{setFailed(true);return;}
  map.current=instance;setFailed(false);
  const labels=new Map<number,maplibregl.Marker>();
  instance.addControl(new maplibregl.NavigationControl({showCompass:true,visualizePitch:true}),'bottom-right');
  instance.on('error',()=>setNotice('Some map tiles could not load. You can still explore reports in List view.'));
  instance.on('style.load',()=>{
   setNotice('');

   instance.addSource('areas',{type:'geojson',data:latest.current.geo||{type:'FeatureCollection',features:[]}});
   instance.addLayer({id:'ward-fill',type:'fill',source:'areas',filter:['==',['get','type'],'ward'],paint:{'fill-color':'#459e9b','fill-opacity':0.045}});
   instance.addLayer({id:'ward-borders',type:'line',source:'areas',paint:{'line-color':'#598e95','line-width':1.2,'line-opacity':0.5}});
   for(const id of ['ward-fill','ward-borders'])instance.setLayoutProperty(id,'visibility',display.current.wards?'visible':'none');
   instance.addSource('reports',{type:'geojson',data:points(latest.current.items),cluster:true,clusterRadius:48,clusterMaxZoom:15,clusterProperties:{resolved_count:['+',['case',['==',['get','status'],'resolved'],1,0]]}});
   instance.addLayer({id:'report-clusters',type:'circle',source:'reports',filter:['has','point_count'],paint:{'circle-color':['case',['==',['get','resolved_count'],['get','point_count']],'#287250',['>',['get','resolved_count'],0],'#896322','#933737'],'circle-opacity':0.94,'circle-radius':['step',['get','point_count'],22,10,27,100,33],'circle-stroke-width':2,'circle-stroke-color':'#ffffff'}});
   instance.addLayer({id:'report-points',type:'circle',source:'reports',filter:['!',['has','point_count']],paint:{'circle-radius':9,'circle-color':['case',['==',['get','status'],'resolved'],'#347257',['match',['get','severity'],'high','#b95045','medium','#cc7d39','#5d8558']],'circle-stroke-color':['case',['==',['get','status'],'resolved'],'#b9dbc5','#ffffff'],'circle-stroke-width':['case',['==',['get','status'],'resolved'],4,2]}});
  });
  // DOM labels only for visible clusters: no per-report DOM pins and no font provider
  // required in the credential-free geographic demo.
  const drawLabels=()=>{
   if(!instance.getLayer('report-clusters'))return;
   const visible=new Set<number>();
   for(const feature of instance.queryRenderedFeatures({layers:['report-clusters']})){
    const id=Number(feature.properties.cluster_id);if(visible.has(id)||feature.geometry.type!=='Point')continue;visible.add(id);
    const count=Number(feature.properties.point_count);
    let marker=labels.get(id);
    if(!marker){
     const button=document.createElement('button');button.type='button';button.className='map-cluster-count';
     button.addEventListener('click',async e=>{e.stopPropagation();try{const zoom=await (instance.getSource('reports') as GeoJSONSource).getClusterExpansionZoom(id);if(map.current===instance)instance.easeTo({center:marker!.getLngLat(),zoom});}catch{/* Source may have changed after filtering. */}});
     marker=new maplibregl.Marker({element:button}).setLngLat(feature.geometry.coordinates as [number,number]).addTo(instance);labels.set(id,marker);
    }
    marker.setLngLat(feature.geometry.coordinates as [number,number]);
    const resolved=Number(feature.properties.resolved_count)||0;
    const button=marker.getElement();button.textContent=count.toLocaleString('en-IN');button.setAttribute('aria-label',`Zoom into cluster of ${count} reports: ${count-resolved} unresolved, ${resolved} resolved`);button.dataset.status=resolved===count?'resolved':resolved?'mixed':'unresolved';
   }
   for(const [id,marker] of labels)if(!visible.has(id)){marker.remove();labels.delete(id);}
  };
  instance.on('render',drawLabels);
  instance.on('moveend',()=>{const p=instance.getCenter();latest.current.onViewport?.({lat:p.lat,lng:p.lng,zoom:instance.getZoom()});});
  instance.on('click',e=>{
   if(latest.current.onLocation){latest.current.onLocation({lat:e.lngLat.lat,lng:e.lngLat.lng});return;}
   if(!instance.getLayer('report-points'))return;
   const report=instance.queryRenderedFeatures(e.point,{layers:['report-points']})[0];
   if(report){latest.current.onReportSelect?.(String(report.properties.id));return;}
   if(!instance.getLayer('ward-fill'))return;
   const area=instance.queryRenderedFeatures(e.point,{layers:['ward-fill']})[0];
   if(area?.properties.id)latest.current.onAreaSelect?.(String(area.properties.id));
  });
  instance.on('mouseenter','report-points',()=>{instance.getCanvas().style.cursor='pointer';});
  instance.on('mouseleave','report-points',()=>{instance.getCanvas().style.cursor='';});
  return()=>{for(const marker of labels.values())marker.remove();instance.remove();map.current=null;};
 },[providerKey]);
 useEffect(()=>{const source=map.current?.getSource('reports') as GeoJSONSource|undefined;source?.setData(points(items));},[items]);
 useEffect(()=>{const source=map.current?.getSource('areas') as GeoJSONSource|undefined;if(geo)source?.setData(geo);},[geo]);
 useEffect(()=>{if(center&&map.current&&!latest.current.viewport){const current=map.current.getCenter();if(Math.abs(current.lng-center.lng)>0.000001||Math.abs(current.lat-center.lat)>0.000001)map.current.flyTo({center:[center.lng,center.lat],zoom:13,essential:false});}},[center]);
 useEffect(()=>{if(!viewport||!map.current)return;const current=map.current.getCenter();if(Math.abs(current.lng-viewport.lng)>.000001||Math.abs(current.lat-viewport.lat)>.000001||Math.abs(map.current.getZoom()-viewport.zoom)>.01)map.current.easeTo({center:[viewport.lng,viewport.lat],zoom:viewport.zoom,essential:false});},[viewport?.lat,viewport?.lng,viewport?.zoom]);
 function toggleWards(){const next=!wards;setWards(next);for(const id of ['ward-fill','ward-borders'])if(map.current?.getLayer(id))map.current.setLayoutProperty(id,'visibility',next?'visible':'none');}
 return <div className="map-canvas-shell"><div ref={root} className="city-map" role="region" tabIndex={0} aria-label="Map of nearby civic reports. A list alternative is available."/><div className="map-display-controls" aria-label="Map appearance"><button aria-pressed={wards} onClick={toggleWards}><Layers size={15}/>Wards<span className="ward-toggle-indicator" aria-hidden="true"/></button></div>{notice&&<p className="map-provider-notice" role="status">{notice}</p>}{failed&&<p role="status">The map could not load. Use the List view to explore reports.</p>}</div>;
}

/* Circular, straight-line road study. The map renderer is injected by SLROADS. */
((root,factory)=>{
  const tool=factory();
  if(typeof module==='object'&&module.exports)module.exports=tool;
  else root.SLRoadStudy=tool;
})(typeof window==='object'?window:null,()=>{
  'use strict';
  const R=6371008.8, RAD=Math.PI/180, MAIN=new Set(['motorway','trunk','primary','secondary','tertiary']);
  const empty=()=>({type:'FeatureCollection',features:[]});
  const boundsCache=new WeakMap();
  let refreshCurrent=()=>{};
  function projector([lng,lat]){
    const lat0=lat*RAD, lng0=lng*RAD, sin0=Math.sin(lat0), cos0=Math.cos(lat0);
    return ([x,y])=>{
      const phi=y*RAD, lambda=x*RAD-lng0, sin=Math.sin(phi), cos=Math.cos(phi);
      const east=cos*Math.sin(lambda), north=cos0*sin-sin0*cos*Math.cos(lambda);
      const distance=Math.atan2(Math.hypot(east,north),sin0*sin+cos0*cos*Math.cos(lambda));
      const norm=Math.hypot(east,north), scale=norm>1e-14?R*distance/norm:R;
      return [east*scale,north*scale];
    };
  }
  function segmentLength(a,b,r){
    const [ax,ay]=a, dx=b[0]-ax, dy=b[1]-ay, d2=dx*dx+dy*dy;
    if(d2===0)return 0;
    const closest=-(ax*dx+ay*dy)/d2;
    const x=ax+closest*dx, y=ay+closest*dy;
    const halfChord2=r*r-x*x-y*y;
    if(halfChord2<=0)return 0;
    const half=Math.sqrt(halfChord2/d2);
    return Math.max(0,Math.min(1,closest+half)-Math.max(0,closest-half))*Math.sqrt(d2);
  }
  function bbox(f){
    const cached=boundsCache.get(f);
    if(cached)return cached;
    const g=f.geometry;
    if(!g||!['LineString','MultiLineString'].includes(g.type))return null;
    const lines=g.type==='LineString'?[g.coordinates]:g.coordinates;
    let west=Infinity,south=Infinity,east=-Infinity,north=-Infinity;
    for(const line of lines)for(const c of line){
      if(!c||!Number.isFinite(c[0])||!Number.isFinite(c[1]))continue;
      west=Math.min(west,c[0]); south=Math.min(south,c[1]);
      east=Math.max(east,c[0]); north=Math.max(north,c[1]);
    }
    if(!Number.isFinite(west))return null;
    const info={west,south,east,north,lines};boundsCache.set(f,info);return info;
  }
  function summarize(roads,center,radius){
    const [lng,lat]=center, project=projector(center), latPad=radius/R/RAD;
    const limit=Math.min(89.9,Math.abs(lat)+latPad);
    const lonPad=latPad/Math.cos(limit*RAD)+1e-8;
    const result={ways:0,metres:0,byClass:new Map(),surface:{paved:0,unpaved:0,unknown:0},hasLocal:false,loadedLocal:false,loaded:0};
    const visited=new Set();
    for(const f of roads){
      const p=f.properties||{}, k=p.cls||'other';
      result.loaded++; result.loadedLocal||=!MAIN.has(k);
      const envelope=bbox(f);
      if(!envelope||envelope.west>lng+lonPad||envelope.east<lng-lonPad||envelope.south>lat+latPad+1e-8||envelope.north<lat-latPad-1e-8)continue;
      const id=p.id??f.id;
      if(id!=null&&visited.has(String(id)))continue;
      if(id!=null)visited.add(String(id));
      let metres=0;
      for(const line of envelope.lines){
        let prev=null;
        for(const c of line){
          const pt=c&&Number.isFinite(c[0])&&Number.isFinite(c[1])?project(c):null;
          if(pt&&prev)metres+=segmentLength(prev,pt,radius);
          prev=pt;
        }
      }
      if(metres<=1e-5)continue;
      const category=p.sc==='paved'||p.sc==='unpaved'?p.sc:'unknown';
      result.surface[category]+=metres;
      result.metres+=metres; result.ways++; result.hasLocal||=!MAIN.has(k);
      result.byClass.set(k,(result.byClass.get(k)||0)+metres);
    }
    return result;
  }
  function ring([lng,lat],metres,n=96){
    const phi=lat*RAD, lon=lng*RAD, d=metres/R, a=[];
    const sin0=Math.sin(phi), cos0=Math.cos(phi), sinD=Math.sin(d), cosD=Math.cos(d);
    for(let i=0;i<n;i++){
      const b=-2*Math.PI*i/n;
      const y=Math.asin(sin0*cosD+cos0*sinD*Math.cos(b));
      const x=lon+Math.atan2(Math.sin(b)*sinD*cos0,cosD-sin0*Math.sin(y));
      a.push([x/RAD,y/RAD]);
    }
    a.push(a[0].slice());return a;
  }
  const LANGUAGES={
    en:{
      heading:'Freetown study circle', toggle:'Show study circle', radius:'Straight-line radius', centre:'Use map centre',
      how:'Drag the pin within the Freetown study window, or pan and use the map centre.',
      metres:'Mapped road length', ways:'OSM ways in circle', noData:'Road data has not loaded yet.',
      main:'Only main roads are currently loaded. Load local roads for more detail.',
      noLocal:'No loaded local roads intersect this circle. Check the local-road layer and map coverage.',
      scope:'Measures only loaded road geometry inside the circle, for the selected road classes. This is not walking access or network completeness.',
      loadLocal:'Load local roads', busy:'Road data is still loading; results may change.', active:'Move study circle centre', unsurfaced:'Surface unknown'
    },
    kri:{
      heading:'Sakul fɔ stɔdi', toggle:'Sho di sakul', radius:'Distans frɔm di sɛnta', centre:'Yuz di map sɛnta',
      how:'Drag di sɛnta pin, ɔ muv di map ɛn yuz di map sɛnta.',
      metres:'Lɛngt fɔ rod dɛn we de na di map', ways:'OSM we dɛn insay di sakul', noData:'Di rod data nɔ lod yet.',
      main:'Na di mena rod dɛn nɔmɔ dɔn lod. Tɔn di lokal rod dɛn ɔn fɔ si mɔ.',
      noLocal:'Di sakul nɔ tɔch ɛni lokal rod we dɔn lod. Chɛk di lokal rod lɛya.',
      scope:'Dis de mɛzhɔ di pis fɔ rod dɛn we dɔn lod insay di sakul. I nɔ de sho usay yu kin waka go.',
      loadLocal:'Lod di lokal rod dɛn', busy:'Di rod data stil de lod; di nɔmba dɛn kin chenj.', active:'Muv di sakul sɛnta', unsurfaced:'Sɔfɛs nɔ no'
    }
  };
  function mount({map,getRoads,getLanguage=()=>document.documentElement.lang,getClassLabel=k=>k,
                  getLoadState=()=>null, loadLocal=null, initialRadius=2000, onSelectionChange=()=>{}, cityBounds=null, defaultCentre=null, panel=document.getElementById('panel-city')}){
    if(!map||!panel||panel.querySelector('.sl-study'))return null;
    const labels=()=>LANGUAGES[getLanguage()]||LANGUAGES.en;
    const SOURCE='sl-study-area', FILL='sl-study-area-fill', EDGE='sl-study-area-edge', HALO='sl-study-area-halo';
    let enabled=false, center=null, radius=initialRadius, marker=null, pin=null, pending=0, outline=0,
      dragging=false, current=null;
    const section=document.createElement('section');
    section.className='sl-study';
    section.innerHTML='<h2 id="sl-study-heading"></h2><label class="sl-study-toggle"><input type="checkbox" id="sl-study-toggle" aria-controls="sl-study-controls"> <span id="sl-study-toggle-label"></span></label><div id="sl-study-controls" hidden><div class="sl-study-radius"><label for="sl-study-radius" id="sl-study-radius-label"></label><output for="sl-study-radius" id="sl-study-radius-value"></output></div><input type="range" id="sl-study-radius" min="250" max="10000" value="2000" step="250"><button type="button" id="sl-study-centre"></button><button type="button" id="sl-study-local" hidden></button><p class="note" id="sl-study-how"></p><div class="sl-study-metrics" aria-live="polite" aria-atomic="true"><div><strong id="sl-study-length">–</strong><span id="sl-study-length-label"></span></div><div><strong id="sl-study-count">–</strong><span id="sl-study-count-label"></span></div></div><ul class="sl-study-classes" id="sl-study-classes"></ul><p class="note" id="sl-study-loaded" role="status"></p><p class="note" id="sl-study-scope"></p><div class="note" id="sl-study-education" hidden></div></div>';
    panel.append(section);
    const node=k=>section.querySelector('#sl-study-'+k), set=(k,v)=>{node(k).textContent=v};
    const slider=node('radius');slider.value=String(radius);
    const isActive=()=>enabled&&!panel.hidden;
    function within([x,y]){
      if(!cityBounds)return [x,y];
      return [Math.min(cityBounds[1][0],Math.max(cityBounds[0][0],x)),Math.min(cityBounds[1][1],Math.max(cityBounds[0][1],y))];
    }
    function inside([x,y]){
      if(!cityBounds)return true;
      return x>=cityBounds[0][0]&&x<=cityBounds[1][0]&&y>=cityBounds[0][1]&&y<=cityBounds[1][1];
    }
    function localize(){
      const l=labels();
      for(const [k,key] of Object.entries({'heading':'heading','toggle-label':'toggle','radius-label':'radius','centre':'centre','local':'loadLocal','how':'how','length-label':'metres','count-label':'ways','scope':'scope'}))set(k,l[key]);
      if(pin)pin.setAttribute('aria-label',l.active);
      setRadiusLabel();
      if(enabled&&current)present(current);
    }
    function setRadiusLabel(){
      const label=radius<1000?radius+' m':new Intl.NumberFormat('en',{maximumFractionDigits:2}).format(radius/1000)+' km';
      node('radius-value').value=label; slider.setAttribute('aria-valuetext',label);
    }
    function ensureLayers(){
      if(!isActive()||map.getLayer(EDGE))return;
      if(typeof map.isStyleLoaded==='function'&&!map.isStyleLoaded())return;
      try{
        if(!map.getSource(SOURCE))map.addSource(SOURCE,{type:'geojson',data:empty()});
        const isShape=k=>['==',['get','shape'],k];
        if(!map.getLayer(FILL))map.addLayer({id:FILL,type:'fill',source:SOURCE,filter:isShape('disc'),paint:{'fill-color':'#b53883','fill-opacity':0.1}});
        if(!map.getLayer(HALO))map.addLayer({id:HALO,type:'line',source:SOURCE,filter:isShape('border'),paint:{'line-color':'#ffffff','line-width':4,'line-opacity':0.9}});
        map.addLayer({id:EDGE,type:'line',source:SOURCE,filter:isShape('border'),paint:{'line-color':'#97185d','line-width':2.5,'line-dasharray':[3,2]}});
      }catch(e){console.warn('Circular study area could not draw',e)}
    }
    function paint(){
      outline=0;
      if(!isActive()||!center)return;
      ensureLayers();
      const boundary=ring(center,radius);
      map.getSource(SOURCE)?.setData({type:'FeatureCollection',features:[
        {type:'Feature',properties:{shape:'disc'},geometry:{type:'Polygon',coordinates:[boundary]}},
        {type:'Feature',properties:{shape:'border'},geometry:{type:'LineString',coordinates:boundary}}
      ]});
    }
    function queuePaint(){if(!outline)outline=requestAnimationFrame(paint)}
    function placePin(){
      if(marker)return;
      if(map.leaf&&window.L){
        marker=window.L.marker([center[1],center[0]],{icon:window.L.divIcon({className:'sl-study-pin',html:'<span></span>',iconSize:[32,32],iconAnchor:[16,16]}),draggable:true,keyboard:true,title:labels().active}).addTo(map.leaf);
        pin=marker.getElement();
      }else if(window.maplibregl&&window.maplibregl.Marker){
        pin=document.createElement('div');pin.className='sl-study-pin';pin.innerHTML='<span></span>';
        marker=new window.maplibregl.Marker({element:pin,draggable:true}).setLngLat(center).addTo(map);
      }
      if(!marker)return;
      pin?.setAttribute('aria-label',labels().active);
      function moved(){
        const p=map.leaf?marker.getLatLng():marker.getLngLat();
        center=within([p.lng,p.lat]);queuePaint();
      }
      marker.on('dragstart',()=>{dragging=true});
      marker.on('drag',moved);
      marker.on('dragend',()=>{moved();movePin();dragging=false;refresh()});
    }
    function movePin(){
      if(!marker)placePin();
      else if(map.leaf)marker.setLatLng([center[1],center[0]]);
      else marker.setLngLat(center);
    }
    function recenter(){
      const p=map.getCenter();
      if(!p||!Number.isFinite(p.lng)||!Number.isFinite(p.lat))return;
      const at=[p.lng,p.lat], here=inside(at);
      center=here?at:defaultCentre||within(at);
      if(!here||map.getZoom()<10.5)map.easeTo({center,zoom:Math.max(12,map.getZoom()),duration:300});
      movePin();queuePaint();refresh();
    }
    function hideOverlay(){
      clearTimeout(pending);if(marker)marker.remove();marker=null;pin=null;
      map.getSource(SOURCE)?.setData(empty());onSelectionChange();
    }
    function present(next){
      const fmt=(n,d=0)=>n.toLocaleString('en',{maximumFractionDigits:d});
      set('length',next.loaded?fmt(next.metres/1000,2)+' km':'–');
      set('count',next.loaded?fmt(next.ways):'–');
      const classes=node('classes');
      classes.replaceChildren(...[...next.byClass].sort((a,b)=>b[1]-a[1]).map(([k,v])=>{
        const li=document.createElement('li'), metric=document.createElement('strong');
        metric.textContent=(v>0&&v<10?'<0.01':fmt(v/1000,2))+' km';li.append(getClassLabel(k),metric);return li;
      }));
      const state=getLoadState();
      node('local').hidden=!loadLocal||next.loadedLocal; node('local').disabled=state==='loading';
      set('loaded',state==='loading'?labels().busy:!next.loaded?labels().noData:!next.loadedLocal?labels().main:!next.hasLocal?labels().noLocal:'');
    }
    function refresh(){
      if(!isActive()||!center||dragging)return;
      clearTimeout(pending);
      pending=setTimeout(()=>{
        if(!isActive()||!center||dragging)return;
        current=summarize(getRoads(),center,radius);present(current);onSelectionChange();
      },90);
    }
    refreshCurrent=refresh;
    node('toggle').addEventListener('change',e=>{
      enabled=e.target.checked;node('controls').hidden=!enabled;
      if(enabled)recenter();else{current=null;hideOverlay()}
    });
    new MutationObserver(()=>{
      if(isActive()){if(center){movePin();queuePaint();refresh()}else recenter()}
      else hideOverlay();
    }).observe(panel,{attributes:true,attributeFilter:['hidden']});
    node('local').addEventListener('click',()=>{loadLocal?.();refresh()});
    node('centre').addEventListener('click',recenter);
    slider.addEventListener('input',()=>{radius=Number(slider.value);setRadiusLabel();queuePaint();refresh()});
    map.on('style.load',queuePaint);
    map.on('idle',()=>{if(isActive()&&!map.getLayer(EDGE))queuePaint()});
    map.on('moveend',refresh);
    new MutationObserver(localize).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
    localize();
    return {refresh,getSnapshot:()=>current,getSelection:()=>isActive()&&center?{center:[...center],radius}:null};
  }
  return {mount,refresh:()=>refreshCurrent(),segmentLength,projector,summarize,ring};
});

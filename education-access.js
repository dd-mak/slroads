/* Freetown education features and precomputed OSM pedestrian access. */
((root,factory)=>{
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.SLRoadEducation=api;
})(typeof window==='object'?window:null,()=>{
  'use strict';
  const source='city-school-walk', poi='city-education-poi';
  const limits=[400,800,1200,1600];
  const colors=['#087b68','#317ab1','#b57a11','#cf5338','#982f68','#666c78'];
  const dotColors={school:'#142c74',university:'#a1277f'};
  const fc=(features=[])=>({type:'FeatureCollection',features});
  const band=d=>d===null?5:limits.filter(x=>d>x).length;
  const point=p=>[p.lon,p.lat];
  const words={
    en:{
      walk:'Walk to schools',pois:'Show schools and universities',school:'School',university:'University',
      hint:'Walking distance from streets and paths to the nearest connected mapped school. Click a coloured segment.',
      method:'Distances follow connected OpenStreetMap streets and paths, measured from each segment midpoint. School access points are estimated where entrances are not mapped. No travel times, slope, crossing safety or wheelchair access are inferred. A missing route can reflect incomplete mapping.',
      loading:'Loading the saved Freetown walking network…',failed:'Walking network unavailable. Try again.',
      dotsLoading:'Loading education markers…',dotsFailed:'Education markers could not load. Turn them on again to retry.',
      key:'Walking distance to the nearest mapped school',connected:'School destinations connected',within:'Network length within 800 m',
      noRoute:'No mapped route',approx:'Estimated network distance',walkDate:'Walking network snapshot',
      poiKey:'School · University',circleTitle:'School access inside this circle',mapped:'Mapped education places inside',
      schoolCircle:'schools',uniCircle:'universities',circleWalk:'of mapped pedestrian network within 800 m walking distance',
      circleNoNetwork:'No mapped pedestrian segments within the circle.',circleGap:'no routed school connection',atMidpoint:'Distance at segment midpoint.'
    },
    kri:{
      walk:'Waka go skul',pois:'Sho skul ɛn yunivasiti dɛn',school:'Skul',university:'Yunivasiti',
      hint:'Di waka distans pan rod ɛn futpat go na di nia skul we jɔyn wit di rod. Klik wan kɔlɔ rod.',
      method:'Wi mɛzhɔ di distans pan OpenStreetMap rod ɛn futpat, frɔm di midul pan ɛni pɔtin fɔ rod. If skul get nɔ de pan di map, wi ɛstimɛt usay fɔ go insay. Wi nɔ mɛzhɔ waka tɛm, il, sef krɔsin ɔ wilchia aksɛs. If rod nɔ de, sɔmtɛm di map nɔ kɔmplɛt.',
      loading:'De lod di Fritɔŋ waka rod dɛn…',failed:'Di waka rod data nɔ de. Tray bak.',
      dotsLoading:'De lod skul ɛn yunivasiti dɛn…',dotsFailed:'Di skul data nɔ lod. Tɔn am ɔn bak fɔ tray.',
      key:'Waka distans go na di nia skul pan di map',connected:'Skul dɛn we jɔyn wit rod',within:'Rod lɛng insay 800 m',
      noRoute:'Rod nɔ de pan di map',approx:'Waka distans we wi ɛstimɛt',walkDate:'Data fɔ waka rod',
      poiKey:'Skul · Yunivasiti',circleTitle:'Waka go skul insay dis sakul',mapped:'Skul ɛn yunivasiti insay di sakul',
      schoolCircle:'skul',uniCircle:'yunivasiti',circleWalk:'fɔ di waka rod dɛn insay 800 m waka go skul',
      circleNoNetwork:'Waka rod nɔ de pan di map insay di sakul.',circleGap:'rod nɔ jɔyn wit skul',atMidpoint:'Distans frɔm di midul pan di rod.'
    }
  };
  const coord=(x,y)=>Number.isFinite(x)&&x>=-14&&x<=-12&&Number.isFinite(y)&&y>=8&&y<=9;
  function valid(p){
    const names=[0,1,2].map(i=>'freetown_school_access_edges_'+i+'.json');
    if(p?.schema!==1||typeof p.updated!=='string'||!Array.isArray(p.places)||
       !Number.isSafeInteger(p.stats?.edge_count)||p.stats.edge_count<1||p.stats.edge_count>200000||
       !Array.isArray(p.bands)||p.bands.join()!==limits.join()||
       p.edge_encoding!=='delta-varint-v1'||!Array.isArray(p.edges_files)||p.edges_files.join()!==names.join())return false;
    return p.places.every(f=>coord(f.lon,f.lat)&&['school','university'].includes(f.kind));
  }
  function decode(base64,count){
    const bytes=atob(base64), data=[];let i=0,x=0,y=0;
    function read(){
      let result=0,step=1;
      for(let k=0;k<5;k++){
        if(i>=bytes.length)throw Error('Truncated route data');
        const b=bytes.charCodeAt(i++);result+=(b&127)*step;
        if(b<128)return result;
        step*=128;
      }
      throw Error('Invalid route varint');
    }
    const unzig=v=>v%2?-(v+1)/2:v/2;
    while(i<bytes.length&&data.length<count){
      x+=unzig(read());y+=unzig(read());const a=x+unzig(read()),b=y+unzig(read()),v=read();
      const edge=[x/1e6,y/1e6,a/1e6,b/1e6,v===0?null:v-1];
      if(!coord(edge[0],edge[1])||!coord(edge[2],edge[3])||(v>1000000))throw Error('Invalid pedestrian segment');
      data.push(edge);
    }
    if(i!==bytes.length||data.length!==count)throw Error('Mismatched number of pedestrian segments');
    return data;
  }
  function groupEdges(edges){
    const groups=new Map();
    for(const edge of edges){
      const [a,b,c,d,v]=edge,col=band(v),id=Math.floor((a+c)/.02)+':'+Math.floor((b+d)/.02)+':'+col;
      if(!groups.has(id))groups.set(id,{col,edges:[]});
      groups.get(id).edges.push(edge);
    }
    const features=[...groups].map(([id,g])=>({type:'Feature',properties:{id,band:g.col},geometry:{type:'MultiLineString',coordinates:g.edges.map(([a,b,c,d])=>[[a,b],[c,d]])}}));
    return {groups,features};
  }
  function nearest(edges,point){
    let best=null,distance=Infinity;const sx=Math.cos(point.lat*Math.PI/180);
    for(const edge of edges){
      const [a,b,c,d]=edge,x=(a-point.lng)*sx,y=b-point.lat,u=(c-a)*sx,v=d-b,len=u*u+v*v;
      const t=len?Math.max(0,Math.min(1,-(x*u+y*v)/len)):0, ds=(x+t*u)**2+(y+t*v)**2;
      if(ds<distance){best=edge;distance=ds;}
    }
    return best;
  }
  function circles(edges,places,center,radius,geometry){
    const project=geometry.projector(center), sums=[0,0,0,0,0,0], r2=radius*radius;
    let school=0,university=0;
    for(const p of places){
      const [x,y]=project(point(p));if(x*x+y*y<=r2){if(p.kind==='school')school++;else university++;}
    }
    const dy=radius/110000, dx=radius/108000;
    for(const [a,b,c,d,value] of edges){
      if(Math.max(a,c)<center[0]-dx||Math.min(a,c)>center[0]+dx||Math.max(b,d)<center[1]-dy||Math.min(b,d)>center[1]+dy)continue;
      sums[band(value)]+=geometry.segmentLength(project([a,b]),project([c,d]),radius);
    }
    return {sums,school,university};
  }
  function mount({map,renderer,loadJSON,language,enabled,markers,schoolMode,panelActive,styleChanged,getCircle,geometry}){
    let data=null, manifestPending=null, routePending=null, error=false, walkData=null, groupMap=new Map(), edges=fc(), points=fc(), totals=[], circleCache=null;
    const el=id=>document.getElementById(id), t=key=>(words[language()]||words.en)[key];
    const fmt=(n,p=0)=>Number(n).toLocaleString('en',{maximumFractionDigits:p});
    const km=n=>fmt(n/1000,2)+' km';
    const isWalk=()=>panelActive()&&enabled()&&schoolMode();
    const isPOI=()=>panelActive()&&markers();
    function layout(id,on){if(map.getLayer(id))map.setLayoutProperty(id,'visibility',on?'visible':'none');}
    function sync(){
      layout(source,isWalk()&&!!walkData);layout(poi,isPOI()&&!!data);
      if(data&&isPOI()){
        const key=el('educationStatus');key.replaceChildren();
        for(const kind of ['school','university']){
          if(key.children.length)key.append('  ·  ');
          const dot=document.createElement('i');dot.style.cssText='background:'+dotColors[kind]+';width:'+(kind==='school'?6:9)+'px;height:'+(kind==='school'?6:9)+'px';dot.setAttribute('aria-hidden','true');key.append(dot,t(kind));
        }
      }
      else if(!isPOI())el('educationStatus').textContent='';
      refreshCircle();
    }
    function setup(){
      map.addSource(source,{type:'geojson',data:edges});
      map.addSource(poi,{type:'geojson',data:points});
      map.addLayer({id:source,type:'line',source,layout:{visibility:'none','line-join':'round','line-cap':'round'},paint:{
        'line-color':['match',['get','band'],...colors.flatMap((c,i)=>[i,c]),colors.at(-1)],
        'line-width':['interpolate',['linear'],['zoom'],10,1.5,13,2.8,17,4.8],'line-opacity':.94}});
      map.addLayer({id:poi,type:'circle',source:poi,layout:{visibility:'none'},paint:{
        'circle-color':['match',['get','kind'],'school',dotColors.school,dotColors.university],
        'circle-radius':['match',['get','kind'],'school',3.1,5],
        'circle-stroke-color':'#fff','circle-stroke-width':1,'circle-opacity':.96}});
      sync();
    }
    function chrome(){
      if(!schoolMode())return;
      el('poiHeading').hidden=true;
      el('poiChoices').style.display='none';
      for(const [id,key] of [['urbanHint','hint'],['urbanMethod','method'],['urbanMetric1','connected'],['urbanMetric2','within']])el(id).textContent=t(key);
    }
    function calculate(group){
      const project=geometry.projector([-13.24,8.46]), lengths=Array(6).fill(0);
      for(const [a,b,c,d,v] of group){
        const q=project([a,b]),r=project([c,d]);
        lengths[band(v)]+=Math.hypot(r[0]-q[0],r[1]-q[1]);
      }
      return lengths;
    }
    function paint(){
      if(!schoolMode())return;
      chrome();sync();
      el('cityRetry').hidden=!error;
      if(!walkData){el('cityStatus').textContent=error?t('failed'):isWalk()?t('loading'):'';return;}
      const total=totals.reduce((a,b)=>a+b,0), percent=total?(totals[0]+totals[1])/total*100:0;
      el('cityTotal').textContent=fmt(data.stats.connected_schools)+' / '+fmt(data.stats.schools);
      el('cityPeak').textContent=fmt(percent,1)+'%';
      el('cityStatus').textContent=t('walkDate')+' · '+data.updated.slice(0,10);
      const key=el('cityKey');key.replaceChildren();
      const heading=document.createElement('div');heading.style.fontWeight='bold';heading.textContent=t('key');key.append(heading);
      const labels=['≤400 m','401–800 m','801–1,200 m','1,201–1,600 m','>1,600 m',t('noRoute')];
      labels.forEach((label,i)=>{
        const row=document.createElement('div'),sample=document.createElement('i'),desc=document.createElement('span');
        row.style.cssText='display:flex;align-items:center;gap:5px';sample.style.cssText='flex:none;background:'+colors[i];
        desc.textContent=label;row.append(sample,desc);key.append(row);
      });
      const note=document.createElement('div');note.className='note';note.textContent=t('atMidpoint');key.append(note);
    }
    function refreshCircle(){
      const node=el('sl-study-education'),selection=getCircle();
      if(!node)return;
      node.replaceChildren();node.hidden=!selection||!data||(!isWalk()&&!isPOI());
      if(node.hidden)return;
      const {center,radius}=selection,key=center.join(',')+'|'+radius;
      if(circleCache?.key!==key)circleCache={key,...circles(isWalk()&&walkData?walkData:[],data.places,center,radius,geometry),walking:isWalk()&&!!walkData};
      if(isWalk()&&walkData&&!circleCache.walking)circleCache={key,...circles(walkData,data.places,center,radius,geometry),walking:true};
      const {sums,school,university}=circleCache;
      const append=(tag,txt)=>{const n=document.createElement(tag);n.textContent=txt;node.append(n);};
      append('strong',isWalk()?t('circleTitle'):t('mapped'));
      const label=(n,kind,plural)=>language()==='en'&&n===1?t(kind).toLowerCase():t(plural);
      append('div',fmt(school)+' '+label(school,'school','schoolCircle')+' · '+fmt(university)+' '+label(university,'university','uniCircle'));
      if(isWalk()){
        const total=sums.reduce((a,b)=>a+b,0);
        append('div',total?km(sums[0]+sums[1])+' / '+km(total)+' '+t('circleWalk')+'.':t('circleNoNetwork'));
        if(sums[5])append('div',km(sums[5])+' · '+t('circleGap'));
      }
    }
    async function getManifest(){
      if(data)return data;
      if(!manifestPending)manifestPending=(async()=>{
        const p=await loadJSON('freetown_school_access.json');
        if(!valid(p))throw Error('Invalid school access manifest');
        points=fc(p.places.map(f=>({type:'Feature',properties:{kind:f.kind,name:String(f.name||'').slice(0,200)},geometry:{type:'Point',coordinates:point(f)}})));
        data=p;circleCache=null;map.getSource(poi)?.setData(points);sync();
        return p;
      })().finally(()=>{manifestPending=null});
      return manifestPending;
    }
    async function getNetwork(p){
      if(walkData)return;
      if(!routePending)routePending=(async()=>{
        const js=await Promise.all(p.edges_files.map(loadJSON));
        const parts=js.map((x,i)=>x?.schema===1&&x.updated===p.updated&&x.part===i?x.edges_b64:null);
        if(parts.some(x=>typeof x!=='string'))throw Error('Invalid route payload');
        const decoded=decode(parts.join(''),p.stats.edge_count);
        const grouped=groupEdges(decoded);
        groupMap=grouped.groups;edges=fc(grouped.features);
        totals=calculate(decoded);walkData=decoded;circleCache=null;map.getSource(source)?.setData(edges);
      })().finally(()=>{routePending=null});
      return routePending;
    }
    async function load(){
      error=false;paint();if(isPOI()&&!data)el('educationStatus').textContent=t('dotsLoading');
      try{
        const p=await getManifest();
        if(isWalk())await getNetwork(p);
        paint();sync();
      }catch(e){
        error=true;paint();if(isPOI()&&!data)el('educationStatus').textContent=t('dotsFailed');
        console.warn('Freetown school access',e);
      }finally{styleChanged();}
    }
    map.on('click',source,e=>{
      if(!isWalk()||!e.features?.length)return;const candidates=groupMap.get(e.features[0].properties.id)?.edges;if(!candidates)return;const d=nearest(candidates,e.lngLat)?.[4];
      new renderer.Popup().setLngLat(e.lngLat).setText(d==null?t('noRoute'):t('approx')+': '+fmt(d)+' m · '+t('atMidpoint')).addTo(map);
    });
    map.on('click',poi,e=>{
      if(!isPOI()||!e.features?.length)return;const {name,kind}=e.features[0].properties;
      new renderer.Popup().setLngLat(e.lngLat).setText(name?t(kind)+' · '+name:t(kind)).addTo(map);
    });
    return {setup,sync,load,chrome,paint,refreshCircle,isWalk,ready:()=>!!walkData,words:t};
  }
  return {mount,valid,decode,groupEdges,nearest,band,circles,words};
});

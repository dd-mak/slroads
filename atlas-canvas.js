/* Map adapter for browsers without WebGL. Keeps the same atlas controls and data. */
(function(){
 const L=window.L;if(!L)return;
 const noop=()=>{};
 function value(x,p={},z=0){
  if(!Array.isArray(x))return x;
  const [op,...a]=x,v=i=>value(a[i],p,z);
  if(typeof op==='number')return x;
  switch(op){
   case 'literal':return a[0];case 'get':return p[a[0]];case 'zoom':return z;
   case '==':return v(0)===v(1);case '>':return v(0)>v(1);case 'in':return v(1)?.includes(v(0));case 'typeof':return typeof v(0);
   case 'number':for(let i=0;i<a.length;i++)if(typeof v(i)==='number')return v(i);return 0;
   case 'coalesce':for(let i=0;i<a.length;i++)if(v(i)!=null)return v(i);return null;
   case 'case':for(let i=0;i<a.length-1;i+=2)if(v(i))return v(i+1);return v(a.length-1);
   case 'match':for(let i=1;i<a.length-1;i+=2)if(v(0)===v(i))return v(i+1);return v(a.length-1);
   case 'step':{let n=v(1);for(let i=2;i<a.length;i+=2){if(v(0)<v(i))break;n=v(i+1)}return n}
   case 'interpolate':{const n=v(1);for(let i=2;i<a.length;i+=2){if(n<=v(i))return i===2?v(i+1):v(i-1)+(v(i+1)-v(i-1))*(n-v(i-2))/(v(i)-v(i-2))}return v(a.length-1)}
   default:return undefined;
  }
 }
 const pairs=([x,y])=>[y,x];
 const ll=q=>Array.isArray(q)?pairs(q):[q.lat,q.lng??q.lon];
 const bounds=a=>a.map(pairs);
 const spatial=new WeakMap();
 function reaches(f,b){
  let ex=spatial.get(f.geometry);
  if(!ex){ex=[Infinity,Infinity,-Infinity,-Infinity];function add(c){
   if(typeof c[0]==='number'){ex[0]=Math.min(ex[0],c[0]);ex[1]=Math.min(ex[1],c[1]);ex[2]=Math.max(ex[2],c[0]);ex[3]=Math.max(ex[3],c[1])}
   else c.forEach(add);
  }
  add(f.geometry.coordinates||[]);spatial.set(f.geometry,ex)}
  return ex[2]>=b.getWest()&&ex[0]<=b.getEast()&&ex[3]>=b.getSouth()&&ex[1]<=b.getNorth();
 }
 class CanvasMap {
  constructor(o){
   this.box=document.getElementById(o.container);this.leaf=L.map(this.box,{zoomControl:false,preferCanvas:true,zoomSnap:.25,maxZoom:19});
   this.touchZoomRotate={disableRotation:noop};this.keyboard={disableRotation:noop};this.dragRotate={disable:noop};
   this.leaf.createPane('smallDots').style.zIndex='455';
   this.handlers=new Map();this.sources=new Map();this.layers=new Map();this.output=new Map();this.dirty=new Set();
   this.leaf.fitBounds(bounds(o.bounds),{padding:[22,22],animate:false});
   this.leaf.on('moveend',()=>{this.invalidate();this.emit('moveend')});
   this.leaf.on('click',e=>this.emit('click',{lngLat:{lng:e.latlng.lng,lat:e.latlng.lat},originalEvent:e.originalEvent}));
   this.setStyle(o.style);this.leaf.attributionControl.setPrefix('Leaflet');
  }
  emit(event,data){for(const fn of this.handlers.get(event)||[])fn(data)}
  on(event,name,fn){const key=fn?event+':'+name:event;const h=this.handlers.get(key)||[];h.push(fn||name);this.handlers.set(key,h);return this}
  setStyle(style){
   for(const group of this.output.values())group.remove();
   this.output.clear();this.layers.clear();this.sources.clear();this.dirty.clear();
   if(this.tiles)this.tiles.remove();this.tiles=null;
   const pane=this.box;pane.style.background=typeof style==='string'&&(style.endsWith('/dark')||style.includes('dark-matter'))?'#151b24':'#e9edf0';
   if(typeof style==='string'){
    this.tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxNativeZoom:19,maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'});
    let rendered=false,failures=0;
    this.tiles.on('tileload',()=>{rendered=true});this.tiles.on('tileerror',()=>{if(!rendered&&++failures===4)this.emit('error',{error:new Error('Basemap tiles failed to fetch'),sourceId:'basemap'})});
    if(document.getElementById('basemap-toggle')?.checked!==false)this.tiles.addTo(this.leaf)
   }
   setTimeout(()=>this.emit('style.load'),0);return this
  }
  getStyle(){return {layers:[],glyphs:null}}
  setBasemap(on){if(!this.tiles)return;if(on)this.tiles.addTo(this.leaf);else this.tiles.remove()}
  addSource(id,o){
   const src={data:o.data,attribution:o.attribution,setData:data=>{src.data=data;this.invalidate(id)}};this.sources.set(id,src);
   if(o.attribution)this.leaf.attributionControl.addAttribution(o.attribution);
  }
  getSource(id){return this.sources.get(id)}
  addLayer(o,before){
   if(before&&this.layers.has(before)){const list=[...this.layers];list.splice(list.findIndex(([id])=>id===before),0,[o.id,o]);this.layers=new Map(list)}
   else this.layers.set(o.id,o);
   this.invalidate(o.source)
  }
  getLayer(id){return this.layers.get(id)}
  moveLayer(id){const l=this.layers.get(id);if(l){this.layers.delete(id);this.layers.set(id,l);this.invalidate(l.source)}}
  setPaintProperty(id,k,v){const l=this.layers.get(id);if(l&&(l.paint??={})[k]!==v){l.paint[k]=v;this.invalidate(l.source)}}
  setLayoutProperty(id,k,v){const l=this.layers.get(id);if(l&&(l.layout??={})[k]!==v){l.layout[k]=v;this.invalidate(l.source)}}
  invalidate(source){
   if(source)this.dirty.add(source);else for(const id of this.sources.keys())this.dirty.add(id);
   if(this.frame)return;
   this.frame=requestAnimationFrame(()=>{this.frame=0;this.render()});
  }
  render(){
   const z=this.getZoom(),box=this.getBounds().pad(.06),dirty=this.dirty;this.dirty=new Set();
   const visible=new Map();
   for(const [id,l] of this.layers){
    if(!dirty.has(l.source))continue;
    if(l.type==='symbol')continue;
    this.output.get(id)?.remove();this.output.delete(id);
    if(z<(l.minzoom||0)||l.layout?.visibility==='none')continue;
    const source=this.sources.get(l.source)?.data;
    if(!source)continue;
    if(!visible.has(l.source)){const features=source.type==='FeatureCollection'?source.features:source.type==='Feature'?[source]:[{type:'Feature',properties:{},geometry:source}];visible.set(l.source,features.filter(f=>f.geometry&&reaches(f,box)))}
    const features=visible.get(l.source).filter(f=>!l.filter||value(l.filter,f.properties,z));
    if(!features.length)continue;
    const hitKey='click:'+id,hit=this.handlers.has(hitKey);
    const v=(key,f,alt)=>value(l.paint?.[key],f.properties,z)??alt;
    const group=L.geoJSON({type:'FeatureCollection',features},{
     interactive:hit, smoothFactor:1.25,
     pointToLayer:(f,latlng)=>L.circleMarker(latlng,{interactive:hit,pane:'smallDots',radius:v('circle-radius',f,1.5)}),

     style:f=>l.type==='circle'?{radius:v('circle-radius',f,1.5),fill:true,fillColor:v('circle-color',f,'#402318'),fillOpacity:v('circle-opacity',f,.88),color:v('circle-stroke-color',f,'#fff'),weight:v('circle-stroke-width',f,.55),opacity:1}:l.type==='fill'?{stroke:false,fill:true,fillColor:v('fill-color',f,'#3878a6'),fillOpacity:v('fill-opacity',f,.4)}:
      {color:v('line-color',f,'#555'),opacity:v('line-opacity',f,1),weight:v('line-width',f,2),dashArray:(l.paint?.['line-dasharray']||[]).map(x=>x*3).join(' ')||null},
     onEachFeature:(f,path)=>{if(hit)path.on('click',e=>this.emit(hitKey,{lngLat:{lng:e.latlng.lng,lat:e.latlng.lat},features:[f]}))}
    });
    group.addTo(this.leaf);this.output.set(id,group);
   }
  }
  addControl(c,position){
   if(c.native){c.native.setPosition(position.replace('-',''));c.native.addTo(this.leaf);return this}
   if(c.onAdd){const ctl=new L.Control({position:position.replace('-','')});ctl.onAdd=()=>c.onAdd(this);ctl.addTo(this.leaf)}return this
  }
  getCanvas(){return this.box}
  getBounds(){return this.leaf.getBounds()}
  getZoom(){return this.leaf.getZoom()}
  getCenter(){return this.leaf.getCenter()}
  fitBounds(a,o={}){this.leaf.fitBounds(bounds(a),{...o,padding:[o.padding||0,o.padding||0]});return this}
  easeTo(o){if(o.bounds)return this.fitBounds(o.bounds,o);this.leaf.setView(o.center?ll(o.center):this.leaf.getCenter(),o.zoom??this.getZoom(),{animate:false});return this}
  setMinZoom(z){this.leaf.setMinZoom(z);return this}
  setMaxBounds(b){this.leaf.setMaxBounds(b||null);return this}
  resize(){this.leaf.invalidateSize({pan:false});return this}
 }
 class Popup{
  constructor(o={}){this.popup=L.popup({maxWidth:parseInt(o.maxWidth,10)||300});this.at=null}
  setLngLat(a){this.at=ll(a);return this}
  setHTML(t){this.popup.setContent(t);return this}
  setText(t){const el=document.createElement('div');el.textContent=t;this.popup.setContent(el);return this}
  addTo(map){this.popup.setLatLng(this.at).openOn(map.leaf);return this}
 }
 class Marker{
  setLngLat(a){this.at=ll(a);return this}
  addTo(m){this.marker=L.circleMarker(this.at,{color:'#34383e',radius:5,fillOpacity:1}).addTo(m.leaf);return this}
  remove(){this.marker?.remove()}
 }
 window.AtlasCanvas={Map:CanvasMap,Popup,Marker,NavigationControl:class{constructor(){this.native=L.control.zoom()}},ScaleControl:class{constructor(){this.native=L.control.scale({imperial:false})}}};
})();

const test=require('node:test');
const assert=require('node:assert/strict');
const {valid,decode,groupEdges,nearest,band,circles}=require('./education-access.js');
const geometry=require('./study-area.js');
const center=[-13.24,8.47];
const example={schema:1,updated:'2026-12-10T21:21:06Z',bands:[400,800,1200,1600],places:[
 {lon:center[0],lat:center[1],kind:'school'},
 {lon:center[0]+.008,lat:center[1],kind:'university'}
],edges:[[-13.25,8.47,-13.23,8.47,800],[-13.24,8.468,-13.24,8.472,null]],stats:{edge_count:2},edge_encoding:'delta-varint-v1',edges_files:[0,1,2].map(i=>'freetown_school_access_edges_'+i+'.json')};
test('fixed walking bands keep boundary and no-route values distinct',()=>{
 assert.deepEqual([0,400,401,800,801,1201,1601,null].map(band),[0,0,1,1,2,3,4,5]);
});
test('schema rejects inconsistent counts and broken distance values',()=>{
 assert.equal(valid(example),true);
 assert.equal(valid({...example,stats:{edge_count:0}}),false);
 assert.equal(valid({...example,edges_files:['../../outside.json']}),false);
});
test('circle clips route geometry and counts only education points inside',()=>{
 const r=circles(example.edges,example.places,center,500,geometry);
 assert.equal(r.school,1);
 assert.equal(r.university,0);
 assert.ok(Math.abs(r.sums[1]-1000)<.01);
 assert.ok(Math.abs(r.sums[5]-444.78)<1);
});

test('delta-varint keeps exact coordinates and groups segments without losing click values',()=>{
 const zig=x=>x>=0?x*2:-2*x-1;
 const enc=x=>{const r=[];while(x>=128){r.push(x%128+128);x=Math.floor(x/128)}return [...r,x];};
 const bytes=[zig(-13250000),zig(8470000),zig(20000),0,801,zig(10000),zig(-2000),0,zig(4000),0].flatMap(enc);
 const raw=Buffer.from(bytes).toString('base64');
 assert.deepEqual(decode(raw,2),example.edges);
 assert.throws(()=>decode(raw,3),/Mismatched/);
 const grouped=groupEdges(example.edges);
 assert.equal(grouped.features.length,2);
 assert.deepEqual(nearest(example.edges,{lng:-13.248,lat:8.47}),example.edges[0]);
});

const test=require('node:test');
const assert=require('node:assert/strict');
const {projector,segmentLength,summarize,ring}=require('./study-area.js');
const near=(a,b,eps=1e-7)=>assert.ok(Math.abs(a-b)<eps,`${a} differs from ${b}`);
test('clips a crossing segment even when both endpoints are outside',()=>{
  near(segmentLength([-20,0],[20,0],10),20);
  near(segmentLength([20,0],[-20,0],10),20);
});
test('counts only the in-circle portion, and excludes tangencies and zero-length lines',()=>{
  near(segmentLength([0,0],[12,0],10),10);
  near(segmentLength([1,0],[3,0],10),2);
  near(segmentLength([-20,10],[20,10],10),0);
  near(segmentLength([8,8],[10,10],10),0);
  near(segmentLength([0,0],[0,0],10),0);
});
test('drawn boundary is closed and matches the analytical radius in Freetown',()=>{
  const center=[-13.23,8.48], project=projector(center), boundary=ring(center,2900);
  assert.deepEqual(boundary[0],boundary.at(-1));
  for(const p of boundary)near(Math.hypot(...project(p)),2900,1e-6);
});
test('deduplicates OSM ways and totals only in-circle geometry by class and surface',()=>{
  const center=[-13.23,8.48], b=ring(center,1800);
  const feature=(id,cls,sc,coordinates)=>({geometry:{type:'LineString',coordinates},properties:{id,cls,sc}});
  const f=feature(1,'primary','paved',[b[24],center,b[72]]);
  const g=feature(2,'residential','unknown',[center,b[0]]);
  const out=feature(3,'track','unpaved',[[-13,8.55],[-13,8.6]]);
  const a=summarize([f,g,out,f],center,1000);
  assert.equal(a.ways,2);assert.equal(a.hasLocal,true);
  near(a.metres,3000,1e-6);near(a.byClass.get('residential'),1000,1e-6);
  near(a.surface.paved,2000,1e-6);near(a.surface.unknown,1000,1e-6);
});
test('includes all line parts and ignores invalid coordinates without reconnecting across them',()=>{
  const c=[-13.23,8.48], b=ring(c,400);
  const f={geometry:{type:'MultiLineString',coordinates:[[c,b[0]],[c,b[24]],[c,null,b[48]]]},
           properties:{id:1,cls:'secondary',sc:'unpaved'}};
  const a=summarize([f],c,700);
  assert.equal(a.ways,1);
  assert.equal(a.hasLocal,false);
  near(a.metres,800,1e-6);
});

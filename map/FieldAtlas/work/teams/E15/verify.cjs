'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
assert(!/(?:https?:\/\/|<link|\bsrc\s*=|\bfetch\(|\bimport\s|localStorage)/i.test(html));
const ids=new Set(Array.from(html.matchAll(/\bid="([^"]+)"/g),m=>m[1]));
let draws=0;
const noop=()=>{};
const context=new Proxy({
 getImageData:(x,z,w,h)=>({data:new Uint8ClampedArray(w*h*4)}),
 createRadialGradient:()=>({addColorStop:noop}),
 drawImage:()=>draws++
},{get:(obj,key)=>obj[key]||noop});
const elements={};
function element(){return {getContext:()=>context,style:{},classList:{toggle:noop},setAttribute:noop,
  getBoundingClientRect:()=>({top:0,height:444}),querySelector:()=>({})}}
const document={createElement:element,addEventListener:noop,getElementById(id){
 assert(ids.has(id),id);return elements[id]??=element()
}};
const body=html.split('<script>')[1].split('</script>')[0];
const test=()=>{
 const click=id=>{assert(!el(id).disabled,id);el(id).onclick()};
 const close=(a,b)=>assert(Math.abs(a-b)<1e-8);
 close(span,3.9277643742873054);
 const footway=(x,z)=>surfaces.sidewalk_grey.some(p=>inside(p,x,z));
 const cell=(x,z)=>z<-506?(x<-469?16:35):(x<-469?15:34);
 const hits=[-.1,.1,span/2,span-.1,span+.1].map(s=>{
   const [x,z]=point(s,0); assert(footway(x,z)); return cell(x,z)
 });
 assert.deepEqual(hits,[15,16,16,16,35]);
 assert.equal(frame.live,13);
 assert.equal(frame.mask.length,1024*1024);
 let samples=0;
 for(const direction of [1,-1]){
   const seams=[];
   for(const p of trail(direction,0)){
     const cells=new Set(),keys=new Set();
     stamp(p,(key,x,z)=>{
       assert(!keys.has(key));keys.add(key);
       assert(footway(x,z));assert.equal(tex(x,0)+size*tex(z,1),key);
       cells.add(cell(x,z));samples++
     });
     assert(keys.size>90);
     if(cells.size>1)seams.push([...cells].sort().join('/'))
   }
   assert.deepEqual(seams,direction===1?['15/16','16/35']:['16/35','15/16']);
 }
 console.log('Geometry passed, five sidewalk probes, both seams crossed by individual soles in each direction,',samples,'on-path samples.');
 click('a');assert.equal(focusIndex,0);click('b');assert.equal(focusIndex,1);click('b');assert.equal(focusIndex,-1);
 canvas.onclick({clientY:100});assert.equal(focusIndex,1);canvas.onclick({clientY:130});assert.equal(focusIndex,-1);
 function revisit(){
   const before=frame.mask.slice(),age=state.time;
   click('leave');assert(!frame);assert(el('clear').disabled&&el('walk').disabled);assert(!el('away').hidden);
   click('leave');assert(el('away').hidden);assert.deepEqual(frame.mask,before);
   assert(lastCheck.ok);assert.equal(lastCheck.changed,0);assert.equal(lastCheck.returned,0);close(state.time,age+60)
 }
 for(const trips of [1,2]){
   if(trips===2)click('walk');
   assert.equal(frame.live,13*trips);
   revisit();
   const before=snapshot(frame);
   el('clear').onmouseenter();assert(preview);click('clear');assert(!preview);
   assert.equal(frame.live,10*trips);assert.equal(frame.removed,3*trips);
   const after=snapshot(frame);
   let deleted=0,deletedKey;
   for(const [key,value] of before){
     const x=world(key%size,0),z=world(Math.floor(key/size),1);
     if(Math.abs(along(x,z))<.9){assert(!after.has(key));deleted++;deletedKey=key}
     else assert.equal(after.get(key),value);
   }
   assert.equal(before.size-after.size,deleted);assert(deleted>0);
   const bad=rebuild(state);bad.mask[deletedKey]=254;
   const badCheck=verify(after,bad,state);assert(!badCheck.ok&&badCheck.changed===1&&badCheck.returned>=1);
   const missing=rebuild(state);missing.mask[after.keys().next().value]=0;
   assert(!verify(after,missing,state).ok);
   for(let j=0;j<3;j++)revisit();
   assert(state.bare);click('clear');assert(!state.bare&&lastCheck.ok);
   for(let j=0;j<3;j++)revisit();
   assert.deepEqual(snapshot(frame),after);
   console.log(trips,'pass(es),',frame.live,'survived,',frame.removed,'erased,',deleted,'cleared texels, zero changes through three revisits before and three after refill.');
   click('leave');click('reset');assert.equal(state.contacts.length,0);assert.equal(state.passes.length,0);
   assert.equal(snapshot(frame).size,0);revisit();assert.equal(snapshot(frame).size,0);click('walk');
 }
 click('reset');assert(!state.contacts.length);assert.equal(snapshot(frame).size,0);
 console.log('Reset while present/away, blank replay and fault detection passed.');
};
new Function('document','assert',body+'\n('+test.toString()+')();')(document,assert);
assert(draws>0);
console.log(draws,'draw calls on mocked Canvas. No browser rendering test.');

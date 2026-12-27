// Exercise the sheet's own data functions in Node with inert element stubs.
// No browser, storage, network, downloads or UI event simulation.
const assert = require('node:assert/strict');
const vm = require('node:vm');
const path = require('node:path');
const html = require('node:fs').readFileSync(path.resolve(__dirname,'../../../docs/District19/Walkthrough.html'),'utf8');
const scripts = [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/gi)];
assert.equal(scripts.length,3);
const elements = new Map();
function element(id){
  if(!elements.has(id)) elements.set(id,{
    id, value:'', textContent:'', innerHTML:'', maxLength:120,
    classList:{toggle(){}}, cloneNode(){return {...this}},
    querySelector(){return null},before(){},append(){},add(){},setAttribute(){}
  });
  return elements.get(id);
}
for (const [,attrs,body] of scripts.slice(0,2)) element(/id="(\w+)"/.exec(attrs)[1]).textContent=body;
element('entry').elements=[...html.matchAll(/<(?:input|textarea|select) name="(\w+)"([^>]*)>/g)].map(([,name,attrs])=>{
  const control={name,required:attrs.includes('required'),maxLength:Number(/maxlength="(\d+)"/.exec(attrs)?.[1])};
  if(name==='category') control.options=[{value:'Movement'},{value:'Visual'}];
  if(name==='priority') control.options=[{value:'P1 · High'}];
  return control;
});
assert.equal(element('entry').elements.length,7);
const context=vm.createContext({
  document:{getElementById:element,querySelectorAll:()=>[],createElement:()=>({append(){}})},
  window:{addEventListener(){},scrollTo(){}},Option:class{}
});
const evaluate=js=>vm.runInContext(js,context,{timeout:3000});
evaluate(scripts[2][2]);
const copy=x=>JSON.parse(JSON.stringify(x));
const initial=copy(evaluate('snapshot()'));
const count=initial.inspectionManifest.count;
assert.equal(evaluate('stops.size'),364+count);
assert.equal(initial.book.route.length,7);
assert.equal(evaluate('parcelIds.length'),count);
assert.equal(evaluate('parcelIds.every(id=>stops.get(id).source.id===id.slice(2))'),true);
assert.equal(evaluate('parcelIds.every(id=>stops.get(id).cells.includes(stops.get(id).source.cell))'),true);
evaluate("book.route.push({id:'X134-',...empty()})");
const legacy=copy(evaluate('snapshot()'));
legacy.schema='tavda-walkthrough-v1';
delete legacy.inspectionManifest;
for(const stop of legacy.book.route)delete stop.ownerDecision;
context.data=legacy;
evaluate('book=validate(data)');
assert.equal(evaluate('book.route.at(-1).id'),'X134-');
assert.equal(evaluate('appendProperties().length'),count);
assert.equal(evaluate('appendProperties().length'),0);
assert.equal(evaluate('book.route.every(r=>!count(r)&&!r.ownerDecision)'),true);
assert.equal(evaluate('book.route.length'),8+count);
const ids=['S07','P-Q02-274846201','P-K53-274846187','P-K61-274846215'];
context.ids=ids;
context.note='<img src=x onerror="x"> & "quoted"';
evaluate("book.route.push({id:'S07',...empty()});book.findings=ids.map((id,i)=>({id,category:'Visual',priority:'P1 · High',location:id,steps:'Replay',actual:note+i,expected:'Visible',evidence:''}))");
evaluate("book.route.find(r=>r.id===ids[1]).ownerDecision=note;book.route.find(r=>r.id===ids[2]).checks[1]='Problem'");
const saved=copy(evaluate('snapshot()'));
assert.equal(saved.book.route.find(r=>r.id===ids[2]).ownerDecision,'');
assert.match(saved.summary,/POST-MERGE OWNER DECISIONS[\s\S]*SCRIPTED REFERENCE ONLY/);
context.data=saved;
evaluate('book=validate(data)');
assert.deepEqual(copy(evaluate('snapshot()')),saved);
evaluate('findings()');
assert(!element('cards').innerHTML.includes('<img'));
assert(element('cards').innerHTML.includes('&#60;img'));
for(const alter of [
  d=>d.book.route[9].id=d.book.route[8].id,
  d=>d.book.route[8].id='P-unknown',
  d=>d.book.route[0].ownerDecision='wrong stop',
  d=>d.book.route[8].checks[5]='Checked',
  d=>d.stops[8].source.target[0]++,
  d=>d.stops[8].source.epoch='1900',
  d=>d.stops[8].id=d.stops[9].id,
  d=>d.inspectionManifest.sha256='stale',
  d=>d.inspectionManifest.count++,
  d=>d.checkOrder.reverse(),
  d=>d.book.findings[0].id='P-unknown',
  d=>d.schema='tavda-walkthrough-v1'
]){
  context.data=copy(saved);
  alter(context.data);
  assert.throws(()=>evaluate('book=validate(data)'));
  assert.deepEqual(copy(evaluate('snapshot()')),saved);
}
evaluate("stops.get(parcelIds[0]).name=note;current=parcelIds[0];sidebar();guide();search()");
for(const key of ['list','page','results']){
  assert(!element(key).innerHTML.includes('<img'));
  assert(element(key).innerHTML.includes('&#60;img'));
}
console.log('PASS Node data tests · '+count+' inspections, v1 migration, idempotent additions, owner isolation, v2 round trip, collisions and escaping');

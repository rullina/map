const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const path=require('node:path');
const project=process.argv[2]||path.resolve(__dirname,'../../..');
const atlas=path.join(__dirname,'../../../map/FieldAtlas/work/atlas/atlas.js');
const source=fs.readFileSync(atlas,'utf8');
const rows=JSON.parse(fs.readFileSync(path.join(project,'map/FieldAtlas/work/teams/A01/ledger.json'),'utf8'));
const labels=['Unity studies','Drafts','On hold'];
let body,buttons,results,status;
const modal={
  open:false,
  querySelector:selector=>({'#ledgerRows':results,'#ledgerStatus':status})[selector],
  querySelectorAll:selector=>selector==='#ledgerFilters button'?buttons:[]
};
function popup(_,html){
  assert.equal(modal.open,false,'Changing filters must preserve the existing buttons and keyboard focus');
  modal.open=true;
  body=html;
  assert.match(html,/id="ledgerFilters"[^>]*role="group"[^>]*aria-label="[^"]+"/);
  buttons=Array.from(html.matchAll(/<button data-do="progress:(\d)"[^>]*aria-pressed="(true|false)"[^>]*>([^<]+)<\/button>/g),
    ([markup,id,pressed,label])=>{
      assert.match(markup,/aria-controls="ledgerRows"/);
      return {id,label,pressed,setAttribute(name,value){assert.equal(name,'aria-pressed');this.pressed=String(value);},
        classList:{toggle(name,value){assert.equal(name,'on');assert.equal(typeof value,'boolean');}}};
    });
  assert.equal(buttons.length,3);
  results={innerHTML:html.split('id="ledgerRows">')[1].split('</div>')[0]};
  status={textContent:html.match(/id="ledgerStatus" role="status">([^<]*)</)[1]};
}
const context={
  DISTRICT:{buildings:Array(1234)},
  ANNEX:{ledger:rows}, cardBySource:new Map(rows.map(row=>[row.id,row.id])),
  models:rows.map(row=>row.id), TAVDA_MODELS:{},
  popup, labs:[], $:()=>modal
};
vm.runInNewContext(source.slice(0,source.indexOf('function selectCard('))+
  source.slice(source.indexOf('function command('),source.indexOf("document.addEventListener('click'")),context);
function check(inspections,review) {
  const counts=[1+inspections,review,14];
  modal.open=false;
  context.progress();
  assert.ok(body.includes('41 Model16 records from 36 handoffs'));
  assert.ok(body.includes('all 1234 building footprints'));
  assert.ok(body.includes('Optional inspections · '+inspections+'.'));
  const controls=buttons;
  for(const i of [0,1,2,0]){
    context.command('progress:'+i);
    assert.strictEqual(buttons,controls);
    for(const [j,b] of buttons.entries()){
      assert.equal(b.id,String(j));
      assert.equal(b.label,counts[j]+' '+labels[j]);
      assert.equal(b.pressed,String(i===j));
    }
    assert.equal((results.innerHTML.match(/class="next ledgerRow"/g)||[]).length,counts[i]);
    assert.ok(status.textContent.includes(counts[i]+' '+labels[i]));
    if(!counts[i])assert.match(results.innerHTML,/No drafts/i);
    const visible = rows.filter(row=>(row.matched ? 0 : row.state==='review' ? 1 : 2)===i);
    for(const row of visible){
      const id=row.matched ? row.id : row.team==='T57' ? 'A07' : row.cell;
      assert.ok(results.innerHTML.includes('data-source-id="'+row.id+'" data-do="go:'+id+'"'),row.id);
    }
    assert.equal((results.innerHTML.match(/>Inspect 3D</g)||[]).length,i===0?counts[0]:0);
    if(i===2)assert.ok(results.innerHTML.includes('Open square'));
  }
}
check(6,20);
function promote(predicate){
  for(const row of rows)if(row.state==='review' && predicate(row))Object.assign(row,{matched:true,state:'inspection'});
}
promote(r=>['K53','Q14'].includes(r.team));
check(8,18);
promote(r=>!['Q03','Q04'].includes(r.team));
check(24,2);
promote(r=>r.team==='Q03');
check(25,1);
promote(r=>r.team==='Q04');
check(26,0);
console.log('PASS Progress filters at 6/8/24/25/26 inspections, pressed states, stable controls and empty drafts');

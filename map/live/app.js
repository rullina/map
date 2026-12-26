function initLive(){
 const labels={research:ui('Research','Поиск'),model:ui('Model','Модель'),verify:ui('Verification','Проверка'),review:ui('Awaiting acceptance','На приёмке'),blocked:ui('Needs data','Нужны данные')};
 const ids=Array.from({length:12},(_,i)=>'Q'+String(i+1).padStart(2,'0'));
 const queue=ids.slice(1,11);
 const feed='https://raw.githubusercontent.com/rullina/map/atlas-live/status.json';
 let selected='Q01',busy=false,online=false,updated='';
 let snapshot={records:atlas.live,accepted:Object.fromEntries(Object.entries(seed.items).map(([k,v])=>[k,v.done]))};
 const ctx=$('region').getContext('2d');
 function drawPlan(){
  ctx.setTransform(1,0,0,1,1669,806);
  ctx.fillStyle='#e6ebdc';ctx.fillRect(-1669,-806,900,1200);
  for(const k of ['forests','water','lots','roads','buildings'])for(const f of base[k]){
   if(f.r< -1669||f.l> -769||f.b< -806||f.t>394)continue;
   if(k==='roads'){
    ctx.strokeStyle='#fffef9';ctx.lineWidth=f.type==='footway'?2:9;ctx.stroke(f.p);
   }else{
    ctx.fillStyle=({forests:'#b7d2b2',water:'#9eced8',lots:'#d5e1d4',buildings:'#a9b8ae'})[k];ctx.fill(f.p);
   }
  }
  if(topView.naturalWidth)ctx.drawImage(topView,-1369,-506,300,300);
 }
 drawPlan();topView.addEventListener('load',drawPlan);
 function job(q){
  const c=cells.get(q);
  return 'Use Sol High or equivalent. Work only on Tavda '+q+' in https://github.com/rullina/map, in a new clean clone of current main. Read AGENTS.md and docs/LIVE.md. Check existing assignments. Stop if occupied. Reserve with python tools/cell.py claim '+q+'. X ['+(c.x-150)+', '+(c.x+150)+'), Z ['+(c.z-150)+', '+(c.z+150)+'). Follow docs/WORKFLOW.md. Build the Unity 1:1 tile in its own paths, verify all nine sectors with located photo evidence and document uncertainties. Check all edges, road exits, ownership, heights and colliders. Commit only this cell. After each milestone publish a concise status with python tools/cell.py report '+q+' PHASE "summary". Use research, model, verify, blocked or review. Cite evidence. Never edit the shared Atlas, overwrite other branches, publish private material or mark missing Unity or field checks complete. Open a PR for review with checks and remaining gaps.';
 }
 function canAssign(q){return online&&queue.includes(q)&&!snapshot.records[q]&&!snapshot.accepted[q]?.length}
 function choose(q){selected=q;$('manualJob').hidden=true;renderLive()}
 function renderLive(){
  const q=selected,c=cells.get(q),r=snapshot.records[q],accepted=snapshot.accepted[q]?.length||0;
  const phase=id=>labels[snapshot.records[id]?.phase]||(snapshot.accepted[id]?.length?ui('Marked','Отмечен'):!queue.includes(id)?ui('Reserve','Резерв'):online?ui('Available','Свободен'):ui('Offline','Нет связи'));
  const address=id=>cells.get(id).roads.map(clean).slice(0,2).join(' · ')||id;
  $('plots').replaceChildren();$('jobs').replaceChildren();
  for(const id of ids){
   const cell=cells.get(id);
   const b=el('button','','<b>'+id+'</b><span class="phase">'+phase(id)+'</span>');
   b.setAttribute('aria-pressed',String(q===id));b.title=address(id);
   b.dataset.phase=snapshot.records[id]?.phase||'';
   b.style.gridColumn=1+(cell.x+1519)/300;b.style.gridRow=1+(cell.z+656)/300;
   b.onclick=()=>choose(id);$('plots').append(b);
   if(queue.includes(id)){
    const row=el('button','','<b>'+id+'</b><span>'+esc(address(id))+'</span><em>'+phase(id)+'</em>');
    row.dataset.phase=b.dataset.phase;row.onclick=()=>choose(id);$('jobs').append(row);
   }
  }
  const evidence=r?.evidence&&r.sha?ext(ui('Evidence','Основание'),repo+'/blob/'+r.sha+'/'+r.evidence):'';
  const source=r?.sha?ext((r.branch?ui('Branch ','Ветка '):'main ')+r.sha.slice(0,7),repo+'/commit/'+r.sha):'';
  const date=r?.time?new Date(r.time).toLocaleString(locale):'';
  const note=r?.message||(q==='Q02'?ui('Draft terrain. The seam with the school differs by up to 1.636 m.','Есть черновой рельеф. Разница на стыке со школой до 1,636 м.'):ui('Reference plan. Unity geometry unconfirmed.','Справочный план. Геометрия Unity пока не подтверждена.'));
  $('currentCell').innerHTML='<div class="row spread"><h3>'+q+' · '+esc(q==='Q01'?ui('School No. 1','Школа № 1'):address(q))+'</h3><em>'+phase(q)+'</em></div>'+
    '<p>'+esc(note)+ui('</p><p class="muted">Verified on main · ','</p><p class="muted">Подтверждено в main · ')+accepted+ui(' of ',' из ')+N+ui(' checks. Reported · ',' проверок. По отчёту · ')+(r?.sectors.length||0)+ui(' of 9 sectors.</p>',' из 9 секторов.</p>')+
    '<div class="row wrap muted">'+source+evidence+esc(date)+'</div><div class="row wrap" style="margin-top:12px">'+
    ui('<button id="cellDetails">Sectors</button><button id="goToCell">Show on map</button>','<button id="cellDetails">Секторы</button><button id="goToCell">На карте</button>')+
    (q==='Q01'?ui('<button class="chooseJob" id="toModel">Model and tasks</button>','<button class="chooseJob" id="toModel">Модель и задачи</button>'):'')+
    (canAssign(q)?ui('<button class="chooseJob" id="copyOne">Copy task</button>','<button class="chooseJob" id="copyOne">Скопировать задание</button>'):'')+'</div>';
  $('goToCell').onclick=()=>{$('report').close();select(c,true)};
  $('cellDetails').onclick=()=>{$('report').close();select(c,true);surveyPage(c)};
  if($('toModel'))$('toModel').onclick=()=>document.querySelector('#report .cover').scrollIntoView();
  if($('copyOne'))$('copyOne').onclick=async()=>{
   try{await navigator.clipboard.writeText(job(q));if($('copyOne'))$('copyOne').textContent=ui('Copied','Скопировано')}
   catch{$('manualJob').hidden=false;$('manualJob').value=job(q);$('manualJob').select()}
  };
  const available=queue.filter(canAssign);
  $('available').textContent=online?ui('Available ','Свободно ')+available.length+ui(' of 10',' из 10'):ui('Availability unknown','Занятость не проверена');
  $('copyAllJobs').disabled=!available.length;
  $('copyAllJobs').onclick=()=>{
   const a=document.createElement('a');a.download='Tavda-jobs.txt';
   a.href=URL.createObjectURL(new Blob([available.map(job).join('\n\n')],{type:'text/plain;charset=utf-8'}));
   a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
  };
 }
 function check(data){
  if(data.schema!==1||!isRecord(data.records)||!isRecord(data.accepted)||!/^[a-f0-9]{40}$/.test(data.main))throw Error();
  for(const [q,row] of Object.entries(data.records)){
   if(!cells.has(q)||q!==row.cell||!Object.hasOwn(labels,row.phase)||typeof row.message!=='string'||
      !Array.isArray(row.sectors)||!row.sectors.every(s=>sectorIds.includes(s))||
      !/^[a-f0-9]{40}$/.test(row.sha)||!Number.isFinite(Date.parse(row.time))||
      row.evidence&&!new RegExp('^(docs|cells)/'+q+'/[A-Za-z0-9_-]+[.](md|csv|json)$').test(row.evidence))throw Error();
  }
  for(const [q,a] of Object.entries(data.accepted))if(!cells.has(q)||!Array.isArray(a)||new Set(a).size!==a.length||a.some(i=>!Number.isInteger(i)||i<0||i>=N))throw Error();
  return data;
 }
 async function sync(){
  if(busy||!$('report').open||document.hidden)return;
  busy=true;$('syncNow').disabled=true;
  const before=JSON.stringify(snapshot),wasOnline=online;
  try{
   const response=await fetch(feed+'?v='+Date.now(),{cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(9500)});
   if(!response.ok)throw Error();
   snapshot=check(await response.json());online=true;
   updated=new Date().toLocaleTimeString(locale);
  }catch{online=false}
  finally{busy=false;$('syncNow').disabled=false}
  $('network').dataset.mode=online?'live':'offline';
  $('network').textContent=online?ui('GitHub · checked at ','GitHub · сверено в ')+updated+ui(' · every 15 s after publication',' · каждые 15 с после публикации'):
   ui('GitHub offline · ','Нет связи с GitHub · ')+(updated?ui('last checked at ','последняя сверка в ')+updated:ui('local copy','локальная копия'))+ui('. Assignments paused.','. Выдача заданий приостановлена.');
  if(before!==JSON.stringify(snapshot)||wasOnline!==online)renderLive();
 }
 $('network').textContent=ui('Local copy · refresh to check availability','Локальная копия · обновить для проверки занятости');
 $('syncNow').onclick=sync;
 renderLive();
 if(location.protocol.startsWith('http')){
  const observer=new MutationObserver(sync);observer.observe($('report'),{attributes:true,attributeFilter:['open']});
  document.addEventListener('visibilitychange',sync);setInterval(sync,15000);sync();
 }
}
initLive();

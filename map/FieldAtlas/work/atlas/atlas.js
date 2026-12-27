const icons={
  map:'M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16 M15 5v16',
  graph:'M9 12H5m14-6-5 4m0 4 5 4 M9 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0 M1 12a2 2 0 1 0 4 0 2 2 0 1 0-4 0 M18 5a2 2 0 1 0 4 0 2 2 0 1 0-4 0 M18 19a2 2 0 1 0 4 0 2 2 0 1 0-4 0',
  model:'M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5 M12 12v10 M7.5 4.5l9 5',
  lab:'M9 3h6 M10 3v6l-7 10a1 1 0 0 0 1 2h16a1 1 0 0 0 1-2L14 9V3 M7 15h10',
  home:'M2 11l10-9 10 9 M5 9v12h14V9 M10 21v-7h4v7',
  tree:'M12 2L5 11h3l-5 7h18l-5-7h3z M12 18v4',
  bike:'M1 16a4 4 0 1 0 8 0 4 4 0 1 0-8 0 M15 16a4 4 0 1 0 8 0 4 4 0 1 0-8 0 M5 16l5-8 4 8H5 M19 16l-4-12h-3 M7 8h9',
  layers:'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
  sun:'M7 12a5 5 0 1 0 10 0 5 5 0 1 0-10 0 M12 1v2m0 18v2M1 12h2m18 0h2M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2',
  plus:'M4 12h16M12 4v16',minus:'M4 12h16',next:'M9 5l7 7-7 7',prev:'M15 5l-7 7 7 7',
  close:'M5 5l14 14M5 19 19 5',expand:'M9 4H4v5M15 4h5v5M9 20H4v-5M15 20h5v-5',
  search:'M3 10a7 7 0 1 0 14 0 7 7 0 1 0-14 0 M15 15l6 6',
  reset:'M4 10a8 8 0 1 1 1 7M4 4v6h6',pin:'M12 22S4 14 4 9a8 8 0 0 1 16 0c0 5-8 13-8 13z M9 9a3 3 0 1 0 6 0 3 3 0 1 0-6 0',
  note:'M14 4H4v16h16v-9M10 14l1-4 8-8 3 3-8 8z',
  stamp:'M6 2h12v10l-6 4-6-4zM7 13l-2 9 7-3 7 3-2-9 M9 8l2 2 4-5',
  view:'M2 12Q12-3 22 12 12 27 2 12zM9 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0',
  check:'M4 12l5 5L20 6',play:'M6 3v18l15-9z',pause:'M7 4v16M17 4v16',
  locator:'M4 12a8 8 0 1 0 16 0 8 8 0 1 0-16 0 M12 1v5M12 18v5M1 12h5M18 12h5'
};
function icon(k,n=18){return '<svg width="'+n+'" height="'+n+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+icons[k]+'"/></svg>';}
const esc=t=>String(t).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const btn=(a,t,cls='',name='')=>'<button data-do="'+a+'" class="'+cls+'" title="'+esc(name)+'"'+(name?' aria-label="'+esc(name)+'"':'')+'>'+t+'</button>';
const control=(a,k,h)=>btn(a,icon(k), '',h);
const group=t=>'<div class="group">'+t+'</div>';
const modal=$('overlay');
let tab=0,imageIndex=0,noteTimer,activeQuiz=-1,expanded=false,guide=false;
let visits=[],notes={},stamps=[];
try {
  const saved=JSON.parse(localStorage.getItem('tavda.field.v1')||'{}');
  visits=saved.visits||[];notes=saved.notes||{};stamps=saved.stamps||[];
}catch{}
function storeField(){
  try{localStorage.setItem('tavda.field.v1',JSON.stringify({visits,notes,stamps}));}
  catch{toast('This browser blocks saving. Export your notes before closing.');}
}
function toast(message){
  $('notice').textContent=message;$('notice').classList.add('show');
  clearTimeout(noteTimer);noteTimer=setTimeout(()=>$('notice').classList.remove('show'),3100);
}
function updateRoute(){
  $('route').innerHTML=icon('stamp',17)+'Field route <span class="meter"><i style="width:'+stamps.length/8*100+'%"></i></span>'+stamps.length+' / 8';
}
function keyFor(id){return models.includes(id)?'model':labs.includes(id)?'lab':'map';}
function go(id){start(keyFor(id),id);if(mode==='map')zoomAt(id);}
function progress(filter=0){
  const records=ANNEX.ledger.map(p=>({...p,address:p.title,status:p.state,type:p.matched?0:p.state==='review'?1:2}));
  const labels=['Unity studies','Drafts','On hold'];
  const inspections=records.filter(p=>p.state==='inspection').length;
  const historical=records.filter(p=>p.state==='Unity').length;
  const folders=new Set(records.map(p=>p.team)).size;
  const counts=labels.map((_,i)=>records.filter(p=>p.type===i).length);
  const summary='Showing '+counts[filter]+' '+labels[filter];
  const rows=records.filter(p=>p.type===filter).map(p=>{
    const model=p.matched&&cardBySource.get(p.id);
    const id=model||(p.team==='T57'?'A07':p.cell);
    const target=model?'Inspect 3D':id==='A07'?'Mask study':'Open square';
    return '<button class="next ledgerRow" data-source-id="'+esc(p.id)+'" data-do="go:'+id+'"><span class="badge">'+p.cell+'</span>'+
      '<span class="col">'+esc(p.address)+'<small>'+esc(p.epoch)+' · '+esc(p.id)+' · '+p.status+'</small></span>'+
      '<span class="destination">'+target+'</span>'+icon('next',15)+'</button>';
  }).join('');
  const content=rows||'<p>No drafts remain in this snapshot. Holds still require separate review.</p>';
  // Keep the active native button in the dialog when Enter or Space changes the filter.
  const results=modal.open && modal.querySelector('#ledgerRows');
  if(results){
    modal.querySelectorAll('#ledgerFilters button').forEach((button,i)=>{
      button.classList.toggle('on',i===filter);
      button.setAttribute('aria-pressed',String(i===filter));
    });
    results.innerHTML=content;
    modal.querySelector('#ledgerStatus').textContent=summary;
    return;
  }
  const choices=labels.map((title,i)=>'<button data-do="progress:'+i+'" class="'+(i===filter?'on':'')+
    '" aria-pressed="'+(i===filter)+'" aria-controls="ledgerRows">'+counts[i]+' '+title+'</button>').join('');
  popup('Tavda · Work in progress',
    '<div class="eyebrow">Local snapshot</div><h3>Unity studies</h3><p>Historical replacement · '+historical+' at 59 Kirova in June 2019. Optional inspections · '+inspections+'. Each study opens its matching 3D mesh. Runtime checks and owner review are separate.</p>'+
    '<div class="cta">'+btn('go:fire59','Inspect the roof','solid')+btn('go:E01','Test the sun','ghost')+'</div>'+
    '<h3>Where work is waiting</h3><p>Review the roof and gate together. The hidden garden boundaries, cuts in the school tree and winter ground still need evidence. Use the pencil on a card to record a correction.</p>'+
    '<h3>'+records.length+' Model16 records from '+folders+' handoffs</h3><p>These are specific properties and studies. They do not represent a completion percentage for all '+DISTRICT.buildings.length+' building footprints.</p>'+
    '<div class="group" id="ledgerFilters" role="group" aria-label="Filter Model16 records">'+choices+'</div>'+
    '<p id="ledgerStatus" role="status">'+summary+'</p><div id="ledgerRows">'+content+'</div>'+
    '<h3>Environment research</h3><p>Ten reports compare sunlight, winter and autumn preparation, mud, weather tools and performance. Lighting is playable. Surface effects are offline simulations.</p>'+labs.map(k=>linkCard(k,k+' · '+cards[k].title)).join('')+
    '<div class="cta">'+btn('export','Export field notes','solid')+'</div>');
}
function selectCard(id){
  selected=id;tab=0;imageIndex=0;
  if(mode==='map')mapLayout();
  document.body.classList.remove('full');
  $('panelToggle').innerHTML=icon('next');
  paintPanel();remember();
}
function graphClick(id){
  if(branches[id]&&id!==focus){focus=id;selected=id;home();mapLayout();}
  else if(id===focus&&focus!=='overview'){focus='overview';selected=focus;mapLayout();}
  else selected=id;
  selectCard(selected);hud();
  for(const item of markers)item.b.classList.toggle('on',item.id===selected);
}
function remember(){
  const id=cards[selected].cell;
  if(id&&!visits.includes(id)){visits.push(id);storeField();}
  updateRoute();
  try{history.replaceState(null,'','#'+mode+'/'+(mode==='model'?cards[selected].modelKey:selected));}catch{}
}
function start(view,id){
  if(flight)stopFlight();
  const old=mode;
  if(modal.open)modal.close();
  mode=view;
  selected=id||(view==='model'?(models.includes(selected)?selected:'fire59'):view==='lab'?'E01':view==='graph'?'overview':selected);
  if(!cards[selected])selected='fire59';
  if(view==='graph')focus=branches[selected]?selected:'overview';
  if(view==='map'&&labs.includes(selected))selected='fire59';
  document.body.dataset.mode=mode;document.body.classList.remove('full');$('panelToggle').innerHTML=icon('next');
  $('hint').hidden=true;tab=0;imageIndex=0;
  $('nav').innerHTML=[['map','District'],['graph','Mind map'],['model','Models'],['lab','Experiments']].map(([k,t])=>btn('mode:'+k,icon(k)+t,k===view?'current':'')).join('');
  surface('',0);setupWorld(old);hud();paintPanel();remember();
}
function modelTray(){
  const tray=$('tray');
  if(mode!=='model'){tray.replaceChildren();return;}
  if(!tray.childElementCount){
    const items=models.map(id=>{
      const m=modelMeta[id],c=cards[id];
      const label=ledgerById.get(m.sourceId)?.title||c.title;
      return btn('model:'+id,'<small>'+c.cell+' · '+esc(m.epoch)+'</small><span>'+esc(label)+'</span>',
        'thumb',label+' · '+m.sourceId+' · '+m.epoch);
    }).join('');
    tray.innerHTML=control('prevModel','prev','Previous model')+'<div class="modelList">'+items+'</div>'+control('nextModel','next','Next model');
  }
  const list=tray.querySelector('.modelList');
  const active=list.children[models.indexOf(selected)];
  for(const b of list.children){
    b.classList.toggle('on',b===active);
    b.setAttribute('aria-current',String(b===active));
  }
  list.scrollLeft=active.offsetLeft+(active.offsetWidth-list.clientWidth)/2;
}
function hud(){
  const titles={
    map:['Sverdlovsk Oblast  /  Russia','Tavda district',`${CELLS.length} squares  ·  ${(CELLS.length*.09).toFixed(2)} km²  ·  ${DISTRICT.buildings.length} mapped footprints`],
    graph:['Connections  /  '+(focus==='overview'?'01':'02'),'How it fits together','Select a branch to follow the work. Drag to orbit.'],
    model:['Game geometry  /  '+cards[selected].cell+'  /  '+modelMeta[selected]?.epoch,cards[selected].title,'Drag to orbit  ·  Scroll to zoom  ·  Right drag to pan'],
    lab:['Lighting study  /  UTC+05','Sun over Tavda','2026 light over a mixed-date miniature']
  }[mode];
  $('hud').innerHTML='<div class="eyebrow">'+titles[0]+'</div><h1>'+titles[1]+'</h1><div class="line">'+titles[2]+'</div>';
  let tools=group(control('zoomIn','plus','Zoom in')+control('zoomOut','minus','Zoom out')+control('reset','reset','Reset view'));
  if(mode==='map')tools+=group(btn('center',icon('locator')+' Find place','','Zoom to selection')+btn('tour',icon('stamp')+' Route')+btn('fly',icon('play',16)+' Fly','fly','Fly the district'));
  if(mode==='graph')tools+=group(btn('root',icon('graph')+' All branches')+btn('tour',icon('stamp')+' Play route'));
  if(mode==='model')tools+=group(btn('front','Street')+btn('whole','Orbit view')+btn('top','Above'));
  $('mapTools').innerHTML=tools;
  let overlay=mode==='map'?group(btn('places','Places',squares?'':'on')+btn('squares','Squares',squares?'on':'')):'';
  if(mode==='model')overlay=group(btn('spin',icon(autoRotate?'pause':'play',15),'',autoRotate?'Stop rotation':'Auto rotate')+btn('wire','Wireframe',wire?'on':'')+(modelMeta[selected].masks?btn('leaves','Hide leaves',leaves?'':'on'):''));
  if(mode==='map'||mode==='lab')overlay+=btn('north','<svg id="arrow" width="51" height="51" viewBox="0 0 50 50"><text x="25" y="11" fill="#eef5ee" font-family="Segoe UI" font-size="11" font-weight="bold" text-anchor="middle">N</text><path d="M25 14L18 37 25 31Z" fill="#ffbd61"/><path d="M25 14L32 37 25 31Z" fill="#eef5ee"/></svg>','compass','Face north');
  $('orientation').innerHTML=overlay;
  modelTray();
  $('caption').innerHTML=mode==='model'?(models.indexOf(selected)+1)+' / '+models.length+' models':mode==='graph'?'Drag to rotate':'<span id="length"></span><div id="scale"></div>';
  dirty=true;
}
function photo(){
  const c=cards[selected],img=c.images[imageIndex];
  if(!img)return '';
  const label=c.archivedImages?'EARLIER DRAFT':img.caption.startsWith('Unity')?'UNITY':'DRAFT';
  return '<div class="photo"><img data-do="expand" alt="'+esc(img.caption)+'" src="'+img.path+'">'+btn('expand',icon('expand'),'expand','Open full screenshot')+
    '<div class="row"><span>'+label+' · '+(imageIndex+1)+' / '+c.images.length+'</span>'+
    (c.images.length>1?control('back','prev','Previous image')+control('forward','next','Next image'):'')+'</div></div>';
}
function preview(c){
  return c.images.length&&!c.archivedImages?'<img alt="" src="'+c.images[0].path+'">':'';
}
function linkCard(id,text){
  const c=cards[id];
  return btn('go:'+id,preview(c)+'<span class="col">'+esc(text||c.title)+'<small>'+c.cell+' · '+c.status+'</small></span>'+icon('next',15),'next');
}
function addressRegister(c){
  return c.places.map(p=>{
    const id=cardBySource.get(p.sourceId);
    const text=esc(p.address)+'<small>'+esc(p.status)+' · '+esc(p.epoch)+'</small>';
    return id?btn('go:'+id,icon('model',16)+'<span class="col">'+text+'</span>'+icon('next',15),'next'):'<p>'+text+'</p>';
  }).join('');
}
function related(c){
  const nearby=Object.keys(cards).filter(id=>id!==c.id&&cards[id].cell===c.cell&&!labs.includes(id)&&id!=='overview');
  const ids=[...new Set([...nearby,...(branches[c.id]||[]),'terrain','E01'])].filter(k=>k!==c.id).slice(0,5);
  return ids.map(id=>linkCard(id)).join('');
}
function getNotes(c){
  if(tab===2)return '<h3>Review notes</h3><p>Saved in this browser. Export to share with the team.</p><textarea id="noteText" placeholder="What should change here?">'+esc(notes[selected]||'')+'</textarea><div class="cta">'+btn('export','Export field notes','ghost')+'</div>';
  if(tab===1)return related(c)+(c.places?.length?'<div class="label">Address register</div>'+addressRegister(c):'');
  const m=modelMeta[selected];
  let info='<h3>Why it matters</h3><p>'+c.why+'</p><h3>What to check</h3><p>'+c.next+'</p>';
  if(c.kind==='square')info+='<span class="label">In this square</span>'+related(c)+addressRegister(c);
  if(m)info+='<div class="kpis"><div>'+m.triangles.toLocaleString('en-US')+'<small>Triangles</small></div><div>'+m.materials+'<small>Materials</small></div><div>'+m.size[1].toFixed(1)+' m<small>Asset height</small></div></div>';
  if(c.id==='fire59'||c.id==='house57')info+='<div class="cta">'+btn('compare',icon('view')+' Compare the same camera','ghost')+'</div>';
  return info;
}
function labPanel(c){
  return '<div class="block"><div class="row meta"><div class="eyebrow">Sun clock</div><div class="clock" id="time"></div></div>'+
    group(['21 Jun','20 Sep','21 Dec'].map((v,i)=>btn('day:'+i,v,i===day?'on':'')).join(''))+
    '<input id="scrub" type="range" min="0" max="1439" step="1" aria-label="Local time in Tavda" value="'+minute+'">'+
    '<div class="kpis"><div><b id="elevation"></b><small>Sun height</small></div><div><b id="azimuth"></b><small>Bearing</small></div><div><b id="shadow"></b><small>1 m post</small></div></div>'+
    '<canvas id="sunChart" style="width:100%;height:164px"></canvas>'+
    '<small>The arc is the sun’s direction. Unity captures keep 59 Kirova in June 2019. The clock controls light only. Gallery images use fixed times.</small></div>'+
    '<div class="block hr"><span class="label">Research teams</span>'+labs.map(k=>btn('lab:'+k,'<span class="badge">'+k+'</span><span class="col">'+cards[k].title+'</span>'+(k===c.id?icon('check',16):icon('next',14)),'next '+(k===c.id?'chosen':''))).join('')+'</div>';
}
function paintPanel(){
  const c=cards[selected],m=modelMeta[selected],isLab=mode==='lab',step=routeStops.findIndex(a=>a[0]===selected);
  const main=isLab?btn('report',icon('note')+' Read the research','solid'):
    mode==='model'?btn('locate',icon('pin')+' Locate in district','solid'):
    m?btn('model:'+selected,icon('model')+' Inspect 3D model','solid'):
    labs.includes(selected)?btn('lab:'+selected,icon('lab')+' Open experiment','solid'):
    selected==='overview'?btn('tour',icon('stamp')+' Play field route','solid'):
    btn('locate',icon('pin')+' Zoom to square','solid');
  const meta=m?(m.epoch==='unknown'?'Date unknown':m.epoch):c.kind==='square'?'300 × 300 m':isLab?'Environment':'Field notes';
  const tag=selected==='overview'?CELLS.length+' squares':c.id.startsWith('E')?c.id:c.cell;
  const source=m?'<small class="modelSource">'+esc(m.sourceId)+(m.edition?' · '+esc(m.edition):'')+'</small>':'';
  let content=photo()+'<div class="block"><div class="row meta"><span class="eyebrow">'+tag+' / '+meta+'</span><span class="flag '+(c.status==='Research'?'hold':'')+'">'+c.status+'</span></div><h2>'+esc(c.title)+'</h2>'+source+'<p>'+esc(c.summary)+'</p>'+
    '<div class="cta">'+main+btn('write',icon('note'),'ghost','Leave review notes')+'</div>';
  if(mode==='model'&&ANNEX.poses[selected])content+='<div class="cta">'+group(ANNEX.poses[selected].map((p,i)=>btn('pose:'+i,p.name)).join(''))+'</div>';
  if(mode==='model'&&['tree','house57'].includes(selected)){
    const opts=selected==='tree'?['autumn']:['snow','mud'];
    content+='<div class="label">Simulated surface · Atlas only</div>'+group(['original',...opts].map(k=>btn('effect:'+k,k,(effectName||'original')===k?'on':'')).join(''))+
      '<input id="amount" aria-label="Effect strength" type="range" min="0" max="100" value="'+strength*100+'"><small>Illustrative only. Drag to adjust. Original restores the dated model.</small>';
  }
  if(['terrain','Q01','Q02','Q06','E04','E10'].includes(selected)){
    const [file,title]=selected==='E04'?['E15','Test footprints across seams']:selected==='E10'?['E16','Freeze and drain a test pool']:['A03','Explore street elevations'];
    content+='<p><a style="color:#86e3ce" target="_blank" rel="noopener" href="'+file+'.html">'+title+' ↗</a></p>';
  }
  if(isLab&&['E03','E04','E05','E09'].includes(selected))content+=linkCard(selected==='E03'?'tree':'house57','Try the surface preview');
  if(step>=0)content+=btn('quiz:'+step,icon('stamp')+'<span class="col">'+(stamps.includes(step)?'Stamp collected':'Checkpoint '+(step+1))+'<small>'+routeStops[step][1]+'</small></span>'+icon('next',15),'next quest');
  content+='</div>';
  if(isLab)content+=labPanel(c);
  content+='<div class="tabs">'+['Overview','Connections','Notes'].map((v,i)=>btn('tab:'+i,v,i===tab?'on':'')).join('')+'</div><div class="notes" id="notes">'+getNotes(c)+'</div>';
  $('panel').innerHTML=content;$('panel').scrollTop=0;
  if($('amount'))$('amount').oninput=e=>{
    if(!activeModel){e.target.value=0;return;}
    surface(effectName||(selected==='tree'?'autumn':'snow'),+e.target.value/100);
    for(const b of document.querySelectorAll('[data-do^="effect:"]'))b.classList.toggle('on',b.dataset.do==='effect:'+(effectName||'original'));
  };
  if(isLab){$('scrub').oninput=e=>{minute=+e.target.value;applySun();};applySun();}
  if(tab===2)$('noteText').oninput=e=>{notes[selected]=e.target.value;storeField();};
}
function popup(title,body,cls=''){
  held.clear();modal.className=cls;
  modal.innerHTML='<div class="modalTitle row"><h2>'+title+'</h2>'+btn('close',icon('close'),'icon','Close')+'</div><div class="modalBody">'+body+'</div>';
  if(!modal.open)modal.showModal();modal.scrollTop=0;
}
function fullShot(){
  const arr=cards[selected].images,img=arr[imageIndex];
  modal.className='viewer';modal.innerHTML='<img src="'+img.path+'" alt="'+esc(img.caption)+'"><div class="row"><p>'+img.caption+' &nbsp; '+(imageIndex+1)+' / '+arr.length+'</p>'+
    (arr.length===1?'':control('back','prev','Previous image')+control('forward','next','Next image'))+control('close','close','Close')+'</div>';
  if(!modal.open)modal.showModal();
}
function flip(dir){
  const n=cards[selected].images.length;
  if(n<2)return;
  imageIndex=(imageIndex+dir+n)%n;
  $('panel').querySelector('.photo').outerHTML=photo();
  if(modal.open&&modal.className==='viewer')fullShot();
}
function compare(){
  const a=selected==='fire59'?'fire/Opening':'yard/OldCourt',b=selected==='fire59'?'fire/Later':'yard/court';
  const labels=selected==='fire59'?['2019','2024']:['Previous · June 2024','Detailed · June 2024'];
  modal.className='viewer';
  modal.innerHTML='<div style="position:relative"><img src="'+SHOTS[b]+'" alt=""><img id="wipe" style="position:absolute;top:0;left:0;clip-path:inset(0 50% 0 0)" src="'+SHOTS[a]+'" alt=""><div id="split" style="position:absolute;inset:0 auto 0 50%;width:2px;background:white"></div></div><div class="row"><span>'+labels[0]+'</span><input type="range" id="compare" aria-label="Compare the two Unity views"><span style="white-space:nowrap">'+labels[1]+'</span>'+control('close','close','Close')+'</div>';
  modal.showModal();
  $('compare').oninput=e=>{$('wipe').style.clipPath='inset(0 '+(100-e.target.value)+'% 0 0)';$('split').style.left=e.target.value+'%';};
}
function search(){
  popup('Find a place or experiment','<input id="query" type="search" placeholder="Square, street, address or topic" autocomplete="off"><div id="results"></div>');
  const input=$('query');
  const run=()=>{
    const words=input.value.trim().toLowerCase().split(/\s+/);
    const set=Object.values(cards).filter(c=>{
      const m=modelMeta[c.id];
      const terms=[c.title,c.id,c.cell,c.summary,c.status,m?.sourceId,m?.epoch,m?.title,...(c.places||[]).map(p=>p.address)].join(' ').toLowerCase();
      return words.every(word=>terms.includes(word));
    });
    const rank=c=>c.id.toLowerCase()===words[0]?0:c.title.toLowerCase().includes(words[0])?1:2;
    set.sort((a,b)=>rank(a)-rank(b)||Number(!modelMeta[a.id])-Number(!modelMeta[b.id]));
    $('results').innerHTML=set.map(c=>{
      const m=modelMeta[c.id];
      return btn('go:'+c.id,preview(c)+'<span class="badge">'+(labs.includes(c.id)?c.id:c.cell)+'</span><span>'+esc(c.title)+'<small>'+c.status+(m?' · '+esc(m.epoch)+' · '+esc(m.sourceId):'')+'</small></span>','result');
    }).join('')||'<p>No match. Try Kirova, Q01 or snow.</p>';
  };
  input.oninput=run;run();input.focus();
  input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();$('results').querySelector('button')?.click();}};
}
function route(){
  popup(stamps.length===8?'Route complete':'Field route · '+stamps.length+' of 8 stamps',
    '<p>Visit a stop, examine its evidence and answer a question. You can visit the stops in any order. Stamps record your exploration. They never approve work.</p>'+
    routeStops.map(([id,title],i)=>btn('visit:'+i,'<span class="badge">'+(stamps.includes(i)?icon('check'):('0'+(i+1)))+'</span><img src="'+cards[id].images[0].path+'" alt=""><span class="col">'+title+'<small>'+cards[id].title+'</small></span>'+icon('next'),'next')).join('')+
    '<div class="row space"><small>'+visits.length+' of '+CELLS.length+' squares viewed</small>'+btn('export',icon('note')+' Export field notes','ghost')+'</div>');
}
function quiz(i){
  activeQuiz=i;
  const [id,title,q,answers]=routeStops[i];
  popup('Checkpoint '+(i+1)+' · '+title,'<p>'+q+'</p>'+answers.map((s,k)=>btn('answer:'+k,s,'choice')).join('')+
    '<div id="feedback"></div><div class="row space">'+btn('close','Back to the scene','ghost')+btn('tour','View route','ghost')+'</div>');
}
function answer(k){
  const i=activeQuiz,correct=k===routeStops[i][4];
  modal.querySelectorAll('.choice')[k].classList.add(correct?'good':'bad');
  $('feedback').textContent=correct?routeStops[i][5]:'Look again at the screenshots or model, then try another answer.';
  if(correct){
    if(!stamps.includes(i))stamps.push(i);
    for(const b of modal.querySelectorAll('.choice'))b.disabled=true;
    storeField();updateRoute();
    const next=routeStops.findIndex((_,j)=>!stamps.includes(j));
    $('feedback').innerHTML+='<div class="cta">'+btn(next<0?'tour':'visit:'+next,icon('stamp')+(next<0?'See completed route':'Next checkpoint'),'solid')+'</div>';
    paintPanel();
  }
}
function exportNotes(){
  const data={edition:'Q01.20',exported:new Date().toISOString(),visitedSquares:visits,routeStamps:stamps.map(i=>routeStops[i][1]),
    reviews:Object.entries(notes).filter(([,v])=>v.trim()).map(([id,text])=>({id,place:cards[id].title,cell:cards[id].cell,
      sourceId:modelMeta[id]?.sourceId,epoch:modelMeta[id]?.epoch,text}))};
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='Tavda-field-notes.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
function help(){
  popup('Explore the Field Atlas','<p><b>District</b> shows a miniature of all '+CELLS.length+' squares. Click the ground or a pin to inspect it. Switch to Squares to find every ID. The building forms are simplified. Heights and plant identities include estimates.</p>'+
    '<p><b>Mind map</b> connects the project to the work behind it. Pick a branch to expand it. Select the hub to return.</p><p><b>Models</b> shows game meshes under studio lighting. Use the arrows beside the address list to step through the catalog. Progress opens each dated property directly. Earlier draft pictures may differ from the mesh.</p>'+
    '<p><b>Experiments</b> changes the sun over the miniature. Select each research team to inspect its findings. Snow, autumn foliage and mud are proposals.</p>'+
    '<p><b>Fly</b> launches the survey drone. Use WASD or the arrow keys to collect five beacons above the district. The last pass returns to School No. 1. Esc returns to inspection.</p>'+
    '<p><b>Controls</b> · Drag to orbit. Right drag or WASD to pan. Scroll to zoom. R resets the camera. Ctrl+K searches. Esc closes a dialog. Use ← and → for screenshots.</p>'+
    '<p>Notes and route stamps stay in this browser profile. Export before moving the folder. Local snapshot dated 27 December 2026. Task state is frozen at assembly.</p>'+btn('tour',icon('stamp')+' Play field route','solid'));
}
function report(){
  const body=REPORTS[selected].split(/\r?\n/).map(line=>{
    const escaped=esc(line).replace(/\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/g,'<a target="_blank" rel="noopener" href="$2">$1 ↗</a>').replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>');
    return line.startsWith('#')?'<h3>'+escaped.replace(/^#+ /,'')+'</h3>':'<p>'+escaped+'</p>';
  }).join('');
  popup(cards[selected].title+' · '+selected,'<p>Research snapshot before integration. The light controls have since passed the Unity replay. External references require internet access. Relative links refer to the source project on the integration PC.</p><div class="report">'+body+'</div>');
}
function command(action){
  const [a,v]=action.split(':');
  if(a==='prevModel'||a==='nextModel'){
    const index=models.indexOf(selected)+(a==='prevModel'?-1:1);
    start('model',models[(index+models.length)%models.length]);return;
  }
  if(a==='pose'){pose(+v);return;}
  if(a==='effect'&&activeModel){
    const offset=$('panel').scrollTop;surface(v,v==='original'?0:1);paintPanel();$('panel').scrollTop=offset;return;
  }
  if(a==='progress'){progress(+v);return;}
  if(['mode','model','lab','go','visit'].includes(a)){
    if(a==='mode')start(v);
    else if(a==='go'||a==='visit')go(a==='go'?v:routeStops[+v][0]);
    else start(a,v);
    return;
  }
  if(a==='tab'||a==='write'){
    tab=a==='write'?2:+v;
    const scroll=$('panel').scrollTop;paintPanel();$('panel').scrollTop=scroll;
    $('notes').scrollIntoView({block:'nearest'});if(tab===2)$('noteText').focus();
    return;
  }
  if(a==='squares'||a==='places'){squares=a==='squares';hud();mapLayout();return;}
  if(['front','top','whole'].includes(a)){modelView(a);return;}
  if(['leaves','wire','spin'].includes(a)){modelParts(a);hud();return;}
  if(a==='day'){day=+v;const t=$('panel').scrollTop;paintPanel();$('panel').scrollTop=t;trackSun();return;}
  const handlers={
    close:()=>modal.close(),tour:route,fly:startFlight,land:stopFlight,export:exportNotes,quiz:()=>quiz(+v),answer:()=>answer(+v),compare,report,expand:fullShot,
    forward:()=>flip(1),back:()=>flip(-1),reset:()=>home(),root:()=>start('graph','overview'),
    center:()=>zoomAt(selected),north:()=>setCamera({a:0,b:1.49}),zoomIn:()=>zoom(.77),zoomOut:()=>zoom(1.3),
    locate:()=>{start('map',selected);zoomAt(selected);}
  };
  handlers[a]?.();
}
document.addEventListener('click',e=>{const t=e.target.closest('[data-do]');if(t)command(t.dataset.do);});
$('brand').onclick=()=>{squares=false;start('map','fire59');home();};
$('lookup').innerHTML=icon('search',16)+'<span>Search</span><kbd>Ctrl K</kbd>';$('lookup').onclick=search;
$('help').onclick=help;$('route').onclick=route;$('status').onclick=()=>progress();
$('panelToggle').onclick=()=>{$('panelToggle').innerHTML=icon(document.body.classList.toggle('full')?'prev':'next');};
modal.onclick=e=>{if(e.target===modal&&(e.clientX<modal.getBoundingClientRect().left||e.clientX>modal.getBoundingClientRect().right||e.clientY<modal.getBoundingClientRect().top||e.clientY>modal.getBoundingClientRect().bottom))modal.close();};
window.addEventListener('keydown',e=>{
  if(flight&&!modal.open){
    if(e.key==='Escape'){stopFlight();return;}
    if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','a','w','s','d','Shift'].includes(e.key)) {
      e.preventDefault();held.add(e.key.toLowerCase());
    }
    return;
  }
  if(e.ctrlKey&&e.key.toLowerCase()==='k'){e.preventDefault();search();return;}
  if(e.target.matches('input,textarea,select'))return;
  if(modal.open&&modal.className!=='viewer')return;
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){flip(e.key==='ArrowRight'?1:-1);return;}
  if(modal.open||e.altKey||e.ctrlKey)return;
  const key=e.key.toLowerCase();
  if('wasd'.includes(key))held.add(key);
  if(key==='r')home();if(key==='?')help();
});
window.addEventListener('keyup',e=>held.delete(e.key.toLowerCase()));
const [initial,routeId]=location.hash.slice(1).split('/');
const id=initial==='model'?(modelCardFor[routeId]||routeId):routeId;
if(['map','model','lab','graph'].includes(initial)&&Object.hasOwn(cards,id)&&(initial!=='model'||models.includes(id))&&(initial!=='lab'||labs.includes(id)))start(initial,id);
else start('map','fire59');
home(true);

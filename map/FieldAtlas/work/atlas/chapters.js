// The same records drive places, the graph, model inspection, search and the guided route.
const cards = Object.fromEntries(CELLS.map(c => [c.id, {...c, cell:c.id, status:'Joined terrain', kind:'square'}]));
function shot(id,caption) {
  if(!SHOTS[id]) throw Error('Missing capture '+id);
  return {path:SHOTS[id],caption:'Unity · '+caption};
}
function add(id, title, summary, why, next, images, status, cell, icon) {
  cards[id]={id,title,summary,why,next,images,status,cell,icon};
}
add('fire59','59 Kirova',
  'June 2019. Much of the upper roof covering is missing. The outer slopes survive. The high timber frame still stands above a broken brick wall and a line of pale concrete fencing.',
  'The roof shape identifies the older street. The owner described a fire. The photos show damage but cannot establish when it happened or how far it spread.',
  'Orbit above the rafters, then compare the 2019 and 2024 views from the same camera. Rear walls and garden use still need evidence.',
  [shot('fire/front','2019 reconstruction. Scorch patterns are interpreted.'),shot('fire/damage','Exposed rafters and the remaining upper windows.'),shot('fire/Roof','Roof structure from the east.'),shot('fire/Opening','June 2019 at the fixed comparison camera.'),shot('fire/Later','June 2024. Low masonry and metal sheets. Fence detailing differs between models.'),shot('fire/rear','Rear view. Hidden details remain provisional.')],
  'In Unity','Q02','home');
add('house57','57 Kirova',
  'Step inside the timber yard next door. This inspection uses the June 2024 house, window trim, fence and entrance.',
  'The date belongs to the house. Showing it with every earlier vehicle and tree would make an impossible street.',
  'Compare the old and new yard. Check the gate, the neighboring pier and the view from the garden. The back of the plot is less certain.',
  [shot('yard/court','June 2024 yard inspection.'),shot('yard/OldCourt','Previous model at the same yard camera.'),shot('yard/stationC','Frontage from street level.'),shot('yard/joinery','Trim and entrance.'),shot('yard/rear','Provisional rear plot.')],
  'Unity inspection','Q02','home');
add('motorcycle','Sidecar motorcycle',
  'A three-wheel silhouette by number 57 belongs to the June 2019 street. Spin the model to see where the sidecar sits.',
  'A truck at 59A on 8 July 2026 and this right-sidecar motorcycle belong to different observations. A roof outline cannot prove the exact vehicle model.',
  'Check the wheel contact, sidecar and opaque body panels from low angles. Keep the vehicle separate from the 2024 yard.',
  [shot('district/Motorcycle','The dated sidecar study near 57 Kirova.'),shot('fire/Opening','Street context, June 2019.')],'Dated study','Q02','bike');
add('tree','School gate tree',
  'T001 belongs to the July 2020 gate study. The model carries a trunk, branching structure and leaf surfaces.',
  'A repeated stock crown would obscure the real gate and distort the route. Twig loss is documented at 77 Lenina. It remains unconfirmed here.',
  'Inspect the bare branch preview and compare the sky gaps. The winter silhouette still needs winter evidence.',
  [shot('district/GateTrees','T001 and T002 in July 2020. Bases and crown split estimated.'),shot('district/GateSign','Entrance context and clearance.')],'Dated study','Q01','tree');
for (const [id,cell,title,dir] of [
  ['kirova107','Q33','107 Kirova','lots'],['lenina77','Q35','77 Lenina','lots'],
  ['lenina57','Q18','57 Lenina','roads'],['lenina48','Q16','48 Lenina','lots'],
  ['gorkogo92a','Q36','92A Maksima Gorkogo','roads']]) {
  const c=cards[cell], items=[shot(dir+'/'+cell,title+' street view.'),shot(dir+'/'+cell+'Rear',title+' rear inspection.')];
  if(dir==='lots')items.push(shot(dir+'/'+cell+'Top',title+' from above.'));
  add(id,title,c.summary,c.why,c.next,items,'Unity inspection',cell,'home');
}
add('terrain','Ground and crossings',
  'The 25 squares share 39 borders. One walking surface runs under streets, buildings and yards. The southern extension joins Q33 at its north edge.',
  'A narrow crack or a second collider can catch a walking character. The broad survey cannot resolve a pothole or individual rut.',
  'Walk a road exit in each direction. Check the same join after applying a wet surface. Author small depressions only where they can be measured.',
  [shot('roads/Road','Ground detail at street level.'),shot('district/Q35Joint','A joined edge near Q35.'),shot('district/MergedDistrict','Earlier terrain overview without Q32.')],'39 borders','Q35','layers');
add('parking','School parking',
  'Six vehicle positions are estimated for 20 September 2024. A seventh shoulder position remains a separate, disputed view.',
  'Body panels should stay opaque from the rear and below. A convincing car also needs believable wheel contact with the parking surface.',
  'Compare both parking views and record missing panels. Keep make and trim uncertain until a dated view resolves them.',
  [shot('district/CarsMerged','Dated vehicle studies.'),shot('district/CarsOld','Earlier parking geometry.')],'Comparison','Q01','bike');
add('overview','Tavda 1:1',
  'The route starts at School No. 1 and follows Kirova. The district contains 25 connected squares. Each square covers 300 × 300 metres.',
  'The miniature shows spatial relationships. Models opens the individual meshes under studio lights. Only Unity captures show the game renderer.',
  'Choose a branch. Check a place, find out why it matters, then collect a stamp on the field route.',
  [shot('district/MergedDistrict','The integrated district before this street revision.'),shot('roads/Kirova','Kirova street context.')],'Local edition','Q01','map');
const labRows=[
 ['Sun path','Change local time to move the sun over Tavda. The 2026 clock runs at UTC+05. The building year stays fixed.','The low winter sun throws much longer shadows. Both the sky and the directional light must agree on true north.','Compare a gate shadow in June and December at midday. The calculation excludes atmospheric refraction.', 'Summer','Winter','In Unity'],
 ['Sky and darkness','Twilight warms the horizon. At night direct sunlight drops to zero. These are lighting tests on the same street.','A daylight photograph already contains a sun. An added disk can create two suns or a warped horizon.','Check the horizon and a metal roof through sunset. The present night view has no simulated street lamps or moon.', 'Evening','Night','In Unity'],
 ['Autumn branches','Keep trunks, twigs, foliage and garden crops separate. Each species and individual crown needs its own response.','Some leaf cards also contain twigs. Hiding the card can erase real branches.','Inspect the school tree without its leaf layer. Rebuild missing twigs in Blender before accepting a winter silhouette.', 'Autumn','Summer','Research'],
 ['Snow and tracks','Keep the joined ground mesh. Test a thin snow layer, modeled banks and local compressed tracks.','A slope mask alone leaves snow under shelters, across cleared paths or on the underside of the roof.','Compare open and covered ground at one gate and carry a track across the next tile. Winter light here still uses bare ground.', 'Winter','Early','Research'],
 ['Mud and drainage','Sculpt confirmed potholes, ditches and old ruts once. Let weather control dampness, puddles and fresh tracks.','A reflective surface on a sloped street can look like water running uphill. Standing water needs a real basin.','Check one closed depression and one draining slope in rain and thaw. Keep the dry collision surface until wheel deformation is justified.', 'Early','Summer','Research'],
 ['Weather tools','Start with the existing Unity Forward renderer. A paid atmosphere system is optional if the sky needs moving storms.','A deferred-only snow effect can leave this map uncovered. A package may also replace the project’s shader setup.','Run one licensed package in isolation only if the existing light cannot meet the goal. Compare visuals, memory and rollback.', 'Evening','Summer','Research'],
 ['Seasonal evidence','A dated building, lighting date and simulated weather are separate choices. A warm autumn day need not match the calendar everywhere.','One old snow measurement cannot establish winter depth in a particular yard or year.','Use the local weather record for plausible conditions. Verify snowbanks and cleared roads with dated street evidence.', 'Autumn','Winter','Research'],
 ['Seam and speed tests','Keep one map and apply shared seasonal masks in world space. Test the highest load at a wet or snowy junction.','A texture reset at a tile boundary can break a continuous track even where the ground already joins.','Compare joins in both directions and profile a desktop build. Performance limits in the report are proposals.', 'Winter','Summer','Research']
];
const lightNames={Summer:'21 Jun · 12:40',Autumn:'20 Sep · 12:30',Winter:'21 Dec · 12:37',Night:'21 Dec · 00:45',Early:'21 Jun · 05:55',Evening:'21 Jun · 20:50'};
const labs=labRows.map(([title,summary,why,next,a,b,status],i)=>{
  const id='E0'+(i+1);
  add(id,title,summary,why,next,[a,b].map(t=>shot('fire/'+t,lightNames[t]+' · 2026 light only. The 2019 street stays fixed.')),status,'Q02','sun');
  return id;
});
add('E09','Winter gate at 57','One February study would test snow beside the gate while keeping a path for pedestrians. This image is the June 2024 baseline.',
  'Snow on the exposed verge is plausible. The drift height and cleared path cannot be inferred from a summer image.',
  'Use the gateposts as reference points in matching winter pictures. Leave snowbank heights open without a scale.',
  [shot('yard/entry','Gate approach in June. No snow has been added.'),shot('yard/court','Dry yard reference.')],'Research','Q02','sun');
add('E10','Thaw on Zavodskaya','The tested road edge in Q04 at Z −496 m is flat in the current mesh. Test a temporary obstruction before adding any standing water. The image shows a district road reference.',
  'Wetness, water depth and frozen ground respond differently. A dark wheel track cannot establish a puddle height.',
  'Try one removable pool at the shoulder. Drain the obstruction and check that the road returns to the dry baseline.',
  [shot('roads/Road','Dry surface reference. The thaw trial is pending.')],'Research','Q04','sun');
labs.push('E09','E10');
const models=['fire59','house57','motorcycle','tree','lenina57','lenina48','lenina77','kirova107','gorkogo92a'];
// A mesh key can also name a square. Keep square IDs and notes stable.
const modelMeta=Object.create(null), modelCardFor=Object.create(null), cardBySource=new Map();
const ledgerById=new Map(ANNEX.ledger.map(row=>[row.id,row]));
const coreKeys=new Set(models);
for(const [key,m] of Object.entries(TAVDA_MODELS)){
  const row=ledgerById.get(m.sourceId);
  if(m.kind==='property'&&(!row?.matched||row.cell!==m.cell||row.epoch!==m.epoch||cardBySource.has(m.sourceId)))
    throw Error('Unmatched property '+m.sourceId);
  const id=cards[key]?.kind==='square'?m.sourceId:key;
  if(!coreKeys.has(key)){
    const archive=ANNEX.homes.find(c=>c.id===key);
    if(!row||cards[id]||archive&&(archive.cell!==row.cell||archive.epoch!==row.epoch))
      throw Error('Conflicting property card '+key);
    add(id,archive?.title||row.title,
      archive?'Earlier draft notes · '+archive.summary:'Inspect the district mesh in isolation. The district view marks its location on the simplified map.',
      archive?.why||row.why,archive?.next||row.next,
      archive?archive.images.map(img=>({...img,caption:'Earlier draft · '+img.caption})):[],
      'Unity inspection',row.cell,'home');
    if(archive)cards[id].archivedImages=true;
    models.push(id);
  }
  cards[id].modelKey=key;
  modelMeta[id]=m;
  modelCardFor[key]=id;
  cardBySource.set(m.sourceId,id);
}
for(const row of ANNEX.ledger){
  if(row.matched&&!cardBySource.has(row.id))throw Error('Missing property mesh '+row.id);
}
cards.A07={...ANNEX.tree,icon:'tree',status:'Mask on hold'};
cards.school={...ANNEX.school,icon:'home',status:'Illustrative interior'};
cards.Q02.summary+=' Miniature roofs and the tree beside 57 are illustrative.';
const branches={
  overview:['fire59','Q01','terrain','motorcycle','E01','lenina77'],
  fire59:['house57','Q02','kirova107','Q03','E03','motorcycle'],
  Q01:['tree','parking','Q04','Q08','Q06','Q02'],
  terrain:['Q05','Q35','Q36','E04','E05','E08'],
  motorcycle:['fire59','house57','parking','Q02','Q01','tree'],
  E01:['E02','E03','E04','E05','E06','E07'],
  lenina77:['lenina57','lenina48','gorkogo92a','Q35','Q17','Q20']
};
const routeStops=[
  ['fire59','The missing roof','What survives above the broken brickwork?',['An intact metal roof','Exposed timber rafters','A row of chimneys'],1,'The frame is visible in June 2019. That observation does not establish a fire date.'],
  ['house57','A different summer','Which yard belongs to the June 2024 inspection?',['57 Kirova','59 Kirova in its damaged state','The school gate'],0,'The yard and the older motorcycle use separate observation dates.'],
  ['motorcycle','Count the wheels','What gives this vehicle its wide outline?',['A trailer','Two spare tyres','A sidecar'],2,'The sidecar sits beside the motorcycle. Its precise make is unconfirmed.'],
  ['tree','A winter silhouette','What might vanish if we hide every leaf card?',['The asphalt','Fine twigs','The school sign'],1,'Some painted twigs share the same surface as the leaves.'],
  ['E01','Chase the shadow','At local midday, which date gives the longest shadow?',['21 June','20 September','21 December'],2,'At about 8.5° elevation, a one-metre post casts a shadow of roughly 6.7 metres on flat ground.'],
  ['E05','After the rain','Where can a puddle stay level?',['In a closed depression','Along the entire slope','On a vertical gate'],0,'Ponding follows the surrounding rim. Water can sit below the lowest spill edge.'],
  ['terrain','Walk the seam','What protects a crossing between squares?',['Overlapping collision slabs','One shared walking surface','A taller fence'],1,'A continuous surface removes duplicate contact planes at the join.'],
  ['Q01','Back to school','Which landmark anchors the reconstruction?',['The rail yard','The town hall','School No. 1'],2,'This is the starting point of the district. Your route is complete.']
];

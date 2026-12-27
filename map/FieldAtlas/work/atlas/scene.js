const $=id=>document.getElementById(id), T=THREE, V=T.Vector3, canvas=$('scene'), world=$('world');
const clamp=(n,a,b)=>Math.min(Math.max(n,a),b), center=new V(-1069,23,-506);
let mode='map',selected='fire59',squares=false,focus='overview',day=0,minute=760;
const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'high-performance'});
renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
renderer.outputColorSpace=T.SRGBColorSpace;
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=T.PCFSoftShadowMap;
renderer.shadowMap.autoUpdate=false;
const scene=new T.Scene(), camera=new T.PerspectiveCamera(34,1,.02,20000);
const district=new T.Group(),network=new T.Group(),studio=new T.Group(),extra=new T.Group();
scene.add(district,network,studio,extra);
const atlas=addDistrict(T,district);
const hemi=new T.HemisphereLight(0xe0f1ff,0xf4d8b4,1.87);
const key=new T.DirectionalLight(0xffead0,2.42),fill=new T.DirectionalLight(0xb3dbff,.55);
fill.position.set(2,2,-3);
scene.add(hemi,key,key.target,fill);
key.shadow.mapSize.set(2048,2048);
key.castShadow=true;
const grid=new T.GridHelper(6000,60,0x89b8bc,0x68929b);
grid.material.transparent=true;grid.material.opacity=.145;grid.material.depthWrite=false;
grid.position.set(center.x,-74,center.z);scene.add(grid);
let activeModel=null, modelRequest=0, dirty=true, wire=false, leaves=true, autoRotate=false;
let w=1,h=1,mouse=null,last=0,zoomRef=2600,markers=[],paths=[],flight=false,modelHome;
let cam={x:center.x,y:19,z:center.z,d:3000,a:-.22,b:.86},goal={...cam};
const base=()=>mode==='model'?modelHome:{x:center.x,y:20,z:center.z,a:mode==='graph'?0:-.23,b:mode==='graph'?1.05:.88,d:zoomRef};
function setCamera(value,now=false){
  goal={...goal,...value};
  if(now)cam={...goal};
  dirty=true;
}
function light(source,direction,size) {
  key.target.position.copy(source);key.position.copy(source).addScaledVector(direction.clone().normalize(),size*2);
  const c=key.shadow.camera;
  Object.assign(c,{left:-size,right:size,bottom:-size,top:size,near:.01*size,far:4*size});
  c.updateProjectionMatrix();key.shadow.bias=-.00012;key.shadow.normalBias=size*.00062;
  renderer.shadowMap.needsUpdate=true;dirty=true;
}
function standardLight(){
  hemi.intensity=2.04;hemi.color.setHex(0xe0f1ff);fill.intensity=.5;key.intensity=2.28;
  key.color.setHex(0xffe6bc);
  light(center,new V(-.67,.85,.55),1160);
}
function sunPosition(d,m){
  const rad=Math.PI/180;
  const stamp=Date.UTC(2026,[5,8,11][d],[21,20,21][d],-5,m);
  const days=(stamp-Date.UTC(2000,0,1,12))/86400000;
  const a=(357.529+.98560028*days)*rad,l=(280.459+.98564736*days)%360;
  const e=(l+1.915*Math.sin(a)+.02*Math.sin(2*a))*rad,o=(23.439-.00000036*days)*rad;
  const ra=Math.atan2(Math.cos(o)*Math.sin(e),Math.cos(e)),dec=Math.asin(Math.sin(o)*Math.sin(e));
  const angle=(15*(m/60-17)+65.274283+l)*rad-ra,lat=58.04342*rad;
  const mer=Math.cos(dec)*Math.cos(angle);
  const ray=new V(-Math.cos(dec)*Math.sin(angle),mer*Math.cos(lat)+Math.sin(dec)*Math.sin(lat),mer*Math.sin(lat)-Math.sin(dec)*Math.cos(lat));
  return {ray,az:(Math.atan2(ray.x,-ray.z)/rad+360)%360,el:Math.asin(ray.y)/rad};
}
function applySun(){
  if($('sunChart'))drawTavdaSunPlot($('sunChart'),day,minute,sunPosition);
  const p=sunPosition(day,minute),f=T.MathUtils.smoothstep(p.el,-10,14);
  hemi.intensity=.22+1.46*f;hemi.color.setHex(0x667eaf).lerp(new T.Color(0xe3f3ff),f);
  key.intensity=2.8*Math.sqrt(clamp(p.ray.y/.6,0,1));fill.intensity=.03+.25*f;
  key.color.setHex(0xff8044).lerp(new T.Color(0xfff0d7),clamp(p.el/24,0,1));
  light(center,p.ray,1140);
  const sun=extra.getObjectByName('Sun');
  if(sun){sun.position.copy(center).addScaledVector(p.ray,815);sun.visible=p.el>=0;}
  if($('time')) {
    $('time').textContent=String(Math.floor(minute/60)).padStart(2,'0')+':'+String(minute%60).padStart(2,'0');
    $('elevation').textContent=p.el.toFixed(1)+'°';
    $('azimuth').textContent=p.az.toFixed(1)+'°';
    $('shadow').textContent=p.el>.01?(1/Math.tan(p.el*Math.PI/180)).toFixed(2)+' m':'No sun';
    $('scrub').value=minute;
  }
}
function dispose(group){
  const resources=new Set();
  group.traverse(obj=>{
    if(obj.geometry)resources.add(obj.geometry);
    if(obj.material)for(const m of [].concat(obj.material)){
      resources.add(m);
      for(const t of Object.values(m))if(t?.isTexture)resources.add(t);
    }
  });
  for(const res of resources)res.dispose();
  group.clear();
}
function line(host,pts,tint,width=0,opacity=1){
  const obj=width?new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts),Math.max(32,pts.length),width,5,false),
    new T.MeshBasicMaterial({color:tint,transparent:opacity<1,opacity})):
    new T.Line(new T.BufferGeometry().setFromPoints(pts),new T.LineBasicMaterial({color:tint,transparent:true,opacity}));
  host.add(obj);return obj;
}
function ball(host,r,color){
  const obj=new T.Mesh(new T.SphereGeometry(r,24,12),new T.MeshBasicMaterial({color}));
  host.add(obj);return obj;
}
function trackSun(){
  dispose(extra);
  const dots=[];
  for(let n=0;n<=1440;n+=6){
    const v=sunPosition(day,n).ray;
    if(v.y>=0)dots.push(v.multiplyScalar(815).add(center));
  }
  line(extra,dots,0xffc76e,2.7,.94);
  const globe=ball(extra,30,0xffcf72);globe.name='Sun';
  const halo=ball(globe,47,0xffc15a);halo.material.transparent=true;halo.material.opacity=.18;
  applySun();
}
function setSize(){
  const old=zoomRef;
  w=world.clientWidth;h=world.clientHeight;
  renderer.setSize(w,h,false);camera.aspect=w/h;
  if($('sunChart'))drawTavdaSunPlot($('sunChart'),day,minute,sunPosition);
  zoomRef=Math.max(2630,4130/camera.aspect);
  if(mode!=='model'){cam.d*=zoomRef/old;goal.d*=zoomRef/old;}
  camera.updateProjectionMatrix();dirty=true;
}
new ResizeObserver(setSize).observe(world);setSize();
function coords(id) {
  const c=cards[id],x=TAVDA_MODELS[id]?.xyz;
  if(x)return new V(x[0],atlas.heightAt(x[0],x[2])+10,x[2]);
  if(id==='overview')return center.clone();
  const cell=cards[c.cell];
  return new V(cell.cx,atlas.heightAt(cell.cx,cell.cz)+8,cell.cz);
}
const markerColors=['#ffbe63','#75d8bf','#88baf9','#f59e89','#b9a0f2','#c1d779'];
function pin(id,point,label,type='',leg=23,tint='#ffc36b'){
  const b=document.createElement('button');
  b.className='pin '+type+(id===selected?' on':'');
  b.style.setProperty('--leg',leg+'px');b.style.setProperty('--branch',tint);
  b.dataset.id=id;b.title=cards[id].title;
  b.innerHTML=label;
  b.onclick=()=>{if(mode==='graph')graphClick(id);else selectCard(id);};
  $('markers').appendChild(b);
  markers.push({b,id,point,leg,type});
}
function clearMarkers(){
  $('markers').replaceChildren();markers=[];paths=[];
  dispose(network);dispose(extra);dirty=true;
}
function graphLayout(){
  const kids=branches[focus]||branches.overview;
  const cc=cards[focus];
  const origin=center.clone().add(new V(0,16,0));
  const pad=new T.Mesh(new T.CylinderGeometry(104,138,38,6),new T.MeshStandardMaterial({color:0xdc8c3d,roughness:.55}));
  pad.position.copy(origin);network.add(pad);
  vignette(network,focus,origin,1.3);
  pin(focus,origin,'<i>'+icon(cc.icon||'map')+'</i>'+cc.title,'branch hub',54);
  kids.forEach((id,i)=>{
    const ang=i*2*Math.PI/6-.50;
    const place=origin.clone().add(new V(Math.cos(ang)*772,50+Math.sin(ang*3)*32,Math.sin(ang)*602+40));
    const tint=markerColors[i];
    const curve=new T.QuadraticBezierCurve3(origin,origin.clone().lerp(place,.5).add(new V(0,172,0)),place);
    line(network,curve.getPoints(32),tint,4,.86);
    const mote=ball(network,12,tint);
    paths.push({curve,mote,offset:i/7});
    const hex=new T.Mesh(new T.CylinderGeometry(92,99,20,6),new T.MeshStandardMaterial({color:tint}));
    hex.position.copy(place);network.add(hex);
    const inside=new T.Mesh(new T.CylinderGeometry(83,83,4,6),new T.MeshStandardMaterial({color:0x253e48}));
    inside.position.copy(place);inside.position.y+=11;network.add(inside);
    vignette(network,id,place,1);
    const label=({Q01:'School No. 1',terrain:'Ground',Q02:'Kirova',motorcycle:'Sidecar',Q35:'Lenina',Q36:'Shop slope'})[id]||(id.startsWith('Q')?id:cards[id].title);
    pin(id,place,'<img alt="" src="'+cards[id].images[0].path+'">'+label,'branch',44,tint);
  });
}
function mapLayout(){
  clearMarkers();
  if(mode==='graph'){graphLayout();return;}
  if(mode==='lab'){trackSun();return;}
  if(mode==='model')return;
  const ids=squares?CELLS.map(c=>c.id):[selected,'fire59','Q01','lenina57','lenina77','kirova107','Q22','Q24','Q15'];
  const used=new Set();
  for(const id of ids) {
    const c=cards[id];
    if(used.has(c.cell))continue;
    used.add(c.cell);
    const point=coords(id),ico=c.icon||'map';
    const label=({Q01:'School No. 1',Q22:'Michurina',Q24:'Telmana',Q15:'Kalinina',terrain:'Ground'})[id]||(c.kind==='square'?id:c.title);
    const active=id===selected||(squares&&cards[selected].cell===id);
    pin(id,point,squares?id:'<i>'+icon(ico,16)+'</i>'+label,squares?'square':'',squares?0:active?38:22);
    if(active) markers.at(-1).b.classList.add('on');
  }
  const cell=DISTRICT.cells.find(c=>c.id===cards[selected].cell);
  for(const c of DISTRICT.cells){
    const main=c===cell;
    if(!squares&&!main)continue;
    const p=[];
    for(let i=0;i<=120;i++){
      const x=c.xmin+Math.min(30,i,Math.max(0,90-i))*10;
      const z=c.zmin+Math.min(30,Math.max(0,i-30),120-i)*10;
      p.push(new V(x,atlas.heightAt(x,z)+1.5,z));
    }
    line(extra,p,main?0xffb63f:0xf7ffff,main?3.4:1,main?1:.66);
  }
  const pt=coords(selected);
  const ring=new T.Mesh(new T.RingGeometry(24,32,48),new T.MeshBasicMaterial({color:0xffb542,side:T.DoubleSide}));
  ring.rotation.x=-Math.PI/2;ring.position.copy(pt);ring.position.y+=3;extra.add(ring);
}
function updatePins(){
  const reserved=[];
  const list=[...markers].sort((a,b)=>Number(b.b.classList.contains('on'))-Number(a.b.classList.contains('on')));
  for(const {b,id,point,leg,type} of list){
    const v=point.clone().project(camera);
    const x=Math.round((v.x+1)*w/2),y=Math.round((1-v.y)*h/2)-leg;
    b.hidden=false;
    const bw=b.offsetWidth,bh=b.offsetHeight;
    const xx=x-bw/2,yy=y-bh;
    const overlaps=reserved.some(r=>xx<r[2]+5&&xx+bw>r[0]-5&&yy<r[3]+5&&y>r[1]-5);
    const hidden=v.z>1||v.z< -1||xx<0||xx+bw>w||yy<4||y>h-3||(overlaps&&mode!=='graph');
    b.hidden=hidden;
    if(!hidden){b.style.transform='translate('+xx+'px,'+yy+'px)';reserved.push([xx,yy,xx+bw,y]);}
  }
}
function home(instant=false){
  camera.fov=34;
  setCamera(base(),instant);
}
function zoomAt(id){
  const p=coords(id);
  setCamera({x:p.x,z:p.z,y:p.y,d:Math.min(1040,zoomRef*.52),b:.85});
}
let effect=null, effectName='', strength=0;
function surface(name,amount){
  if(effectName!==name||!amount){effect?.dispose();effect=null;effectName='';strength=0;}
  if(activeModel&&amount){
    effect??=({snow:TavdaSnow,mud:TavdaMud,autumn:TavdaAutumn})[name](T,activeModel);
    effectName=name;strength=amount;effect.set(amount);
  }
  renderer.shadowMap.needsUpdate=true;dirty=true;
}
function pose(i){
  if(!activeModel)return;
  const {eye,target,fov}=ANNEX.poses[selected][i],diff=new V(...eye).sub(new V(...target));
  camera.fov=fov;autoRotate=false;
  setCamera({x:target[0],y:target[1],z:target[2],d:diff.length(),a:Math.atan2(diff.x,diff.z),b:Math.asin(diff.y/diff.length())},true);
  hud();
}
function modelView(kind){
  camera.fov=34;
  if(!activeModel)return;
  const info=activeModel.userData, s=info.size, span=Math.max(...s);
  if(kind==='front'&&info.cameraEye){
    const eye=new V(...info.cameraEye),at=new V(...info.cameraTarget),diff=eye.clone().sub(at);
    setCamera({x:at.x,y:at.y,z:at.z,d:diff.length()*Math.tan(info.fov*Math.PI/360)/Math.tan(17*Math.PI/180),
      a:Math.atan2(diff.x,diff.z),b:Math.asin(diff.y/diff.length())},true);
  }else if(kind==='top')setCamera({x:0,y:s[1]/2,z:0,a:0,b:1.559,d:span*1.95},true);
  else if(kind==='whole')setCamera({x:0,y:s[1]*.36,z:0,a:-.52,b:.75,d:span*1.85},true);
  else home(true);
}
async function showModel(id){
  const req=++modelRequest;
  $('loading').hidden=false;$('loading').innerHTML='<i></i>Opening '+cards[id].title+'…';
  try{
    const m=await loadTavdaModel(T,id);
    if(mode!=='model'||modelRequest!==req){dispose(m);return;}
    activeModel=m;studio.add(m);
    const info=m.userData,s=info.size,span=Math.max(...s);
    const baseM=new T.Mesh(new T.CylinderGeometry(span*.71,span*.72,.027*span,96),
      new T.MeshStandardMaterial({color:0x344950,roughness:.98}));
    baseM.position.y=-.016*span;baseM.receiveShadow=true;studio.add(baseM);
    const strip=new T.Mesh(new T.TorusGeometry(span*.68,.0015*span,6,120),new T.MeshBasicMaterial({color:0xb7b589}));
    strip.rotation.x=-Math.PI/2;strip.position.y=-.002*span;studio.add(strip);
    let t=info.cameraTarget;
    modelHome=t?{x:t[0],y:t[1]-.25,z:t[2],d:Math.max(1.3*s[1],Math.abs(info.cameraEye[2]-t[2]))*1.42,a:-.38,b:.32}:
      {x:0,y:s[1]*.5,z:0,d:span*2.13,a:-.54,b:.26};
    home(true);light(new V(0,s[1]*.4,0),new V(-.56,.85,.7),span*.84);
    hemi.intensity=1.82;key.intensity=2.42;
    $('loading').hidden=true;
    dirty=true;
  }catch(e){
    if(req===modelRequest){$('loading').textContent='Model unavailable. '+e.message;console.error(e);}
  }
}
function setupWorld(oldMode){
  camera.fov=34;
  modelRequest++;activeModel=null;wire=false;leaves=true;autoRotate=false;
  dispose(studio);district.visible=mode==='map'||mode==='lab';grid.visible=mode!=='model';
  network.visible=mode==='graph';studio.visible=mode==='model';
  $('loading').hidden=true;
  standardLight();mapLayout();
  if(mode==='model')showModel(selected);
  else if(mode!==oldMode||oldMode==='graph'||!oldMode)home(true);
  dirty=true;
}
function modelParts(action){
  if(!activeModel)return;
  if(action==='wire')wire=!wire;
  if(action==='leaves')leaves=!leaves;
  if(action==='spin')autoRotate=!autoRotate;
  for(const part of activeModel.children){
    part.material.wireframe=wire;
    part.visible=leaves||!part.material.userData.leaf;
  }
  renderer.shadowMap.needsUpdate=true;dirty=true;
}
function zoom(f){
  if(mode==='model'&&!activeModel)return;
  const span=activeModel?Math.max(...activeModel.userData.size):1;
  setCamera({d:clamp(goal.d*f,mode==='model'?span*.02:mode==='graph'?1150:70,mode==='model'?span*5:zoomRef*1.6)});
}
function pickCell(e){
  const rect=canvas.getBoundingClientRect(), ray=new T.Raycaster();
  ray.setFromCamera(new T.Vector2((e.clientX-rect.left)*2/w-1,1-(e.clientY-rect.top)*2/h),camera);
  const hit=ray.intersectObject(atlas.layers.terrain.children[0],false)[0];
  if(!hit)return;
  const {x,z}=hit.point;
  return DISTRICT.cells.find(c=>x>=c.xmin&&x<c.xmax&&z>=c.zmin&&z<c.zmax);
}
function pan(dx,dy){
  const k=goal.d*.63/h;
  setCamera({x:goal.x-k*(dx*Math.cos(cam.a)+dy*Math.sin(cam.a)),z:goal.z+k*(dx*Math.sin(cam.a)-dy*Math.cos(cam.a))});
}
canvas.oncontextmenu=e=>e.preventDefault();
canvas.onpointerdown=e=>{
  if(flight)return;
  canvas.setPointerCapture(e.pointerId);mouse={x:e.clientX,y:e.clientY,pan:e.button!==0||e.shiftKey,dist:0};
  $('hint').hidden=true;
};
canvas.onpointermove=e=>{
  if(flight)return;
  if(!mouse){
    if(mode!=='map'||performance.now()-last<60)return;
    last=performance.now();
    const cell=pickCell(e);
    $('hint').hidden=!cell;
    if(cell){$('hint').textContent=cell.id+'  ·  '+cards[cell.id].title;
      $('hint').style.left=Math.min(e.offsetX+20,w-255)+'px';$('hint').style.top=(e.offsetY+15)+'px';}
    return;
  }
  const dx=e.clientX-mouse.x,dy=e.clientY-mouse.y;
  mouse.dist+=Math.abs(dx)+Math.abs(dy);mouse.x=e.clientX;mouse.y=e.clientY;
  if(mouse.pan)pan(dx,dy);
  else setCamera({a:goal.a-dx*.006,b:clamp(goal.b+dy*.005,mode==='model'?-.08:mode==='graph'?.62:.19,1.56)});
};
canvas.onpointerleave=()=>$('hint').hidden=true;
canvas.onpointercancel=()=>{mouse=null;};
canvas.onpointerup=e=>{
  if(mouse&&!mouse.pan&&mouse.dist<5&&mode==='map'){const cell=pickCell(e);if(cell)selectCard(cell.id);}
  mouse=null;
};
canvas.onwheel=e=>{e.preventDefault();if(!flight)zoom(Math.exp(clamp(e.deltaY,-160,160)*.0016));};
const held=new Set();
window.addEventListener('blur',()=>held.clear());
let prev=0;
function frame(now){
  requestAnimationFrame(frame);
  const dt=Math.min((now-prev)*.001,.08);prev=now;
  if(document.hidden)return;
  if(flight)advanceFlight(dt,now);
  else if(held.size&&!$('overlay').open){
    const move=k=>held.has(k)?dt*330:0;
    pan(move('a')-move('d'),move('w')-move('s'));
  }
  if(autoRotate&&!mouse){goal.a+=.28*dt;dirty=true;}
  if(paths.length){
    for(const p of paths)p.mote.position.copy(p.curve.getPoint((now*.0002+p.offset)%1));
    dirty=true;
  }
  let shifted=false;
  for(const key of Object.keys(cam)){
    const diff=goal[key]-cam[key];
    if(Math.abs(diff)>.000005){cam[key]+=diff*(1-Math.exp(-dt*13));shifted=true;}
  }
  if(!dirty&&!shifted)return;
  dirty=false;
  const r=cam.d*Math.cos(cam.b);
  camera.position.set(cam.x+r*Math.sin(cam.a),cam.y+cam.d*Math.sin(cam.b),cam.z+r*Math.cos(cam.a));
  camera.lookAt(cam.x,cam.y,cam.z);
  camera.near=cam.d*(mode==='model'?.001:.012);
  camera.far=mode==='model'?1000:20000;
  camera.updateProjectionMatrix();camera.updateMatrixWorld();
  if($('arrow'))$('arrow').style.transform='rotate('+(-cam.a)+'rad)';
  if($('scale')){
    const ppm=h/(2*cam.d*Math.tan(17*Math.PI/180));
    const metres=[1,2,5,10,20,50,100,200,500,1000].filter(v=>v*ppm<140).pop()||1;
    $('scale').style.width=metres*ppm+'px';$('length').textContent=metres+' m';
  }
  updatePins();
  renderer.render(scene,camera);
}
requestAnimationFrame(frame);

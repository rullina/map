// Miniature symbols for the mind map. Actual meshes are loaded only in Models.
function vignette(parent,id,at,size){
  const g=new T.Group();
  g.position.copy(at);g.position.y+=16;g.rotation.y=-.46;g.scale.setScalar(size);parent.add(g);
  const place=(geo,color,x,y,z)=>{
    const p=new T.Mesh(geo,new T.MeshStandardMaterial({color,roughness:.83}));
    p.position.set(x,y,z);g.add(p);return p;
  };
  const box=(x,y,z,w,h,d,color)=>place(new T.BoxGeometry(w,h,d),color,x,y,z);
  const tree=(x,z)=>{
    box(x,14,z,5,26,5,0x72553e);
    for(let i=0;i<3;i++)place(new T.ConeGeometry(17-3*i,28,7),[0x257b6c,0x68ab76,0x91c46c][i],x,25+11*i,z);
  };
  if(labs.includes(id)){
    const sun=ball(g,30,0xffc255);sun.position.y=42;
    for(let i=0;i<10;i++){
      const a=Math.PI*2*i/10;
      box(43*Math.cos(a),42+43*Math.sin(a),0,14,5,5,0xffd170).rotation.z=a;
    }
    return;
  }
  if(id==='motorcycle'||id==='parking'){
    for(const [x,z] of [[-35,0],[35,0],[17,35]]){
      place(new T.TorusGeometry(15,6,8,18),0x162431,x,22,z);
      place(new T.CylinderGeometry(10,10,12,16),0xc3d3ca,x,22,z).rotation.x=Math.PI/2;
    }
    box(0,28,0,69,13,14,0xb95a42);box(-5,40,0,36,10,23,0xfca763);
    box(6,37,32,48,14,23,0x6fa57e);box(31,43,0,6,39,6,0xe5dcc4).rotation.z=.31;
    return;
  }
  if(['terrain','tree','Q05'].includes(id)){
    for(let i=0;i<3;i++)box(0,6+11*i,0,91-18*i,12,78-10*i,[0xb4764c,0xe3b474,0xa8cb72][i]);
    tree(32,22);tree(-38,-27);
    place(new T.ConeGeometry(28,55,6),0xa3cdab,0,51,0);
    place(new T.ConeGeometry(12,22,6),0xfff4e5,0,69,0);
    return;
  }
  box(0,2,0,99,6,81,0x94b46a);
  const school=id==='Q01'||id==='overview',large=school||id==='lenina77'||id==='lenina48';
  const w=large?80:56,h=large?48:36;
  box(0,4+h/2,-6,w,h,39,0xfce2b2);
  if(large){
    box(0,h+6,-6,w+6,6,44,0x7b959d);
    box(0,15,21,16,27,16,0xb06748);
  }else{
    for(const i of [-1,1]){
      for(const x of [-26,-9,9,26]){
        box(x,h+14,-6+i*12,3,4,33,0x553731).rotation.x=i*.65;
      }
      if(id!=='fire59')box(0,h+14,-6+i*12,66,4,35,0xbd513b).rotation.x=i*.65;
    }
    box(0,h+24,-6,62,3,3,0x573c37);
  }
  for(const x of [-.37,-.18,.18,.37])for(const y of [.32,.73])box(w*x,h*y+5,14,7,9,3,0x497485);
  tree(-43,21);tree(39,-26);
}

const beacons=['fire59','kirova107','lenina77','lenina57','Q01'];
const flyingRig=new T.Group();
scene.add(flyingRig);
let drone,targetGate,waypoint,velocity,elapsed,rotors,follow;
function startFlight(){
  if(flight)return;
  if(modal.open)modal.close();
  start('map','Q01');
  flight=true;mouse=null;held.clear();clearMarkers();
  document.body.classList.add('full','flying');
  $('flightHUD').hidden=false;
  $('flightHUD').innerHTML='<div id="telemetry"><div id="pointer">↑</div><div><b id="distance"></b><small>to the beacon</small></div><span id="flightTime"></span>'+btn('land','Land · Esc','ghost')+'</div>';
  waypoint=0;elapsed=0;velocity=new V();rotors=[];
  drone=new T.Group();flyingRig.add(drone);
  drone.position.copy(coords('Q01'));drone.position.y+=46;
  function part(geo,tint,x,y,z){
    const mesh=new T.Mesh(geo,new T.MeshStandardMaterial({color:tint,roughness:.51}));
    mesh.position.set(x,y,z);drone.add(mesh);return mesh;
  }
  part(new T.BoxGeometry(8,4.4,13),0xf5ae43,0,0,0);
  part(new T.BoxGeometry(6,2,7),0x1d353d,0,2,0);
  part(new T.BoxGeometry(7,2,1),0xfaf5db,0,0,-6.6);
  for(const i of [-1,1]){
    part(new T.BoxGeometry(1.6,2,29),0x203638,0,0,0).rotation.y=i*.85;
    for(const j of [-1,1]){
      const x=i*10,z=j*9;
      part(new T.CylinderGeometry(1.7,1.7,3,12),0xffc780,x,1,z);
      part(new T.TorusGeometry(5.8,.36,6,20),0x132329,x,3,z).rotation.x=Math.PI/2;
      rotors.push(part(new T.BoxGeometry(10,.6,1.4),0x284653,x,3,z));
      const led=ball(drone,1.15,j>0?0xff6546:0x88ffcc);led.position.set(x,3.3,z);
    }
  }
  targetGate=new T.Group();flyingRig.add(targetGate);
  for(const size of [24,28]){
    const ring=new T.Mesh(new T.TorusGeometry(size,1,8,48),new T.MeshBasicMaterial({color:size===24?0xffb546:0xffedbb}));
    ring.rotation.x=Math.PI/2;targetGate.add(ring);
  }
  const beacon=new T.Mesh(new T.CylinderGeometry(3,23,62,24,1,true),new T.MeshBasicMaterial({color:0xffb336,transparent:true,opacity:.29,side:T.DoubleSide,depthWrite:false}));
  targetGate.add(beacon);beacon.position.y=-30;
  const token=new T.Mesh(new T.OctahedronGeometry(10),new T.MeshStandardMaterial({color:0xf99a27,emissive:0xa45209,flatShading:true}));
  token.name='token';targetGate.add(token);
  follow=drone.position.clone();
  nextBeacon();
  setCamera({x:follow.x,y:follow.y,z:follow.z,d:244,a:0,b:.98},true);
}
function nextBeacon(){
  const id=beacons[waypoint];
  targetGate.position.copy(coords(id));targetGate.position.y=atlas.heightAt(targetGate.position.x,targetGate.position.z)+56;
  $('hud').innerHTML='<div class="pilot"><div class="eyebrow">Survey flight · '+(waypoint+1)+' / 5</div><h1>'+cards[id].title+'</h1><div class="line">WASD or arrows to fly · Shift to boost · Reach the gold ring</div></div>';
}
function stopFlight(){
  if(!flight)return;
  flight=false;held.clear();dispose(flyingRig);
  document.body.classList.remove('full','flying');
  $('flightHUD').hidden=true;
  hud();mapLayout();home(true);
}
function advanceFlight(dt,now){
  if(modal.open)return;
  elapsed+=dt;
  const down=(a,b)=>Number(held.has(a)||held.has(b));
  const dir=new V(down('d','arrowright')-down('a','arrowleft'),0,down('s','arrowdown')-down('w','arrowup'));
  dir.normalize().multiplyScalar(held.has('shift')?181:88);
  velocity.lerp(dir,1-Math.exp(-dt*7));
  const p=drone.position;
  p.addScaledVector(velocity,dt);
  p.x=clamp(p.x,-1967,-171);p.z=clamp(p.z,-1104,92);
  p.y=T.MathUtils.lerp(p.y,atlas.heightAt(p.x,p.z)+56,1-Math.exp(-dt*5))+Math.sin(now*.002)*dt*3;
  for(const r of rotors)r.rotation.y+=dt*36;
  drone.rotation.z=-velocity.x*.0018;drone.rotation.x=velocity.z*.0018;
  const delta=targetGate.position.clone().sub(p);delta.y=0;
  const distance=delta.length();
  const look=delta.clone().clampLength(0,65);
  follow.lerp(p.clone().add(look),1-Math.exp(-dt*4.5));
  setCamera({x:follow.x,y:follow.y-24,z:follow.z},true);
  targetGate.getObjectByName('token').rotation.y+=dt*2;
  $('distance').textContent=Math.round(distance)+' m';
  $('pointer').style.transform='rotate('+Math.atan2(delta.x,-delta.z)+'rad)';
  $('flightTime').textContent=elapsed.toFixed(1)+' s';
  if(distance>=26)return;
  const id=beacons[waypoint++],c=cards[id];
  if(!visits.includes(c.cell))visits.push(c.cell);
  storeField();
  if(waypoint<beacons.length){toast(c.title+' · Beacon recorded');nextBeacon();return;}
  stopFlight();
  let best=elapsed;
  try{
    best=Math.min(elapsed,Number(localStorage.getItem('tavda.best'))||Infinity);
    localStorage.setItem('tavda.best',String(best));
  }catch{}
  popup('Flight complete','<p>All five beacons reached in '+elapsed.toFixed(1)+' seconds. Personal best '+best.toFixed(1)+' seconds.</p>'+
    beacons.map(k=>linkCard(k)).join('')+'<div class="cta">'+btn('fly','Fly again','solid')+btn('tour','Field route','ghost')+'</div>');
}

'use strict';
// Node 24, offline. Use the actual Atlas loader, geometry and Three.js.
// Emulate script insertion and skip pixel decoding. No renderer is created.
const assert = require('node:assert/strict');
const path = require('node:path');
const {fileURLToPath, pathToFileURL} = require('node:url');
const atlas = path.resolve(process.argv[2] || path.join(__dirname, '../../../outputs/Tavda-Atlas'));
const T = require(path.join(atlas, 'three.min.js'));
global.window = global;
global.Image = class { async decode() {} };
global.document = {
  currentScript: {src:pathToFileURL(path.join(atlas, 'models.js')).href},
  createElement: () => ({remove(){}}),
  head: { appendChild(script) {
    document.currentScript = script;
    require(fileURLToPath(script.src));
    script.onload();
  }}
};
require(path.join(atlas, 'models.js'));
require('./snow.js');
const down = new T.Raycaster(new T.Vector3(), new T.Vector3(0,-1,0));
function hits(objects,x,z) {
  down.ray.origin.set(x,20,z);
  return down.intersectObjects(objects,false);
}
function close(actual, expected, tolerance=1e-5) {
  assert.ok(Math.abs(actual-expected)<tolerance, actual+' differs from '+expected);
}
function area(layer) {
  const pos = layer.geometry.attributes.position;
  const a = new T.Vector3(), b = a.clone(), c = a.clone();
  let total=0;
  for (let i=0;i<pos.count;i+=3) {
    a.fromBufferAttribute(pos,i);
    b.fromBufferAttribute(pos,i+1);
    c.fromBufferAttribute(pos,i+2);
    const y = b.sub(a).cross(c.sub(a)).y;
    assert.ok(y>0,'Reversed or degenerate overlay');
    total+=y/2;
  }
  return total;
}
function watch(layer) {
  let freed = 0;
  for (const resource of [layer.material.map,layer.geometry,layer.material])
    resource.addEventListener('dispose',()=>++freed);
  return () => assert.equal(freed,3);
}

function fixture() {
  const group = new T.Group();
  function add(name,geo,x,y,z) {
    const mesh = new T.Mesh(geo,new T.MeshStandardMaterial({name:'K57 '+name}));
    mesh.position.set(x,y,z);
    group.add(mesh);
    return mesh;
  }
  // Two triangles span all the paving. A roof, a downward-only hood,
  // and a soffit each cover part of it. One leaf card crosses open paving.
  const pad = (w,h) => new T.PlaneGeometry(w,h).rotateX(-Math.PI/2);
  add('Apron',pad(8,4),0,0,0);
  add('Sheet',new T.BoxGeometry(2,.2,2),-2,2,0).scale.x=-1;
  add('Sheet',pad(1,2).rotateX(Math.PI).toNonIndexed(),1,2,0);
  add('Soffit',pad(1,2),3,2,0);
  add('Leaf',pad(1,1),0,3,0).material.userData.leaf=true;
  add('Interior',pad(2,2),7,1,0);
  add('Glaze0',pad(2,2),10,1,0);
  add('Fence',new T.PlaneGeometry(2,2),13,1,0);
  add('Sheet',pad(2,2).rotateX(1.2),16,2,0);
  add('Sheet',pad(2,2),19,2,0).visible=false;
  group.updateMatrixWorld(true);
  const original = group.children.slice();
  const dry = JSON.stringify(group.toJSON());
  const snow = window.TavdaSnow(T,group);
  snow.set(0);
  assert.equal(group.children.length,original.length);
  snow.set(.25);
  const layer = group.children.at(-1);
  assert.equal(layer.material.opacity,.25);
  assert.equal(layer.material.side,T.FrontSide);
  assert.equal(layer.material.depthWrite,false);
  close(area(layer),28); // 32 - 4 - 2 - 2 + 4
  for (const [x,expected] of [[-2,2.1],[-.99,0],[0,0],[.49,0],[.51,null],[1,null],[3,null],[7,null],[10,null],[16,null],[19,null]]) {
    const result = hits([layer],x,.17);
    assert.equal(result.length,expected===null ? 0 : 1,'x = '+x);
    if (expected!==null) close(result[0].point.y,expected);
  }
  const up = new T.Raycaster(new T.Vector3(-2,-1,.17),new T.Vector3(0,1,0));
  assert.equal(up.intersectObject(layer).length,0);
  const freed = watch(layer);
  snow.set(2);
  assert.equal(group.children.at(-1),layer);
  assert.equal(layer.material.opacity,1);
  snow.set(-1);
  freed();
  assert.equal(JSON.stringify(group.toJSON()),dry);
  original[1].visible=false;
  snow.set(.5);
  const rebuilt = group.children.at(-1);
  close(hits([rebuilt],-2,.17)[0].point.y,0);
  const released = watch(rebuilt);
  snow.dispose(); snow.dispose(); snow.set(1);
  released();
  original[1].visible=true;
  assert.equal(JSON.stringify(group.toJSON()),dry);
  console.log('PASS partial shelter, mirrored roof, downward hood, dry exclusions, slope, rebuild and disposal');
}

async function real() {
  const group = await window.loadTavdaModel(T,'house57');
  group.updateMatrixWorld(true);
  assert.equal(group.userData.sourceId,'Q02-274846201');
  assert.equal(group.userData.epoch,'2024-06');
  const originals = group.children.slice();
  const solid = originals.filter(m=>!/^K57 (Leaf|ShadowGrass|Dry|Sedge)$/.test(m.name));
  const refs = originals.map(m=>[m.geometry,m.material,m.visible]);
  const snow = window.TavdaSnow(T,group);
  console.time('CPU layer creation');
  snow.set(1);
  console.timeEnd('CPU layer creation');
  assert.equal(group.children.length,originals.length+1);
  const layer = group.children.at(-1);
  const total = area(layer);
  assert.ok(total>0);
  const probes = [
    [-6.50,11.40,'Sheet'],[-6.46,12,'Sheet'],[-7.05,13,'Apron'],
    [-7.81,14.9,'Apron'],[-10,14,'Lawn'],[-10.6,13,'Apron'],
    [1,10,'Sheet'],[2,12,'Sheet'],[-9,7,'Sheet'],[-5,12,'Flashing'],[-3,14,'Lawn']
  ];
  for (const [x,z,name] of probes) {
    const source = hits(solid,x,z);
    assert.equal(source[0].object.name,'K57 '+name,'Source at '+x+','+z);
    if (x===-6.50 || x===-6.46) assert.ok(source.some(h=>h.object.name==='K57 Apron'));
    const snowHits = hits([layer],x,z);
    assert.equal(snowHits.length,1,'Expected a single exposed layer at '+x+','+z);
    close(snowHits[0].point.y,source[0].point.y);
    const red = layer.geometry.attributes.color.getX(snowHits[0].face.a);
    if (x===-7.05) assert.ok(red<.7);
    if (x===-10.6) assert.ok(red>.75);
  }
  const released = watch(layer);
  snow.set(0); snow.dispose();
  released();
  assert.equal(group.children.length,originals.length);
  originals.forEach((m,i)=>{
    assert.equal(group.children[i],m);
    assert.equal(m.geometry,refs[i][0]);
    assert.equal(m.material,refs[i][1]);
    assert.equal(m.visible,refs[i][2]);
  });
  console.log('PASS',group.userData.sourceId,group.userData.epoch,group.userData.triangles,'source triangles,',
    layer.geometry.attributes.position.count/3,'upward snow triangles,',probes.length,'real-mesh probes, dry reset');
}
fixture();
real().catch(error=>{console.error(error);process.exitCode=1;});

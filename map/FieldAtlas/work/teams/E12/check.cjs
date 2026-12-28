// node check.cjs [path to Tavda-Atlas]. CPU only. PNG decoding is checked separately.
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const out = path.resolve(process.argv[2] || path.join(__dirname, '../../../outputs/Tavda-Atlas'));
const T = require(path.join(out, 'three.min.js'));
global.window = global;
global.document = {
  currentScript: { src: pathToFileURL(path.join(out,'models.js')).href },
  createElement: () => ({ remove() {} }),
  head: { appendChild(script) {
    document.currentScript = script;
    require(path.join(out,'models/tree.js'));
    script.onload();
  }}
};
global.Image = class { async decode() {} };
require(path.join(out,'models.js'));
require('./autumn.js');

async function run() {
  const tree = await loadTavdaModel(T, 'tree');
  const [leaves, bark, wood] = tree.children;
  assert.equal(tree.userData.sourceId, 'T01-T001');
  const original = tree.children.map(m => [m.geometry, m.material, m.material.map, m.visible]);
  const checkOriginal = () => tree.children.forEach((m, i) => {
    const [geometry, material, map, visible] = original[i];
    assert.equal(m.geometry, geometry);
    assert.equal(m.material, material);
    assert.equal(m.material.map, map);
    assert.equal(m.visible, visible);
  });
  const unrelated = TavdaAutumn(T, {userData:{sourceId:'T01-T002'}, children:tree.children});
  unrelated.set(1);
  unrelated.dispose();
  const controller = TavdaAutumn(T, tree);
  controller.set(-2);
  checkOriginal();
  const released = [];
  for (const resource of original.flat().filter(x => x?.dispose))
    resource.addEventListener('dispose', () => released.push(resource));
  controller.set(.35);
  const {geometry, material, customDepthMaterial:depth, customDistanceMaterial:distance} = leaves;
  assert.notEqual(geometry, original[0][0]);
  assert.equal(material.userData.leaf, true);
  for (const m of [bark, wood]) {
    const record = original[tree.children.indexOf(m)];
    assert.equal(m.geometry, record[0]);
    assert.equal(m.material, record[1]);
    assert.equal(m.visible, record[3]);
  }
  for (const key of ['position','normal','uv','color'])
    assert.deepEqual(geometry.attributes[key].array, original[0][0].attributes[key].array);
  assert.deepEqual(geometry.index.array, original[0][0].index.array);
  const clones = [geometry, material, depth, distance];
  for (const obj of clones) obj.addEventListener('dispose', () => released.push(obj));
  const shaders = [material, depth, distance].map((pass, index) => {
    assert.equal(pass.map, original[0][2]);
    assert.equal(pass.alphaTest, original[0][1].alphaTest);
    assert.equal(pass.side, T.DoubleSide);
    const lib = T.ShaderLib[['standard','depth','distanceRGBA'][index]];
    const shader = {uniforms:{}, vertexShader:lib.vertexShader, fragmentShader:lib.fragmentShader};
    pass.onBeforeCompile(shader);
    assert.match(shader.vertexShader, /vTavdaSpray = vec2/);
    const fragment = shader.fragmentShader.replace('#include <map_fragment>', T.ShaderChunk.map_fragment);
    assert(fragment.indexOf('vec4 sampledDiffuseColor') >= 0);
    assert(fragment.indexOf('vec4 sampledDiffuseColor') < fragment.indexOf('vec3 tavdaTexel'));
    assert(fragment.indexOf('vec3 tavdaTexel') < fragment.indexOf('#include <alphatest_fragment>'));
    assert.equal(fragment.includes('vec3 hueT'), index === 0);
    assert.equal(shader.uniforms.tavdaAutumn.value, .35);
    return shader;
  });
  const masks = shaders.map(s => s.fragmentShader.match(/vec3 tavdaTexel[^]*?discard;/)[0]);
  assert.equal(new Set(masks).size,1);
  const timing = geometry.getAttribute('tavdaSpray');
  const sprays = [], bins = [0,0,0,0];
  for (let i=0; i<timing.count; i+=8) {
    const age = timing.getX(i), dropAt = timing.getY(i);
    for(let j=i+1; j<i+8; j++) {
      assert.equal(timing.getX(j),age);
      assert.equal(timing.getY(j),dropAt);
    }
    assert(age>0 && age<=1 && dropAt>.25);
    sprays.push({age, dropAt, height:geometry.attributes.position.getY(i)});
    if(dropAt>1) bins[age<.26 ? 0 : age<.46 ? 1 : age<.74 ? 2 : 3]++;
  }
  const fallen = [.25,.5,.75,1].map(a=>sprays.filter(x=>x.dropAt<=a).length);
  assert.equal(fallen[0],0);
  assert(fallen[3]/sprays.length>.06 && fallen[3]/sprays.length<.16);
  assert(bins.every(n=>n>20));
  const mean = rows => rows.reduce((a,b)=>a+b.age,0)/rows.length;
  const low = mean(sprays.filter(x=>x.height<9));
  const high = mean(sprays.filter(x=>x.height>16));
  assert(high>low);
  console.log({revision:T.REVISION, sprays:sprays.length, fallen, retainedAgeBins:bins, low, high});
  leaves.visible = false;
  material.wireframe = true;
  controller.set(2);
  assert(shaders.every(s=>s.uniforms.tavdaAutumn.value===1));
  assert.equal(leaves.geometry,geometry);
  controller.set(0);
  assert.equal(leaves.visible,false);
  assert.equal(leaves.material.wireframe,true);
  assert.equal(leaves.customDepthMaterial,undefined);
  assert.equal(leaves.customDistanceMaterial,undefined);
  leaves.material.wireframe = false;
  leaves.visible = true;
  checkOriginal();
  controller.set(1);
  assert.equal(leaves.material.wireframe,false);
  controller.set(NaN);
  checkOriginal();
  controller.set(1);
  controller.dispose();
  controller.dispose();
  controller.set(1);
  checkOriginal();
  assert.equal(released.length,4);
  clones.forEach(x=>assert(released.includes(x)));
  const again = TavdaAutumn(T, tree);
  again.set(1);
  assert.deepEqual(leaves.geometry.attributes.tavdaSpray.array,timing.array);
  again.dispose();
  checkOriginal();
  console.log('PASS: model, timing, masks, reset, controls, resource ownership');
}
run().catch(error => { console.error(error); process.exitCode = 1; });

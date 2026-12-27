// Run with Node 24. Use Atlas's own decoder and r160, without a renderer.
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const { fileURLToPath, pathToFileURL } = require('node:url');
const atlas = path.resolve(process.argv[2] || path.join(__dirname, '../../../outputs/Tavda-Atlas'));
const T = require(path.join(atlas, 'three.min.js'));
global.window = {};
global.Image = class { async decode() {} };
global.document = {
  currentScript: { src: pathToFileURL(path.join(atlas, 'models.js')).href },
  createElement(type) {
    assert.equal(type, 'script');
    return { remove() {} };
  },
  head: {
    appendChild(script) {
      document.currentScript = script;
      require(fileURLToPath(script.src));
      script.onload();
    }
  }
};
require(path.join(atlas, 'models.js'));
require('./mud.js');

function survey(part) {
  const g = part.geometry, pos = g.attributes.position;
  const [a,b,c,n] = Array.from({length:4}, () => new T.Vector3());
  const bins = Array.from({length:4}, () => ({triangles:0, area:0}));
  let area = 0, zero = 0;
  for (let i=0; i<g.index.count; i+=3) {
    a.fromBufferAttribute(pos, g.index.getX(i));
    b.fromBufferAttribute(pos, g.index.getX(i+1));
    c.fromBufferAttribute(pos, g.index.getX(i+2));
    n.crossVectors(b.sub(a), c.sub(a));
    const length = n.length();
    if (!length) { zero++; continue; }
    area += length/2;
    const up = n.y/length;
    const bin = bins[up >= 0.99 ? 0 : up > 0.92 ? 1 : up >= 0 ? 2 : 3];
    bin.triangles++;
    bin.area += length/2;
  }
  const {min,max} = g.boundingBox;
  console.log(part.name, g.index.count/3, 'triangles, m2', area.toFixed(3),
    'degenerate', zero, 'full / fade / steep / down', bins.map(b=>b.triangles+'/'+b.area.toFixed(3)).join(' '),
    'bounds', [...min,...max].map(x => x.toFixed(2)).join(' '));
}

async function main() {
  const group = await window.loadTavdaModel(T, 'house57');
  assert.equal(group.userData.sourceId, 'Q02-274846201');
  assert.equal(group.children.length, 31);
  for (const name of ['K57 Lawn','K57 Apron','K57 Earth','K57 Loam']) survey(group.getObjectByName(name));
  const parts = group.children.slice();
  const dry = parts.map(p => p.material);
  const geometry = parts.map(p => p.geometry);
  const originals = new Set([...dry,...geometry,...dry.flatMap(m => [m.map,m.normalMap]).filter(Boolean)]);
  for (const obj of originals) obj.addEventListener('dispose', () => assert.fail('Disposed source resource'));
  const expected = ['K57 Loam','K57 Earth'];
  const indices = expected.map(name => parts.indexOf(group.getObjectByName(name)));
  function verify(active) {
    assert.equal(group.children.length, parts.length);
    const changed = [];
    parts.forEach((p,i) => {
      assert.equal(group.children[i], p);
      assert.equal(p.geometry, geometry[i]);
      assert.equal(p.visible, true);
      if (p.material !== dry[i]) changed.push(p.name);
      for (const key of ['map','normalMap','metalness','side','alphaTest','vertexColors']) {
        assert.equal(p.material[key], dry[i][key]);
      }
    });
    assert.deepEqual(changed, active ? expected : []);
  }
  const wrong = new T.Group();
  wrong.userData = {...group.userData, id:'lenina57'};
  wrong.add(parts[indices[0]].clone());
  const other = window.TavdaMud(T,wrong);
  other.set(1);
  assert.equal(wrong.children[0].material, dry[indices[0]]);
  other.dispose();
  const controller = window.TavdaMud(T,group);
  verify(false);
  controller.set(0.35);
  verify(true);
  let releases = 0;
  const wet = indices.map(i => parts[i].material);
  const uniforms = wet.map((m,k) => {
    m.addEventListener('dispose', () => releases++);
    const standard = T.ShaderLib.standard;
    const shader = {vertexShader: standard.vertexShader, fragmentShader: standard.fragmentShader, uniforms:{}};
    m.onBeforeCompile(shader);
    assert.notEqual(m.customProgramCacheKey(), dry[indices[k]].customProgramCacheKey());
    assert.match(shader.vertexShader, /vTavdaSoil = transformed;/);
    const f = shader.fragmentShader;
    assert.match(f, /uniform float uTavdaMud;/);
    assert.match(f, /smoothstep\(0\.92, 0\.99, up\)/);
    assert.ok(f.indexOf('diffuseColor.rgb *=') > f.indexOf('#include <roughnessmap_fragment>'));
    assert.ok(f.indexOf('roughnessFactor = mix') < f.indexOf('#include <lights_physical_fragment>'));
    assert.equal(shader.uniforms.uTavdaMud.value,0.35);
    return shader.uniforms.uTavdaMud;
  });
  for (const [value,result] of [[2,1],[0.8,0.8],[0,0],[1,1],[-1,0],[NaN,0],[0.5,0.5]]) {
    controller.set(value);
    verify(result > 0);
    uniforms.forEach((u,k) => {
      assert.equal(u.value,result);
      if (result) assert.equal(parts[indices[k]].material,wet[k]);
    });
  }
  controller.dispose();
  controller.dispose();
  controller.set(1);
  verify(false);
  assert.equal(releases,2);
  const again = window.TavdaMud(T,group);
  again.set(1);
  for (const part of parts) part.material.wireframe = true;
  again.set(0);
  verify(false);
  assert.ok(dry.every(m => m.wireframe));
  for (const m of dry) m.wireframe = false;
  again.set(1);
  const first = parts[indices[0]];
  assert.equal(first.material.wireframe,false);
  const replacement = first.material.clone();
  first.material = replacement;
  again.dispose();
  assert.equal(first.material,replacement);
  first.material = dry[indices[0]];
  replacement.dispose();
  verify(false);
  console.log('PASS Three r'+T.REVISION+' • 2 receivers, 29 protected • shader injection, bounds, reset, disposal, wireframe, replacement and other model');
}
main().catch(error => { console.error(error); process.exitCode = 1; });

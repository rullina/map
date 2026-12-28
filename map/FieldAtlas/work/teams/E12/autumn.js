/* Simulated early autumn for the July 2020 school gate study. Three.js r160.
   After set(), request a frame and refresh any manually updated shadow map.
   Dispose before releasing the model. The viewer owns visibility and wireframe. */
window.TavdaAutumn = function (THREE, group) {
  'use strict';
  const skip = { set() {}, dispose() {} };
  if (group?.userData?.sourceId !== 'T01-T001') return skip;
  const mesh = group.children.find(part => part.isMesh && part.material?.userData?.leaf &&
    part.material.name === 'T01 hanging leaves');
  if (!mesh || mesh.customDepthMaterial || mesh.customDistanceMaterial) return skip;
  const { geometry, material } = mesh;
  const pos = geometry.attributes.position;
  if (!material.isMeshStandardMaterial || !material.map || !(material.alphaTest > 0) ||
      !geometry.attributes.uv || pos?.count !== 17696 || geometry.index?.count !== 39816) return skip;

  // TVD1 remaps each bent spray to eight consecutive vertices (six triangles).
  // Share timing across a whole spray. Reject a changed vertex layout.
  const timing = new Float32Array(pos.count * 2);
  const point = new THREE.Vector3(), middle = new THREE.Vector3();
  const fraction = x => x - Math.floor(x);
  for (let i = 0; i < pos.count; i += 8) {
    for (let k = 18 * (i / 8); k < 18 * (i / 8 + 1); k++) {
      const index = geometry.index.getX(k);
      if (index < i || index >= i + 8) return skip;
    }
    middle.set(0, 0, 0);
    for (let j = i; j < i + 8; j++) middle.add(point.fromBufferAttribute(pos, j));
    const { x, y, z } = middle.multiplyScalar(1 / 8);
    const height = (y - 4.39) / 15.26;
    const edge = Math.hypot(x, z) / 4.73;
    const patch = .18 * Math.sin(1.05*x + .84*y - .72*z) + .13 * Math.sin(1.6*z + .93*x - .57*y);
    const seed = 12.9898*x + 78.233*y + 37.719*z;
    const local = fraction(Math.sin(seed) * 43758.5453);
    const age = THREE.MathUtils.clamp(.53 + .38*(height-.5) + .22*(edge-.55) +
      patch + .26*(local-.5), .04, 1);
    const fall = fraction(Math.sin(seed * 3.17 + 1.7) * 31971.13);
    const dropAt = .25 + .75 * fall / (.025 + .16 * age);
    for (let j = i; j < i + 8; j++) {
      timing[2*j] = age;
      timing[2*j+1] = dropAt;
    }
  }

  const amount = { value: 0 };
  const crown = geometry.clone();
  crown.setAttribute('tavdaSpray', new THREE.BufferAttribute(timing, 2));
  const foliage = material.clone();
  const cutout = { map: material.map, side: material.side, alphaTest: material.alphaTest };
  const depth = new THREE.MeshDepthMaterial({ ...cutout, depthPacking: THREE.RGBADepthPacking });
  const distance = new THREE.MeshDistanceMaterial(cutout);

  // The atlas has three brown stem tones (R >= G). All source leaf pixels
  // have G > R. Keep the original alpha test, including for twig shadows.
  const mask = `
    vec3 tavdaTexel = sampledDiffuseColor.rgb;
    float tavdaGreen = (tavdaTexel.g - tavdaTexel.r) / max(tavdaTexel.g, 0.0001);
    if (vTavdaSpray.y > 0.5 && tavdaGreen > 0.03) discard;
  `;
  const pigment = `
    float phaseT = vTavdaSpray.x;
    float leafT = smoothstep(0.0, 0.055, tavdaGreen);
    vec3 strawT = mix(vec3(1.24, 1.18, 0.17), vec3(2.42, 1.46, 0.18),
                      smoothstep(0.18, 0.57, phaseT));
    vec3 hueT = mix(strawT, vec3(1.63, 0.67, 0.105), smoothstep(0.64, 0.99, phaseT));
    // Keep fine luminance variation in linear light and roll off highlights.
    float toneT = dot(tavdaTexel, vec3(0.24, 0.83, 0.08));
    vec3 colorT = hueT * toneT;
    float peakT = max(colorT.r, colorT.g);
    colorT /= 1.0 + max(peakT - 0.68, 0.0);
    diffuseColor.rgb = mix(diffuseColor.rgb, colorT, leafT * smoothstep(0.04, 0.42, phaseT));
  `;
  for (const pass of [foliage, depth, distance]) {
    pass.customProgramCacheKey = () => 'TavdaAutumn-v1-' + pass.type;
    pass.onBeforeCompile = shader => {
      shader.uniforms.tavdaAutumn = amount;
      shader.vertexShader = `
        attribute vec2 tavdaSpray;
        uniform float tavdaAutumn;
        varying vec2 vTavdaSpray;
      ` + shader.vertexShader.replace('#include <begin_vertex>', `
        #include <begin_vertex>
        vTavdaSpray = vec2(tavdaSpray.x * tavdaAutumn, step(tavdaSpray.y, tavdaAutumn));
      `);
      shader.fragmentShader = 'varying vec2 vTavdaSpray;\n' +
        shader.fragmentShader.replace('#include <map_fragment>',
          '#include <map_fragment>\n' + mask + (pass === foliage ? pigment : ''));
    };
  }

  let active = false, disposed = false;
  function set(value) {
    if (disposed) return;
    amount.value = Number.isFinite(value) ? THREE.MathUtils.clamp(value, 0, 1) : 0;
    const enable = amount.value > 0;
    if (enable === active) return;
    const next = enable ? foliage : material;
    next.wireframe = mesh.material.wireframe;
    mesh.geometry = enable ? crown : geometry;
    mesh.material = next;
    if (enable) {
      mesh.customDepthMaterial = depth;
      mesh.customDistanceMaterial = distance;
    } else {
      delete mesh.customDepthMaterial;
      delete mesh.customDistanceMaterial;
    }
    active = enable;
  }
  return {
    set,
    dispose() {
      if (disposed) return;
      set(0);
      disposed = true;
      for (const resource of [crown, foliage, depth, distance]) resource.dispose();
    }
  };
};

// Classic script for the Field Atlas house57 studio. Dispose before unloading the model.
window.TavdaMud = function (THREE, group) {
  'use strict';
  const amount = { value: 0 };
  const receivers = [];
  let disposed = false;

  // All Atlas parts use the same metre-scale, Y-up model frame. Keep patches
  // attached to the property and independent of UV seams, camera and sunlight.
  const helpers = `
    uniform float uTavdaMud;
    varying vec3 vTavdaSoil;
    float tavdaGrain(vec2 cell) {
      vec3 p = fract(cell.xyx * vec3(0.1031, 0.1030, 0.0973));
      p += dot(p, p.yzx + 33.33);
      return fract((p.x + p.y) * p.z);
    }
    float tavdaClumps(vec2 p) {
      vec2 i = floor(p);
      vec2 f = fract(p);
      f = f * f * (3.0 - 2.0 * f);
      return mix(
        mix(tavdaGrain(i), tavdaGrain(i + vec2(1., 0.)), f.x),
        mix(tavdaGrain(i + vec2(0., 1.)), tavdaGrain(i + vec2(1.)), f.x), f.y);
    }
  `;
  const soil = `
    {
      // Geometric slope before normal mapping. Exclude clod sides and undersides.
      vec3 dx = dFdx(vTavdaSoil), dy = dFdy(vTavdaSoil);
      vec3 face = cross(dx, dy);
      float up = face.y / max(length(face), 1.e-12);
      float damp = uTavdaMud * smoothstep(0.92, 0.99, up);
      vec2 p = vTavdaSoil.xz;
      vec2 q = mat2(0.8, 0.6, -0.6, 0.8) * p;
      float detail = 1.0 - smoothstep(0.025, 0.095, max(length(dx), length(dy)));
      float retention = 0.55 * tavdaClumps(p * 0.77) +
                        0.30 * tavdaClumps(q * 3.4) +
                        0.15 * mix(0.5, tavdaClumps(p * 13.7), detail);
      float mud = smoothstep(0.42, 0.91, damp * (0.32 + retention));
      // Retain the authored grit and tangent normals. No water layer or flat highlights.
      diffuseColor.rgb *= 1.0 - damp * (0.20 + 0.14 * retention);
      diffuseColor.rgb *= mix(vec3(1.0), vec3(0.66, 0.59, 0.52), mud);
      roughnessFactor = mix(roughnessFactor, 0.78, damp);
      roughnessFactor = mix(roughnessFactor, 0.53, mud);
    }
  `;
  function preview(dry) {
    const wet = dry.clone();
    wet.onBeforeCompile = function (shader, renderer) {
      dry.onBeforeCompile.call(this, shader, renderer);
      shader.uniforms.uTavdaMud = amount;
      shader.vertexShader = 'varying vec3 vTavdaSoil;\n' + shader.vertexShader.replace(
        '#include <begin_vertex>', '#include <begin_vertex>\n vTavdaSoil = transformed;');
      shader.fragmentShader = helpers + shader.fragmentShader.replace(
        '#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + soil);
    };
    wet.customProgramCacheKey = () => dry.customProgramCacheKey() + '|tavda-mud-1';
    return wet;
  }

  if (group?.userData?.id === 'house57' && group.userData.sourceId === 'Q02-274846201') {
    for (const part of group.children) {
      const dry = part.material;
      if (!part.isMesh || !dry?.isMeshStandardMaterial || dry.name !== part.name ||
          (dry.name !== 'K57 Earth' && dry.name !== 'K57 Loam') ||
          dry.userData.leaf || dry.alphaTest || dry.transparent || dry.side !== THREE.FrontSide ||
          dry.metalness !== 0) continue;
      receivers.push({ part, dry, wet: null });
    }
  }

  function set(value) {
    if (disposed) return;
    amount.value = Number.isFinite(value) ? THREE.MathUtils.clamp(value, 0, 1) : 0;
    for (const r of receivers) {
      if (amount.value > 0 && r.part.material === r.dry) {
        r.wet ??= preview(r.dry);
        r.wet.wireframe = r.dry.wireframe;
        r.part.material = r.wet;
      } else if (!amount.value && r.wet && r.part.material === r.wet) {
        // Preserve the studio's wireframe toggle across a weather change.
        r.dry.wireframe = r.wet.wireframe;
        r.part.material = r.dry;
      }
    }
  }

  function dispose() {
    if (disposed) return;
    set(0);
    disposed = true;
    for (const r of receivers) r.wet?.dispose();
    receivers.length = 0;
  }
  return { set, dispose };
};

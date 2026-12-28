// Load as a classic script beside models/. No server or module resolution needed.
(() => {
  "use strict";
  const catalog = window.TAVDA_MODELS = /*CATALOG*/{};
  const base = new URL("models/", document.currentScript.src || document.baseURI);
  const pending = new Map();
  const linear = Float32Array.from({length: 256}, (_, i) => {
    const s = i / 255;
    return s <= 0.04045 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  });

  // Keep only in-flight requests. The caller owns each returned model.
  function request(id) {
    if (pending.has(id)) return pending.get(id);
    const result = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = new URL(id + ".js", base).href;
      script.onload = script.onerror = () => {
        const data = script.tavda;
        delete script.tavda;
        script.remove();
        if (data && data[0].id === id) resolve(data);
        else reject(new Error("Could not read models/" + id + ".js"));
      };
      document.head.appendChild(script);
    }).finally(() => pending.delete(id));
    pending.set(id, result);
    return result;
  }

  async function inflate(encoded) {
    if (typeof DecompressionStream === "undefined")
      throw new Error("Use a desktop browser with gzip DecompressionStream support.");
    let bytes;
    if (Uint8Array.fromBase64) bytes = Uint8Array.fromBase64(encoded);
    else {
      const binary = atob(encoded);
      bytes = new Uint8Array(binary.length);
      for (let i = 0; i < bytes.length; i++) bytes[i] = binary.charCodeAt(i);
    }
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    return new Response(stream).arrayBuffer();
  }

  function restore(buffer, meta) {
    const [magic, n, ni, nm] = new Uint32Array(buffer, 0, 4);
    const offset = 16 + n * 36;
    if (magic !== 0x31445654 || n !== meta.vertices || ni !== 3 * meta.triangles ||
        nm !== meta.materials || buffer.byteLength < offset + ni * 4)
      throw new Error("Invalid TVD1 mesh for " + meta.sourceId);
    const packed = new Uint8Array(buffer);
    const rgba = new Uint8Array(n * 36);
    const indices = new Uint32Array(ni);
    let start = 16;
    for (let col = 0; col < 36; col++, start += n) {
      let value = 0;
      for (let j = 0; j < n; j++) rgba[36*j + col] = (value += packed[start+j]);
    }
    let last = 0;
    for (let j = 0; j < ni; j++) {
      const k = offset + j;
      const delta = packed[k] | (packed[k+ni] << 8) | (packed[k+2*ni] << 16) | (packed[k+3*ni] << 24);
      indices[j] = last = (last + delta) >>> 0;
      if (last >= n) throw new Error("Invalid TVD1 triangle");
    }
    return {rgba, attributes: new Float32Array(rgba.buffer), indices};
  }

  async function picture(T, buffer, name, span, color) {
    const bytes = new Uint8Array(buffer, span[0], span[1]);
    const url = URL.createObjectURL(new Blob([bytes], {type: bytes[0]===255 ? "image/jpeg" : "image/png"}));
    try {
      const image = new Image();
      image.src = url;
      await image.decode();
      const map = new T.Texture(image);
      map.name = name;
      map.colorSpace = color ? T.SRGBColorSpace : T.NoColorSpace;
      map.anisotropy = 4;
      map.wrapS = map.wrapT = T.RepeatWrapping;
      // TVD1 already stores bottom-left UVs. Flip image rows only at upload.
      map.flipY = true;
      map.needsUpdate = true;
      return map;
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  // Give each material its own compact vertex range and bounds for picking.
  function geometry(T, meta, data, remap, start, mat) {
    const {rgba, attributes: v, indices} = data;
    const source = indices.subarray(start, start + mat.indices);
    const local = new Uint32Array(source.length);
    let count = 0;
    for (let j = 0; j < source.length; j++) {
      const i = source[j];
      if (!remap[i]) remap[i] = ++count;
      local[j] = remap[i] - 1;
    }
    const pos = new Float32Array(count * 3), norm = new Float32Array(count * 3);
    const color = new Float32Array(count * 4), uv = new Float32Array(count * 2);
    const [x, z] = meta.front, [cx, cy, cz] = meta.center;
    for (let j = 0; j < source.length; j++) {
      const i = source[j];
      if (!remap[i]) continue;
      remap[i] = 0;
      const a = i * 9, b = i * 36 + 24, k = local[j], p = k * 3;
      pos[p]     = z*v[a] - x*v[a+2] - cx;
      pos[p + 1] = v[a+1] - cy;
      pos[p + 2] = x*v[a] + z*v[a+2] - cz;
      norm[p]     = z*v[a+3] - x*v[a+5];
      norm[p + 1] = v[a+4];
      norm[p + 2] = x*v[a+3] + z*v[a+5];
      color[4*k] = linear[rgba[b]];
      color[4*k+1] = linear[rgba[b+1]];
      color[4*k+2] = linear[rgba[b+2]];
      color[4*k+3] = rgba[b+3] / 255;
      uv[2*k] = v[a+7];
      uv[2*k+1] = v[a+8];
    }
    const g = new T.BufferGeometry();
    g.name = mat.name;
    g.setAttribute("position", new T.BufferAttribute(pos, 3));
    g.setAttribute("normal", new T.BufferAttribute(norm, 3));
    g.setAttribute("color", new T.BufferAttribute(color, 4));
    g.setAttribute("uv", new T.BufferAttribute(uv, 2));
    g.setIndex(new T.BufferAttribute(count < 65535 ? new Uint16Array(local) : local, 1));
    g.addGroup(0, local.length, 0);
    g.groups[0].name = mat.name;
    g.computeBoundingBox();
    g.computeBoundingSphere();
    return g;
  }

  window.loadTavdaModel = async function(T, id) {
    if (!Object.prototype.hasOwnProperty.call(catalog, id)) throw new Error("Unknown model " + id);
    const meta = catalog[id];
    const [info, encoded] = await request(id);
    const buffer = await inflate(encoded);
    const data = restore(buffer, meta);
    const images = new Map();
    function texture(name, color) {
      if (!name) return null;
      const key = name + color;
      if (!images.has(key)) images.set(key, picture(T, buffer, name, info.images[name], color));
      return images.get(key);
    }
    const textures = await Promise.all(info.materials.map(m =>
      Promise.all([texture(m.albedo, true), texture(m.normal, false)])));
    const group = new T.Group();
    group.name = meta.title;
    group.userData = {id, ...meta};
    const remap = new Uint32Array(meta.vertices);
    let start = 0;
    info.materials.forEach((m, i) => {
      const [map, normalMap] = textures[i];
      const mat = new T.MeshStandardMaterial({
        name: m.name, map, normalMap, vertexColors: true, alphaTest: m.cutoff,
        side: m.both ? T.DoubleSide : T.FrontSide, roughness: m.rough, metalness: m.metallic
      });
      mat.userData.leaf = m.leaf;
      const part = new T.Mesh(geometry(T, meta, data, remap, start, m), mat);
      part.name = m.name;
      part.castShadow = part.receiveShadow = true;
      group.add(part);
      start += m.indices;
    });
    return group;
  };
})();

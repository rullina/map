/* E11 · Static, Y-up Atlas model space. The June 2024 mesh stays intact. */
(function () {
  "use strict";

  // Positive inside a clockwise XZ footprint (outward face points up).
  function edge(a, b) {
    const x = b.z - a.z, z = a.x - b.x;
    return {x, y: 0, z, d: -x * a.x - z * a.z};
  }
  function distance(h, p) {
    return h.x * p.x + h.y * p.y + h.z * p.z + h.d;
  }

  // Reject disjoint convex polygons before creating any clipped vertices.
  function separated(planes, poly, start) {
    for (let i=start; i<planes.length; i++) {
      const h = planes[i];
      let j=0;
      while (j<poly.length && distance(h,poly[j]) <= 1e-12) j++;
      if (j === poly.length) return true;
    }
    return false;
  }

  // Subtract a blocker's vertical shadow. Keep every outside slice, and
  // discard only the overlap BELOW the blocker, even on crossing slopes.
  function subtract(poly, planes, kept) {
    if (separated(planes,poly,0)) {
      kept.push(poly);
      return;
    }
    let inside = poly;
    const start = kept.length;
    for (const plane of planes) {
      let a = inside[inside.length - 1], da = distance(plane, a);
      const next = [], outside = [];
      for (const b of inside) {
        const db = distance(plane, b);
        if ((da > 0) !== (db > 0)) {
          const t = da / (da - db);
          const cut = {x:a.x + (b.x-a.x)*t, y:a.y + (b.y-a.y)*t, z:a.z + (b.z-a.z)*t};
          next.push(cut);
          outside.push(cut);
        }
        (db > 0 ? next : outside).push(b);
        a = b;
        da = db;
      }
      if (next.length < 3) {
        kept.length = start;
        kept.push(poly);
        return;
      }
      if (outside.length >= 3) kept.push(outside);
      inside = next;
    }
  }

  // Split long strips before subtraction so each roof rib only clips
  // nearby pieces. Keep larger blockers first within each region.
  function clipRegion(poly, blocks, depth=0) {
    if (blocks.length > 36 && depth < 8) {
      let x0=Infinity, x1=-Infinity, z0=Infinity, z1=-Infinity;
      for (const p of poly) {
        x0=Math.min(x0,p.x); x1=Math.max(x1,p.x);
        z0=Math.min(z0,p.z); z1=Math.max(z1,p.z);
      }
      const alongX = x1-x0 > z1-z0;
      const plane = alongX ? {x:1,y:0,z:0,d:-(x0+x1)/2} : {x:0,y:0,z:1,d:-(z0+z1)/2};
      const low = [], high = [];
      subtract(poly,[plane],low);
      subtract(poly,[{x:-plane.x,y:0,z:-plane.z,d:-plane.d}],high);
      if (low.length && high.length) {
        const half = part => clipRegion(part,blocks.filter(g => !separated(g.planes,part,0)),depth+1);
        return half(low[0]).concat(half(high[0]));
      }
    }
    let pieces = [poly];
    for (const block of blocks) {
      const kept = [];
      for (const piece of pieces) subtract(piece, block.planes, kept);
      pieces = kept;
      if (!pieces.length) break;
    }
    return pieces;
  }

  function exposedGeometry(T, group) {
    const receivers = [], bins = new Map();
    const a = new T.Vector3(), b = a.clone(), c = a.clone(), n = a.clone(), v = a.clone();
    const point = p => ({x:p.x, y:p.y, z:p.z});
    function cells(f, visit) {
      for (let x = Math.floor(f.left); x <= Math.floor(f.right); ++x)
        for (let z = Math.floor(f.near); z <= Math.floor(f.far); ++z)
          visit(x + ',' + z);
    }

    // Atlas emits one static indexed mesh per material. Also accept
    // unindexed fixtures and child transforms in the same local frame.
    for (const mesh of group.children) {
      if (!mesh.isMesh || !mesh.visible || !mesh.material.visible) continue;
      const mat = mesh.material, name = mat.name;
      if (mat.userData.leaf || /^(K57 )?(Leaf|Sedge|Dry|ShadowGrass)$/.test(name)) continue;
      const receives = /^(K57 )?(Lawn|Apron|Loam|Earth|Sheet|Flashing|Fence)$/.test(name);
      const {index, attributes} = mesh.geometry;
      const matrix = mesh.matrixAutoUpdate ?
        new T.Matrix4().compose(mesh.position, mesh.quaternion, mesh.scale) : mesh.matrix;
      const mirror = matrix.determinant() < 0;
      const read = (p,i) => p.fromBufferAttribute(attributes.position, index ? index.getX(i) : i).applyMatrix4(matrix);
      const count = index ? index.count : attributes.position.count;
      for (let i=0; i<count; i+=3) {
        read(a,i);
        read(b,i+(mirror ? 2 : 1));
        read(c,i+(mirror ? 1 : 2));
        n.subVectors(b,a).cross(v.subVectors(c,a));
        if (Math.abs(n.y) < 1e-10) continue;
        const up = n.y / n.length();
        // Both sides shelter. Only outward, gently sloping faces receive.
        const p = point(a), q = point(n.y > 0 ? b : c), r = point(n.y > 0 ? c : b);
        const f = {
          left: Math.min(a.x,b.x,c.x), right: Math.max(a.x,b.x,c.x),
          near: Math.min(a.z,b.z,c.z), far: Math.max(a.z,b.z,c.z),
          low: Math.min(a.y,b.y,c.y), high: Math.max(a.y,b.y,c.y),
          poly: [p,q,r], area: Math.abs(n.y), seen: null,
          planes: [
            {x:-n.x/n.y, y:-1, z:-n.z/n.y, d:n.dot(a)/n.y - 1e-6},
            edge(p,q), edge(q,r), edge(r,p)
          ]
        };
        cells(f, key => {
          if (!bins.has(key)) bins.set(key, []);
          bins.get(key).push(f);
        });
        if (receives && up >= 0.60) {
          f.normal = point(n.normalize());
          f.apron = name === 'K57 Apron';
          receivers.push(f);
        }
      }
    }

    const positions = [], normals = [], colors = [], uv = [];
    for (const f of receivers) {
      const blocks = [];
      cells(f, key => {
        for (const g of bins.get(key)) {
          if (g === f || g.seen === f || g.high <= f.low + 1e-6 ||
              g.left >= f.right || g.right <= f.left || g.near >= f.far || g.far <= f.near) continue;
          g.seen = f;
          if (!separated(g.planes,f.poly,0) && !separated(f.planes,g.poly,1)) blocks.push(g);
        }
      });
      blocks.sort((a,b) => b.area-a.area);
      const pieces = clipRegion(f.poly,blocks);
      const normal = f.normal;
      const weight = 0.6 + 0.4 * Math.min(1, (normal.y-0.60)/0.28);
      function emit(p) {
        positions.push(p.x,p.y,p.z);
        normals.push(normal.x,normal.y,normal.z);
        // Slightly cooler, denser-looking cover on the modeled wicket path.
        // Leave the broad garage apron untouched. No inferred tyre marks.
        const offset = Math.abs(p.x + 7.07 + 0.40*(p.z-13));
        const packed = f.apron ? Math.max(0, Math.min(1, (0.74-offset)*3, p.z-11, 16-p.z)) : 0;
        colors.push(.77-.27*packed, .855-.24*packed, .94-.18*packed, weight);
        uv.push(p.x/4,p.z/4);
      }
      for (const poly of pieces) {
        // Cull slivers that collapse or reverse when packed for Three.js.
        const packed = poly.map(p => ({x:Math.fround(p.x), y:Math.fround(p.y), z:Math.fround(p.z)}));
        for (let j=2; j<poly.length; ++j) {
          if (distance(edge(packed[0],packed[j-1]), packed[j]) <= 1e-9) continue;
          emit(packed[0]); emit(packed[j-1]); emit(packed[j]);
        }
      }
    }
    if (!positions.length) return null;
    const geo = new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));
    geo.setAttribute('normal',new T.Float32BufferAttribute(normals,3));
    geo.setAttribute('color',new T.Float32BufferAttribute(colors,4));
    geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    return geo;
  }

  function grain(T) {
    const size = 256, data = new Uint8Array(size*size*4);
    let seed = 57;
    for (let i=0; i<data.length; i+=4) {
      seed = (Math.imul(seed,1664525) + 1013904223) >>> 0;
      const value = 226 + (seed >>> 26)*.46;
      data[i] = data[i+1] = data[i+2] = value;
      data[i+3] = 255;
    }
    const tex = new T.DataTexture(data,size,size);
    tex.wrapS = tex.wrapT = T.RepeatWrapping;
    tex.generateMipmaps = true;
    tex.magFilter = T.LinearFilter;
    tex.minFilter = T.LinearMipmapLinearFilter;
    tex.needsUpdate = true;
    return tex;
  }

  window.TavdaSnow = function (THREE, group) {
    let layer = null, disposed = false;
    function clear() {
      if (!layer) return;
      layer.removeFromParent();
      layer.geometry.dispose();
      layer.material.map.dispose();
      layer.material.dispose();
      layer = null;
    }
    function set(amount) {
      if (disposed) return;
      amount = Number.isFinite(amount) ? Math.min(1,Math.max(0,amount)) : 0;
      if (!amount) return clear();
      if (!layer) {
        const geometry = exposedGeometry(THREE,group);
        if (!geometry) return;
        const material = new THREE.MeshStandardMaterial({
          name:'E11 snow', map:grain(THREE), vertexColors:true, roughness:.97,
          side:THREE.FrontSide, transparent:true, depthWrite:false,
          polygonOffset:true, polygonOffsetFactor:-1, polygonOffsetUnits:-1,
          wireframe:group.children.some(m => m.material?.wireframe)
        });
        layer = new THREE.Mesh(geometry,material);
        layer.name = 'E11 · Snow at the gate';
        layer.receiveShadow = true;
        group.add(layer);
      }
      layer.material.opacity = amount;
    }
    return {set, dispose() { disposed = true; clear(); }};
  };
})();

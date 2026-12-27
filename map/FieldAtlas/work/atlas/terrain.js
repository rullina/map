/* Native district coordinates in metres. East +X, up +Y, south +Z. */
'use strict';
window.addDistrict = function addDistrict(T, group, {relief = 1} = {}) {
  const d = window.DISTRICT;
  const [left, north, right, south] = d.bounds;
  const {xmin: turn, zmin: seam} = d.cells.find(c=>c.id==='Q32');
  function limitFlight(p) {
    p.x=clamp(p.x,left+2,right-2);
    p.z=clamp(p.z,north+2,south-2);
    // Project onto the nearer outside edge, leaving the shared seam open.
    if(p.x<turn+2 && p.z>seam-2) {
      if(turn+2-p.x < p.z-seam+2) p.x=turn+2;
      else p.z=seam-2;
    }
  }
  const {vertices: v, indices: faces} = d.terrain;
  const layers = {};
  for (const key of ['terrain', 'roads', 'buildings', 'trees', 'base']) {
    const node = layers[key] = new T.Group();
    node.name = key;
    group.add(node);
  }
  const clamp = (x,a,b) => Math.max(a,Math.min(b,x));
  let seed = 931017;
  const random = () => (seed = (Math.imul(seed,1664525)+1013904223)>>>0)/4294967296;
  const pick = items => items[Math.floor(random()*items.length)];
  const colors = new Map();
  function color(hex) {
    if (!colors.has(hex)) colors.set(hex, new T.Color(hex));
    return colors.get(hex);
  }

  // Index the original triangles. Bilinear interpolation would change their diagonals.
  const cols = Math.ceil((right-left)/30), rows = Math.ceil((south-north)/30);
  const col = x => clamp(Math.floor((x-left)/30),0,cols-1);
  const row = z => clamp(Math.floor((z-north)/30),0,rows-1);
  const bins = Array.from({length:cols*rows},()=>[]);
  let low = Infinity;
  for(let k=0;k<faces.length;k+=3) {
    const a=faces[k]*3, i=faces[k+1]*3, j=faces[k+2]*3;
    const x=v[a], z=v[a+2], A=v[i]-x, B=v[i+2]-z, C=v[j]-x, D=v[j+2]-z;
    const m=1/(A*D-B*C);
    const p=[x,z,v[a+1],D*m,-C*m,-B*m,A*m,v[i+1]-v[a+1],v[j+1]-v[a+1]];
    low=Math.min(low,v[a+1]*relief,v[i+1]*relief,v[j+1]*relief);
    for(let q=col(Math.min(x,v[i],v[j]));q<=col(Math.max(x,v[i],v[j]));q++)
      for(let s=row(Math.min(z,v[i+2],v[j+2]));s<=row(Math.max(z,v[i+2],v[j+2]));s++)
        bins[q+s*cols].push(p);
  }
  function heightAt(x,z) {
    x=clamp(x,left,right);
    z=clamp(z,north,south);
    for(const p of bins[col(x)+row(z)*cols]) {
      const u=(x-p[0])*p[3]+(z-p[1])*p[4], w=(x-p[0])*p[5]+(z-p[1])*p[6];
      if(u>=-1e-6 && w>=-1e-6 && u+w<=1.000001) return (p[2]+p[7]*u+p[8]*w)*relief;
    }
    return low;
  }

  function batch() {
    const pos=[], rgb=[], ids=[];
    function vertex(p,c,brightness=1) {
      pos.push(...p);
      const tint=color(c);
      rgb.push(tint.r*brightness,tint.g*brightness,tint.b*brightness);
      return pos.length/3-1;
    }
    function tri(a,b,c,tint,light) {
      ids.push(vertex(a,tint,light),vertex(b,tint,light),vertex(c,tint,light));
    }
    function quad(a,b,c,e,tint,light) {
      const i=vertex(a,tint,light);
      vertex(b,tint,light); vertex(c,tint,light); vertex(e,tint,light);
      ids.push(i,i+1,i+2,i,i+2,i+3);
    }
    function finish(layer,name,cast=false,opts={}) {
      if(!ids.length) return;
      const g=new T.BufferGeometry();
      g.setAttribute('position',new T.Float32BufferAttribute(pos,3));
      g.setAttribute('color',new T.Float32BufferAttribute(rgb,3));
      if(opts.map) {
        const uv=new Float32Array(pos.length/3*2);
        for(let i=0,j=0;i<pos.length;i+=3) {
          uv[j++]=pos[i]/75; uv[j++]=pos[i+2]/75;
        }
        g.setAttribute('uv',new T.BufferAttribute(uv,2));
      }
      g.setIndex(ids);
      g.computeVertexNormals();
      const m=new T.Mesh(g,new T.MeshLambertMaterial({vertexColors:true,...opts}));
      m.castShadow=cast; m.receiveShadow=true; m.name=name;
      layer.add(m);
      pos.length=rgb.length=ids.length=0;
      return m;
    }
    return {ids,vertex,tri,quad,finish};
  }

  // Fine paper grain fades into the grass through mipmaps.
  const size=256, pixels=new Uint8Array(size*size*4);
  for(let i=0;i<pixels.length;i+=4) {
    const lum=217+random()*38;
    pixels.set([lum,lum,lum,255],i);
  }
  const grain=new T.DataTexture(pixels,size,size);
  grain.wrapS=grain.wrapT=T.RepeatWrapping;
  grain.generateMipmaps=true;
  grain.magFilter=T.LinearFilter;
  grain.minFilter=T.LinearMipMapLinearFilter;
  grain.needsUpdate=true;
  const mottling=(x,z)=>1+.058*Math.sin(x*.033+z*.041)+.042*Math.cos(x*.073-z*.062)
    +.036*Math.sin(x*.173)*Math.sin(z*.151);
  // Walk the six exterior edges clockwise in XZ, including the inside corner.
  const corners=(o,y)=>[
    [left-o,y,north-o],[right+o,y,north-o],[right+o,y,south+o],
    [turn-o,y,south+o],[turn-o,y,seam+o],[left-o,y,seam+o]
  ];
  const meadow=batch(), outline=corners(0,0), points=[];
  for(let k=0;k<v.length;k+=3) {
    const x=v[k],z=v[k+2],p=[x,v[k+1]*relief,z];
    meadow.vertex(p,0xbac687,mottling(x,z));
    points.push(p);
  }
  meadow.ids.push(...faces);
  meadow.finish(layers.terrain,'Walking surface',false,{map:grain});
  const slab=batch();
  for(let side=0;side<outline.length;side++) {
    const next=(side+1)%outline.length, start=outline[side], end=outline[next];
    const along=side%2*2, fixed=2-along, sign=Math.sign(end[along]-start[along]);
    const edge=points.filter(p=>p[fixed]===start[fixed] &&
      sign*(p[along]-start[along])>=0 && sign*(p[along]-end[along])<=0)
      .sort((a,b)=>sign*(a[along]-b[along]));
    for(let k=1;k<edge.length;k++) {
      const a=edge[k-1],b=edge[k];
      const lower=(p,h)=>[p[0],h,p[2]];
      slab.quad(lower(a,a[1]-3),a,b,lower(b,b[1]-3),0x839256);
      slab.quad(lower(a,low-16),lower(a,a[1]-3),lower(b,b[1]-3),lower(b,low-16),0xb58557);
    }
    let a=corners(0,low-16)[side],b=corners(0,low-16)[next];
    for(const [depth,offset,tint] of [
      [20,0,0xe2bd82],[36,0,0x94644c],[40,-4,0x673f32],[44,-4,0x453a34],
      [48,1,0xf2cd86],[52,1,0xc89455],[62,1,0x4e4440],[65,-3,0x342e2d]
    ]) {
      const ring=corners(offset,low-depth),u=ring[side],w=ring[next];
      slab.quad(u,a,b,w,tint);
      a=u; b=w;
    }
  }
  const bottom=corners(-3,low-65);
  slab.quad(bottom[0],bottom[1],[right-3,low-65,seam-3],bottom[5],0x352e2b);
  slab.quad(bottom[4],[right-3,low-65,seam-3],bottom[2],bottom[3],0x352e2b);
  slab.finish(layers.base,'Cut earth and maple plinth');

  const lots={
    industrial:0xc3b39c,residential:0xced392,park:0x97b873,commercial:0xd4c195,
    college:0xe3caa0,school:0xd7cc90,kindergarten:0xe2cc9b,grassland:0xa8c679,
    garages:0xc4ac8e,pitch:0x7aae79,parking:0xb2ada3,playground:0xdbaf7f,
    garden:0xa9be6f,forest:0x648e57,railway:0x706965,steel:0xd8cebe
  };
  const roads={
    stadium_grass:0x81b46b,stadium_track_clay:0xd17851,gravel_road:0x9c896e,
    paint_yellow:0xffc951,paving_asphalt:0x606974,road_shoulder:0xd7bd97,
    road_worn:0x837d75,sand_road:0xbda075,sidewalk_grey:0xd5cfc0,unpaved_estimate:0xb79b72,
    yard_earth:0xbb985f,yard_edge:0x93764b,yard_green:0x849d56,yard_loam:0x9e794f,
    yard_olive:0xaeb16a,yard_pale:0xd9c18c,yard_track:0xcda871,paint_q3_hazard:0xffbe51,
    q04_compacted:0xb5986a,q6_slab:0xc5c3b4,q07_apron:0xd7ccb5,q07_bare:0xc09b72,
    q07_side:0xd1c2ac,q07_yard:0xb7bf76,yard_79_drive:0xc8aa85,yard_79_wheel:0xb08d64,
    yard_79_gardenRow:0x8b9447,yard_79_strips:0xc4a875,yard_79_soil:0x966944,
    yard_79_yard:0xafbc75,yard_79_paleBand:0xdcc69d,yard_79_eastPatch:0x99ad6c,
    yard_79_frontBed:0xad815b,pond_extent_q21:0x579ca0
  };
  // These source patches share the walking surface. Bias the depth buffer only.
  function patches(data,palette,order) {
    const levels=new Map();
    for(const [key,indices] of Object.entries(data.groups)) {
      const level=order(key);
      if(!levels.has(level)) levels.set(level,batch());
      const out=levels.get(level),local=new Map();
      for(const index of indices) {
        if(!local.has(index)) {
          const i=index*3,x=data.vertices[i],y=data.vertices[i+1],z=data.vertices[i+2];
          local.set(index,out.vertex([x,y*relief,z],palette[key]??0xfff5d9,level<5?mottling(x,z):1));
        }
        out.ids.push(local.get(index));
      }
    }
    for(const [level,out] of levels) {
      out.finish(level<4?layers.terrain:layers.roads,'Surface '+level,false,{
        map:grain,polygonOffset:true,polygonOffsetFactor:0,polygonOffsetUnits:-level*2
      });
    }
  }
  patches(d.lots,lots,key=>key==='railway'?9:key==='steel'?10:
    /^(forest|pitch|playground|parking|garden)$/.test(key)?3:key==='residential'?1:2);
  patches(d.ground,roads,key=>/paint|crossing/.test(key)?8:/road_worn|track_clay/.test(key)?7:
    /paving|gravel|sand_road|unpaved|sidewalk/.test(key)?6:/shoulder|yard_79_yard/.test(key)?4:5);

  const school={
    access_button:0xfbc654,brick_rooftop_vent:0xa85436,door_dark:0x563932,glass_s1:0x42677b,
    plinth_s1_grey:0x8c8175,porch_concrete:0xbeb4a2,roof_galvanized:0x658c94,roof_ridge:0x9bb8bd,
    school_door:0x98633d,sign_bordeaux:0x992c37,trim_limestone:0xe4caa0,trim_window_white:0xfff6dc,
    wall_s1_white:0xf9e4bc,yellow_canopy:0xffb427
  };
  const landmark=batch(),schoolSite=d.buildings.find(b=>b.roof==='school');
  const adjust=(relief-1)*heightAt(schoolSite.x,schoolSite.z)/(relief||1);
  for(const [name,ids] of Object.entries(d.school.groups)) {
    const pt=i=>[d.school.vertices[i*3],d.school.vertices[i*3+1]+adjust,d.school.vertices[i*3+2]];
    for(let i=0;i<ids.length;i+=3) landmark.tri(pt(ids[i]),pt(ids[i+1]),pt(ids[i+2]),school[name]);
  }
  landmark.finish(layers.buildings,'School No. 1',true,{side:T.DoubleSide});
  const homes=batch();
  for(const h of d.buildings) {
    if(h.roof==='school'||h.hidden)continue;
    const [ax,az]=h.axis, ridge=(h.span[1]+h.span[0])/2;
    const wall=pick([0xf2dfb7,0xe7cf99,0xe4c396,0xffe6b6,0xcf996b,0xe9dcbd,0xe8bd91]);
    const roof=pick([0xa94836,0xb96941,0xc87446,0xb46240,0x97735c,0xb85b45,0x688384,0x71858e,0x885745]);
    const brink=Math.max(...h.points.map(([x,z])=>heightAt(x,z)))+h.height;
    const rise=h.roof==='flat'?.25:clamp((h.span[1]-h.span[0])*.26,1.6,3.65);
    const top=h.points.map(([x,z])=>[x,brink,z]);
    const roofEdge=h.points.map(([x,z])=>[x+(x-h.x)*.045,brink+.16,z+(z-h.z)*.045]);
    const high=h.points.map(([x,z])=>{
      const normal=-az*x+ax*z, along=(ax*(x-h.x)+az*(z-h.z))*(h.roof==='hip'?.54:.94);
      return [h.x+ax*along+az*(normal-ridge),brink+rise,h.z+az*along-ax*(normal-ridge)];
    });
    for(let i=0;i<top.length;i++){
      const j=(i+1)%top.length,a=top[i],b=top[j],edge=roofEdge[i],next=roofEdge[j];
      const foot=p=>[p[0],heightAt(p[0],p[2])-.3,p[2]];
      homes.quad(foot(a),a,b,foot(b),wall);
      homes.quad(a,edge,next,b,0x604438);
      if(h.roof!=='flat') homes.quad(edge,high[i],high[j],next,roof);
      const dx=b[0]-a[0],dz=b[2]-a[2],L=Math.hypot(dx,dz);
      const n=Math.floor(L/3.4);
      for(let floor=0;floor<h.levels;floor++) for(let k=0;k<n;k++) {
        const t=(k+.5)/n, lift=brink-(floor+.5)*h.height/h.levels;
        const pt=(w,y)=>[a[0]+dx*(t+w/L)+(a[0]-h.x)*.009,lift+y,a[2]+dz*(t+w/L)+(a[2]-h.z)*.009];
        homes.quad(pt(-.68,-.69),pt(-.68,.69),pt(.68,.69),pt(.68,-.69),0x557383);
      }
    }
    if(h.roof==='flat')for(let i=0;i<h.faces.length;i+=3)homes.tri(...h.faces.slice(i,i+3).map(k=>roofEdge[k]),pick([0x969997,0x949691]));
  }
  homes.finish(layers.buildings,'Estimated roof silhouettes',true,{side:T.DoubleSide});
  const trunks=batch(),crowns=batch(),ico=new T.IcosahedronGeometry(1,0).attributes.position;
  for(const [x,z,h,r] of d.trees){
    const ground=heightAt(x,z), trunk=h*.55, shade=pick([0x406a40,0x558543,0x588343,0x709449,0x446f42,0x638644,0x34694f,0x859e48]);
    for(let i=0;i<4;i++){
      const pt=(k,y)=>[x+.21*Math.sin(k*1.571),ground+y,z+.21*Math.cos(k*1.571)];
      trunks.quad(pt(i,0),pt(i+1,0),pt(i+1,trunk),pt(i,trunk),0x785335);
    }
    for(let c=0;c<3;c++){
      const radius=r*(c?.63:.89), cx=x+(c?(c===1?1:-1)*r*.55:0), cz=z+(c?random()-.5:0)*r;
      const pt=i=>[cx+ico.getX(i)*radius,ground+h*(c?.52:.68)+ico.getY(i)*h*(c?.22:.34),cz+ico.getZ(i)*radius];
      for(let i=0;i<ico.count;i+=3)crowns.tri(pt(i),pt(i+1),pt(i+2),shade,.88+random()*.22);
    }
  }
  trunks.finish(layers.trees,'Stems',true,{side:T.DoubleSide});
  crowns.finish(layers.trees,'Crowns',true);
  return {heightAt,layers,limitFlight};
};

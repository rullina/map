// District adaptation of Q02 EstateReader at 397586e. Metres and native Unity winding.
using System;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UObject = UnityEngine.Object;

namespace Tavda3D
{
    public sealed class TavdaKirova : MonoBehaviour
    {
        [Serializable] public class Site
        {
            public int feature, triangles;
            public float[] origin_world, front, yard;
            public float yaw_y_deg;
            public string label;
        }
        [Serializable] class Part
        {
            public string cache;
            public float[] origin_world;
            public int triangles;
        }
        [Serializable] class Index { public Site[] sites; public Part[] modules; }
        public Site[] Sites { get; private set; }
        public int Triangles { get; private set; }
        public int Solids { get; private set; }
        public int MaterialCount => surfaces.Count;
        public readonly Dictionary<int,Transform> Lots = new Dictionary<int,Transform>();
        readonly Dictionary<string,Material> surfaces = new Dictionary<string,Material>();
        readonly List<UObject> owned = new List<UObject>();
        static readonly string Folder = "Kirova";
        string dir;
        T Own<T>(T obj) where T : UObject { owned.Add(obj); return obj; }

        public void Release()
        {
            foreach (var obj in owned) if (obj) Destroy(obj);
            owned.Clear();
        }
        void OnDestroy() => Release();

        static Vector3 Point(float[] p) => new Vector3(p[0],p[1],p[2]);

        public void Build(HashSet<int> ids, Shader lit, Shader tri, Dictionary<string,Material> common,
            List<Mesh> meshes, List<GameObject> green, List<GameObject> optional)
        {
            dir = Path.Combine(Application.streamingAssetsPath,Folder);
            var data = JsonUtility.FromJson<Index>(File.ReadAllText(Path.Combine(dir,"sites.json")));
            Sites = data.sites;
            using (var zip = ZipFile.OpenRead(Path.Combine(dir,"row.bytes")))
            {
                if (Sites.Length != ids.Count || zip.Entries.Count != ids.Count)
                    throw new InvalidDataException("Incomplete Kirova site list");
                foreach (var site in Sites)
                {
                    if (!ids.Remove(site.feature)) throw new InvalidDataException("Unexpected site " + site.feature);
                    var entry = zip.GetEntry(site.feature.ToString());
                    if (entry == null || entry.Length > 64000000) throw new InvalidDataException(site.label);
                    using var stream = entry.Open();
                    using var bytes = new MemoryStream((int)entry.Length);
                    stream.CopyTo(bytes);
                    bytes.Position = 0;
                    using var reader = new BinaryReader(bytes);
                    ReadLot(reader,site);
                }
            }
            foreach (var part in data.modules)
            {
                if (part.cache!="q02_green.bytes" && part.cache!="q02_optional.bytes" && part.cache!="q02_furniture.bytes")
                    throw new InvalidDataException("Unexpected boulevard module");
                var mesh = TavdaQuarterMesh.Read(Path.Combine(dir,part.cache),part.triangles);
                var go = TavdaQuarterMesh.InstantiatePart(mesh,transform,Path.GetFileNameWithoutExtension(part.cache),
                    Point(part.origin_world),lit,tri,common,meshes,true);
                if (part.cache=="q02_green.bytes") green.Add(go);
                if (part.cache=="q02_optional.bytes") optional.Add(go);
            }
        }

        public static void Check(TavdaWorldBootstrap root,TavdaFreeCameraController cam)
        {
            var kirova = root.Kirova;
            var old = root.ActiveGroup.Find("Q02/Previous street");
            if (!kirova || !old || kirova.Lots.Count!=18 || kirova.MaterialCount!=32 || kirova.Triangles!=2016586 || kirova.Solids!=200)
                throw new Exception("Incomplete Kirova study");
            root.ShowKirova(false);
            if (!old.gameObject.activeInHierarchy || kirova.gameObject.activeInHierarchy)
                throw new Exception("Study leaked into previous street");
            root.ShowKirova(true);
            if (old.gameObject.activeInHierarchy || !kirova.gameObject.activeInHierarchy)
                throw new Exception("Previous street leaked into study");
            int sides=0;
            foreach (var pair in kirova.Lots)
            {
                var home=pair.Value;
                var point=home.position;
                if (!cam.PlaceOnGround(point) || Mathf.Abs(cam.transform.position.y-point.y-1.72f)>.001f)
                    throw new Exception("Ground mismatch "+pair.Key);
                var solids=home.GetComponentsInChildren<MeshCollider>();
                    foreach (var solid in solids)
                        if (!solid.sharedMesh.isReadable || solid.bounds.size.sqrMagnitude < .000001f)
                            throw new Exception("Unavailable solid "+solid.name);
                if (pair.Key == 274846205)
                {
                    Physics.SyncTransforms();
                    foreach (float x in new[]{-9.156f, -7.846f, -5.395f, 4.155f})
                    {
                        var gateRay = new Ray(home.TransformPoint(x,1.16f,12f),home.TransformDirection(Vector3.back));
                        if (!Array.Exists(solids, solid => solid.Raycast(gateRay, out _, 9f)))
                            throw new Exception("Kirova 59 missing gate collision at local x=" + x);
                    }
                    Debug.Log("[Kirova] 59 closed gate and metalwork 4/4 hits");
                }
                int hits=0;
                foreach (var d in new[]{Vector3.right,Vector3.left,Vector3.forward,Vector3.back})
                {
                    var ray = new Ray(home.TransformPoint(12*d+Vector3.up*.58f),-home.TransformDirection(d));
                    foreach (var solid in solids)
                        {
                            if (!solid.Raycast(ray,out var hit,13)) continue;
                            hits++;
                            break;
                        }
                }
                if (pair.Key==274469332 ? solids.Length!=0 : hits!=4) throw new Exception("Side ray "+pair.Key);
                sides+=hits;
            }
            Debug.Log($"[Kirova] {kirova.Lots.Count} sites, {kirova.Triangles} tris, {kirova.Solids} colliders, {sides}/68 sides, open plot clear");
        }

        static string Key(BinaryReader f)
        {
            var bytes = new List<byte>();
            for (byte b=f.ReadByte(); b!=0; b=f.ReadByte())
            {
                if (bytes.Count > 256) throw new InvalidDataException("Invalid mesh label");
                bytes.Add(b);
            }
            return Encoding.UTF8.GetString(bytes.ToArray());
        }

        Material Surface(string name)
        {
            if (surfaces.TryGetValue(name,out var cached)) return cached;
            if (!System.Text.RegularExpressions.Regex.IsMatch(name,@"^[a-zA-Z0-9_]+$"))
                throw new InvalidDataException("Invalid material");
            var source = Resources.Load<Material>("KirovaLit");
            if (!source || !source.shader.isSupported) throw new InvalidOperationException("KirovaLit unavailable");
            var m = Own(new Material(source){name=name});
            Texture2D Read(string channel,bool linear)
            {
                var t = Own(new Texture2D(2,2,TextureFormat.RGBA32,true,linear){name=name+channel,anisoLevel=4});
                if (!t.LoadImage(File.ReadAllBytes(Path.Combine(dir,name+"_"+channel+".png"))))
                    throw new InvalidDataException(name);
                return t;
            }
            var color = Read("base",false);
            var normal = Read("normal",true);
            var mask = Read("orm",true);
            var pixels = mask.GetPixels32();
            // Source RGBA = AO, roughness, metallic, smoothness. URP reads metallic R, AO G, smoothness A.
            for (int i=0; i<pixels.Length; i++)
                pixels[i] = new Color32(pixels[i].b,pixels[i].r,0,pixels[i].a);
            mask.SetPixels32(pixels);
            foreach (var tex in new[]{normal,color,mask}) tex.Apply(true,true);
            m.SetTexture("_BaseMap",color);
            m.SetTexture("_BumpMap",normal);
            m.SetTexture("_MetallicGlossMap",mask);
            m.SetTexture("_OcclusionMap",mask);
            m.SetFloat("_Smoothness",1);
            m.SetFloat("_BumpScale",1);
            m.SetFloat("_OcclusionStrength",1);
            m.SetFloat("_Cull",2);
            foreach (var keyword in new[]{"_NORMALMAP","_METALLICSPECGLOSSMAP","_OCCLUSIONMAP"}) m.EnableKeyword(keyword);
            surfaces.Add(name,m);
            return m;
        }

        internal Transform AddHistorical(string path,Site site)
        {
            if (site.feature!=274846205 || !Lots.ContainsKey(site.feature))
                throw new InvalidDataException("Missing historic 59 Kirova");
            using var f=new BinaryReader(new MemoryStream(File.ReadAllBytes(path)));
            return ReadLot(f,site,true);
        }

        internal Transform AddKirovaPair(string path)
        {
            var src=Array.Find(Sites,s=>s.feature==274469313);
            if (src==null || src.triangles!=115524) throw new InvalidDataException("Kirova 60 changed");
            var pair=new Site {feature=src.feature,label="60 tree pair",triangles=65140,
                              origin_world=src.origin_world,yaw_y_deg=src.yaw_y_deg};
            using var f=new BinaryReader(new MemoryStream(File.ReadAllBytes(path)));
            var obj=ReadLot(f,pair,true);
            obj.name="60 Kirova tree pair";
            if (obj.GetComponentsInChildren<MeshCollider>(true).Length!=2)
                throw new InvalidDataException("Expected two bole colliders");
            return obj;
        }

        Transform ReadLot(BinaryReader f,Site site,bool historical=false)
        {
            if (f.ReadUInt32()!=0x31503251) throw new InvalidDataException("Expected Q2P1");
            var parcel = new GameObject((historical ? "2019 Q02 " : "Q02 ")+site.feature).transform;
            parcel.SetParent(transform,false);
            parcel.SetPositionAndRotation(Point(site.origin_world),Quaternion.Euler(0,site.yaw_y_deg,0));
            if (!historical) Lots.Add(site.feature,parcel);
            int count=f.ReadInt32(), triangles=0;
            for (int j=0; j<count; j++)
            {
                string group=Key(f), part=Key(f), surface=Key(f);
                var holder=parcel.Find(group);
                if (!holder)
                {
                    holder=new GameObject(group).transform;
                    holder.SetParent(parcel,false);
                }
                bool solid=f.ReadBoolean();
                int n=f.ReadInt32(), ni=f.ReadInt32();
                if (n<3 || ni<3 || ni%3!=0 || n>2000000 || ni>6000000)
                    throw new InvalidDataException("Invalid geometry size for "+site.feature);
                var pos=new Vector3[n];
                var normals=new Vector3[n];
                var uv=new Vector2[n];
                var indices=new int[ni];
                for (int i=0; i<n; i++)
                {
                    pos[i]=new Vector3(f.ReadSingle(),f.ReadSingle(),f.ReadSingle());
                    normals[i]=new Vector3(f.ReadSingle(),f.ReadSingle(),f.ReadSingle());
                    uv[i]=new Vector2(f.ReadSingle(),f.ReadSingle());
                }
                for (int i=0; i<ni; i++) indices[i]=f.ReadInt32();
                var mesh=Own(new Mesh {name=part,indexFormat=IndexFormat.UInt32,
                    vertices=pos,normals=normals,uv=uv,triangles=indices});
                mesh.RecalculateTangents();
                mesh.RecalculateBounds();
                var go=new GameObject(part);
                go.transform.SetParent(holder,false);
                go.AddComponent<MeshFilter>().sharedMesh=mesh;
                go.AddComponent<MeshRenderer>().sharedMaterial=Surface(surface);
                if (solid)
                {
                    go.AddComponent<MeshCollider>().sharedMesh=mesh;
                    if (!historical) Solids++;
                }
                // In Player, PhysX cooks these meshes when the inactive district becomes active.
                if (!solid) mesh.UploadMeshData(true);
                triangles+=ni/3;
            }
            if (f.BaseStream.Position!=f.BaseStream.Length || triangles!=site.triangles)
                throw new InvalidDataException("Incomplete site "+site.feature);
            if (!historical) Triangles+=triangles;
            return parcel;
        }
    }
}

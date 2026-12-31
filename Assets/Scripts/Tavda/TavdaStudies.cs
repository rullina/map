using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UObject = UnityEngine.Object;

namespace Tavda3D
{
    // Reversible review of dated observations. Selecting a date only changes the
    // named subjects. Other blocks keep the sources listed in their own registers.
    public sealed partial class TavdaStudies
    {
        [Serializable] class Index
        {
            public int version;
            public Study[] objects;
            public Selector[] selectors;
            public Patch[] parts;
            public TavdaKirova.Site historical;
        }
        [Serializable] class Study
        {
            public string key,mode,parent,kind,owner,epoch;
            public float[] origin;
            public float yaw;
            public bool solid;
            public Shape mesh,collision;
        }
        [Serializable] class Shape
        {
            public string file;
            public string sha256 = string.Empty;
            public int vertices,triangles;
            public Surface[] materials;
            public float[] low,high;
            public NearMesh lower;
        }
        [Serializable] class ParkShape : Shape
        {
            public float[] origin;
            public Vector3[] kerbVertices;
            public int[] kerbFaces;
        }
        internal MeshCollider ParkKerb { get; private set; }

        void AttachKerb(Transform parent, ParkShape entrance)
        {
            // Two closed strips only. Keep the opening, paint and rail out of the walk mesh.
            var points = entrance.kerbVertices;
            var faces = entrance.kerbFaces;
            if (points == null || points.Length != 360 || faces == null || faces.Length != 712*3)
                throw new InvalidDataException("Park kerb topology");
            foreach (var point in points)
                if (!(Mathf.Abs(point.x) < 40 && Mathf.Abs(point.z) < 25 && Mathf.Abs(point.y) < 3))
                    throw new InvalidDataException("Park kerb bounds");
            foreach (var index in faces)
                if ((uint)index >= (uint)points.Length) throw new InvalidDataException("Park kerb index");
            var mesh = Own(new Mesh {name="Q16 kerb", vertices=points, triangles=faces});
            var part = new GameObject("Kerb");
            part.transform.SetParent(parent,false);
            ParkKerb = part.AddComponent<MeshCollider>();
            ParkKerb.sharedMesh = mesh;
        }

        internal float SupportedHeight(Vector3 at, float floor)
        {
            if (!ParkKerb || !ParkKerb.enabled || !ParkKerb.gameObject.activeInHierarchy)
                return floor;
            at.y = floor+.25f;
            // On the ramp the 7 mm by 3.4 mm bevel has an upward normal component as low as 0.883.
            if (ParkKerb.Raycast(new Ray(at,Vector3.down),out var hit,.25f) && hit.normal.y > .87f)
                return Mathf.Max(floor,hit.point.y);
            return floor;
        }
        // Avoid recursive JsonUtility schemas.
        [Serializable] class NearMesh
        {
            public string file;
            public int vertices,triangles;
            public Surface[] materials;
            public float[] low,high;
            public Shape AsShape() => new Shape { file=file,vertices=vertices,triangles=triangles,materials=materials,low=low,high=high };
        }
        [Serializable] class Surface
        {
            public string name,albedo,normal;
            public float rough,metallic,cutoff;
            public bool both,leaf;
            public int indices;
        }
        [Serializable] class Selector
        {
            public int feature,triangles;
            public bool solid;
            public string group,part,material,mode;
        }
        [Serializable] class Patch
        {
            public string file,target,mode;
            public int triangles,vertices;
            public float[] origin;
            public bool solid;
        }

        public static readonly string[] Labels={
            "September 2024  /  Ground cover and six parking positions",
            "June 2019  /  Fire-damaged 59 Kirova and sidecar",
            "July 2020  /  School gate tree",
            "June 2024  /  Kirova 59 · visible shoots only",
            "July 2026  /  Truck near Kirova 61",
            "September 2024  /  Seventh vehicle · disputed shoulder",
            "Aerial study only  /  Unsupported crowns and western shrub"
        };
        public int Current { get; private set; }
        public bool Enabled { get; private set; }
        public int Count => studies.Count;
        public string Caption => ActiveParcel>=0 ? ParcelName(ActiveParcel) : Enabled ? Labels[Current] : "Earlier placeholders";
        public int SourceTriangles { get; private set; }
        public IReadOnlyDictionary<string,GameObject> Models => studies;
        readonly Dictionary<string,GameObject> studies=new Dictionary<string,GameObject>();
        readonly List<(GameObject obj,string mode)> additions=new List<(GameObject,string)>();
        readonly List<(GameObject obj,string mode)> removals=new List<(GameObject,string)>();
        readonly Dictionary<Transform,HashSet<string>> replacements=new Dictionary<Transform,HashSet<string>>();
        readonly Dictionary<string,Texture2D> images=new Dictionary<string,Texture2D>();
        readonly List<UObject> owned=new List<UObject>();
        readonly string path=Path.Combine(Application.streamingAssetsPath,"Details");
        Shader surface;
        readonly List<Material> panes = new List<Material>();
        Material paneSky;

        // These exterior panes have opaque backing. Keep other finishes and openings unchanged.
        static bool ReflectsSky(Shape shape, Surface s)
        {
            if (s.leaf || s.both || s.cutoff != 0) return false;
            if (shape.file == School41R24.FileKey && s.name == School41R24.Pane) return true;
            return (shape.file == "K59-274846205.bytes" && s.name == "K59 Glass") ||
                   (shape.file == "Q02-274846201.bytes" &&
                    (s.name == "K57 Glaze0" || s.name == "K57 Glaze1" || s.name == "K57 Glaze2"));
        }

        internal void BindPaneSky(Material sky)
        {
            paneSky = sky;
            foreach (var pane in panes) ApplyPaneSky(pane);
        }

        void ApplyPaneSky(Material pane)
        {
            if (!paneSky)
            {
                pane.SetFloat("_ReflectSky", 0);
                return;
            }
            pane.SetTexture("_Daylight", paneSky.GetTexture("_Daylight"));
            pane.SetColor("_HorizonColor", paneSky.GetColor("_HorizonColor"));
            pane.SetColor("_GroundColor", paneSky.GetColor("_GroundColor"));
            pane.SetVector("_SunDir", paneSky.GetVector("_SunDir"));
            pane.SetFloat("_SolarPreview", paneSky.GetFloat("_SolarPreview"));
            pane.SetFloat("_ReflectSky", 1);
        }

        Transform original59, historical59;

        T Own<T>(T item) where T:UObject { owned.Add(item); return item; }
        public void Release()
        {
            foreach (var obj in owned) if (obj) UObject.Destroy(obj);
            panes.Clear();
            paneSky = null;
            owned.Clear();
            images.Clear();
        }
        static Vector3 Point(float[] xyz)
        {
            if (xyz==null || xyz.Length!=3) throw new InvalidDataException("Expected a metric triple");
            return new Vector3(xyz[0],xyz[1],xyz[2]);
        }
        string FilePath(string name,bool image=false)
        {
            if (string.IsNullOrEmpty(name) || Path.GetFileName(name)!=name || !name.EndsWith(".bytes",StringComparison.Ordinal))
                throw new InvalidDataException("Unexpected asset "+name);
            return image ? Path.Combine(path,"Textures",name) : Path.Combine(path,name);
        }
        Texture2D Picture(string file,bool linear)
        {
            string key=file+"|"+linear;
            if (images.TryGetValue(key,out var before)) return before;
            var tex=Own(new Texture2D(2,2,TextureFormat.RGBA32,true,linear){name=file,anisoLevel=4});
            if (!tex.LoadImage(File.ReadAllBytes(FilePath(file,true)),true))
                throw new InvalidDataException("Cannot load "+file);
            images.Add(key,tex);
            return tex;
        }
        Material Finish(Surface s,Shape shape)
        {
            var m=Own(new Material(surface){name=s.name});
            m.SetFloat("_Cull",s.both ? 0 : 2);
            m.SetFloat("_Leaf",s.leaf ? 1 : 0);
            m.SetFloat("_Metallic",s.metallic);
            m.SetFloat("_Roughness",s.rough);
            m.SetFloat("_Cutoff",s.cutoff);
            m.SetVector("_Vertical",new Vector4(shape.low[1],1/Mathf.Max(.05f,shape.high[1]-shape.low[1]),0,0));
            if (!string.IsNullOrEmpty(s.albedo)) m.SetTexture("_BaseMap",Picture(s.albedo,false));
            if (!string.IsNullOrEmpty(s.normal))
            {
                m.SetTexture("_Normal",Picture(s.normal,true));
                m.SetFloat("_Relief",1);
            }
            if (shape.file == "K63-274846219.bytes" && s.name == "K63 Parcel")
            {
                if (s.indices != 216 || shape.sha256 != "b64ec88d17b9f5af37b89e1c402263ee4eee43b9f045ba8b7a4729214b902f10")
                    throw new InvalidDataException("Check 63 Kirova parcel UVs");
                // 43 m atlas. Match the street edge without darkening the rear soil.
                m.SetVector("_GrassEdge", new Vector4(43f, 3.47f, .18f, 1.35f));
            }
            if (ReflectsSky(shape, s))
            {
                panes.Add(m);
                ApplyPaneSky(m);
            }
            return m;
        }
        static readonly VertexAttributeDescriptor[] Layout={
            new VertexAttributeDescriptor(VertexAttribute.Position,VertexAttributeFormat.Float32,3),
            new VertexAttributeDescriptor(VertexAttribute.Normal,VertexAttributeFormat.Float32,3),
            new VertexAttributeDescriptor(VertexAttribute.Color,VertexAttributeFormat.UNorm8,4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0,VertexAttributeFormat.Float32,2)
        };
        // The street strips hide obsolete driveways. Only the front triangles use
        // district ground. Keep the original yard materials and collision meshes.
        void MatchFrontGrass(Shape s, Mesh mesh, ref Material[] materials)
        {
            bool west = s.file == "K65-274846224.bytes";
            if (!west && s.file != "K67-274846228.bytes") return;
            string hash = west ? "63a3a904534c13fd3027ad067be569c70b52422b37dedd1c226ed613978848cc"
                               : "38179b117ce8e2f369524ff884578de41c86f3ba6fc9118dc319968bb0f70646";
            string name = west ? "65 Lawn" : "67 | Turf";
            int index = Array.FindIndex(s.materials, m => m.name == name);
            int front = 3 * (west ? 51 : 408);
            if (s.sha256 != hash || index < 0 || s.materials[index].indices != (west ? 270 : 1608))
                throw new InvalidDataException("Check street and garden ranges in " + s.file);

            var strip = mesh.GetSubMesh(index);
            var garden = strip;
            strip.indexCount = front;
            garden.indexStart += front;
            garden.indexCount -= front;
            int extra = materials.Length;
            mesh.subMeshCount = extra + 1;
            mesh.SetSubMesh(index, garden, MeshUpdateFlags.DontRecalculateBounds);
            mesh.SetSubMesh(extra, strip, MeshUpdateFlags.DontRecalculateBounds);
            Array.Resize(ref materials, extra + 1);
            var grass = Own(TavdaGround.Create("terrain_grass"));
            // The district wear mask still paints drives ending at the new palings.
            grass.SetTexture("_Coverage", Texture2D.blackTexture);
            materials[extra] = grass;
        }

        MeshRenderer Attach(Transform root,Shape s,bool solid,bool collisionOnly=false)
        {
            byte[] data = SchoolLook.Active && !solid && !collisionOnly &&
                s.file == School41R24.FileKey && root.name == "Q16-128848227"
                ? School41R24.Read(FilePath(s.file), ref s)
                : File.ReadAllBytes(FilePath(s.file));
            using var bin=new BinaryReader(new MemoryStream(data,false));
            if (bin.ReadUInt32()!=0x31445654) throw new InvalidDataException(s.file);
            int n=bin.ReadInt32(), ni=bin.ReadInt32(), nm=bin.ReadInt32();
            if (n!=s.vertices || ni!=3*s.triangles || nm!=s.materials.Length ||
                n<3 || n>3000000 || ni<3 || ni>12000000 || nm<1 || nm>1024 ||
                data.Length!=16+36*n+4*ni) throw new InvalidDataException(s.file);
            var mesh=Own(new Mesh { name=s.file });
            var low=Point(s.low);
            var high=Point(s.high);
            var bounds=new Bounds((low+high)*.5f,high-low);
            mesh.SetVertexBufferParams(n,Layout);
            if (mesh.GetVertexBufferStride(0)!=36) throw new InvalidDataException("Vertex layout");
            mesh.SetVertexBufferData(data,16,0,n*36);
            int[] indices=new int[ni];
            Buffer.BlockCopy(data,16+n*36,indices,0,ni*4);
            for (int t=0;t<ni;t++)
                if ((uint)indices[t]>=(uint)n) throw new InvalidDataException("Outside vertex buffer "+s.file);
            mesh.SetIndexBufferParams(ni,IndexFormat.UInt32);
            mesh.SetIndexBufferData(indices,0,0,ni);
            mesh.subMeshCount=nm;
            int start=0;
            var materials=new Material[nm];
            for (int i=0;i<nm;i++)
            {
                var info=s.materials[i];
                int count=info.indices;
                if (count<3 || count%3!=0 || count>ni-start) throw new InvalidDataException(info.name);
                var sub=new SubMeshDescriptor(start,count){bounds=bounds,firstVertex=0,vertexCount=n};
                mesh.SetSubMesh(i,sub,MeshUpdateFlags.DontRecalculateBounds);
                if (!collisionOnly) materials[i]=Finish(info,s);
                start+=count;
            }
            if (start!=ni) throw new InvalidDataException(s.file);
            if (!collisionOnly) MatchFrontGrass(s,mesh,ref materials);
            mesh.bounds=bounds;
            var part=new GameObject(Path.GetFileNameWithoutExtension(s.file));
            part.transform.SetParent(root,false);
            if (collisionOnly)
            {
                part.AddComponent<MeshCollider>().sharedMesh=mesh;
                return null;
            }
            part.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=part.AddComponent<MeshRenderer>();
            renderer.sharedMaterials=materials;
            // Vehicle bodies and wheels are one static collision mesh. Never add a
            // collider to the canopy of a tree whose stem has not been identified.
            if (solid) part.AddComponent<MeshCollider>().sharedMesh=mesh;
            else mesh.UploadMeshData(true);
            return renderer;
        }
        void Model(Study s,Transform group,List<GameObject> vegetation,List<GameObject> optional)
        {
            var parent=group;
            if (s.owner=="T01" || s.mode=="strip" || s.owner=="V01" || (s.mode=="outline" && s.owner!="T02"))
                parent=group.Find(s.kind=="car" ? "Q01/q01_optional" : "Q01/q01_vegetation");
            else if (s.owner=="Q03") parent=group.Find("Q03/Q03 studied/Retained q03_estimates.bytes");
            else if (s.owner=="Q07") parent=group.Find("Q07/q07_yard");
            else if (s.owner=="Q23") parent=group.Find("Q23/q23_trees");
            else if (!string.IsNullOrEmpty(s.parent) || s.owner=="T02") parent=group.Find("Q02/Kirova mixed dates");
            else throw new InvalidDataException(s.key);
            if (!parent) throw new InvalidDataException("Missing parent for "+s.key);
            if (!string.IsNullOrEmpty(s.parent) || s.owner=="T02" || s.owner=="Q03" || s.owner=="Q07")
            {
                var layer=new GameObject(s.key+" visibility");
                layer.transform.SetParent(parent,false);
                (s.kind=="car" ? optional : vegetation).Add(layer);
                parent=layer.transform;
            }
            var model=new GameObject(s.key);
            studies.Add(s.key,model);
            model.transform.SetParent(parent,false);
            model.transform.SetPositionAndRotation(Point(s.origin),Quaternion.Euler(0,s.yaw,0));
            MeshRenderer near;
            if (s.collision!=null && !string.IsNullOrEmpty(s.collision.file))
            {
                if (s.owner!="V01" || s.mode!="parking" || !s.solid ||
                    s.collision.file!=s.key+".bytes" || s.mesh.file!=s.key+"-visual.bytes")
                    throw new InvalidDataException(s.key);
                near=Attach(model.transform,s.mesh,false);
                Attach(model.transform,s.collision,true,true);
                if (SchoolLook.Active) SchoolAutoFinish.Install(near);
            }
            else
            {
                if (s.owner=="V01" && s.mesh.file!=s.key+".bytes")
                    throw new InvalidDataException("Missing original vehicle collider "+s.key);
                near=Attach(model.transform,s.mesh,s.solid);
            }
            SourceTriangles+=s.mesh.triangles;
            var groupLOD=model.AddComponent<LODGroup>();
            var levels=new List<LOD>();
            bool alternative=s.mesh.lower!=null && !string.IsNullOrEmpty(s.mesh.lower.file);
            levels.Add(new LOD(alternative ? .027f : .003f,new Renderer[]{near}));
            if (alternative)
            {
                var far=Attach(model.transform,s.mesh.lower.AsShape(),false);
                levels.Add(new LOD(.003f,new Renderer[]{far}));
            }
            groupLOD.SetLODs(levels.ToArray());
            if (SchoolLook.Active && s.owner=="V01" && s.mode=="parking") SchoolCarTrim.Install(near,s.mesh.sha256,groupLOD,owned);
            groupLOD.RecalculateBounds();
            if (SchoolLook.Active && s.mode=="strip" && s.kind=="plant" && !s.solid &&
                !alternative && (s.owner=="T11" || s.owner=="T13"))
                School41R30.Install(near, s.mesh.sha256, groupLOD, owned);
            additions.Add((model,s.mode));
        }
        public void Build(Transform group,TavdaKirova row,Shader lit,Shader tri,Dictionary<string,Material> cache,
                          List<Mesh> meshes,List<GameObject> vegetation,List<GameObject> optional)
        {
            surface=Resources.Load<Shader>("FieldSurface");
            if (!surface || !surface.isSupported) throw new InvalidOperationException("Missing field surface shader");
            var index=JsonUtility.FromJson<Index>(File.ReadAllText(Path.Combine(path,"index.json")));
            if (index.version!=1 || index.objects.Length==0) throw new InvalidDataException("Empty observations");
            bool school=Array.Exists(index.parts,p=>p.mode=="school");
            foreach (var p in index.parts)
            {
                if (!row && !p.target.StartsWith("Q01/",StringComparison.Ordinal)) continue;
                var original=group.Find(p.target);
                if (!original || !original.GetComponent<MeshRenderer>()) throw new InvalidDataException(p.target);
                if (!replacements.TryGetValue(original,out var modes))
                {
                    modes=new HashSet<string>();
                    replacements.Add(original,modes);
                }
                // September parcel swaps find the active strip by its original child name.
                string partName=Path.GetFileNameWithoutExtension(p.file);
                if (p.mode=="school") partName="plants-strip";
                if (p.mode=="strip")
                {
                    p.mode=school ? "prior" : "masked";
                    if (school) partName="plants-prior";
                }
                if (!modes.Add(p.mode)) throw new InvalidDataException("Duplicate replacement "+p.mode);
                if (SchoolLook.Active && p.mode=="parking" && partName=="parking-clear" && p.target=="Q01/q01_optional")
                    modes.Add("gate");
                var data=TavdaQuarterMesh.Read(FilePath(p.file),p.triangles);
                if (data.vertices.Length!=p.vertices) throw new InvalidDataException(p.file);
                var child=TavdaQuarterMesh.InstantiatePart(data,original,partName,
                    Point(p.origin),lit,tri,cache,meshes,p.solid);
                additions.Add((child,p.mode));
                // A separate render-only layer follows the September stems. The
                // original strip remains intact for all other study dates.
                if (p.mode=="school")
                {
                    var canopy=JsonUtility.FromJson<Shape>(File.ReadAllText(Path.Combine(path,"School-canopy.json")));
                    if (p.file!="plants-school.bytes" || canopy.file!="School-canopy.bytes" ||
                        canopy.materials?.Length!=2 || canopy.materials[0].leaf ||
                        !canopy.materials[1].leaf || !canopy.materials[1].both ||
                        canopy.materials[1].albedo!="N2-sprays.bytes" || canopy.materials[1].cutoff<=.001f)
                        throw new InvalidDataException("School tree layers");
                    Attach(child.transform,canopy,false);
                }
            }
            if (row)
            {
                var park = group.Find("Q16");
                if (park && group.Find("Q17"))
                {
                    var trees = JsonUtility.FromJson<ParkShape>(File.ReadAllText(Path.Combine(path,"Park-trees.json")));
                    if (trees.file!="Park-trees.bytes" || trees.materials?.Length!=4 ||
                        trees.materials[3].albedo!="63958ecbd7ba31f2900a0ac3.bytes" ||
                        trees.materials[3].normal!="012e92e343d33d9205a95b30.bytes" || trees.materials[3].leaf ||
                        trees.materials[0].normal!="N2-normal.bytes" || !trees.materials[2].leaf ||
                        !trees.materials[2].both || trees.materials[2].cutoff<=.001f ||
                        trees.materials[2].albedo!="N2-sprays.bytes")
                        throw new InvalidDataException("Park tree materials");
                    // Keep V (vegetation) independent of T (study). Never acquire a collider.
                    var layer = new GameObject("Park vegetation");
                    layer.transform.SetParent(park,false);
                    layer.transform.localPosition = Point(trees.origin);
                    vegetation.Add(layer);
                    var treesRenderer = Attach(layer.transform,trees,false);
                    additions.Add((treesRenderer.gameObject,"district"));
                    var entrance = JsonUtility.FromJson<ParkShape>(File.ReadAllText(Path.Combine(path,"Park-entrance.json")));
                    if (entrance.file!="Park-entrance.bytes" || entrance.materials?.Length!=5 ||
                        entrance.materials[3].name!="Street paint")
                        throw new InvalidDataException("Park entrance materials");
                    // The hardware is a dated visual study. V must leave it visible.
                    var hardware = Attach(park,entrance,false);
                    hardware.transform.localPosition = Point(entrance.origin);
                    AttachKerb(hardware.transform,entrance);
                    additions.Add((hardware.gameObject,"district"));
                }
                parcelLit=lit; parcelTri=tri; parcelMaterials=cache; parcelMeshes=meshes;
                ReplaceN2Visual(row);
                verge57=CreateVerge57(row);
                ReadParcels(group,row);
                var west=group.Find("Q23/q23_trees");
                if (!west || west.GetComponent<Collider>()) throw new InvalidDataException("Q23 tree part changed");
                replacements.Add(west,new HashSet<string>{"district"});
                vegetation.Add(west.gameObject);
                var pair=row.AddKirovaPair(FilePath("kirova-60.bytes"));
                var pairOnly=new GameObject("Kirova 60 • vegetation");
                pairOnly.transform.SetParent(row.transform,false);
                pair.SetParent(pairOnly.transform,true);
                vegetation.Add(pairOnly);
                additions.Add((pair.gameObject,"district"));
                original59=row.Lots[274846205];
                historical59=CreateHistorical59(index.historical);
                foreach (var item in index.selectors)
                {
                    var child=row.Lots[item.feature].Find(item.group+"/"+item.part);
                    if (!child || (child.GetComponent<Collider>()!=null)!=item.solid || child.GetComponent<MeshRenderer>().sharedMaterial.name!=item.material
                       || child.GetComponent<MeshFilter>().sharedMesh.GetIndexCount(0)!=3*item.triangles)
                        throw new InvalidDataException("Unexpected alternate part "+item.part);
                    removals.Add((child.gameObject,item.mode));
                }
            }
            foreach (var s in index.objects)
                if (row || s.owner=="V01" || s.owner=="T01" || s.mode=="strip" || (s.mode=="outline" && s.owner!="T02")) Model(s,group,vegetation,optional);
            if (SchoolLook.Active)
            {
                opposite = School41Opposite.Install(group,meshes);
                School41R04.Install(group);
                // The retained Q06 group and the two Q05 lots bypass the vegetation hierarchy.
                // Register the visual children once. Never hide their parent surfaces or colliders.
                foreach (var t in group.GetComponentsInChildren<Transform>(true))
                    if (t.name=="Corridor trees" || t.name=="Q16 canopy preview")
                        vegetation.Add(t.gameObject);
            }
            Debug.Log($"[Studies] {Count} objects, {SourceTriangles} triangles across all dates. {removals.Count} part selectors.");
        }

        bool Matches(string mode)
        {
            switch(mode)
            {
                case "masked": return Current!=2;
                case "school": return Current==0 || Current==5;
                case "prior": return Current!=0 && Current!=2 && Current!=5;
                case "strip": return Current==0 || Current==5 || Current==6;
                case "outline": return Current==6;
                case "district": return true;
                case "north": return Current!=6;
                case "northExtra": return Current==6;
                case "gate": return Current==2;
                case "parking": return Current==0 || Current==5;
                case "edge": return Current==5;
                case "june19": return Current==1;
                case "june24": return Current==3;
                case "truck": return Current==4;
                default: throw new InvalidDataException("Unrecognized observation "+mode);
            }
        }
        School41Opposite opposite;
        bool detailsVisible = true;
        static readonly int Court = Shader.PropertyToID("_SchoolCourt");
        void RefreshCourt()
        {
            Shader.SetGlobalFloat(Court, SchoolLook.Active && detailsVisible && Enabled &&
                (Current==0 || Current==5) ? 1 : 0);
        }
        internal void SetDetails(bool value)
        {
            if (detailsVisible==value) return;
            detailsVisible=value;
            RefreshCourt();
        }

        public void Select(bool enabled,int frame) => SelectFrame(enabled,frame,false);

        void SelectFrame(bool enabled,int frame,bool inspecting)
        {
            if ((uint)frame>=Labels.Length) throw new ArgumentOutOfRangeException(nameof(frame));
            HideParcel(restoreCorridor:false);
            Current=frame;
            Enabled=enabled;
            RefreshCourt();
            opposite?.Select(enabled,frame);
            SelectVerge(false);
            foreach (var pair in replacements)
            {
                bool visible=true;
                if (enabled)
                    foreach (var mode in pair.Value) if (Matches(mode)) visible=false;
                pair.Key.GetComponent<MeshRenderer>().enabled=visible;
                if (pair.Key.TryGetComponent<MeshCollider>(out var shell)) shell.enabled=visible;
            }
            foreach (var (obj,mode) in removals) obj.SetActive(!enabled || !Matches(mode));
            if (original59)
            {
                bool old=enabled && Current==1;
                historical59.gameObject.SetActive(old);
                original59.gameObject.SetActive(!old);
            }
            foreach (var (obj,mode) in additions)
                obj.SetActive(enabled && (Matches(mode) || (SchoolLook.Active && Current==2 &&
                    mode=="parking" && obj.name=="parking-clear")));
            if(SchoolLook.Active){
                // A property inspection owns its visible replacements and solid supports.
                CorridorLots(enabled && Current==0 && !inspecting);
                foreach(var pair in replacements){
                    if(pair.Key.name!="q01_optional")continue;
                    var fittings=pair.Key.Find("School car fittings");
                    if(fittings)fittings.gameObject.SetActive(pair.Key.GetComponent<MeshRenderer>().enabled);
                }
                foreach(var (obj,mode) in additions){
                    if(mode!="school" || obj.name!="plants-strip")continue;
                    var root=obj.transform.parent;
                    var grove=root.Find("School grove");
                    if(!grove)continue;
                    bool show=enabled && Current==0;
                    // Preserve the dated colliders, switch only the renderer of overlapping crowns.
                    grove.gameObject.SetActive(!enabled || show);
                    foreach(var renderer in obj.GetComponentsInChildren<MeshRenderer>(true))renderer.forceRenderingOff=show;
                    if(show)root.GetComponent<MeshRenderer>().enabled=true;
                }
                foreach(var (obj,mode) in additions)
                    if(mode=="gate" && obj.name=="plants-gate") SchoolGrove.SelectGate(obj,enabled && Current==2);
            }
            Physics.SyncTransforms();
        }
    }
}

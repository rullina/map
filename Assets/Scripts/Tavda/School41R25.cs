using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // School41 private preview. A date-neutral detail of the existing Q16 grass.
    internal sealed class School41R25 : MonoBehaviour
    {
        const string Label = "School41 R25 crossing lawn";
        const int Batches = 7;
        static readonly string[] Surfaces = { "gravel_road", "paving_asphalt", "road_shoulder",
            "sidewalk_grey", "stadium_grass", "terrain_grass", "unpaved_estimate" };
        MeshRenderer ground;
        Transform vegetation;
        MeshRenderer[] patches;
        Shader shader;
        Material shared;
        bool visible;

        static uint Mix(uint h, uint x) => unchecked((h ^ x) * 16777619u);
        static uint Bits(float f) => unchecked((uint)BitConverter.SingleToInt32Bits(f));
        static int Word(byte[] b, int i) => b[i] | (b[i+1] << 8);

        // Pin every ground submesh, including roads and footways. The offline bake
        // additionally pins the older verge, loaded boundary and walk replay.
        static bool Compatible(Mesh src, string[] keys, Vector3[] v, out int[] grass)
        {
            grass = null;
            uint h = 2166136261u;
            for (int k = 0; k < keys.Length; ++k)
            {
                if (keys[k] != Surfaces[k]) return false;
                int[] ids = src.GetTriangles(k);
                if (keys[k] == "terrain_grass") grass = ids;
                foreach (int i in ids)
                {
                    var a = v[i];
                    h = Mix(Mix(Mix(Mix(h, (uint)i), Bits(a.x)), Bits(a.y)), Bits(a.z));
                }
            }
            return h == 0x22df1291u && grass != null;
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q16_ground" || keys == null || keys.Length != Surfaces.Length ||
                owned == null || part.transform.Find(Label) ||
                part.transform.position != new Vector3(-619,24,-656) ||
                part.transform.lossyScale != Vector3.one || part.transform.rotation != Quaternion.identity) return;
            var ground = part.GetComponent<MeshRenderer>();
            var src = part.GetComponent<MeshFilter>()?.sharedMesh;
            if (!ground || !src || !src.isReadable || src.vertexCount != 8520 || src.subMeshCount != keys.Length) return;
            Vector3[] v = src.vertices;
            if (!Compatible(src, keys, v, out var grass)) return;
            var asset = Resources.Load<TextAsset>("School41R25");
            var shader = Resources.Load<Shader>("SchoolVerge");
            if (!asset || !shader || !shader.isSupported) return;
            byte[] data = asset.bytes;
            uint h = 2166136261u;
            foreach (byte b in data) h = Mix(h,b);
            if (data.Length != 22048 || h != 0x26995e86u) return;

            int start = owned.Count;
            var root = new GameObject(Label) { layer = part.layer };
            try
            {
                root.SetActive(false);
                root.transform.SetParent(part.transform,false);
                var host = root.AddComponent<School41R25>();
                host.ground = ground;
                host.shader = shader;
                host.patches = new MeshRenderer[Batches];
                // The district always builds Q01 first. V controls its vegetation object.
                var tile = part.transform.parent;
                if (tile && tile.parent) host.vegetation = tile.parent.Find("Q01/q01_vegetation");

                var writer = new Lawn();
                int i = 0;
                for (int bin = 0; bin < Batches; ++bin)
                {
                    // Little-endian face, two barycentric weights, type/vigour, patch ID.
                    while (i < data.Length && data[i+7] == bin)
                    {
                        int k = Word(data,i)*3;
                        Vector3 a = v[grass[k]], ab = v[grass[k+1]]-a, ac = v[grass[k+2]]-a;
                        int u = Word(data,i+2), w = Word(data,i+4);
                        var p = a + ab*(u/65535f) + ac*(w/65535f);
                        uint seed = Mix(Mix((uint)k,(uint)u),(uint)w);
                        writer.Draw(p, ab, ac, data[i+6], seed);
                        i += 8;
                    }
                    var mesh = writer.Finish(owned);
                    var patch = new GameObject("Lawn " + bin) { layer = part.layer };
                    patch.transform.SetParent(root.transform,false);
                    patch.AddComponent<MeshFilter>().sharedMesh = mesh;
                    var r = host.patches[bin] = patch.AddComponent<MeshRenderer>();
                    r.enabled = false;
                    r.shadowCastingMode = ShadowCastingMode.Off;
                    r.receiveShadows = true;
                    r.lightProbeUsage = LightProbeUsage.Off;
                    r.reflectionProbeUsage = ReflectionProbeUsage.Off;
                    r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                    var lod = patch.AddComponent<LODGroup>();
                    lod.SetLODs(new[] { new LOD(.050f,new Renderer[] { r }) });
                    lod.localReferencePoint = mesh.bounds.center;
                    lod.size = 1.65f;
                }
                root.SetActive(true);
            }
            catch (Exception e)
            {
                root.SetActive(false);
                Release(root);
                while (owned.Count > start)
                {
                    Release(owned[owned.Count-1]);
                    owned.RemoveAt(owned.Count-1);
                }
                Debug.LogWarning("[R25] Skipped crossing lawn. " + e.Message,part);
            }
        }

        // Allocate only when the inactive district actually becomes visible.
        void OnEnable()
        {
            if (!shader || patches == null) return;
            if (!shared)
            {
                shared = new Material(shader) { name = Label };
                foreach (var patch in patches) patch.sharedMaterial = shared;
            }
            LateUpdate();
        }

        void LateUpdate()
        {
            if (!shared) return;
            bool show = ground && ground.enabled && (!vegetation || vegetation.gameObject.activeSelf);
            if (visible == show) return;
            visible = show;
            foreach (var patch in patches) patch.enabled = show;
        }

        static void Release(UnityEngine.Object o)
        {
            if (Application.isPlaying) Destroy(o);
            else DestroyImmediate(o);
        }

        void OnDestroy()
        {
            if (shared) Release(shared);
        }

        sealed class Lawn
        {
            readonly List<Vector3> pos = new List<Vector3>(16000);
            readonly List<Vector3> growth = new List<Vector3>(16000);
            readonly List<Color32> tint = new List<Color32>(16000);
            readonly List<int> indices = new List<int>(30000);
            Vector3 anchor;
            float dx, dz;
            uint state;

            float Unit()
            {
                state ^= state << 13;
                state ^= state >> 17;
                state ^= state << 5;
                return (state >> 8) * (1f/16777216f);
            }

            static Vector3 Axis(float angle) => new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle));
            static Vector3 Across(Vector3 d) => new Vector3(-d.z,0,d.x);
            static Color32 Rgb(byte r, byte g, byte b) => new Color32(r,g,b,255);

            // Height follows the source face. UV0 is the full offset from a buried
            // hinge, so SchoolVerge can retract each piece cleanly over 15–28 m.
            void Vertex(Vector3 shift, float height, Color32 color)
            {
                shift.y = dx*shift.x + dz*shift.z + height + .004f;
                pos.Add(anchor + shift);
                growth.Add(shift);
                tint.Add(color);
            }

            void Tri(int i, int j, int k)
            {
                indices.Add(i); indices.Add(j); indices.Add(k);
            }

            void Blade(Vector3 d, float rise, float reach, float width, Color32 color, bool bent)
            {
                int n = pos.Count;
                var s = Across(d);
                var basePt = d*(Unit()*.021f) + s*((Unit()-.5f)*.023f);
                var mid = basePt + d*(reach*(.32f+.17f*Unit()));
                var tip = basePt + d*reach + s*((Unit()-.5f)*.021f);
                var foot = s*(width*.78f);
                var shoulder = s*(width*(bent ? .66f : .83f));
                float bend = rise*(bent ? .91f : .70f);
                var shadow = Color32.Lerp(color,Rgb(48,56,28),.57f);
                var light = Color32.Lerp(color,Rgb(196,181,108),.21f);
                Vertex(basePt-foot,-.0038f,shadow);
                Vertex(basePt+foot,-.0038f,shadow);
                Vertex(mid-shoulder,bend,color);
                Vertex(mid+shoulder,bend,Color32.Lerp(color,light,.43f));
                Vertex(tip,bent ? rise*.46f : rise,light);
                Tri(n,n+1,n+2); Tri(n+2,n+1,n+3); Tri(n+2,n+3,n+4);
            }

            void Tuft(float strength)
            {
                float angle = Unit()*6.2831853f;
                float length = (.027f+.059f*strength)*(.85f+.30f*Unit());
                var green = Color32.Lerp(Rgb(70,89,38),Rgb(130,142,67),.42f*strength+.54f*Unit());
                int count = 4+(int)(Unit()*4);
                for (int i = 0; i < count; ++i)
                {
                    angle += 2.03f+.78f*Unit();
                    bool bent = Unit() < .24f;
                    var color = Unit() < .12f ? Rgb(149,137,72) : green;
                    Blade(Axis(angle),length*(.66f+.43f*Unit()),.018f+.054f*Unit(),
                          .0042f+.0046f*Unit(),color,bent);
                }
            }

            // One asymmetric curled leaf. The low centre touches the slope, the
            // margins curl in opposite amounts and a tapered petiole trails behind.
            void Litter(float dry)
            {
                var d = Axis(Unit()*6.2831853f);
                var s = Across(d);
                float len = .024f+.031f*Unit(), width = len*(.30f+.24f*Unit());
                float roll = .004f+.010f*Unit();
                var body = Color32.Lerp(Rgb(102,104,46),Rgb(179,126,54),dry);
                if (Unit()<.22f) body = Color32.Lerp(body,Rgb(108,68,39),.66f);
                var lip = Color32.Lerp(body,Rgb(207,176,93),.46f);
                var dark = Color32.Lerp(body,Rgb(72,54,29),.48f);
                int n = pos.Count;
                Vertex(new Vector3(0,0,0),-.00045f,dark);
                Vertex(d*(-.76f*len),.0021f,body);
                Vertex(d*(-.46f*len)+s*(.78f*width),roll*.74f,body);
                Vertex(d*(.04f*len)+s*width,roll,lip);
                Vertex(d*(.53f*len)+s*(width*(.30f+.41f*Unit())),.0045f,body);
                Vertex(d*len-s*(.21f*width),.004f+.013f*Unit(),lip);
                Vertex(d*(.24f*len)-s*(.7f*width),.0031f,dark);
                Vertex(d*(-.15f*len)-s*(1.07f*width),.0072f,body);
                Vertex(d*(-.56f*len)-s*(.58f*width),.0044f,body);
                for (int i=1; i<=8; ++i) Tri(n,n+i,n+(i%8)+1);
                Vertex(d*(-1.23f*len)+s*.003f,.0008f,dark);
                Vertex(d*(-.76f*len)-s*.0023f,.0021f,dark);
                Tri(n+1,n+10,n+9);
            }

            // A broken mat of dry fibres with raked-down blades. The ragged rim
            // sinks through the surface in places, exposing the original texture.
            void Thatch(float pressure)
            {
                int n = pos.Count;
                float heading = .297f + (Unit()-.5f)*1.04f;
                if (Unit()<.31f) heading += 1.57f;
                var d = Axis(heading);
                var s = Across(d);
                var straw = Color32.Lerp(Rgb(99,117,58),Rgb(153,128,76),pressure);
                var soil = Color32.Lerp(straw,Rgb(105,82,50),.63f);
                float a = .037f+.048f*Unit(), b = .013f+.028f*Unit();
                Vertex(new Vector3(0,0,0),.0022f+.0014f*Unit(),soil);
                for (int i=0; i<9; ++i)
                {
                    float angle = (i+.32f*Unit())*(-6.2831853f/9f);
                    float r = .51f+.49f*Unit();
                    var edge = d*(a*r*Mathf.Cos(angle))+s*(b*r*Mathf.Sin(angle));
                    Vertex(edge, i%3==0 ? -.0011f : .0009f+.0018f*Unit(),
                           Color32.Lerp(soil,straw,Unit()));
                    Tri(n,n+1+i,n+1+(i+1)%9);
                }
                for (int j=0; j<3; ++j)
                    Blade(Axis(heading+(Unit()-.5f)*1.41f+(j==2 ? 3.14f : 0f)),
                          .009f+.017f*(1f-pressure)+.007f*Unit(),.035f+.037f*Unit(),
                          .0034f+.0031f*Unit(),straw,true);
            }

            internal void Draw(Vector3 p, Vector3 ab, Vector3 ac, byte code, uint seed)
            {
                anchor = p - Vector3.up*.004f;
                float det = ab.x*ac.z-ab.z*ac.x;
                dx = (ab.y*ac.z-ab.z*ac.y)/det;
                dz = (ab.x*ac.y-ab.y*ac.x)/det;
                state = seed | 1u;
                float strength = (code & 63)/63f;
                switch (code >> 6)
                {
                    case 0: Tuft(strength); break;
                    case 1: Litter(strength); break;
                    case 2: Thatch(strength); break;
                }
            }

            internal Mesh Finish(List<Mesh> owned)
            {
                var mesh = new Mesh { name = Label };
                owned.Add(mesh);
                mesh.SetVertices(pos);
                mesh.SetColors(tint);
                mesh.SetUVs(0,growth);
                mesh.SetTriangles(indices,0,true);
                mesh.UploadMeshData(true);
                pos.Clear(); tint.Clear(); growth.Clear(); indices.Clear();
                return mesh;
            }
        }
    }
}

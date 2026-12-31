using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Visual study of the two existing Q01 beds. Run after SchoolFlowers and SchoolCars.
    internal static class School41R17
    {
        const string Label = "School41 R17 bed margins";
        static readonly Vector3 Up = Vector3.up;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || keys == null || owned == null) return;
            bool parking = part.name == "parking-clear";
            if (!parking && part.name != "q01_optional") return;
            Transform root = parking ? part.transform.parent : part.transform;
            if (!root || root.name != "q01_optional" ||
                (part.transform.position - new Vector3(-1219,35,-356)).sqrMagnitude > 1e-6f) return;
            // Both dated render meshes carry the same bed faces. The plants and
            // their single bed group stay under the B toggle across date switches.
            if (parking && !root.Find(Label)) return;
            int soil = parking ? 5 : 15, rim = soil+1;
            if (keys.Length != soil+3 || keys[soil] != "mulch" || keys[rim] != "planter") return;
            var filter = part.GetComponent<MeshFilter>();
            var src = filter ? filter.sharedMesh : null;
            if (!src || !src.isReadable || src.subMeshCount != keys.Length ||
                src.GetIndexCount(soil) != 60 || src.GetIndexCount(rim) != 300) return;
            var p = src.vertices;
            var earth = src.GetTriangles(soil);
            var stone = src.GetTriangles(rim);
            if (!SameBeds(p, earth, stone)) return;

            if (!parking)
            {
                if (root.Find(Label)) return;
                var flowers = root.Find("Entrance flowers");
                var petals = flowers ? flowers.GetComponent<MeshRenderer>() : null;
                var renderer = part.GetComponent<MeshRenderer>();
                if (!petals || !petals.sharedMaterial || !renderer) return;
                var mats = renderer.sharedMaterials;
                if (mats.Length != keys.Length || !mats[soil] || !mats[rim]) return;

                var fine = new Batch();
                for (int bed=0; bed<2; ++bed) new Bed(fine, p, earth, stone, bed).Build();
                var far = new Batch();
                far.Copy(0, p, stone);
                far.Copy(1, p, earth);
                var group = Child(root, Label).AddComponent<LODGroup>();
                var nearRenderer = fine.Attach(group.transform, "Worn rim and leaf fall", owned,
                                               mats[rim], mats[soil], petals.sharedMaterial);
                var farRenderer = far.Attach(group.transform, "Original bed surfaces", owned,
                                              mats[rim], mats[soil]);
                group.SetLODs(new[] {
                    new LOD(.46f, new Renderer[] { nearRenderer }),
                    new LOD(0, new Renderer[] { farRenderer })
                });
                group.RecalculateBounds();
            }
            // Only render indices, after the independent physical mesh was built.
            src.SetTriangles(Array.Empty<int>(), soil, false);
            src.SetTriangles(Array.Empty<int>(), rim, false);
        }

        static bool SameBeds(Vector3[] p, int[] earth, int[] stone)
        {
            // Fingerprint indexed positions, invariant to the parking vertex remap.
            uint tag = 2166136261u;
            void Add(float f) => tag = unchecked((tag ^ (uint)BitConverter.SingleToInt32Bits(f)) * 16777619u);
            void Read(int[] ids)
            {
                foreach (int i in ids) { Add(p[i].x); Add(p[i].y); Add(p[i].z); }
            }
            Read(earth);
            Read(stone);
            return tag == 0xd4147d94u;
        }

        static GameObject Child(Transform parent, string name)
        {
            var go = new GameObject(name) { isStatic = true, layer = parent.gameObject.layer };
            go.transform.SetParent(parent, false);
            return go;
        }

        sealed class Batch
        {
            readonly List<Vector3> points = new List<Vector3>();
            readonly List<Color> tint = new List<Color>();
            readonly List<Vector2> uv = new List<Vector2>();
            readonly List<int>[] tris = { new List<int>(), new List<int>(), new List<int>() };

            public int Point(Vector3 p, Color c, float s=.875f, float t=.75f)
            {
                c.a = 1;
                int index = points.Count;
                points.Add(p);
                tint.Add(c);
                uv.Add(new Vector2(s,t));
                return index;
            }

            public void Tri(int slot, int a, int b, int c)
            {
                var list = tris[slot];
                list.Add(a); list.Add(b); list.Add(c);
            }

            public void Face(int slot, Vector3 a, Vector3 b, Vector3 c)
            {
                // Hard edges also keep the SchoolSurface projection axis constant on each face.
                Tri(slot, Point(a,Color.white), Point(b,Color.white), Point(c,Color.white));
            }

            public void Copy(int slot, Vector3[] p, int[] ids)
            {
                for (int i=0; i<ids.Length; i+=3) Face(slot,p[ids[i]],p[ids[i+1]],p[ids[i+2]]);
            }

            public Renderer Attach(Transform root, string name, List<Mesh> owned, params Material[] mats)
            {
                var mesh = new Mesh { name = name };
                owned.Add(mesh);
                mesh.SetVertices(points);
                mesh.SetColors(tint);
                mesh.SetUVs(0,uv);
                mesh.subMeshCount = mats.Length;
                for (int i=0; i<mats.Length; ++i) mesh.SetTriangles(tris[i],i,false);
                mesh.RecalculateNormals();
                mesh.RecalculateBounds();
                mesh.UploadMeshData(true);
                var go = Child(root,name);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                var mr = go.AddComponent<MeshRenderer>();
                mr.sharedMaterials = mats;
                return mr;
            }
        }

        sealed class Bed
        {
            readonly Batch mesh;
            System.Random rng;
            readonly int bed;
            readonly Vector3 center, u, v, bottom;
            readonly Vector3[,] corner = new Vector3[4,9];
            readonly List<Vector3> occupied = new List<Vector3>();

            public Bed(Batch mesh, Vector3[] p, int[] earth, int[] stone, int bed)
            {
                this.mesh = mesh;
                this.bed = bed;
                rng = new System.Random(41017+bed*911);
                for (int i=0; i<4; ++i)
                {
                    // Trace the actual Q01M cross-section, including mitred corners.
                    for (int k=0; k<6; ++k) corner[i,k] = p[stone[(50*bed+2+8*k+2*i)*3]];
                    corner[i,6] = p[earth[(10*bed+2*i)*3]];
                    corner[i,8] = p[earth[(10*bed+2*((i+3)%4))*3+2]];
                    corner[i,7] = Vector3.Lerp(corner[i,6],corner[i,8],.41f);
                }
                center = (corner[0,8]+corner[2,8])*.5f;
                bottom = (corner[0,0]+corner[2,0])*.5f;
                u = (corner[2,8]-corner[1,8]).normalized;
                v = (corner[0,8]-corner[1,8]).normalized;
            }

            float Range(float min, float max) => min + (max-min)*(float)rng.NextDouble();

            public void Build()
            {
                // Signed stations on the four existing sides. Negative = inner arris.
                if (bed == 0)
                {
                    Edge(0, .13f, -.38f, .55f, -.713f, .857f, -.908f);
                    Edge(1, -.18f, .48f, -.792f, .906f);
                    Edge(2, -.054f, .28f, -.52f, .738f, -.821f);
                    Edge(3, .24f, -.61f);
                }
                else
                {
                    Edge(0, -.16f, .32f, -.553f, .89f);
                    Edge(1, .092f, -.33f, .568f, .815f);
                    Edge(2, .087f, -.207f, .431f, .647f, -.86f);
                    Edge(3, -.22f, .42f, -.813f);
                }
                // Keep the litter fixed when a chip is adjusted.
                rng = new System.Random(17041+bed*911);
                Fall();
            }

            void Edge(int side, params float[] chips)
            {
                int next = (side+1)%4;
                Vector3 inward = side==0 ? u : side==1 ? v : side==2 ? -u : -v;
                float length = (corner[side,4]-corner[next,4]).magnitude;
                var a = new Vector3[9];
                var b = new Vector3[9];
                for (int j=0; j<9; ++j) a[j]=corner[side,j];
                float last = 0;
                void Step(float t, float nick)
                {
                    for (int j=0; j<9; ++j)
                        b[j] = t==1 ? corner[next,j] : Vector3.Lerp(corner[side,j],corner[next,j],t);
                    if (t<1)
                    {
                        float inner = Mathf.Max(-nick,0), outer = Mathf.Max(nick,0);
                        float wear = Range(.00015f,.0014f);
                        b[2] += inward*(.008f*outer) - Up*(.015f*outer);
                        b[3] += inward*(.017f*outer+wear) - Up*(.005f*outer+wear);
                        b[4] -= inward*(.018f*inner+wear) + Up*(.006f*inner+wear*.7f);
                        b[5] -= inward*(.010f*inner) + Up*(.013f*inner);
                        // Dry earth banks against the inside wall, with occasional exposed troughs.
                        // The flat planting plane and the stem roots stay at their original height.
                        float s = t*length + side*1.91f + bed*4.63f;
                        float lap = Mathf.Clamp01(.48f+.34f*Mathf.Sin(8.3f*s)+.21f*Mathf.Sin(21*s)+Range(-.13f,.13f));
                        b[6] += Up*(.002f+.026f*lap);
                        b[7] = Vector3.Lerp(b[6],b[8],Range(.26f,.64f));
                        b[7].y = center.y + lap*.014f - .005f + Range(-.0015f,.002f);
                    }
                    mesh.Face(0,a[0],bottom,b[0]);
                    for (int j=0; j<8; ++j)
                    {
                        int slot = j<6 ? 0 : 1;
                        mesh.Face(slot,a[j],b[j],b[j+1]);
                        mesh.Face(slot,a[j],b[j+1],a[j+1]);
                    }
                    mesh.Face(1,a[8],b[8],center);
                    (a,b) = (b,a);
                    last = t;
                }
                void Span(float end)
                {
                    while ((end-last)*length>.155f) Step(last+Range(.077f,.128f)/length,0);
                    Step(end,0);
                }
                foreach (float chip in chips)
                {
                    float t = Mathf.Abs(chip), w = Range(.023f,.05f)/length;
                    float depth = Mathf.Sign(chip)*Range(.52f,1);
                    Span(t-w);
                    Step(t-w*.56f,depth*Range(.34f,.78f));
                    Step(t-w*.13f,depth);
                    Step(t+w*.44f,depth*Range(.41f,.92f));
                    Step(t+w,0);
                }
                Span(1);
            }

            static Color Tone(byte r, byte g, byte b) => ((Color)new Color32(r,g,b,255)).linear;

            void Fall()
            {
                // Illustrative early autumn litter in the open gaps of each bed.
                // Axes are from the soil itself. No additional planting anchors.
                if (bed==0)
                {
                    Leaf(-.291f,-1.428f, .56f,.073f,0);
                    Leaf(-.879f,-1.881f, 2.94f,.049f,1);
                    Leaf(-.892f,-.867f,-1.2f,.057f,2);
                    Leaf(-.252f,-.433f, 1.8f,.042f,3);
                    Leaf( .307f,-1.946f, 2.1f,.046f,1);
                    Leaf( .744f,-.828f,-.2f,.059f,0);
                    Leaf( .850f,-.78f,  .45f,.038f,3);
                    Leaf(-.901f, .825f, 3.1f,.052f,1);
                    Leaf(-.364f,1.421f, 1.1f,.063f,2);
                    Leaf( .164f, .35f, -2.4f,.047f,3);
                    Leaf( .775f,2.011f,-.78f,.059f,0);
                    Gravel(-.366f,-1.281f);
                    Gravel(-.889f,-1.482f);
                    Gravel(-.253f,-1.761f);
                }
                else
                {
                    Leaf( .893f,-1.409f, .31f,.041f,3);
                    Leaf( .774f,-2.005f, 2.6f,.061f,1);
                    Leaf( .351f,-1.422f,-.7f,.068f,0);
                    Leaf( .284f,-1.481f, .94f,.034f,2);
                    Leaf(-.277f,-1.834f, 2.2f,.047f,1);
                    Leaf(-.917f,-.227f, 1.9f,.056f,2);
                    Leaf(-.396f, .291f, 2.8f,.073f,0);
                    Leaf( .197f, .786f,-1.8f,.046f,3);
                    Leaf( .351f,1.329f, .32f,.056f,0);
                    Leaf( .878f,1.535f, .97f,.047f,2);
                    Leaf(-.316f,1.982f,-2.2f,.054f,1);
                    Leaf(-.636f,2.039f, 1.4f,.037f,3);
                }
                for (int i=0; i<34; ++i) Gravel(Range(-.91f,.91f),Range(-2.08f,2.08f));
            }

            void Leaf(float x, float z, float yaw, float length, int tone)
            {
                occupied.Add(new Vector3(x,z,length*.78f));
                Color baseColor = tone==0 ? Tone(172,117,43) : tone==1 ? Tone(132,79,41) :
                                  tone==2 ? Tone(129,122,54) : Tone(114,83,48);
                Vector3 dir = u*Mathf.Cos(yaw) + v*Mathf.Sin(yaw);
                Vector3 side = Vector3.Cross(dir,Up);
                Vector3 start = center + u*x + v*z - dir*(.5f*length);
                float width = length*Range(.21f,.33f), bend = Range(-.15f,.15f);
                float curl = Range(.057f,.148f), roll = Range(-.10f,.10f);
                int previous = -1, first = -1;
                for (int i=0; i<=8; ++i)
                {
                    float t = i*.125f;
                    float profile = Mathf.Sin(Mathf.PI*Mathf.Pow(t,.81f));
                    float half = i==0 ? .00083f : width*(.016f+profile*(i%2==0 ? .91f : 1.02f));
                    float q = t<.375f ? (.375f-t)/.375f : (t-.375f)/.625f;
                    float lift = i==3 ? -.00016f : .00039f+length*q*q*(i<3 ? .041f : curl);
                    var shaft = start + dir*(length*t) + side*(length*bend*t*t) + Up*lift;
                    int row = -1;
                    for (int j=-2; j<=2; ++j)
                    {
                        float s = j*.5f;
                        float fold = half*(s*s*(.29f+.08f*Mathf.Sin(t*9)) + s*roll);
                        var pt = shaft + side*(s*half*Range(.9f,1.075f)) + Up*fold;
                        Color c = baseColor*((.76f+.26f*t)*(j==0 ? 1.22f : Range(.71f,1.02f)));
                        int index = mesh.Point(pt,c,.25f+.232f*s,.019f+.96f*t);
                        if (j==-2) row = index;
                        if (previous>=0 && j>-2)
                        {
                            int k = previous+j+1;
                            mesh.Tri(2,k,k+1,index-1);
                            mesh.Tri(2,k+1,index,index-1);
                        }
                    }
                    if (i==0) first=row;
                    previous = row;
                }
                // Slender stem bends down into the soil. Its end and the blade touch the ground.
                Vector3 tip = start - dir*(length*.21f) + side*(length*.038f) - Up*.0006f;
                Color vein = baseColor*.84f;
                int n = mesh.Point(tip-side*.00044f,vein);
                mesh.Point(tip+side*.00044f,vein);
                mesh.Tri(2,n,n+1,first+2);
                for (int i=0; i<4; ++i) mesh.Tri(2,i<2 ? n : n+1,first+i+1,first+i);
            }

            void Gravel(float x, float z)
            {
                int count = rng.Next(1,5);
                for (int i=0; i<count; ++i)
                {
                    float dx = x + (i==0 ? 0 : Range(-.057f,.057f));
                    float dz = z + (i==0 ? 0 : Range(-.057f,.057f));
                    if (Mathf.Abs(dx)>.93f || Mathf.Abs(dz)>2.10f) continue;
                    float a = dx-.6f*Mathf.Round(dx/.6f), b = dz-.57f*Mathf.Round(dz/.57f);
                    if (a*a+b*b<.0484f) continue;
                    float radius = i==0 ? Range(.007f,.014f) : Range(.0035f,.008f);
                    bool near = false;
                    foreach (var p in occupied)
                    {
                        float gap = p.z+radius+.003f;
                        if ((dx-p.x)*(dx-p.x)+(dz-p.y)*(dz-p.y)<gap*gap) { near=true; break; }
                    }
                    if (near) continue;
                    occupied.Add(new Vector3(dx,dz,radius));
                    Pebble(center + u*dx + v*dz,radius);
                }
            }

            void Pebble(Vector3 at, float radius)
            {
                int sides = rng.Next(5,8);
                float h = radius*Range(.33f,.78f), angle = Range(0,6.2832f);
                float ratio = Range(.59f,.94f);
                var c = Color.Lerp(Tone(91,73,60),Tone(170,154,126),Range(0,1));
                var axis = u*Mathf.Cos(angle)+v*Mathf.Sin(angle);
                var across = Vector3.Cross(Up,axis);
                int top = mesh.Point(at+Up*h+axis*(.12f*radius),c);
                for (int i=0; i<sides; ++i)
                {
                    float t = (i+Range(-.13f,.13f))*6.2831853f/sides;
                    var spoke = (axis*Mathf.Cos(t) + across*(Mathf.Sin(t)*ratio))*radius*Range(.81f,1);
                    mesh.Point(at+spoke-Up*(radius*.24f),c*.37f);
                    mesh.Point(at+spoke*Range(.59f,.92f)+Up*(h*Range(.39f,.79f)),c*Range(.64f,.99f));
                }
                for (int i=0; i<sides; ++i)
                {
                    int a = top+1+i*2, b = top+1+((i+1)%sides)*2;
                    mesh.Tri(2,a,b,b+1);
                    mesh.Tri(2,a,b+1,a+1);
                    mesh.Tri(2,a+1,b+1,top);
                }
            }
        }
    }
}

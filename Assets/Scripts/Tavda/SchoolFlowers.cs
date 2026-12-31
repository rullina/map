using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // School36 streetscape, illustrative two-bed study. Only replace the four
    // visual-only submeshes on a render copy. Preserve the original collision input.
    public sealed class SchoolFlowers : MonoBehaviour
    {
        const string Label = "Entrance flowers";
        const string Geometry = "89CECF7BC9F6C93457BDE8A00956333D44B644944D7CEE7776DB0844CCB3EC80";
        MeshFilter source;
        Mesh original, retained, plants;
        Material material;
        Texture2D texture;

        public static void Install(GameObject part)
        {
            if (!part || part.name != "q01_optional") throw new ArgumentException("Expected Q01 optional details");
            if (part.transform.Find(Label)) return;
            var go = new GameObject(Label) { layer = part.layer, isStatic = true };
            var owner = go.AddComponent<SchoolFlowers>();
            try
            {
                go.transform.SetParent(part.transform, false);
                owner.Load(part);
            }
            catch
            {
                go.SetActive(false);
                owner.Release();
                Discard(go);
                throw;
            }
        }

        void Load(GameObject part)
        {
            source = part.GetComponent<MeshFilter>();
            original = source.sharedMesh;
            var mats = part.GetComponent<MeshRenderer>().sharedMaterials;
            if (!original || !original.isReadable || original.vertexCount != 21829 ||
                original.subMeshCount != 18 || mats.Length != 18 ||
                (part.transform.position - new Vector3(-1219,35,-356)).sqrMagnitude > .000001f)
                throw new InvalidDataException("Unexpected flower bed layout");
            string[] names = {"Q01_bloom_cream","Q01_bloom_gold","Q01_bloom_red","Q01_bush_green"};
            int[] sizes = {672,896,784,1008};
            for (int i=0; i<4; ++i)
                if (!mats[i] || mats[i].name != names[i] || original.GetIndexCount(i) != 3*sizes[i])
                    throw new InvalidDataException("Flower material range " + i);

            var points = original.vertices;
            var green = original.GetTriangles(3);
            var soil = original.GetTriangles(15);
            using (var stream = new MemoryStream(360000))
            using (var w = new BinaryWriter(stream))
            using (var hash = SHA256.Create())
            {
                foreach (var p in points) { w.Write(p.x); w.Write(p.y); w.Write(p.z); }
                for (int i=0; i<18; ++i)
                {
                    var indices = original.GetTriangles(i);
                    w.Write(indices.Length);
                    foreach (int j in indices) w.Write(j);
                }
                w.Flush();
                stream.Position=0;
                if (BitConverter.ToString(hash.ComputeHash(stream)).Replace("-","") != Geometry)
                    throw new InvalidDataException("Recheck Q01 flower anchors");
            }

            var shader = Resources.Load<Shader>("SchoolFoliage");
            if (!shader || !shader.isSupported) throw new InvalidDataException("SchoolFoliage unavailable");
            var garden = new Garden();
            garden.Build(points,green,soil);
            plants = new Mesh { name = Label, indexFormat = IndexFormat.UInt32 };
            plants.SetVertices(garden.p);
            plants.SetColors(garden.tint);
            plants.SetUVs(0,garden.uv);
            plants.SetTriangles(garden.faces,0,true);
            plants.RecalculateNormals();
            plants.UploadMeshData(true);
            texture = new Texture2D(256,256,TextureFormat.RGBA32,true,false) {
                name = "Petal grain and leaf veins", wrapMode = TextureWrapMode.Clamp,
                filterMode = FilterMode.Trilinear, anisoLevel = 4
            };
            texture.SetPixels32(Veins());
            texture.Apply(true,true);
            material = new Material(shader) {name = "Entrance bedding plants"};
            material.SetTexture("_BaseMap",texture);
            material.SetVector("_Tint",Vector4.one);
            material.SetFloat("_Cutoff",.1f);
            gameObject.AddComponent<MeshFilter>().sharedMesh = plants;
            gameObject.AddComponent<MeshRenderer>().sharedMaterial = material;

            retained = Instantiate(original);
            retained.name = original.name + " (retained details)";
            for (int i=0;i<4;++i) retained.SetTriangles(Array.Empty<int>(),i,false);
            source.sharedMesh = retained;
            Debug.Log($"[School40] Flowers 42 clumps, 84 heads, {garden.faces.Count/3} triangles");
        }

        static Color32[] Veins()
        {
            // Left half: curved secondary veins and pale midrib. Right: radial petal fibres.
            var a = new Color32[256*256];
            var rng = new System.Random(1941);
            for (int y=0; y<256; ++y)
            for (int x=0; x<256; ++x)
            {
                float t=(y+.5f)/256, r=((x%128)+.5f)/64-1, w=Mathf.Abs(r);
                float b;
                if (x<128)
                {
                    float bend=t*7.35f-w*(.66f+.4f*t)-r*.135f;
                    float vein=Mathf.Abs(bend-Mathf.Round(bend));
                    b=232+10*w+23*Mathf.Exp(-vein*26)-6*Mathf.Sin(6.2832f*bend);
                    if (w<.03f*(1.2f-t)+.01f) b=255;
                }
                else b=244+4*Mathf.Sin(27*r+1.4f*t)+4*Mathf.Sin(61*r-2*t)+3*w;
                byte tone=(byte)Mathf.Clamp(b+rng.Next(-4,5),0,255);
                a[y*256+x]=new Color32(tone,tone,tone,255);
            }
            return a;
        }

        static void Discard(UnityEngine.Object o)
        {
            if (!o) return;
            if (Application.isPlaying) Destroy(o);
            else DestroyImmediate(o);
        }
        void Release()
        {
            if (source && retained && source.sharedMesh == retained) source.sharedMesh=original;
            Discard(retained); Discard(plants); Discard(texture); Discard(material);
            retained=null; plants=null; texture=null; material=null;
        }
        void OnDestroy() => Release();

        sealed class Garden
        {
            public readonly List<Vector3> p = new List<Vector3>(135000);
            public readonly List<Color> tint = new List<Color>(135000);
            public readonly List<Vector2> uv = new List<Vector2>(135000);
            public readonly List<int> faces = new List<int>(530000);
            readonly System.Random rng = new System.Random(401175);
            readonly Color green = Srgb(79,104,47);
            readonly Color red = Srgb(193,64,51);
            readonly Color gold = Srgb(249,185,46);
            readonly Color cream = Srgb(252,241,210);
            const float Tau=6.283185307f;
            const float Spiral=2.39996323f;
            static readonly Vector3 Up=Vector3.up;
            static Color Srgb(byte r,byte g,byte b) => ((Color)new Color32(r,g,b,255)).linear;
            float R(float a,float b) => a+(b-a)*(float)rng.NextDouble();
            static Vector3 Ray(float angle) => new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle));
            static Vector3 Rim(Vector3 a,Vector3 b,float angle) => a*Mathf.Cos(angle)+b*Mathf.Sin(angle);

            void Point(Vector3 pos, Color c,float x=.747f,float y=.5f)
            {
                p.Add(pos);
                c.a=1;
                tint.Add(c);
                uv.Add(new Vector2(x,y));
            }
            void Tri(int a,int b,int c)
            {
                faces.Add(a); faces.Add(b); faces.Add(c);
            }
            void Band(int first,int next,int width,bool loop=false)
            {
                for (int i=0;i<(loop?width:width-1);++i)
                {
                    int j=(i+1)%width;
                    Tri(first+i,first+j,next+i);
                    Tri(next+i,first+j,next+j);
                }
            }

            // A tapered midrib follows a drooping arc. The margins twist and curl
            // independently, so a low view reads folded blades rather than fans.
            void Leaf(Vector3 start,float angle,float reach,float lift,float fall,float width)
            {
                Vector3 outwards=Ray(angle), side=Vector3.Cross(outwards,Up);
                float bow=R(-.22f,.22f), twist=R(-.61f,.61f), phase=R(0,Tau);
                Color c=green*R(.72f,1.32f);
                c.r*=R(.82f,1.14f);
                c.g*=R(.96f,1.18f);
                c.b*=R(.76f,1.25f);
                for (int i=0;i<=8;++i)
                {
                    float t=i*.125f;
                    float lobe=Mathf.Pow(Mathf.Max(0,Mathf.Sin(t*Mathf.PI)),.74f);
                    float half=width*(.021f+lobe*(.98f+.15f*t));
                    var axis=start+outwards*(reach*t)+side*(reach*bow*t*t)+Up*(lift*t+fall*4*t*(1-t));
                    for (int j=-2;j<=2;++j)
                    {
                        float a=j*.5f,w=Mathf.Abs(a);
                        float edge=1+.055f*Mathf.Sin(19*t+phase+j);
                        var vertex=axis+side*(half*a*edge)+Up*(half*(twist*t*a+w*(.19f+.064f*Mathf.Sin(t*10+phase))));
                        float level=(.46f+.79f*t)*(1+.095f*w+(j==0?.15f:0));
                        Point(vertex,c*level,.25f+a*.234f,.02f+t*.96f);
                    }
                    if (i>0) Band(p.Count-10,p.Count-5,5);
                }
            }

            void Stem(Vector3 root,Vector3 foot,Vector3 head)
            {
                var bend=Ray(R(0,Tau))*R(.003f,.012f);
                for (int i=0;i<=5;++i)
                {
                    float t=Mathf.Max(0,(i-1)*.25f);
                    var q=i==0 ? root : foot+(head-foot)*t+bend*(4*t*(1-t));
                    float radius=.0033f-.00125f*t;
                    for (int k=0;k<7;++k) Point(q+Ray(-k*Tau/7)*radius,green*(.58f+.54f*t));
                    if (i>0) Band(p.Count-14,p.Count-7,7,true);
                }
                float phase=R(0,Tau);
                for (int i=0;i<4;++i)
                {
                    float t=.035f+i*.142f;
                    var node=foot+(head-foot)*t+bend*(4*t*(1-t));
                    Leaf(node,phase+i*Spiral,R(.053f,.086f)-.007f*i,R(.014f,.028f),R(.008f,.023f),R(.009f,.017f));
                }
            }

            void Petal(Vector3 hub,Vector3 direction,Vector3 up,Color color,float radius,float width,float rise)
            {
                var side=Vector3.Cross(direction,up);
                float curl=R(-.24f,.24f), arc=R(-.003f,.003f), bow=R(-.16f,.16f);
                for (int i=0;i<=6;++i)
                {
                    float t=i/6f;
                    float profile=.23f+.77f*Mathf.Pow(Mathf.Max(0,Mathf.Sin(t*2.52f)),.68f);
                    float half=width*profile;
                    var shaft=hub+direction*(.006f+t*radius)+up*(rise*t+arc*4*t*(1-t))+side*(radius*bow*t*t);
                    for (int j=-2;j<=2;++j)
                    {
                        float a=j*.5f;
                        float roll=.0025f*t*a*a+.0009f*t*(j==0?1:0)+half*curl*a;
                        float rim=i==6 ? .0038f*a*a+(j==0?.00085f:0) : 0;
                        float shade=.72f+.34f*t+.055f*a*a;
                        Point(shaft+side*(half*a)+up*roll-direction*rim,color*shade,.75f+a*.234f,.025f+t*.95f);
                    }
                    if (i>0) Band(p.Count-10,p.Count-5,5);
                }
            }

            void Blossom(Vector3 hub,Color hue,Color disk,float scale)
            {
                float phase=R(0,Tau);
                var across=Ray(phase);
                var axis=(Up+Ray(phase+Tau*.25f)*R(.07f,.31f)).normalized;
                var outwards=Vector3.Cross(axis,across);
                // Ring of sepals at the end of the pedicel, then a curved head.
                int ring=p.Count;
                const int sides=18;
                for (int j=0;j<=4;++j)
                {
                    float radius=j==0?.0023f:j==1?.009f:j==2?.013f:j==3?.0105f:.005f;
                    float height=j==0?-.012f:j==1?-.004f:j==2?.0025f:j==3?.008f:.011f;
                    for (int k=0;k<sides;++k)
                    {
                        var direction=Rim(across,outwards,k*Tau/sides);
                        Point(hub+axis*height+direction*(radius*scale),j<2?green*.8f:disk*(.68f+.075f*j));
                    }
                    if (j>0) Band(ring+(j-1)*sides,ring+j*sides,sides,true);
                }
                int cap=p.Count;
                Point(hub+axis*.012f,disk);
                for (int k=0;k<sides;++k) Tri(ring+4*sides+k,ring+4*sides+(k+1)%sides,cap);

                int count=rng.Next(11,16);
                float sweep=R(.005f,.013f);
                for (int r=0;r<2;++r)
                {
                    int num=r==0?count:count-4;
                    for (int j=0;j<num;++j)
                    {
                        float angle=(j+r*.43f+R(-.081f,.081f))*Tau/num;
                        var d=Rim(across,outwards,angle);
                        float len=(r==0?.042f:.030f)*scale*R(.93f,1.055f);
                        float width=(r==0?.0102f:.0083f)*scale*R(.81f,1.09f);
                        Petal(hub+axis*(r==0?-.001f:.002f),d,axis,hue*R(.89f,1.075f),
                              len,width,sweep+R(-.004f,.0038f)+r*.0033f);
                    }
                }
                // Small pollen pads follow a phyllotactic spiral across the disk.
                for (int i=0;i<28;++i)
                {
                    float f=(i+.4f)/28, radius=.0105f*Mathf.Sqrt(f)*scale;
                    var d=Rim(across,outwards,i*Spiral);
                    var q=hub+d*radius+axis*(.0119f-.0044f*f);
                    Color c=disk*R(.82f,1.18f);
                    int start=p.Count;
                    for (int j=0;j<5;++j) Point(q+Rim(across,outwards,j*Tau/5)*.00135f-axis*.0013f,c*.79f);
                    Point(q+axis*R(.0010f,.0019f),Color.Lerp(c,cream,.20f));
                    for (int j=0;j<5;++j) Tri(start+j,start+(j+1)%5,start+5);
                }
            }

            public void Build(Vector3[] source,int[] shrubs,int[] soil)
            {
                for (int bed=0;bed<2;++bed)
                {
                    float y=source[soil[(10*bed+8)*3]].y;
                    for (int cell=0;cell<21;++cell)
                    {
                        // The old crown contains 16 triangles followed by two 4-face stems.
                        int first=(bed*21+cell)*72;
                        var center=Vector3.zero;
                        for (int j=0;j<6;++j) center+=source[shrubs[first+6*j]]/6f;
                        center.y=y-.0015f;
                        float phase=R(0,Tau);
                        for (int j=0;j<17;++j)
                        {
                            float t=j/16f;
                            Leaf(center,phase+j*Spiral,R(.155f,.202f)-.079f*t,R(.008f,.034f)+.088f*t,
                                 R(.038f,.067f)-.024f*t,R(.018f,.033f)-.005f*t);
                        }
                        int key=(cell/3+cell%3)%3;
                        Color petals=key==0?red:key==1?cream:gold;
                        for (int s=0;s<2;++s)
                        {
                            int k=first+48+s*12;
                            var foot=source[shrubs[k]];
                            var soilRoot=foot;
                            soilRoot.y=y-.0015f;
                            var hub=Vector3.zero;
                            for (int j=0;j<4;++j) hub+=source[shrubs[k+j*3+1]]*.25f;
                            hub+=Up*.012f;
                            float turn=R(0,Tau);
                            for (int j=0;j<7;++j)
                                Leaf(soilRoot,turn+j*Spiral,R(.064f,.113f),R(.022f,.058f),R(.017f,.049f),R(.011f,.024f));
                            Stem(soilRoot,foot,hub);
                            Blossom(hub,petals,key==2?red:gold,R(.93f,1.04f));
                        }
                    }
                }
            }
        }
    }
}

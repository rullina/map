using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Private render study for q16_46. Original Q01M meshes and collider stay bound.
    public sealed class SchoolL46 : MonoBehaviour
    {
        Material material;

        static void Drop(UnityEngine.Object item)
        {
            if (!item) return;
            if (Application.isPlaying) Destroy(item);
            else DestroyImmediate(item);
        }

        void OnDestroy() => Drop(material);

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q16_46" || part.GetComponentInChildren<SchoolL46>(true)) return;
            GameObject child = null;
            Mesh added = null;
            try
            {
                Mesh source = part.GetComponent<MeshFilter>().sharedMesh;
                if (!source || source.vertexCount != 462 || source.subMeshCount != 5 ||
                    keys.Length != 5 || keys[1] != "retail" || keys[4] != "wall" ||
                    source.GetIndexCount(1) != 114 || source.GetIndexCount(4) != 240 ||
                    (part.transform.position - new Vector3(-619,24,-656)).sqrMagnitude > .000001f)
                    throw new InvalidDataException("Unexpected q16_46 layout");

                var shader = Resources.Load<Shader>("SchoolL46");
                if (!shader || !shader.isSupported) throw new InvalidDataException("Missing SchoolL46 shader");
                var skin = new Skin();
                skin.Build(source.vertices, source.GetTriangles(4), source.GetTriangles(1));

                // Create the owner active before parenting into an inactive district.
                child = new GameObject("Ленина, 46 · фасад") { layer = part.layer, isStatic = true };
                var owner = child.AddComponent<SchoolL46>();
                child.SetActive(false);
                child.transform.SetParent(part.transform, false);
                var mat = owner.material = new Material(shader);
                mat.name = "Ленина, 46";
                void Tile(string property, string name, bool normal = false)
                {
                    var map = TavdaTextureLoader.LoadTexture("../school40/" + name + ".png", normal);
                    if (!map) throw new InvalidDataException("Missing L46 tile " + name);
                    mat.SetTexture(property, map);
                }
                Tile("_Brick", "U11");
                Tile("_BrickNormal", "U11n", true);
                Tile("_Stone", "U02");
                Tile("_StoneNormal", "U02n", true);
                mat.SetTexture("_Daylight", Resources.Load<Texture2D>("TavdaDay"));

                added = new Mesh { name = "Q16 · 128848226 + 175953974 + 175953973", indexFormat = IndexFormat.UInt32 };
                skin.Apply(added);
                child.AddComponent<MeshFilter>().sharedMesh = added;
                child.AddComponent<MeshRenderer>().sharedMaterial = mat;
                owned.Add(added);
                child.SetActive(true);
            }
            catch (Exception e)
            {
                if (added) { owned.Remove(added); Drop(added); }
                Drop(child);
                Debug.LogWarning("[L46] Retaining source volumes. " + e.Message, part);
            }
        }

        // Shape, height and placement of all architectural details below are estimates.
        internal sealed class Skin
        {
            const int Metal = 0, Brick = 1, Stone = 2, Window = 3, Retail = 4, Ribbed = 5;
            const int Chalk = 0xddd9cc, Zinc = 0x929797, Seam = 0x555c61, Rubber = 0x31383a;
            const int Cream = 0xe0d7c3, StoneGrey = 0x97948b, Teal = 0x457172, Sash = 0xe7e6de;
            readonly List<Vector3> positions = new List<Vector3>(80000);
            readonly List<Vector3> normals = new List<Vector3>(80000);
            readonly List<Vector4> uv = new List<Vector4>(80000);
            readonly List<Color32> colors = new List<Color32>(80000);
            readonly List<int> indices = new List<int>(120000);
            Vector3 origin, along, front;
            float length;

            internal void Apply(Mesh mesh)
            {
                mesh.SetVertices(positions);
                mesh.SetNormals(normals);
                mesh.SetColors(colors);
                mesh.SetUVs(0, uv);
                mesh.SetTriangles(indices, 0, true);
                mesh.UploadMeshData(true);
            }

            // Use the visible cache endpoints, including both independent shop returns.
            void Run(Vector3 a, Vector3 b, float expected)
            {
                a.y = b.y = 0;
                origin = a;
                length = (b-a).magnitude;
                if (Mathf.Abs(length - expected) > .015f)
                    throw new InvalidDataException("Recheck Q16 source wall endpoints");
                along = (b-a) / length;
                front = Vector3.Cross(Vector3.up, along);
            }

            Vector3 Point(float x, float y, float d)
                => origin + along*x + Vector3.up*(y-24) + front*d;

            void Face(Vector3 a, Vector3 b, Vector3 c, Vector3 d, int rgb, int role = Metal, int seed = 0)
            {
                var normal = Vector3.Cross(b-a, d-a).normalized;
                int k = positions.Count;
                var color = new Color32((byte)(rgb>>16), (byte)(rgb>>8), (byte)rgb, 255);
                void Vertex(Vector3 p, float u, float v)
                {
                    positions.Add(p);
                    normals.Add(normal);
                    colors.Add(color);
                    uv.Add(new Vector4(u, v, role, seed));
                }
                Vertex(a,0,0); Vertex(b,0,1); Vertex(c,1,1); Vertex(d,1,0);
                indices.Add(k); indices.Add(k+1); indices.Add(k+2);
                indices.Add(k); indices.Add(k+2); indices.Add(k+3);
            }

            void Panel(float l, float r, float b, float t, float z, int rgb, int role = Metal, int seed = 0)
                => Face(Point(l,b,z), Point(l,t,z), Point(r,t,z), Point(r,b,z), rgb, role, seed);

            void Box(float l, float r, float b, float t, float inner, float outer, int rgb, int role = Metal)
            {
                var a=Point(l,b,outer); var d=Point(r,b,outer);
                var h=Vector3.up*(t-b); var q=front*(inner-outer);
                Face(a,a+h,d+h,d,rgb,role);
                Face(d+q,d+h+q,a+h+q,a+q,rgb,role);
                Face(a+q,a+h+q,a+h,a,rgb,role);
                Face(d,d+h,d+h+q,d+q,rgb,role);
                Face(a+h,a+h+q,d+h+q,d+h,rgb,role);
                Face(a+q,a,d,d+q,rgb,role);
            }

            void Pipe(float x, float b, float t, int shade)
            {
                const float radius = .067f;
                var center = Point(x,b,.135f);
                for (int j=0; j<10; ++j)
                {
                    Vector3 Rim(int k)
                    {
                        float a = Mathf.PI * .2f * k;
                        return center + radius*(Mathf.Sin(a)*along + Mathf.Cos(a)*front);
                    }
                    var a=Rim(j); var d=Rim(j+1); var rise=Vector3.up*(t-b);
                    Face(a,a+rise,d+rise,d,shade);
                }
                for (float h=b+.26f; h<t-.15f; h+=2.95f)
                    Box(x-.078f,x+.078f,h,h+.038f,.02f,.213f,Seam);
            }

            void Lite(float x, float sill, float width, float h, int seed)
            {
                float l=x-width*.5f, r=x+width*.5f, top=sill+h;
                int frame=(seed%13==0 || seed%19==2) ? 0xb7ab95 : Sash;
                Panel(l-.058f,r+.058f,sill-.05f,top+.06f,.036f,0x58574e);
                Panel(l,r,sill,top,.055f,0x52697a,Window,seed);
                Box(l-.025f,l+.048f,sill,top,.047f,.125f,frame);
                Box(r-.048f,r+.025f,sill,top,.047f,.125f,frame);
                Box(l+.048f,r-.048f,top-.061f,top,.047f,.125f,frame);
                Box(l+.048f,r-.048f,sill,sill+.065f,.047f,.125f,frame);
                float post=l+width*(width>1.85f ? .34f : seed%4==0 ? .63f : .36f);
                Box(post-.036f,post+.036f,sill+.065f,top-.061f,.051f,.132f,frame);
                if (width>1.85f)
                    Box(x+.256f,x+.319f,sill+.065f,top-.061f,.05f,.13f,frame);
                if (seed%3==1)
                    Box(l+.048f,r-.048f,top-.394f,top-.343f,.058f,.121f,frame);
                Box(l-.085f,r+.085f,sill-.06f,sill-.015f,.023f,.219f,Zinc);
                Box(l-.085f,r+.085f,sill-.099f,sill-.043f,.205f,.224f,0x737b7c);
                Box(l-.12f,r+.12f,top+.06f,top+.135f,.018f,.056f,0xc4bfaf,Stone);
            }

            void Loggia(float x, float y, int seed, bool upper)
            {
                float l=x-1.32f, r=x+1.32f;
                bool enclosed=seed%7!=1 && seed%9!=0;
                int cladding=seed%5==0 ? 0x829395 : seed%7==2 ? 0xb7a995 : 0xc8c6bc;
                Box(l-.05f,r+.05f,y-.123f,y+.018f,.01f,1.14f,0xaba99f,Stone);
                Box(l,r,y+.020f,y+.975f,1.012f,1.073f,cladding,Ribbed);
                Box(l,l+.065f,y+.018f,y+.975f,.055f,1.012f,cladding,Ribbed);
                Box(r-.065f,r,y+.018f,y+.975f,.055f,1.012f,cladding,Ribbed);
                Box(l-.016f,r+.016f,y+.975f,y+1.025f,1.004f,1.106f,Seam);
                if (!enclosed) return;
                int frame=seed%5==3 ? 0x8e7c68 : Chalk;
                float b=y+1.025f, t=y+2.912f;
                Panel(l,r,b,t,1.035f,0x556979,Window,seed+59);
                for (int j=0; j<=4; ++j)
                {
                    float cx=l+(r-l)*.25f*j;
                    Box(cx-.029f,cx+.029f,b,t,.998f,1.083f,frame);
                }
                foreach(float side in new[]{l,r})
                {
                    float sign=side==l ? -1 : 1;
                    var a=Point(side,b,.08f);
                    var z=Point(side,b,1.04f);
                    if(sign>0) (a,z)=(z,a);
                    var h=Vector3.up*(t-b);
                    Face(a,a+h,z+h,z,0x445563,Window,seed+59);
                    Box(side-.024f,side+.024f,b,t,.08f,.14f,frame);
                }
                Box(l-.035f,r+.035f,b,b+.055f,.99f,1.105f,frame);
                Box(l-.035f,r+.035f,t-.062f,t,1.002f,1.105f,frame);
                if (upper) Box(l-.08f,r+.08f,t,t+.077f,.015f,1.188f,0x687277);
            }

            void Block(bool street)
            {
                Panel(0,length,22.02f,39.445f,.017f,Cream,Brick);
                Box(0,length,22.009f,23.34f,.004f,.047f,StoneGrey,Stone);
                Box(0,length,23.34f,23.415f,.014f,.106f,0x868780);
                for (int level=0; level<4; ++level)
                {
                    float y=27.085f+3.04f*level;
                    Box(0,length,y-.18f,y-.11f,.007f,.064f,0xc4bba7,Stone);
                }
                Box(0,length,38.935f,39.055f,.01f,.098f,0xbab29e,Stone);
                Box(-.14f,length+.14f,39.225f,39.37f,-.02f,.27f,Chalk,Stone);
                Box(-.19f,length+.19f,39.37f,39.46f,-.05f,.33f,0x625657);
                Box(-.20f,length+.20f,39.31f,39.407f,.30f,.388f,0x737777);

                // Multi-room groups follow the long residential wing. No shop layout
                // carries across the split into the two exposed ground-floor ends.
                float[] stations = street ? new[] {
                    1.91f,4.87f,8.04f,11.13f,14.42f,17.36f,20.42f,23.54f,26.71f,29.74f,
                    32.65f,35.70f,38.81f,41.78f,44.91f,47.98f,51.02f,54.22f,57.28f,60.29f,
                    63.24f,66.47f,69.65f,72.72f,75.82f,79.07f,82.28f,85.52f }
                    : new[] { 1.75f, 5.38f, 9.06f, 12.63f };
                for (int k=0; k<stations.Length; ++k)
                {
                    float x=stations[k];
                    bool balcony=street && (k==2 || k==6 || k==10 || k==14 || k==18 || k==21 || k==25);
                    float w=k%4==1 ? 1.95f : k%4==3 ? 1.34f : 1.48f;
                    if (street ? x<12.95f || x>80 : x<2.7f)
                    {
                        Lite(x,24.34f,w,1.62f,181+k);
                        if (k%2==0) Vent(x,22.99f,.69f,.25f);
                    }
                    for (int level=0; level<4; ++level)
                    {
                        float slab=27.085f+3.04f*level;
                        int seed=1+37*level+k+(street ? 0 : 149);
                        Lite(x,slab+(balcony?.15f:.795f),balcony ? 1.96f : w,balcony ? 2.18f : 1.535f,seed);
                        if (balcony) Loggia(x,slab,seed,level==3);
                    }
                }
                Pipe(.42f,22.94f,39.31f,0x858785);
                if (street)
                {
                    Pipe(24.95f,27.03f,39.31f,0x9a9c94);
                    Pipe(52.48f,27.03f,39.31f,0x858782);
                    Pipe(86.99f,22.70f,39.31f,0x9a9c94);
                }
            }

            void Vent(float x, float y, float w, float h)
            {
                float a=x-w*.5f,b=x+w*.5f;
                Box(a,b,y,y+h,.041f,.084f,0x464b4c);
                for(float p=y+.025f; p<y+h-.025f; p+=.058f)
                    Box(a+.024f,b-.024f,p,p+.023f,.081f,.117f,0x999a93);
            }

            void ShopSkin(float top)
            {
                Panel(0,length,21.47f,top-.018f,.019f,0xcac9bf,Stone);
                Box(0,length,21.455f,22.876f,.01f,.081f,0x7e807e,Stone);
                Box(0,length,22.876f,22.94f,.055f,.112f,0x777c7c);
                // A continuous, unlettered strip. The observed colour is uncertain.
                Box(-.022f,length+.022f,25.445f,top-.085f,.015f,.164f,0xc6c6bb,Stone);
                Box(-.084f,length+.084f,25.638f,26.151f,.092f,.206f,Teal);
                Box(-.106f,length+.106f,25.577f,25.642f,.015f,.273f,0x3d5355);
                Box(-.102f,length+.102f,26.136f,26.182f,.148f,.237f,0xa8b6b4);
                Box(-.084f,length+.084f,top-.105f,top+.014f,-.056f,.244f,0x747b7d);
                int panels=Mathf.Max(1, Mathf.RoundToInt(length/1.76f));
                for (int j=1; j<panels; ++j)
                {
                    float x=length*j/panels;
                    Panel(x-.009f,x+.009f,25.648f,26.134f,.213f,0x314f50);
                    if (top>26.5f)
                        Panel(x-.006f,x+.006f,26.19f,top-.106f,.172f,0x999995);
                }
            }

            void Display(float l, float r, int n, int seed)
            {
                const float b=23.004f, t=25.344f;
                Panel(l-.045f,r+.045f,b-.033f,t+.044f,.041f,0x505453);
                Panel(l,r,b,t,.068f,0x3e5666,Retail,seed);
                Box(l-.052f,r+.052f,b-.046f,b+.061f,.052f,.174f,Chalk);
                Box(l-.052f,r+.052f,t-.065f,t+.034f,.043f,.174f,Chalk);
                Box(l-.064f,r+.064f,b-.087f,b-.042f,.082f,.216f,Zinc);
                for (int j=0; j<=n; ++j)
                {
                    float x=l+(r-l)*j/n;
                    float w=(j==0||j==n) ? .056f : .036f;
                    Box(x-w,x+w,b+.061f,t-.065f,.063f,.178f,Chalk);
                    Panel(x+w,x+w+.013f,b+.065f,t-.073f,.103f,Seam);
                }
                float rail=seed%3==0 ? 24.77f : 24.88f;
                Box(l,r,rail,rail+.075f,.077f,.152f,Chalk);
            }

            void Entrance(float x, float floor, int seed)
            {
                // Visual double door at an inferred address-axis position. The
                // underlying solid stays closed. No ramp, steps or path are added.
                float left=x-1.12f, right=x+1.12f, head=floor+2.305f;
                Panel(left-.06f,right+.06f,floor-.035f,25.41f,.125f,Rubber);
                Panel(left,right,floor+.24f,head,.142f,0x405366,Retail,seed);
                Panel(left,right,head+.02f,25.33f,.14f,0x384658,Retail,seed+1);
                Box(left-.022f,right+.022f,floor-.023f,floor+.068f,.022f,.31f,Seam);
                Box(left,right,floor+.068f,floor+.24f,.132f,.202f,Zinc);
                Box(left,right,head-.048f,head+.058f,.118f,.21f,Sash);
                Box(left,right,25.305f,25.37f,.118f,.21f,Sash);
                foreach(float side in new[]{left,x,right})
                    Box(side-.056f,side+.056f,floor+.068f,25.305f,.136f,.216f,Sash);
                foreach(float sign in new[]{-1f,1f})
                {
                    float cx=x+sign*.182f;
                    Box(cx-.022f,cx+.022f,floor+.88f,floor+1.41f,.264f,.304f,0xc3c8c6);
                    foreach(float dy in new[]{.91f,1.344f})
                        Box(cx-.029f,cx+.029f,floor+dy,floor+dy+.052f,.141f,.275f,0x637274);
                }
                Box(left-.21f,right+.21f,25.392f,25.483f,.062f,.42f,0x9ba5a4);
                Box(left-.21f,right+.21f,25.437f,25.506f,.38f,.443f,Seam);
            }

            internal void Build(Vector3[] vertices, int[] wall, int[] retail)
            {
                Vector3 W(int t,int p=0) => vertices[wall[3*t+p]];
                Vector3 R(int t,int p=0) => vertices[retail[3*t+p]];
                Run(W(72,1),W(66),87.78f);
                Block(true);
                Run(W(64,1),W(62),14.528f);
                Block(false);
                // The first visible return ends at the next source plan vertex.
                Run(W(74,1),W(74),10.669f);
                Panel(0,length,22.38f,39.41f,.019f,Cream,Brick);
                Box(0,length,22.375f,23.53f,.012f,.062f,StoneGrey,Stone);
                Box(0,length,39.20f,39.43f,.012f,.289f,Chalk);
                for (int floor=0; floor<5; ++floor)
                {
                    float y=24.42f+3.10f*floor;
                    Lite(2.27f,y,1.57f,1.52f,230+floor);
                    Lite(5.44f,y,1.34f,1.52f,240+floor);
                    Lite(8.69f,y,1.48f,1.52f,250+floor);
                }

                Run(R(12,1),R(8),64.890f);
                ShopSkin(26.92f);
                Display(.62f,4.80f,3,1);
                Display(5.24f,9.16f,3,2);
                Entrance(10.771f,22.395f,3);
                Display(12.38f,18.53f,4,4);
                Display(19.02f,24.98f,4,5);
                Display(26.24f,30.13f,3,6);
                Display(30.61f,36.23f,4,7);
                Display(37.18f,43.32f,4,8);
                Display(43.81f,48.46f,3,9);
                Display(49.13f,52.77f,3,10);
                Entrance(54.379f,22.017f,11);
                Display(56.00f,60.25f,3,12);
                Display(60.77f,64.27f,3,13);
                Pipe(.26f,22.52f,26.805f,0x787e7c);
                Pipe(25.52f,22.22f,26.805f,0x8c9997);
                Pipe(48.79f,22.12f,26.805f,0x8c9997);
                Pipe(64.59f,22.47f,26.805f,0x787e7c);

                Run(R(14,1),R(14),5.113f);
                ShopSkin(26.92f);
                Display(1.45f,4.715f,3,14);
                Vent(.73f,24.41f,.79f,.46f);
                Pipe(.30f,22.78f,26.81f,0x798581);
                Run(R(6,1),R(6),5.115f);
                ShopSkin(26.92f);
                Display(.38f,4.07f,3,15);
                Vent(4.66f,24.47f,.54f,.38f);

                Run(R(34,1),R(32),4.146f);
                ShopSkin(26.31f);
                if (!School41R07.TryBuild(R(12,1),R(8),R(34,1),R(32),Entrance,Face)) Display(.57f,3.72f,2,16);
                Run(R(30,1),R(30),11.03f);
                ShopSkin(26.31f);
                Display(.41f,5.11f,3,17);
                Display(5.72f,10.56f,3,18);
            }
        }
    }
}

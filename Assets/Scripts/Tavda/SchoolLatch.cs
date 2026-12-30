using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // A single folded iron detail on the east post of 2047562343. Render only.
    internal sealed class SchoolLatch : MonoBehaviour
    {
        const string Child = "School east gate ironwork";
        static readonly Vector3 East = new Vector3(.96267927f, 0, .27064483f);
        static readonly Vector3 Post = new Vector3(-10.56f, .41424f, 40.37f) + 2.24f * East;
        Material steel;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q01_g1_school1" || owned == null ||
                keys == null || keys.Length != 34 || keys[9] != "metal_fence_dark" ||
                part.transform.Find(Child) || !part.transform.Find("School fence sections")) return;
            var filter = part.GetComponent<MeshFilter>();
            Mesh source = filter ? filter.sharedMesh : null;
            // School36 G1 after U33. A changed bake needs a new fit.
            if (!source || source.vertexCount != 64268 || source.subMeshCount != keys.Length ||
                source.GetIndexCount(9) != 8822 * 3 ||
                (part.transform.TransformPoint(Post) -
                 new Vector3(-1227.34360f, 35.99924f, -315.85376f)).sqrMagnitude > .000001f) return;

            var forge = new Forge();
            forge.Build();
            var mesh = new Mesh { name = "Q01 east gate hinges and fan" };
            owned.Add(mesh);
            mesh.SetVertices(forge.points);
            mesh.SetNormals(forge.normals);
            mesh.SetColors(forge.colors);
            mesh.SetTriangles(forge.tris, 0);
            var child = new GameObject(Child) { layer = part.layer, isStatic = part.isStatic };
            child.transform.SetParent(part.transform, false);
            child.transform.localPosition = Post;
            child.transform.localRotation = Quaternion.LookRotation(Vector3.Cross(East, Vector3.up));
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            child.AddComponent<MeshRenderer>().sharedMaterial = part.GetComponent<MeshRenderer>().sharedMaterials[9];
            child.AddComponent<SchoolLatch>();
        }

        // An inactive study layer allocates no private material until first shown.
        void Awake()
        {
            var shader = Resources.Load<Shader>("SchoolLatchSteel");
            if (!shader || !shader.isSupported) return; // Retain the original opaque fence finish.
            steel = new Material(shader) { name = "Q01 gate oxide" };
            GetComponent<MeshRenderer>().sharedMaterial = steel;
        }

        void OnDestroy()
        {
            if (!steel) return;
            if (Application.isPlaying) Destroy(steel);
            else DestroyImmediate(steel);
        }

        // Post-centred metres. +X follows the gate width towards E01, +Z faces the street.
        sealed class Forge
        {
            public readonly List<Vector3> points = new List<Vector3>(6144);
            public readonly List<Vector3> normals = new List<Vector3>(6144);
            public readonly List<Color32> colors = new List<Color32>(6144);
            public readonly List<int> tris = new List<int>(9216);

            // sRGB paint and local susceptibility to corrosion. U33 frame = #713F31.
            static readonly Color32 Frame = new Color32(113,63,49,120);
            static readonly Color32 Rod = new Color32(93,57,46,151);
            static readonly Color32 Back = new Color32(64,72,71,117);
            static readonly Color32 Sleeve = new Color32(102,78,64,158);
            static readonly Color32 Edge = new Color32(134,104,82,155);
            static readonly Color32 Rub = new Color32(126,126,116,41);
            static readonly Color32 Weld = new Color32(77,59,50,195);
            static readonly Color32 Joint = new Color32(44,38,34,7);
            const float AxisX = -.037f, Depth = .130f, EyeX = .694f, EyeY = .930f, Radius = .152f;

            public void Build()
            {
                Hinge(.428f);
                Hinge(1.425f);
                Plate(.044f, .082f, .278f, 1.578f, .114f, .146f, .0035f, Frame);
                // Only the adjacent folded motif. The curved return closes all six ends.
                Eye();
                Ray(1.535f, 104);
                Ray(1.510f, 141);
                Ray(.942f, 166);
                Ray(.919f, 194);
                Ray(.349f, 219);
                Ray(.325f, 256);
            }

            void Hinge(float y)
            {
                // Seat the backing shoe 3 mm into the baked 180 mm post. Two webs
                // carry the lower knuckle and link its upper half to the folded stile.
                Plate(-.076f, .018f, y-.105f, y+.096f, .087f, .099f, .003f, Back);
                Plate(-.051f,-.023f, y-.079f, y-.011f, .096f, .117f, .002f, Weld);
                Plate(-.025f, .049f, y+.013f, y+.077f, .122f, .138f, .003f, Frame);
                Bead(-.074f, .091f, y-.087f, .159f);
                Bead( .016f, .091f, y-.090f, .167f);
                Bead( .043f, .137f, y+.018f, .054f);
                // Turned pin, two worn shoulders and a recessed dark bearing line.
                Turn(new Vector3(AxisX,y,Depth), Vector3.up, 18,
                    (-.096f, .011f, Joint), (-.093f, .014f, Rub),
                    (-.089f, .014f, Joint), (-.087f, .021f, Weld),
                    (-.084f, .024f, Edge),  (-.009f, .024f, Sleeve),
                    (-.006f, .025f, Edge),  (-.003f, .025f, Sleeve),
                    (-.002f, .019f, Joint), ( .001f, .019f, Joint),
                    ( .002f, .024f, Rub),   ( .005f, .024f, Edge),
                    ( .007f, .023f, Frame), ( .081f, .023f, Frame),
                    ( .084f, .020f, Edge),  ( .085f, .014f, Joint),
                    ( .091f, .014f, Rub),   ( .094f, .016f, Sleeve),
                    ( .098f, .016f, Sleeve),( .101f, .012f, Rub));
            }

            void Bead(float x, float z, float y, float height)
            {
                Turn(new Vector3(x,y,z), Vector3.up, 7, (0,.0017f,Weld),
                    (.004f,.0036f,Weld), (height-.005f,.0034f,Weld), (height,.0018f,Weld));
            }

            void Ray(float height, float degrees)
            {
                float t = degrees * Mathf.Deg2Rad;
                var start = new Vector3(.072f, height, Depth);
                var end = new Vector3(EyeX+Radius*Mathf.Cos(t), EyeY+Radius*Mathf.Sin(t), Depth);
                float length = Vector3.Distance(end, start);
                Turn(start, (end-start)/length, 10,
                    (0,.006f,Weld), (.014f,.009f,Weld), (.020f,.006f,Weld),
                    (length-.013f,.006f,Rod), (length-.007f,.008f,Weld), (length,.005f,Weld));
            }

            void Vertex(Vector3 p, Vector3 normal, Color32 color)
            {
                points.Add(p);
                normals.Add(normal);
                colors.Add(color);
            }

            void Triangle(int a, int b, int c)
            {
                tris.Add(a); tris.Add(b); tris.Add(c);
            }

            void Quad(int a, int b, int c, int d)
            {
                Triangle(a,b,c);
                Triangle(a,c,d);
            }

            void Cap(Vector3 center, Vector3 normal, Vector3[] rim, bool reverse, Color32 color)
            {
                int first = points.Count;
                Vertex(center, normal, color);
                foreach (var p in rim) Vertex(p, normal, color);
                for (int i=0; i<rim.Length; ++i)
                {
                    int a = first+1+i, b = first+1+(i+1)%rim.Length;
                    if (reverse) Triangle(first,b,a);
                    else Triangle(first,a,b);
                }
            }

            // The color of each station applies to the band ending at it.
            void Turn(Vector3 center, Vector3 axis, int sides,
                      params (float h, float r, Color32 color)[] section)
            {
                Vector3 x = Vector3.Cross(axis,Vector3.forward), y = Vector3.Cross(axis,x);
                var radial = new Vector3[sides];
                var a = new Vector3[sides];
                var b = new Vector3[sides];
                for (int i=0; i<sides; ++i)
                {
                    float t = i * (2*Mathf.PI/sides);
                    radial[i] = Mathf.Cos(t)*x + Mathf.Sin(t)*y;
                    a[i] = center + axis*section[0].h + radial[i]*section[0].r;
                }
                Cap(center+axis*section[0].h,-axis,a,true,section[0].color);
                for (int j=1; j<section.Length; ++j)
                {
                    var lo = section[j-1];
                    var hi = section[j];
                    Vector3 c = center + axis*hi.h;
                    int k = points.Count;
                    for (int i=0; i<sides; ++i)
                    {
                        Vector3 n = Vector3.Normalize(radial[i]*(hi.h-lo.h)-axis*(hi.r-lo.r));
                        b[i] = c + radial[i]*hi.r;
                        Vertex(a[i],n,hi.color);
                        Vertex(b[i],n,hi.color);
                        int p = k+2*i, q = k+2*((i+1)%sides);
                        Quad(p,q,q+1,p+1);
                    }
                    (a,b) = (b,a);
                }
                var last = section[section.Length-1];
                Cap(center+axis*last.h,axis,a,false,last.color);
            }

            void Eye()
            {
                const int steps = 48, sides = 10;
                int first = points.Count;
                var center = new Vector3(EyeX,EyeY,Depth);
                for (int i=0; i<steps; ++i)
                {
                    float angle = i*(2*Mathf.PI/steps);
                    var radial = new Vector3(Mathf.Cos(angle), Mathf.Sin(angle),0);
                    for (int j=0; j<sides; ++j)
                    {
                        float t = j*(2*Mathf.PI/sides);
                        Vector3 n = radial*Mathf.Cos(t) + Vector3.forward*Mathf.Sin(t);
                        Vertex(center+radial*Radius+n*.008f,n,Rod);
                        int a = first+i*sides, b = first+((i+1)%steps)*sides, q = (j+1)%sides;
                        Quad(a+j,b+j,b+q,a+q);
                    }
                }
            }

            // Clipped plate corners with a rolled highlight on both faces.
            void Plate(float x0, float x1, float y0, float y1, float back, float front,
                       float edge, Color32 paint)
            {
                Vector3[] Ring(float z, float d)
                {
                    float l=x0+d, r=x1-d, b=y0+d, t=y1-d, c=2*edge-d*.6f;
                    return new[] { new Vector3(l+c,b,z), new Vector3(r-c,b,z),
                        new Vector3(r,b+c,z), new Vector3(r,t-c,z), new Vector3(r-c,t,z),
                        new Vector3(l+c,t,z), new Vector3(l,t-c,z), new Vector3(l,b+c,z) };
                }
                var rings = new[] { Ring(back,edge), Ring(back+edge,0),
                                    Ring(front-edge,0), Ring(front,edge) };
                Vector3 middle = new Vector3((x0+x1)*.5f,(y0+y1)*.5f,0);
                Cap(middle+Vector3.forward*back,Vector3.back,rings[0],true,paint);
                Cap(middle+Vector3.forward*front,Vector3.forward,rings[3],false,paint);
                for (int j=1; j<4; ++j)
                for (int i=0; i<8; ++i)
                {
                    int next = (i+1)%8, k = points.Count;
                    Vector3 a=rings[j-1][i], b=rings[j-1][next], c=rings[j][next], d=rings[j][i];
                    Vector3 n = Vector3.Normalize(Vector3.Cross(Vector3.Normalize(b-a),d-a));
                    Color32 color = j==2 ? paint : Edge;
                    Vertex(a,n,color); Vertex(b,n,color); Vertex(c,n,color); Vertex(d,n,color);
                    Quad(k,k+1,k+2,k+3);
                }
            }
        }
    }
}

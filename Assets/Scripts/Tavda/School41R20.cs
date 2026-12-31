using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Q01 / 873129311. The original 44 mm core stays in all parcel variants.
    // Pressings, closures and fittings are a visual estimate for this run only.
    internal sealed class School41R20 : MonoBehaviour
    {
        const string Child = "R20 873129311 folded fence";
        Material enamel;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q01_static_details" || owned == null ||
                keys == null || keys.Length != 13 || keys[3] != "fence_steel" ||
                keys[7] != "metal_fence_dark" || part.transform.Find(Child)) return;
            var filter = part.GetComponent<MeshFilter>();
            Mesh src = filter ? filter.sharedMesh : null;
            if (!src || !src.isReadable || src.vertexCount != 23236 || src.subMeshCount != 13 ||
                src.GetIndexCount(3) != 3240 || src.GetIndexCount(7) != 25164 ||
                (part.transform.position - new Vector3(-1219f,35.626f,-356f)).sqrMagnitude > .000001f)
                return;
            var run = new Run();
            if (!run.Build(src.vertices, src.GetTriangles(3), src.GetTriangles(7))) return;

            var mesh = new Mesh { name = Child };
            owned.Add(mesh);
            mesh.SetVertices(run.points);
            mesh.SetNormals(run.normals);
            mesh.SetColors(run.paint);
            mesh.SetTriangles(run.triangles, 0);
            var child = new GameObject(Child) { layer = part.layer, isStatic = part.isStatic };
            child.SetActive(false);
            child.transform.SetParent(part.transform, false);
            child.transform.localPosition = run.origin;
            child.transform.localRotation = Quaternion.LookRotation(run.yard);
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = child.AddComponent<MeshRenderer>();
            // At distance use the baked panels alone. The five parcel masks share this run,
            // so the one detail child stays with the part when its own renderer is masked.
            var group = child.AddComponent<LODGroup>();
            group.SetLODs(new[] { new LOD(.20f, new Renderer[] { renderer }) });
            group.RecalculateBounds();
            child.AddComponent<School41R20>();
            child.SetActive(true);
        }

        void Awake()
        {
            // District creation can discard an inactive object before its first activation.
            var renderer = GetComponent<MeshRenderer>();
            var shader = Resources.Load<Shader>("SchoolLatchSteel");
            if (!shader || !shader.isSupported) { renderer.enabled = false; return; }
            enamel = new Material(shader) { name = "R20 pressed steel" };
            renderer.sharedMaterial = enamel;
        }

        void OnDestroy()
        {
            if (!enamel) return;
            if (Application.isPlaying) Destroy(enamel);
            else DestroyImmediate(enamel);
        }

        // Local X follows the baked posts east, Y starts at the western grade, +Z into the yard.
        // RGB is sRGB enamel. Alpha controls oxidation in School40's existing steel shader.
        internal sealed class Run
        {
            internal readonly List<Vector3> points = new List<Vector3>(10000);
            internal readonly List<Vector3> normals = new List<Vector3>(10000);
            internal readonly List<Color32> paint = new List<Color32>(10000);
            internal readonly List<int> triangles = new List<int>(13824);
            internal Vector3 origin, yard;
            static readonly Color32 Lip = new Color32(114,130,129,69);
            static readonly Color32 Fold = new Color32(79,97,100,76);
            static readonly Color32 Steel = new Color32(75,86,85,99);
            static readonly Color32 Dark = new Color32(52,63,64,100);
            static readonly Color32 Zinc = new Color32(144,148,139,48);
            static readonly Color32 Oxide = new Color32(98,83,69,146);

            static uint Mix(uint h, float v) =>
                unchecked((h ^ (uint)BitConverter.SingleToInt32Bits(v)) * 16777619u);

            static uint Stamp(uint h, Vector3[] v, int[] ids, int first, int count)
            {
                for (int i = 3*first; i < 3*(first+count); ++i)
                {
                    Vector3 p = v[ids[i]];
                    h = Mix(Mix(Mix(h,p.x),p.y),p.z);
                }
                return h;
            }

            internal bool Build(Vector3[] v, int[] sheets, int[] posts)
            {
                // Guard the five bays, their six uprights and the opposite jamb (read only).
                // A rebake or a closed driveway requires a new fit.
                const int first = 540, post = 3576;
                uint hash = Stamp(2166136261u, v, sheets, first, 30);
                if (Stamp(hash, v, posts, post, 70) != 0xbd9f852cu) return false;
                Vector3 Crown(int i) => (v[posts[(post+10*i+8)*3]] + v[posts[(post+10*i+8)*3+2]])*.5f;
                var dir = Crown(5) - Crown(0);
                dir.y = 0;
                dir = dir.normalized;
                yard = Vector3.Cross(dir,Vector3.up);
                origin = Crown(0);
                origin.y = v[sheets[first*3]].y + .12f;
                var x = new float[6];
                var top = new float[6];
                for (int i = 0; i < 6; ++i)
                {
                    Vector3 p = Crown(i) - origin;
                    x[i] = Vector3.Dot(p, dir);
                    top[i] = v[sheets[first*3 + (i < 5 ? i*18+1 : 4*18+2)]].y - origin.y;
                    Post(x[i],p.y,top[i],i);
                }
                // Fixed sheet joints and finish differences, indexed west to east by source bay.
                Bay(0, -.036f, .012f, new Color32(101,119,119, 71));
                Bay(1,  .008f, .013f, new Color32(104,124,123, 50));
                Bay(2,  .026f, .014f, new Color32(102,122,122, 57));
                Bay(3, -.011f, .013f, new Color32(102,121,120, 66));
                Bay(4, -.061f, .012f, new Color32( 99,116,117, 89));
                return true;

                void Bay(int i, float joint, float lift, Color32 tone)
                {
                    float a = x[i], b = x[i+1], seam = .5f*(a+b) + joint;
                    float slope = (top[i+1]-top[i])/(b-a);
                    float Y(float s) => top[i] + (s-a)*slope;
                    float left = a+.048f, right = b-.048f;
                    Sheet(left,Y(left),seam-.005f,slope,lift,tone);
                    Sheet(seam+.005f,Y(seam+.005f),right,slope,lift,tone);
                    // Concealed lap, folded drip edge and a narrow raised cover at the splice.
                    Bar(seam-.014f,seam+.014f,Y(seam-.014f),slope,-1.57f,-.014f,-.040f,-.018f,Fold);
                    Bar(left,right,Y(left),slope,-.029f,.006f,-.047f,.032f,Fold);
                    Bar(left,right,Y(left),slope,-.005f,.012f,-.049f,.034f,Lip);
                    Bar(seam-.022f,seam+.022f,Y(seam-.022f),slope,-.035f,.016f,-.051f,.036f,Steel);
                    // Two rails sit on the yard side at the screw lines.
                    for (int j=0; j<2; ++j)
                    {
                        float h = j == 0 ? -.25f : -1.225f;
                        Bar(left,right,Y(left),slope,h-.029f,h+.029f,.017f,.047f,Steel);
                    }
                }
            }

            // Each half-sheet is a closed pressing. Its front stands 8 to 22 mm
            // proud of the baked steel. The inner return sits inside the original core.
            void Sheet(float a, float y, float b, float slope, float lift, Color32 tone)
            {
                float pitch = (b-a)/6;
                float Top(float s) => y + (s-a)*slope;
                Ring At(float s, float z) => Slice(s,Top(s)-1.57f,Top(s)-.017f,z,-.016f);
                Ring last = At(a,-.030f);
                Start(last,Fold);
                for (int j=0; j<6; ++j)
                {
                    float mid = a+(j+.5f)*pitch;
                    Step(mid-.037f,-.030f,tone);
                    Step(mid-.019f,-.030f-lift,Lip);
                    Step(mid+.019f,-.030f-lift,tone);
                    Step(mid+.037f,-.030f,Fold);
                }
                Step(b,-.030f,tone);
                End(last,Fold);
                for (int j=1; j<=5; j+=4)
                {
                    float x = a+j*pitch;
                    Stud(x,Top(x)-.250f,-.026f,.011f,.011f);
                    Stud(x,Top(x)-1.225f,-.026f,.011f,.011f);
                }

                void Step(float s, float z, Color32 c)
                {
                    var next = At(s,z);
                    Join(last,next,c);
                    last = next;
                }
            }

            void Post(float x, float crown, float top, int i)
            {
                // Caps stop inside the terminal post faces, including the clear entry edge.
                float l = x-(i == 0 ? .049f : .057f), r = x+(i == 5 ? .049f : .057f);
                var skirt = Lid(l,r,crown-.025f,.058f);
                var rim = Lid(l,r,crown+.006f,.058f);
                var head = Lid(l+.016f,r-.016f,crown+.023f,.041f);
                Start(skirt,Dark);
                Join(skirt,rim,Steel);
                Join(rim,head,i==5 ? Oxide : Lip);
                End(head,Steel);

                for (int j=0; j<2; ++j)
                {
                    float y = top-(j==0 ? .25f : 1.225f);
                    float lo = x-(i==0 ? .043f : .084f), hi = x+(i==5 ? .043f : .084f);
                    // Backing strap, two stud heads and a visible clamping shoe.
                    Bar(lo,hi,y,0,-.045f,.045f,.039f,.060f,Dark);
                    Bar(x-.042f,x+.042f,y,0,-.051f,.051f,-.059f,-.045f,Steel);
                    Stud(x-.022f,y,-.056f,.013f,.014f);
                    if (i<5) Stud(x+.022f,y,-.056f,.013f,.014f);
                    else
                    {
                        // Street-side pin seats only. No leaf across the opening.
                        Bar(x+.002f,x+.041f,y,0,-.061f,.059f,-.079f,-.055f,Oxide);
                        Turn(new Vector3(x+.022f,y-.094f,-.079f),Vector3.up,.014f,.198f,Steel,Zinc,10);
                        Turn(new Vector3(x+.022f,y-.076f,-.079f),Vector3.up,.021f,.068f,Oxide,Steel,10);
                        Turn(new Vector3(x+.022f,y+.004f,-.079f),Vector3.up,.021f,.074f,Steel,Lip,10);
                    }
                }
            }

            // A ring winds towards the end of the extrusion.
            readonly struct Ring
            {
                public readonly Vector3 a,b,c,d;
                public Ring(Vector3 a, Vector3 b, Vector3 c, Vector3 d)
                { this.a=a; this.b=b; this.c=c; this.d=d; }
            }

            static Ring Slice(float x,float lo,float hi,float near,float far) =>
                new Ring(new Vector3(x,lo,near),new Vector3(x,hi,near),
                         new Vector3(x,hi,far),new Vector3(x,lo,far));

            static Ring Lid(float l,float r,float y,float z) =>
                new Ring(new Vector3(l,y,-z),new Vector3(l,y,z),
                         new Vector3(r,y,z),new Vector3(r,y,-z));

            void Start(Ring a, Color32 c) => Quad(a.a,a.d,a.c,a.b,c);
            void End(Ring b, Color32 c) => Quad(b.a,b.b,b.c,b.d,c);
            void Join(Ring u, Ring v, Color32 c)
            {
                Quad(u.a,u.b,v.b,v.a,c);
                Quad(u.b,u.c,v.c,v.b,c);
                Quad(u.c,u.d,v.d,v.c,c);
                Quad(u.d,u.a,v.a,v.d,c);
            }

            void Bar(float a,float b,float y,float slope,float lo,float hi,float near,float far,Color32 c)
            {
                float z = y+(b-a)*slope;
                Ring left = Slice(a,y+lo,y+hi,near,far);
                Ring right = Slice(b,z+lo,z+hi,near,far);
                Start(left,c);
                Join(left,right,c);
                End(right,c);
            }

            void Stud(float x,float y,float z,float radius,float length) =>
                Turn(new Vector3(x,y,z),Vector3.back,radius,length,Steel,Zinc,6);

            void Turn(Vector3 p,Vector3 axis,float radius,float length,Color32 side,Color32 face,int sides)
            {
                Vector3 u = Vector3.right*radius, v = Vector3.Cross(axis,u), h = axis*length;
                Vector3 a = p+u;
                for (int i=1; i<=sides; ++i)
                {
                    float t = (i % sides)*(2*Mathf.PI/sides);
                    Vector3 b = p+u*Mathf.Cos(t)+v*Mathf.Sin(t);
                    Quad(a,b,b+h,a+h,side);
                    Tri(p,b,a,Dark);
                    Tri(p+h,a+h,b+h,face);
                    a = b;
                }
            }

            void Vertex(Vector3 p, Vector3 n, Color32 c)
            {
                points.Add(p);
                normals.Add(n);
                paint.Add(c);
            }

            void Tri(Vector3 a,Vector3 b,Vector3 c,Color32 tint)
            {
                Vector3 n = Vector3.Cross(b-a,c-a).normalized;
                int j = points.Count;
                Vertex(a,n,tint); Vertex(b,n,tint); Vertex(c,n,tint);
                triangles.Add(j); triangles.Add(j+1); triangles.Add(j+2);
            }

            void Quad(Vector3 a,Vector3 b,Vector3 c,Vector3 d,Color32 tint)
            {
                int j = points.Count;
                Tri(a,b,c,tint);
                Vertex(d,normals[j],tint);
                triangles.Add(j); triangles.Add(j+2); triangles.Add(j+3);
            }
        }
    }
}

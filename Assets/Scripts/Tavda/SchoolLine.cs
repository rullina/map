// U41. Local Q06 metres. Preview of existing geometry, including three inactive study runs.
// Keep every component under the corresponding optional part. Source renderers stay untouched.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    internal sealed class SchoolLine : MonoBehaviour
    {
        const string Child = "U41 - SchoolLine";
        static readonly Vector3 Up = Vector3.up, East = Vector3.right;
        internal static readonly Vector3 Origin = new Vector3(-1219, 28, -656);

        // docs/Q06/estimates.csv paired with q06_optional.bytes, at grade.
        internal static readonly Vector3[] Lamps = {
            new(-65.25946f, 1.40571f, 133.33862f), new(-54.67071f, .99977f, 97.88614f),
            new(-44.16975f, 1.09223f, 62.40761f), new(-33.70645f, 1.99954f, 26.91790f),
            new(-12.43386f, .69420f, -43.95538f), new(-1.70776f, -.52344f, -79.36655f),
            new(9.01075f, -1.00084f, -114.78001f)
        };
        static readonly Vector3 LightAxis = new Vector3(-11.7f,0,-3.6f).normalized;

        internal sealed class Run
        {
            internal readonly string site;
            internal readonly int vertices, shaft, wire;
            internal readonly float sag;
            internal readonly Vector3 arm;
            internal readonly Vector3[] tops;
            internal readonly float[] heights;
            internal Run(string site, int vertices, int shaft, int wire, float sag, Vector3 arm,
                         Vector3[] tops, params float[] heights)
            {
                this.site=site; this.vertices=vertices; this.shaft=shaft; this.wire=wire;
                this.sag=sag; this.arm=arm.normalized; this.tops=tops; this.heights=heights;
            }
        }

        // Visual/Optional in Q06Review. The exact post centres, heights above grade,
        // fixture directions and single-cable sags are model measurements. No inter-site edges.
        internal static readonly Run[] Runs = {
            new("Q06_129126619",60574,59860,57932,.64f,new(-.95844f,0,-.28529f),
                new Vector3[]{new(6.34296f,7.18272f,-83.24371f),new(-2.78645f,8.24511f,-52.57363f),
                              new(-11.05998f,9.10686f,-24.77887f)},7.50f,7.50f,7.50f),
            new("Q06_129126930",2066,1814,444,.54f,new(.95839f,0,.28547f),
                new Vector3[]{new(-2.63289f,8.36620f,77.99542f),new(6.21667f,9.24954f,48.28540f)},6.85f,7.25f),
            new("Q06_291269847",780,528,48,.78f,new(.95650f,0,.29173f),
                new Vector3[]{new(-29.32056f,8.22468f,-44.69674f),new(-19.40188f,6.51997f,-77.21780f)},7.60f,7.50f)
        };

        static bool Near(Vector3 a,Vector3 b,float r=.001f) => (a-b).sqrMagnitude<r*r;

        // Match both levels of each octagon and both rectangles of its actual lamp.
        internal static bool Matches(Vector3[] v,int[] post,int[] light,Vector3 p)
        {
            bool Has(int[] ids,Vector3 a)
            {
                foreach(int i in ids) if(Near(v[i],a)) return true;
                return false;
            }
            for(int j=0;j<8;++j)
            {
                float t=j*Mathf.PI*.25f;
                Vector3 c=p+.115f*new Vector3(Mathf.Cos(t),0,Mathf.Sin(t));
                if(!Has(post,c-.20f*Up) || !Has(post,c+7.4f*Up)) return false;
            }
            for(int j=0;j<4;++j)
            {
                Vector3 c=p+((j&1)==0?-.095f:1.135f)*LightAxis+
                    ((j&2)==0?-.165f:.165f)*Vector3.Cross(LightAxis,Up);
                if(!Has(light,c+7.28f*Up) || !Has(light,c+7.48f*Up)) return false;
            }
            return true;
        }

        // Mesh vertex offsets are valid only for the pinned source layout. Reject any
        // moved/missing pole or unconnected conductor instead of extending a nearby line.
        internal static bool Anchored(Run r,Vector3[] v,Vector3 offset)
        {
            if(v.Length!=r.vertices) return false;
            for(int j=0;j<r.tops.Length;j++)
            {
                Vector3 top=r.tops[j]-offset, low=top-(r.heights[j]+.25f)*Up;
                int first=r.shaft+j*126;
                int bottom=0, crown=0;
                for(int i=first;i<first+60;i++)
                {
                    Vector3 delta=v[i]-low;
                    if(Mathf.Abs(delta.y)<.001f && Mathf.Abs(delta.magnitude-.130f)<.001f) bottom++;
                    delta=v[i]-top;
                    if(Mathf.Abs(delta.y)<.001f && Mathf.Abs(delta.magnitude-.075f)<.001f) crown++;
                }
                if(bottom!=30 || crown!=30) return false;
                if(j==0) continue;
                int start=r.wire+(j-1)*480;
                for(int s=0;s<=16;s++)
                {
                    float t=s/16f;
                    Vector3 c=Vector3.Lerp(r.tops[j-1],r.tops[j],t)-offset-Up*(.18f+4*r.sag*t*(1-t));
                    int hit=0, k=start+Math.Min(s,15)*30;
                    for(int i=k;i<k+30;i++) if(Near(v[i],c,.019f)) hit++;
                    if(hit<15) return false;
                }
            }
            return true;
        }

        // The parent can stay inactive for its whole lifetime. Allocate GPU assets only
        // on first activation. Mesh ownership and lifetime stay with the district loader.
        Material finish;
        Texture2D zinc;
        Shader surface;
        readonly List<(MeshRenderer display,Transform source)> runs = new();

        internal static void Install(GameObject part,string[] keys,List<Mesh> owned)
        {
            if(!part || keys==null || owned==null) return;
            bool studied=part.name=="Retained q06_optional.bytes";
            if(!studied && part.name!="q06_optional") return;
            Transform t=part.transform;
            if(t.Find(Child) || !Near(t.position,Origin) || !Near(t.lossyScale,Vector3.one)
               || Quaternion.Angle(t.rotation,Quaternion.identity)>.01f) return;
            int pi=Array.IndexOf(keys,"metal_pole"), li=Array.IndexOf(keys,"q6_light");
            if(pi<0 || li<0 || !part.TryGetComponent<MeshFilter>(out var filter)) return;
            Mesh src=filter.sharedMesh;
            if(!src || !src.isReadable || src.subMeshCount!=keys.Length) return;
            var shader=Resources.Load<Shader>("FieldSurface");
            if(!shader || !shader.isSupported) return;
            var verts=src.vertices;
            var posts=src.GetTriangles(pi);
            var lights=src.GetTriangles(li);
            var trim=new Shape();
            for(int i=0;i<Lamps.Length;i++)
                if(Matches(verts,posts,lights,Lamps[i])) trim.Retrofit(Lamps[i],i);
            if(trim.points.Count==0) return;
            var root=new GameObject(Child);
            root.SetActive(false);
            root.transform.SetParent(t,false);
            var owner=root.AddComponent<SchoolLine>();
            owner.surface=shader;
            trim.Attach(root.transform,"U41 lamp fittings",owned);
            if(studied && t.parent)
            {
                foreach(var r in Runs)
                {
                    Transform o=t.parent.Find(r.site+"/Visual/Optional");
                    if(!o || o.gameObject.activeSelf || !o.parent.gameObject.activeSelf ||
                       !o.parent.parent.gameObject.activeSelf || !Near(o.lossyScale,Vector3.one)
                       || Quaternion.Angle(o.rotation,Quaternion.identity)>.01f ||
                       !o.TryGetComponent<MeshFilter>(out var f)) continue;
                    var m=f.sharedMesh;
                    if(!m || !m.isReadable || m.vertexCount!=r.vertices ||
                       !Anchored(r,m.vertices,o.position-t.position)) continue;
                    var shape=new Shape();
                    shape.Build(r);
                    var renderer=shape.Attach(root.transform,"U41 line "+r.site,owned);
                    owner.runs.Add((renderer,o));
                }
            }
            root.SetActive(true);
        }

        void OnEnable()
        {
            if(!finish && surface)
            {
                zinc=Patina();
                finish=new Material(surface){name="U41 - galvanized fittings"};
                finish.SetTexture("_BaseMap",zinc);
                finish.SetFloat("_Roughness",.55f);
                finish.SetFloat("_Metallic",.18f);
                foreach(var renderer in GetComponentsInChildren<MeshRenderer>(true))
                    renderer.sharedMaterial=finish;
            }
            LateUpdate();
        }

        void LateUpdate()
        {
            // Never stack a preview on an independently enabled source Optional.
            foreach(var (display,source) in runs)
            {
                bool visible=source && !source.gameObject.activeSelf && source.parent.gameObject.activeInHierarchy;
                if(display && display.enabled!=visible) display.enabled=visible;
            }
        }

        void OnDestroy()
        {
            if(finish) Destroy(finish);
            if(zinc) Destroy(zinc);
        }

        // Seamless original sRGB machining grain and oxidized streaks. One small repeat
        // around a post and 1.4 m vertically. Non-post hardware uses a clean sample.
        static Texture2D Patina()
        {
            const int W=128,H=256;
            var tex=new Texture2D(W,H,TextureFormat.RGBA32,true,false)
                {name="U41 - weathering",wrapMode=TextureWrapMode.Repeat,anisoLevel=3};
            var pixels=new Color32[W*H];
            uint state=41;
            float Random01()
            {
                state=unchecked(1664525u*state+1013904223u);
                return (state>>8)*(1f/16777216f);
            }
            for(int x=0;x<W;x++)
            {
                float stripe=Random01()*12,phase=Random01()*6.283185f;
                for(int y=0;y<H;y++)
                {
                    float r=Random01(),streak=(1+Mathf.Sin(phase+y*(6.283185f/H)))*stripe;
                    float c=254-r*20-streak-(r<.035f?42:0);
                    pixels[y*W+x]=new Color32((byte)c,(byte)(c-1),(byte)(c-3),255);
                }
            }
            for(int i=0;i<38;i++)
            {
                int x=(int)(W*Random01()),y=(int)(H*Random01()),n=3+(int)(Random01()*30);
                for(int j=0;j<n;j++)
                {
                    int k=x+((y-j+H)%H)*W;
                    float a=(1f-(float)j/n)*(.2f+Random01()*.69f);
                    pixels[k]=Color32.Lerp(pixels[k],new Color32(178,113,76,255),a);
                }
            }
            pixels[0]=new Color32(255,255,255,255);
            tex.SetPixels32(pixels);
            tex.Apply(true,true);
            return tex;
        }

        internal sealed class Shape
        {
            // Values are sRGB as consumed by FieldSurface. Zinc, rail, ivory and
            // warm lens follow the two Q06 palettes, with darker folds and recesses.
            const int Zinc=0xA3ABB0, Edge=0xBEC4BF, Strap=0x727D7F, Rail=0x353A3C,
                      Seam=0x252A29, Boot=0x535B59, Rust=0x916449, Ivory=0xD7D8C9,
                      Glass=0xFFF5D0, Enamel=0x879698;
            internal readonly List<Vector3> points=new(), normals=new();
            internal readonly List<Color32> colors=new();
            internal readonly List<Vector2> uv=new();
            internal readonly List<int> indices=new();
#if U41_CHECK
            internal readonly List<(int vertex,int index)> solids=new();
#endif
            static readonly Vector2 Clean=new Vector2(.5f/128,.5f/256);

            int Put(Vector3 v,Vector3 n,int rgb,Vector2 map)
            {
                points.Add(v);
                normals.Add(n);
                colors.Add(new Color32((byte)(rgb>>16),(byte)(rgb>>8),(byte)rgb,255));
                uv.Add(map);
                return points.Count-1;
            }
            void Tri(int i,int j,int k) { indices.Add(i);indices.Add(j);indices.Add(k); }
            void Quad(int i,int j,int k,int l) { Tri(i,j,k);Tri(i,k,l); }

            // Profile sweeps with separate cap normals. A shared ring between cable
            // segments avoids intersections, light cracks or beads in the silhouette.
            void Sweep(Vector3[] centres,float[] radii,int[] tone,Vector3 x,int sides,bool weather=false)
            {
#if U41_CHECK
                solids.Add((points.Count,indices.Count));
#endif
                int last=centres.Length-1, previous=-1;
                for(int j=0;j<=last;j++)
                {
                    int lo=Math.Max(0,j-1),hi=Math.Min(j+1,last);
                    Vector3 d=centres[hi]-centres[lo], y=d.normalized,z=Vector3.Cross(x,y).normalized;
                    Vector3 right=Vector3.Cross(y,z);
                    float slope=(radii[hi]-radii[lo])/d.magnitude;
                    int start=points.Count;
                    for(int k=0;k<=sides;k++)
                    {
                        float a=(k%sides)*(Mathf.PI*2/sides);
                        Vector3 outward=right*Mathf.Cos(a)+z*Mathf.Sin(a);
                        int p=Put(centres[j]+radii[j]*outward,(outward-slope*y).normalized,tone[j],
                            weather?new Vector2((float)k/sides,centres[j].y/1.4f):Clean);
                        if(j>0 && k>0) Quad(previous+k-1,p-1,p,previous+k);
                    }
                    previous=start;
                    if(j==0 || j==last)
                    {
                        Vector3 n=j==0?-y:y;
                        int c=Put(centres[j],n,tone[j],Clean);
                        for(int k=0;k<sides;k++) Put(points[start+k],n,tone[j],Clean);
                        for(int k=0;k<sides;k++)
                        {
                            int a=c+1+k,b=c+1+(k+1)%sides;
                            if(j==0) Tri(c,a,b); else Tri(c,b,a);
                        }
                    }
                }
            }

            void Rod(Vector3 a,Vector3 b,float r,int tint,int n=8)
            {
                var d=(b-a).normalized;
                Vector3 x=Mathf.Abs(d.y)>.95f ? (n==10 ? Vector3.forward : East) : Vector3.Cross(d,Up).normalized;
                Sweep(new[]{a,b},new[]{r,r},new[]{tint,tint},x,n);
            }

            // Oriented rectangular prism, with optional clipped corners on the lamp shell.
            void Block(Vector3 c,Vector3 x,float width,float height,float depth,int tint,float bevel=0)
            {
#if U41_CHECK
                solids.Add((points.Count,indices.Count));
#endif
                Vector3 z=Vector3.Cross(x,Up),a=x*(width*.5f),b=z*(depth*.5f),h=Up*(height*.5f);
                Vector3[] ring=bevel==0 ? new[]{-a-b,a-b,a+b,b-a} :
                    new[]{ -a-b+x*bevel,a-b-x*bevel,a-b+z*bevel,a+b-z*bevel,
                           a+b-x*bevel,b-a+x*bevel,b-a-z*bevel,-a-b+z*bevel };
                int n=ring.Length;
                int bottom=Put(c-h,-Up,tint,Clean),top=Put(c+h,Up,tint,Clean);
                foreach(var d in ring) { Put(c+d-h,-Up,tint,Clean);Put(c+d+h,Up,tint,Clean); }
                for(int j=0;j<n;j++)
                {
                    int k=(j+1)%n;
                    Vector3 p=c+ring[j],q=c+ring[k],normal=Vector3.Cross(Up,q-p).normalized;
                    int i=Put(p-h,normal,tint,Clean);
                    Put(p+h,normal,tint,Clean);Put(q+h,normal,tint,Clean);Put(q-h,normal,tint,Clean);
                    Quad(i,i+1,i+2,i+3);
                    Tri(bottom,bottom+2+j*2,bottom+2+k*2);
                    Tri(top,top+2+k*2,top+2+j*2);
                }
            }

            void Band(Vector3 p,float radius,float width,int n,int color)
            {
                var h=Up*(.5f*width);
                Rod(p-h,p+h,radius,color,n);
            }

            // Hinged service lid and band clamps. No lettering or applied graphics.
            void Access(Vector3 p,Vector3 face,int sides,float radius,int ordinal)
            {
                Vector3 side=Vector3.Cross(face,Up);
                Vector3 c=p+Up*(1.18f+.025f*(ordinal%3));
                Band(p+.095f*Up,radius+.016f,.265f,sides,Boot);
                Band(p+.236f*Up,radius+.012f,.022f,sides,Rust);
                Band(p+.256f*Up,radius+.010f,.019f,sides,Zinc);
                foreach(int s in new[]{-1,1})
                {
                    Vector3 a=c+s*.186f*Up;
                    Band(a,radius+.006f,.036f,sides,Strap);
                    Band(a+.017f*Up,radius+.008f,.006f,sides,Edge);
                    Block(a+face*(radius+.003f),face,.036f,.05f,.047f,Rail);
                    Rod(a+face*(radius+.017f),a+face*(radius+.030f),.013f,Zinc,6);
                }
                Vector3 f=c+face*radius;
                Block(f-.011f*face,face,.049f,.307f,.142f,Seam,.008f);
                Block(f+.008f*face,face,.038f,.286f,.129f,Enamel,.011f);
                Block(f+.02f*face+.136f*Up,face,.031f,.012f,.138f,Edge);
                for(int i=-1;i<=1;i+=2)
                {
                    var a=f+Up*(i*.108f);
                    Rod(a+.024f*face,a+.030f*face,.014f,i<0?Rust:Strap);
                    Rod(a+.029f*face,a+.038f*face,.0095f,Edge,6);
                    Block(a+.038f*face,face,.0025f,.0025f,.012f,Seam);
                    Block(f+.027f*face+.055f*i*Up,face,.006f,.009f,.082f,Zinc,.002f);
                    Rod(a-.063f*side-.026f*Up+.010f*face,a-.063f*side+.026f*Up+.010f*face,.010f,Boot,6);
                }
                Block(f+.027f*face-.098f*Up+.038f*side,face,.004f,.065f,.008f,Rust);
            }

            internal void Retrofit(Vector3 p,int i)
            {
                // The 8 corners follow Q06's actual octagon. Nothing spans adjacent lamps.
                Vector3 x=LightAxis,z=Vector3.Cross(x,Up);
                Access(p,x,8,.115f,i);
                Band(p+Up*6.76f,.126f,.051f,8,Rail);
                Band(p+Up*7.19f,.126f,.042f,8,Strap);
                Rod(p+Up*6.76f+x*.093f,p+Up*7.307f+x*.588f,.031f,Strap);
                // Existing cream slab remains exposed as a diffuser between the lips.
                var h=p+.52f*x+Up*7.38f;
                Block(h+.093f*Up,x,1.252f,.043f,.354f,Strap,.035f);
                Block(h+.12f*Up,x,1.065f,.028f,.287f,Zinc,.07f);
                foreach(int s in new[]{-1,1})
                {
                    Block(h+.162f*s*z-.074f*Up,x,1.242f,.08f,.026f,Boot);
                    Block(h+.606f*s*x-.074f*Up,x,.038f,.08f,.325f,Boot);
                    Block(h-.012f*Up+s*.42f*x,x,.033f,.21f,.343f,Strap);
                }
            }

            void Post(Vector3 top,float h,Vector3 arm,int i)
            {
                var p=top-h*Up;
                Sweep(new[]{p-.25f*Up,p+.28f*Up,p+.50f*Up,p+1.49f*Up,top-.34f*Up,top},
                    new[]{.13f,.126f,.124f,.117f,.078f,.075f},
                    new[]{0x605448,0x958777,0xA6A69E,0xA8B1B6,0xA3ABB0,Strap},Vector3.forward,10,true);
                Access(p,arm,10,.123f,i);
                Band(top-.18f*Up,.09f,.088f,10,Rail);
                Band(top-.033f*Up,.093f,.07f,10,Strap);
                Band(top+.018f*Up,.088f,.038f,10,Edge);
                // The rising arm and head follow the inactive study, including its tilt
                // direction. Socket, lower stay, seams, fins and clips are inferred.
                Vector3 knee=top+.67f*Up+1.64f*arm;
                Rod(top-.018f*Up,knee,.048f,Strap);
                Rod(knee-arm*.027f,knee+arm*.24f,.052f,Zinc);
                Band(top-.58f*Up,.093f,.055f,10,Strap);
                Rod(top-.58f*Up+arm*.064f,top+.457f*Up+1.14f*arm,.023f,Boot);
                var centre=top+.72f*Up+2.075f*arm;
                Block(centre,arm,.67f,.139f,.292f,Strap,.062f);
                Block(centre+.068f*Up,arm,.587f,.034f,.263f,Zinc,.08f);
                Block(centre-.062f*Up,arm,.62f,.03f,.267f,Seam,.047f);
                Block(centre-.081f*Up,arm,.57f,.032f,.24f,Glass,.045f);
                Block(centre-.098f*Up,arm,.483f,.018f,.204f,0xE3E7D8,.04f);
                for(int j=-2;j<=2;j++)
                    Block(centre+.087f*Up+.077f*j*arm,arm,.021f,.017f,.21f,Strap);
            }

            void Bushing(Vector3 p,Vector3 direction)
            {
                // Compression fitting and two flared skirts around a terminated lead.
                Rod(p+direction*.038f,p+direction*.135f,.032f,Rail);
                Vector3 x=Vector3.Cross(direction,Up).normalized;
                Sweep(new[]{p+.098f*direction,p+.116f*direction,p+.131f*direction,
                            p+.159f*direction,p+.177f*direction,p+.203f*direction},
                      new[]{.041f,.061f,.033f,.057f,.034f,.028f},
                      new[]{Strap,Ivory,0x929E92,Ivory,0xB5BFAF,Boot},x,10);
            }

            void Span(Vector3 a,Vector3 b,float sag)
            {
                a-=Up*.18f; b-=Up*.18f;
                Vector3 horizontal=b-a; horizontal.y=0;
                float trim=.178f/horizontal.magnitude;
                Vector3 At(float u) => Vector3.Lerp(a,b,u)-Up*(4*sag*u*(1-u));
                Bushing(a,(At(trim)-a).normalized);
                Bushing(b,(At(1-trim)-b).normalized);
                const int n=32;
                var path=new Vector3[n+1]; var radius=new float[n+1]; var color=new int[n+1];
                for(int i=0;i<=n;i++)
                {
                    float u=Mathf.Clamp((float)i/n,trim,1-trim);
                    path[i]=At(u); radius[i]=.017f; color[i]=Rail;
                }
                Sweep(path,radius,color,Vector3.Cross(horizontal,Up).normalized,8);
            }

            internal void Build(Run r)
            {
                for(int j=0;j<r.tops.Length;j++)
                {
                    Post(r.tops[j],r.heights[j],r.arm,j);
                    if(j>0) Span(r.tops[j-1],r.tops[j],r.sag);
                }
            }

            internal MeshRenderer Attach(Transform parent,string label,List<Mesh> owned)
            {
                var mesh=new Mesh {name=label};
                owned.Add(mesh);
                mesh.SetVertices(points);
                mesh.SetNormals(normals);
                mesh.SetColors(colors);
                mesh.SetUVs(0,uv);
                mesh.SetTriangles(indices,0);
                var child=new GameObject(label);
                child.transform.SetParent(parent,false);
                child.AddComponent<MeshFilter>().sharedMesh=mesh;
                return child.AddComponent<MeshRenderer>();
            }
        }
    }
}

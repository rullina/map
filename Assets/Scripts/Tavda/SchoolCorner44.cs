using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Private, additive exterior study. The six wall spans, four entrance prisms,
    // plinth and roof datums come from Q05. No interior or replacement collider.
    internal sealed class SchoolCorner44 : MonoBehaviour
    {
        const string Label = "SchoolCorner44 · Q05 129127641";
        Material finish;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q05_context" || part.transform.Find(Label)) return;
            var filter = part.GetComponent<MeshFilter>();
            var shell = filter ? filter.sharedMesh : null;
            var solid = part.GetComponent<MeshCollider>();
            if (!shell || !solid || !solid.sharedMesh || solid.sharedMesh == shell ||
                owned == null || keys == null || keys.Length != 25 || shell.subMeshCount != 25 ||
                keys[1] != "q05_concrete" || keys[3] != "q05_shadow" ||
                keys[4] != "q05_stone" || keys[8] != "roof_129127641" ||
                (part.transform.position - new Vector3(-919,28,-656)).sqrMagnitude > .000001f ||
                Quaternion.Angle(part.transform.rotation, Quaternion.identity) > .01f ||
                (part.transform.lossyScale - Vector3.one).sqrMagnitude > .000001f)
                throw new InvalidOperationException("SchoolCorner44 requires the Q05 context and cooked collision mesh");

            var shader = Resources.Load<Shader>("SchoolCorner44");
            if (!shader || !shader.isSupported) throw new InvalidOperationException("SchoolCorner44 shader unavailable");
            // SchoolMidway retains the vertex array, changing only other index ranges.
            var b = new Facade();
            b.Build(shell.vertices);
            var mesh = new Mesh { name = Label, indexFormat = b.points.Count < 65535 ? IndexFormat.UInt16 : IndexFormat.UInt32 };
            owned.Add(mesh);
            mesh.SetVertices(b.points);
            mesh.SetNormals(b.normals);
            mesh.SetColors(b.tints);
            mesh.SetUVs(0, b.uv);
            mesh.SetUVs(1, b.finish);
            mesh.SetTriangles(b.indices, 0, true);
            var child = new GameObject(Label) { layer = part.layer, isStatic = true };
            child.transform.SetParent(part.transform, false);
            var owner = child.AddComponent<SchoolCorner44>();
            owner.finish = new Material(shader) { name = Label };
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            child.AddComponent<MeshRenderer>().sharedMaterial = owner.finish;
        }

        void OnDestroy()
        {
            if (!finish) return;
            if (Application.isPlaying) Destroy(finish);
            else DestroyImmediate(finish);
        }

        // All coordinates in part-local metres. +u follows survey order, +d faces the street.
        sealed class Facade
        {
            public readonly List<Vector3> points = new List<Vector3>(48000);
            public readonly List<Vector3> normals = new List<Vector3>(48000);
            public readonly List<Color32> tints = new List<Color32>(48000);
            public readonly List<Vector2> uv = new List<Vector2>(48000);
            public readonly List<Vector2> finish = new List<Vector2>(48000);
            public readonly List<int> indices = new List<int>(72000);
            const int Render = 0, Stone = 1, Enamel = 2, Zinc = 3, Glass = 4, Flute = 5, Stain = 6;
            const int Cream = 0xBCB3A0, Sand = 0xC4BBA7, Base = 0x817B70, Cut = 0x918C80;
            const int Chalk = 0xE1DFD4, Iron = 0x465457, Lip = 0x9B9C93, Seal = 0x394143;
            const int Green = 0x476663, Blue = 0x475F6A;
            const float Skin = .156f, Pitch = 2.92f, Roof = 14.6f;
            readonly Vector3[] path = new Vector3[7];
            readonly Vector3[] dirs = new Vector3[6];
            readonly Vector3[] front = new Vector3[6];
            readonly Vector3 up = Vector3.up;
            Vector3 start, along, outside;
            float length, leftJoin, rightJoin, station;
            int bay;

            // Vertex anchors on q05_concrete, in order 18,0,1,2,3,4,5. Stop if the cache moves.
            static readonly int[] Anchor = { 667,666,558,564,570,576,582 };
            static readonly float[] X = { 82.81284f,92.58746f,110.39272f,159.57222f,167.57339f,155.51273f,143.63469f };
            static readonly float[] Z = { -109.07660f,-106.24908f,-100.87235f,-86.23383f,-83.85160f,-43.33131f,-3.44553f };
            static readonly int[] Entries = { 1,2,3,5 };
            static readonly int[] Prisms = { 1992,1560,1956,1920 };

            void Survey(Vector3[] v)
            {
                if (v.Length != 4830) throw new InvalidOperationException("SchoolCorner44 vertex count");
                for (int i = 0; i < path.Length; ++i)
                {
                    path[i] = v[Anchor[i]];
                    if ((path[i] - new Vector3(X[i],-1.65061f,Z[i])).sqrMagnitude > .000001f)
                        throw new InvalidOperationException("SchoolCorner44 wall anchor drift");
                    if (i == 0) continue;
                    dirs[i-1] = (path[i] - path[i-1]).normalized;
                    front[i-1] = Vector3.Cross(up, dirs[i-1]);
                }
                int[] walls = { 666,558,564,570,576,582 }, stone = { 2706,2598,2604,2610,2616,2622 };
                for (int i = 0; i < walls.Length; i++)
                {
                    int w = walls[i], s = stone[i];
                    if ((v[w+1]-path[i]).sqrMagnitude > .000001f || (v[w]-path[i+1]).sqrMagnitude > .000001f ||
                        (v[w+2]-path[i]-up*Roof).sqrMagnitude > .000001f ||
                        (v[s]-path[i+1]+up*2.54254f).sqrMagnitude > .000001f ||
                        (v[s+1]-path[i]+up*2.54254f).sqrMagnitude > .000001f ||
                        (v[s+2]-path[i]).sqrMagnitude > .000001f)
                        throw new InvalidOperationException("SchoolCorner44 wall or foundation changed");
                }
                for (int k = 0; k < Entries.Length; ++k)
                {
                    int i = Entries[k];
                    for (int j = Prisms[k]; j < Prisms[k]+36; ++j)
                    {
                        Vector3 r = v[j] - path[i];
                        if (Mathf.Abs(Mathf.Abs(Vector3.Dot(r,dirs[i]))-.63f) > .001f ||
                            Mathf.Abs(Mathf.Abs(Vector3.Dot(r,front[i]))-.11f) > .001f ||
                            Mathf.Min(Mathf.Abs(r.y), Mathf.Abs(r.y-2.16f)) > .001f)
                            throw new InvalidOperationException("SchoolCorner44 entrance changed");
                    }
                }
            }

            // Exact mitres on continuous strips, including the return at the street corner.
            Vector3 P(float u, float y, float d)
            {
                float dx = u == 0f ? leftJoin*d : u == length ? rightJoin*d : 0f;
                return start + along*(u+dx) + up*y + outside*d;
            }

            void Q(int surface, int color, Vector3 a, Vector3 b, Vector3 c, Vector3 d, float seed = 0)
            {
                int j = points.Count;
                Vector3 n = Vector3.Cross(b-a,c-a).normalized;
                var rgb = new Color32((byte)(color >> 16), (byte)(color >> 8), (byte)color, 255);
                var tag = new Vector2(surface, seed);
                points.Add(a); points.Add(b); points.Add(c); points.Add(d);
                for (int k=0; k<4; ++k)
                {
                    normals.Add(n); tints.Add(rgb); finish.Add(tag);
                    if (surface == Glass || surface == Stain)
                        uv.Add(new Vector2(k < 2 ? 0f : 1f, k == 1 || k == 2 ? 1f : 0f));
                    else
                    {
                        Vector3 r = points[j+k] - start;
                        uv.Add(new Vector2(station + Vector3.Dot(r,along) + .37f*Vector3.Dot(r,outside), r.y));
                    }
                }
                indices.Add(j); indices.Add(j+1); indices.Add(j+2);
                indices.Add(j); indices.Add(j+2); indices.Add(j+3);
            }
            void Face(int type, int color, float l, float r, float b, float t, float z, float seed = 0)
            {
                Q(type,color,P(l,b,z),P(l,t,z),P(r,t,z),P(r,b,z),seed);
            }
            void Jamb(int type,int color,float x,float b,float t,float z0,float z1)
            {
                Q(type,color,P(x,b,z0),P(x,t,z0),P(x,t,z1),P(x,b,z1));
            }
            void Shelf(int type,int color,float l,float r,float y,float z0,float z1)
            {
                Q(type,color,P(l,y,z0),P(r,y,z0),P(r,y,z1),P(l,y,z1));
            }
            void Box(int type,int color,float l,float r,float b,float t,float back,float z,bool close=false)
            {
                Face(type,color,l,r,b,t,z);
                Jamb(type,color,l,b,t,back,z);
                Jamb(type,color,r,b,t,z,back);
                Shelf(type,color,l,r,t,back,z);
                Shelf(type,color,l,r,b,z,back);
                if (close) Face(type,color,r,l,b,t,back);
            }

            // Closed rectangular rail or bracket between arbitrary local points.
            void Bar(Vector3 a,Vector3 b,float w,int paint)
            {
                Vector3 axis=(b-a).normalized;
                Vector3 u=Vector3.Cross(axis,Mathf.Abs(axis.y)>.92f ? along : up).normalized*(w*.5f);
                Vector3 v=Vector3.Cross(axis,u);
                Q(Zinc,paint,a-u-v,a+u-v,b+u-v,b-u-v);
                Q(Zinc,paint,a+u-v,a+u+v,b+u+v,b+u-v);
                Q(Zinc,paint,a+u+v,a-u+v,b-u+v,b+u+v);
                Q(Zinc,paint,a-u+v,a-u-v,b-u-v,b-u+v);
                Q(Zinc,paint,a-u-v,a-u+v,a+u+v,a+u-v);
                Q(Zinc,paint,b-u-v,b+u-v,b+u+v,b-u+v);
            }

            // An inferred bay cut into the NEW skin. The glazing remains in front
            // of the intact concrete. Slanted reveals leave visible jambs at grazing angles.
            void Opening(float x, float width, float sill, float head, float depth, int id, bool wide, bool entry)
            {
                float l=x-width*.5f, r=x+width*.5f, cut=.030f, z=.033f;
                int timber = id%13 == 5 ? 0xB6A791 : id%11 == 4 ? 0xCDCAC0 : Chalk;
                int glass = id%9 == 4 ? 0x776D5D : id%7 == 3 ? 0x556562 : 0x384953;
                Q(Render,0xA39A88,P(l,sill,depth),P(l,head,depth),P(l+cut,head-cut,z),P(l+cut,sill+cut,z));
                Q(Render,0xA39A88,P(r,sill,depth),P(r-cut,sill+cut,z),P(r-cut,head-cut,z),P(r,head,depth));
                Q(Render,0x887F70,P(l,head,depth),P(r,head,depth),P(r-cut,head-cut,z),P(l+cut,head-cut,z));
                Q(Zinc,Lip,P(l,sill,depth),P(l+cut,sill+cut,z),P(r-cut,sill+cut,z),P(r,sill,depth));
                l+=cut; r-=cut; sill+=cut; head-=cut;
                float f = z+.052f;
                // Uneven glazing divisions and repaired casements. Window backing is opaque.
                Face(Glass,glass,l,r,sill,head,z,id);
                const float trim=.073f;
                Box(Enamel,timber,l,l+trim,sill,head,z,f);
                Box(Enamel,timber,r-trim,r,sill,head,z,f);
                Box(Enamel,timber,l+trim,r-trim,sill,sill+trim,z,f);
                Box(Enamel,timber,l+trim,r-trim,head-trim,head,z,f);
                float split = wide ? .305f : entry ? .5f : id%3==0 ? .595f : .402f;
                float first=l+(r-l)*split;
                Box(Enamel,timber,first-.039f,first+.039f,sill+trim,head-trim,z,f+.008f);
                if(wide)
                {
                    float other = r-(r-l)*split;
                    Box(Enamel,timber,other-.039f,other+.039f,sill+trim,head-trim,z,f+.008f);
                }
                if(entry || id%5==1 || id%7==2)
                {
                    float a = entry || split<.5f ? l+trim : first+.039f;
                    float b = entry || split>.5f ? r-trim : first-.039f;
                    Box(Enamel,timber,a,b,head-.45f,head-.394f,z,f+.004f);
                }
                // Folded sill, with a small dark underside and a separate turned nose.
                Box(Zinc,Lip,l-.084f,r+.084f,sill-.070f,sill-.029f,depth-.008f,depth+.087f);
                Box(Zinc,0x696F70,l-.084f,r+.084f,sill-.078f,sill-.055f,depth+.076f,depth+.097f);
            }

            void Stack(float l,float r,float x,char pattern,int wing,bool entry=false)
            {
                ++bay;
                bool projecting = pattern=='P';
                float z = entry ? .212f : projecting ? .274f : Skin;
                float w = entry ? 1.22f : projecting ? 2.28f : pattern=='W' ? 2.05f : pattern=='D' ? 1.54f : 1.34f;
                int plaster=entry ? Sand : (bay%6==3 ? 0xB9AF9C : Cream);
                int apron = wing<4 ? 0x9B9D8F : 0x939E98;
                if (projecting)
                {
                    Jamb(Render,Cream,l,0,Roof,Skin,z);
                    Jamb(Render,Cream,r,0,Roof,z,Skin);
                    Shelf(Render,Base,l,r,0,z,Skin);
                }
                float a = x-w*.5f, b=x+w*.5f;
                for(int floor=entry?1:0;floor<5;floor++)
                {
                    float foot=floor*Pitch, top=floor==4 ? Roof : (floor+1)*Pitch;
                    float sill=foot+(projecting?.66f:.795f), head=foot+2.31f;
                    Face(Render,plaster,l,a,foot,top,z);
                    Face(Render,plaster,b,r,foot,top,z);
                    Face(Stain,plaster,a,b,foot,sill,z,bay*5+floor);
                    Face(Render,plaster,a,b,head,top,z);
                    Opening(x,w,sill,head,z,17*bay+floor*7,w>2,entry);
                    if(projecting && floor>0)
                    {
                        // Recessed ribbed aprons connect these wider bays across the slab line.
                        Box(Flute,apron,a-.055f,b+.055f,foot-.43f,sill-.11f,z-.008f,z+.022f);
                        Box(Zinc,0xBBB9AB,a-.079f,b+.079f,foot-.456f,foot-.39f,z+.005f,z+.049f);
                        Face(Enamel,0xD1CBBA,x-.021f,x+.021f,foot-.39f,sill-.11f,z+.026f);
                    }
                }
            }

            // Heights below the entrance datum at d=.23 m, sampled from the district walk.
            // Interpolate only for the splash line and minor metalwork, never for collision.
            static readonly float[][] Grade =
            {
                new[]{1.911f,1.772f}, new[]{1.772f,1.507f},
                new[]{1.507f,1.499f,1.594f,1.689f,1.787f,1.922f,2.057f,2.191f,2.185f,2.145f,2.105f,2.065f,2.025f,1.985f,1.945f,1.905f,1.920f,2.015f,2.109f},
                new[]{2.109f,2.387f},
                new[]{2.380f,2.207f,2.034f,1.958f,1.918f,1.878f,1.839f,1.720f,1.587f,1.454f,1.321f,1.187f,1.054f,.921f,.788f,.655f},
                new[]{.655f,.514f,.398f,.356f,.35f,.35f,.35f,.35f,.35f,.35f,.35f,.35f,.35f,.35f,.35f}
            };

            float Drop(int wing,float x)
            {
                float[] g = Grade[wing];
                float u = x/length*(g.Length-1);
                int i = Mathf.Clamp((int)u,0,g.Length-2);
                return Mathf.Lerp(g[i],g[i+1],u-i);
            }

            void Foundation(int wing)
            {
                var g = Grade[wing];
                for(int i=1;i<g.Length;i++)
                {
                    float a=(i-1)*length/(g.Length-1), b=i+1==g.Length?length:i*length/(g.Length-1);
                    int j=finish.Count;
                    Face(Stone,Base,a,b,-2.54254f,0,.137f);
                    finish[j]=finish[j+1]=new Vector2(Stone,g[i-1]);
                    finish[j+2]=finish[j+3]=new Vector2(Stone,g[i]);
                }
                if(wing==0) Jamb(Stone,Base,0,-2.54254f,0,0,.137f);
                if(wing==5) Jamb(Stone,Base,length,-2.54254f,0,.137f,0);
                // Continuous coping and drip with open mitres between adjacent spans.
                Strip(0,length,-.112f,.022f,.126f,.215f,Cut,wing);
                Strip(0,length,Roof-.19f,Roof-.052f,.136f,.257f,Sand,wing);
                Strip(0,length,Roof-.052f,Roof,.003f,.303f,0x756E65,wing);
            }

            void Strip(float l,float r,float bottom,float top,float back,float z,int color,int wing)
            {
                Face(Zinc,color,l,r,bottom,top,z);
                Shelf(Zinc,color,l,r,top,back,z);
                Shelf(Zinc,color,l,r,bottom,z,back);
                if(wing==0) Jamb(Zinc,color,l,bottom,top,back,z);
                if(wing==5) Jamb(Zinc,color,r,bottom,top,z,back);
            }

            void Vent(float x)
            {
                Box(Stone,Cut,x-.385f,x+.385f,-.85f,-.432f,.129f,.162f);
                Face(Enamel,Seal,x-.331f,x+.331f,-.796f,-.486f,.170f);
                for(int i=0;i<5;i++)
                {
                    float y=-.757f+i*.055f;
                    Box(Zinc,0x65665F,x-.339f,x+.339f,y,y+.025f,.169f,.192f);
                }
            }

            void Pipe(int wing,float x)
            {
                float bottom=.29f-Drop(wing,x);
                const int facets=10;
                for(int k=0;k<facets;k++)
                {
                    float a=k*(Mathf.PI*2/facets), b=(k+1)*(Mathf.PI*2/facets);
                    Vector3 ra=(along*Mathf.Cos(a)+outside*Mathf.Sin(a))*.068f;
                    Vector3 rb=(along*Mathf.Cos(b)+outside*Mathf.Sin(b))*.068f;
                    var high=P(x,Roof-.12f,.298f);
                    var low=P(x,bottom+.17f,.298f);
                    var toe=P(x,bottom,.37f);
                    Q(Zinc,0x878B83,low+ra,low+rb,high+rb,high+ra);
                    Q(Zinc,0x777C76,toe+ra,toe+rb,low+rb,low+ra);
                    Q(Enamel,Seal,toe+rb,toe+ra,toe+ra*.08f,toe+rb*.08f);
                }
                for(int i=0;i<5;i++)
                {
                    float y=i*Pitch+.47f;
                    Box(Zinc,0x636861,x-.078f,x+.078f,y,y+.054f,.15f,.376f);
                }
            }

            void Stair(int side, int count, float drop, int paint)
            {
                const float step=.29f, end=1.01f, outer=1.52f, inner=.172f;
                float rise=drop/count, bottom=-drop-.24f;
                // Solid cheek with tread noses. The last riser intersects the sloping grass.
                Box(Stone,0x827F74,-end,end,bottom,-.047f,.132f,outer);
                Box(Stone,0xADA99C,-end-.015f,end+.015f,-.047f,-.012f,.136f,outer+.035f);
                for(int i=1;i<count;i++)
                {
                    float x0=side*(end+step*(i-1)), x1=side*(end+step*i);
                    float l=Mathf.Min(x0,x1), r=Mathf.Max(x0,x1), y=-rise*i-.012f;
                    Face(Stone,0x858075,l,r,bottom,y,outer);
                    Face(Stone,Base,r,l,bottom,y,inner);
                    Shelf(Stone,0xB1AC9F,l,r,y,inner,outer+.032f);
                    Jamb(Stone,0x8D897D,x1,i==count-1 ? bottom : y-rise,y,
                         side==1 ? outer : inner,side==1 ? inner : outer);
                    Face(Zinc,0xA5A293,l,r,y-.037f,y,outer+.032f);
                    Shelf(Stone,Base,l,r,y-.037f,outer+.032f,outer);
                }
                const float rail=.91f, edge=1.446f;
                // Side rails follow the actual pitch, with a return on the closed end.
                Bar(P(-side*.941f,rail,.25f),P(-side*.941f,rail,edge),.048f,paint);
                Bar(P(-side*.941f,rail,edge),P(side*.92f,rail,edge),.052f,paint);
                Bar(P(-side*.941f,.42f,edge),P(side*.92f,.42f,edge),.028f,paint);
                for(int j=0;j<6;j++)
                {
                    float x=side*(-.941f+j*.3722f);
                    Bar(P(x,-.018f,edge),P(x,rail,edge),j%5==0?.044f:.025f,paint);
                }
                for(int i=0;i<3;i++)
                {
                    float z=.25f+.395f*i;
                    Bar(P(-side*.941f,-.018f,z),P(-side*.941f,rail,z),.035f,paint);
                }
                float last=.92f+(count-1)*step;
                for(int i=1;i<count;i++)
                {
                    float x=side*(.92f+i*step), y=-i*rise;
                    Bar(P(x,y-.018f,edge),P(x,y+rail,edge),i%3==0 || i==count-1?.043f:.024f,paint);
                }
                for(int k=0;k<2;k++)
                {
                    float h=k==0?rail:.42f;
                    Bar(P(side*.92f,h,edge),P(side*last,h-rise*(count-1),edge),k==0?.046f:.031f,paint);
                }
                Bar(P(side*.92f,rail,.253f),P(side*last,rail-rise*(count-1),.253f),.046f,paint);
                Bar(P(side*last,-rise*(count-1)-.018f,.253f),P(side*last,rail-rise*(count-1),.253f),.037f,paint);
                Bar(P(side*.92f,-.018f,.253f),P(side*.92f,rail,.253f),.037f,paint);
            }

            void Entrance(int wing,int side,int count,float drop,int paint)
            {
                float saved = leftJoin;
                leftJoin=0;
                const float edge=1.017f;
                // Shallow independent bay straddles the bend at the mapped node.
                Jamb(Render,Cream,-edge,0,Roof,.115f,.212f);
                Jamb(Render,Cream,edge,0,Roof,.212f,.115f);
                Stack(-edge,edge,0,'N',wing,true);
                Face(Render,Sand,-edge,-.63f,0,2.16f,.212f);
                Face(Render,Sand,.63f,edge,0,2.16f,.212f);
                Face(Render,Sand,-edge,edge,2.16f,Pitch,.212f);
                // Protect the full 1.26 x 2.16 x .22 m proxy including its .11 m outward half.
                Face(Enamel,Seal,-.63f,.63f,0,2.16f,.123f);
                Box(Enamel,paint,-.68f,-.548f,0,2.16f,.119f,.248f);
                Box(Enamel,paint,.548f,.68f,0,2.16f,.119f,.248f);
                Box(Enamel,paint,-.68f,.68f,2.076f,2.217f,.122f,.249f);
                Box(Enamel,paint,-.533f,.533f,.031f,2.057f,.125f,.174f);
                Face(Glass,0x374852,-.422f,.422f,.814f,1.942f,.182f,wing*19+12);
                Box(Enamel,paint,-.043f,.043f,.81f,1.944f,.18f,.212f);
                Box(Enamel,paint,-.426f,.426f,1.62f,1.667f,.18f,.221f);
                Box(Zinc,0x8C9590,-.448f,.448f,1.931f,1.969f,.17f,.201f);
                Box(Zinc,0x8C9590,-.451f,-.413f,.803f,1.931f,.17f,.201f);
                Box(Zinc,0x8C9590,.413f,.451f,.803f,1.931f,.17f,.201f);
                Box(Enamel,Iron,-.43f,.43f,.314f,.66f,.17f,.188f);
                Box(Enamel,paint,-.399f,.399f,.345f,.629f,.183f,.207f);
                for (int i=0;i<3;i++)
                {
                    float y=.27f+i*.726f;
                    Box(Zinc,0xABA797,-.583f,-.513f,y,y+.135f,.147f,.261f);
                }
                Box(Enamel,paint,-.47f,.47f,.736f,.811f,.17f,.216f);
                Box(Zinc,0x9C9E93,-.479f,.479f,.064f,.235f,.17f,.19f);
                Box(Zinc,Lip,-.61f,.61f,-.015f,.037f,.12f,.314f);
                for(int i=0;i<2;i++)
                {
                    float y=.932f+.34f*i;
                    Box(Zinc,Lip,.418f,.477f,y,y+.051f,.167f,.281f);
                }
                Bar(P(.447f,.941f,.281f),P(.447f,1.321f,.281f),.033f,0xBABBAD);
                Box(Zinc,Iron,.785f,.907f,1.18f,1.409f,.199f,.267f);
                Box(Enamel,Chalk,.813f,.878f,1.221f,1.272f,.261f,.279f);
                // Metal hood, folded skirt, diagonal stays and a sealed light.
                Box(Zinc,0x929A93,-1.219f,1.219f,2.478f,2.554f,.150f,1.435f,true);
                Box(Enamel,paint,-1.242f,1.242f,2.371f,2.525f,1.398f,1.469f,true);
                Box(Zinc,0xC1BEB1,-1.246f,1.246f,2.52f,2.566f,1.383f,1.48f,true);
                for(int k=-1;k<=1;k+=2)
                {
                    float x=k*.904f;
                    Bar(P(x,1.895f,.221f),P(x,2.485f,1.155f),.055f,paint);
                    Bar(P(x,2.46f,.208f),P(x,2.46f,1.43f),.056f,paint);
                }
                Box(Enamel,0xD4CDB7,-.251f,.251f,2.397f,2.486f,.405f,.62f,true);
                Stair(side,count,drop,paint);
                leftJoin=saved;
            }

            // Individual schedules for the six street spans. P = wide shallow stack.
            // Rear entrance spacings suggest groups, but do not establish any opening.
            static readonly string[] Rhythm = { "DWN","DWPWD","DWNPDWNDPNWDPNW","WD","WDPWNDPNWDPN","NDWPNDWPWDND" };
            static readonly float[] First = { 1.79f,2.48f,2.51f,2.64f,2.61f,2.51f };
            static readonly float[] Last = { 7.79f,16.12f,48.68f,5.91f,39.75f,39.65f };

            public void Build(Vector3[] v)
            {
                Survey(v);
                for (int i=0; i<6; ++i)
                {
                    start=path[i]; along=dirs[i]; outside=front[i]; length=(path[i+1]-start).magnitude;
                    leftJoin=i==0 ? 0f : Vector3.Dot(front[i-1],along)/(1f+Vector3.Dot(front[i-1],outside));
                    rightJoin=i==5 ? 0f : Vector3.Dot(front[i+1],along)/(1f+Vector3.Dot(front[i+1],outside));
                    Foundation(i);
                    string run=Rhythm[i];
                    float spacing=(Last[i]-First[i])/(run.Length-1);
                    for (int j=0;j<run.Length;j++)
                    {
                        float x=First[i]+spacing*j;
                        float l=j>0 ? x-.5f*spacing : (i==0 || i==4 ? 0f : .965f);
                        float r=j<run.Length-1 ? x+.5f*spacing : (i==3 || i==5 ? length : length-.965f);
                        Stack(l,r,x,run[j],i);
                    }
                    if (i==0) Jamb(Render,Cream,0,0,Roof,0,Skin);
                    if (i==5) Jamb(Render,Cream,length,0,Roof,Skin,0);
                    switch (i)
                    {
                        case 0: Pipe(i,3.36f); Vent(5.3f); break;
                        case 1: Entrance(i,1,11,1.748f,Green); Vent(9.3f); break;
                        case 2: Entrance(i,-1,10,1.589f,Blue); Pipe(i,14.37f); Pipe(i,37.12f);
                            Vent(9.2f); Vent(25.6f); Vent(39.0f); break;
                        case 3: Entrance(i,-1,12,2.011f,Green); Pipe(i,7.67f); Vent(3.6f); break;
                        case 4: Pipe(i,17.82f); Pipe(i,31.3f); Vent(6.1f); Vent(23.0f); break;
                        case 5: Entrance(i,1,4,.558f,Blue); Pipe(i,17.70f); Pipe(i,40.95f); break;
                    }
                    station+=length;
                }
            }
        }
    }
}

using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Private elevation study. Original Q05 envelopes remain behind the relief.
    internal sealed class SchoolPanels : MonoBehaviour
    {
        const string Label = "U38 street elevations";
        Material surface;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q05_context" || part.transform.Find(Label)) return;
            var mf = part.GetComponent<MeshFilter>();
            var collider = part.GetComponent<MeshCollider>();
            var source = mf ? mf.sharedMesh : null;
            if (!source || !collider || !collider.sharedMesh || owned == null ||
                keys == null || keys.Length != 25 || keys[1] != "q05_concrete" ||
                keys[3] != "q05_shadow" || keys[4] != "q05_stone" ||
                keys[9] != "roof_129127758" || keys[10] != "roof_129127851" ||
                source.vertexCount != 4830 || source.subMeshCount != keys.Length ||
                (part.transform.position - new Vector3(-919,28,-656)).sqrMagnitude > 1e-6f)
            {
                Debug.LogWarning("[U38] Skipped incompatible Q05 context");
                return;
            }
            // Midway keeps the source vertices but changes triangle offsets.
            var v = source.vertices;
            if (!Matches(v, source.GetTriangles(1)))
            {
                Debug.LogWarning("[U38] Recheck wall anchors before installation");
                return;
            }
            var shader = Resources.Load<Shader>("SchoolPanels");
            if (!shader || !shader.isSupported)
            {
                Debug.LogWarning("[U38] SchoolPanels shader unavailable");
                return;
            }
            var root = new GameObject(Label) { layer = part.layer, isStatic = true };
            var owner = root.AddComponent<SchoolPanels>();
            root.transform.SetParent(part.transform, false);
            owner.surface = new Material(shader) { name = "U38 mineral paint and glass" };
            foreach (bool forty in new[] { true, false })
            {
                var b = new Elevation();
                b.Build(v, forty);
                var name = forty ? "U38 129127851" : "U38 129127758";
                var mesh = new Mesh {
                    name = name,
                    indexFormat = b.points.Count < 65535 ? IndexFormat.UInt16 : IndexFormat.UInt32
                };
                owned.Add(mesh);
                mesh.SetVertices(b.points);
                mesh.SetNormals(b.normals);
                mesh.SetColors(b.colors);
                mesh.SetUVs(0, b.uv);
                mesh.SetUVs(1, b.style);
                mesh.SetTriangles(b.indices, 0, true);
                var leaf = new GameObject(name) { layer = part.layer, isStatic = true };
                leaf.transform.SetParent(root.transform, false);
                leaf.AddComponent<MeshFilter>().sharedMesh = mesh;
                leaf.AddComponent<MeshRenderer>().sharedMaterial = owner.surface;
            }
        }

        static bool Matches(Vector3[] v, int[] visible)
        {
            bool At(int k, float x, float y, float z) =>
                (v[k] - new Vector3(x,y,z)).sqrMagnitude < 1e-6f;
            if (!At(775,-44.55190f,-3.65015f,-145.82317f) ||
                !At(774,-38.66003f,-3.65015f,-144.06432f) ||
                !At(780,24.14740f,-3.65015f,-125.37377f) ||
                !At(786,20.60638f,-3.65015f,-113.47372f) ||
                !At(788,24.14740f,10.94985f,-125.37377f) ||
                !At(697,45.42297f,-2.65038f,-118.96177f) ||
                !At(696,57.61916f,-2.65038f,-115.34389f) ||
                !At(702,54.14885f,-2.65038f,-103.67760f) ||
                !At(721,33.57441f,-2.65038f,-79.16505f) ||
                !At(720,39.51342f,-2.65038f,-99.11350f) ||
                !At(698,45.42297f,11.94962f,-118.96177f)) return false;
            var active = new HashSet<int>(visible);
            foreach (int start in new[] { 696,702,720,726,774,780,786 })
                for (int j = start; j < start + 6; ++j)
                    if (!active.Contains(j)) return false;
            return true;
        }

        void OnDestroy()
        {
            if (!surface) return;
            if (Application.isPlaying) Destroy(surface);
            else DestroyImmediate(surface);
        }

        sealed class Elevation
        {
            public readonly List<Vector3> points = new(32000), normals = new(32000);
            public readonly List<Vector4> uv = new(32000), style = new(32000);
            public readonly List<Color32> colors = new(32000);
            public readonly List<int> indices = new(48000);

            const int Stucco = 0, Drips = 1, Stone = 2, Glass = 3, Paint = 4,
                      Metal = 5, Ribbed = 6, Recess = 7;
            const int Ivory = 0xE8E5D9, Cement = 0xBCB3A0, Chalk = 0xD2CCBB,
                      Zinc = 0x949E9E, Slate = 0x58605E, Iron = 0x454D4A,
                      Verge = 0x817B70, Shade = 0x353D3E, Pane = 0x586D75;
            const float Floor = 2.92f, Face = .155f, Top = 14.53f;
            Vector3 origin, along, outward, leftJoin, rightJoin;
            bool joinLeft, joinRight;
            float length, seed, baseLeft, baseRight, rampStart, rampEnd;
            int accent;
            bool warm;

            // Local coordinates (station, height over the source base, outward offset).
            static Vector3 P(float u, float h, float d) => new(u,h,d);
            Vector3 Project(Vector3 a)
            {
                // The two faces at each shared corner terminate on the same bisector.
                var axis = a.x < .0001f ? leftJoin : a.x > length-.0001f ? rightJoin : outward;
                return origin + along*a.x + Vector3.up*a.y + axis*a.z;
            }
            void Quad(int kind, int rgb, Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                int k = points.Count;
                var A = Project(a);
                var B = Project(b);
                var C = Project(c);
                Vector3 normal = Vector3.Cross(B-A,C-A).normalized;
                var color = new Color32((byte)(rgb>>16),(byte)(rgb>>8),(byte)rgb,255);
                void Add(Vector3 local, Vector3 position, float s, float t)
                {
                    points.Add(position);
                    normals.Add(normal);
                    colors.Add(color);
                    uv.Add(new Vector4(local.x,local.y,s,t));
                    float grade = Mathf.Lerp(baseLeft,baseRight,(local.x-rampStart)/(rampEnd-rampStart));
                    style.Add(new Vector4(kind,seed,local.y-grade,local.z));
                }
                Add(a,A,0,0); Add(b,B,0,1); Add(c,C,1,1); Add(d,Project(d),1,0);
                indices.Add(k); indices.Add(k+1); indices.Add(k+2);
                indices.Add(k); indices.Add(k+2); indices.Add(k+3);
            }

            void Sheet(int kind, int rgb, float l, float r, float low, float high, float face)
            {
                Quad(kind,rgb,P(l,low,face),P(l,high,face),P(r,high,face),P(r,low,face));
            }

            // Wall-backed parts omit only the hidden rear. Freestanding rails are closed.
            void Box(int kind, int rgb, float l, float r, float b, float t, float back, float f,
                     bool rear = false)
            {
                Sheet(kind,rgb,l,r,b,t,f);
                if (!joinLeft || l>.0001f)
                    Quad(kind,rgb,P(l,b,back),P(l,t,back),P(l,t,f),P(l,b,f));
                if (!joinRight || r<length-.0001f)
                    Quad(kind,rgb,P(r,b,f),P(r,t,f),P(r,t,back),P(r,b,back));
                Quad(kind,rgb,P(l,t,f),P(l,t,back),P(r,t,back),P(r,t,f));
                Quad(kind,rgb,P(l,b,back),P(l,b,f),P(r,b,f),P(r,b,back));
                if (rear) Sheet(kind,rgb,r,l,b,t,back);
            }

            // Four sloped surfaces form either a panel arris or a window reveal.
            void Rim(int kind, int rgb, float l, float r, float b, float t,
                     float margin, float outer, float inner)
            {
                var a = P(l,b,outer); var e = P(l+margin,b+margin,inner);
                var c = P(l,t,outer); var g = P(l+margin,t-margin,inner);
                var d = P(r,t,outer); var h = P(r-margin,t-margin,inner);
                var f = P(r,b,outer); var j = P(r-margin,b+margin,inner);
                Quad(kind,rgb,a,c,g,e);
                Quad(kind,rgb,c,d,h,g);
                Quad(kind,rgb,d,f,j,h);
                Quad(kind,rgb,f,a,e,j);
            }

            void Sash(float x, float w, float b, float t, int id, bool stair, bool tall)
            {
                float l = x-w*.5f, r = x+w*.5f;
                int frame = stair ? 0xCBD3CA : id%11 == 3 ? 0x9D8468 :
                    id%7 == 2 ? 0xD2C3A5 : id%13 == 1 ? 0xB8BDB6 : Ivory;
                Rim(Stucco,Chalk,l,r,b,t,.033f,Face,.043f);
                l += .033f; r -= .033f; b += .033f; t -= .033f;
                Sheet(Glass,Pane,l,r,b,t,.043f);
                const float trim = .067f;
                Box(Paint,frame,l,l+trim,b,t,.043f,.101f);
                Box(Paint,frame,r-trim,r,b,t,.043f,.101f);
                Box(Paint,frame,l+trim,r-trim,t-trim,t,.043f,.101f);
                Box(Paint,frame,l+trim,r-trim,b,b+trim,.043f,.101f);
                bool triple = w > 1.81f && !tall;
                float split = x+w*(triple ? -.163f : (id%3==0 ? -.119f : .107f));
                Box(Paint,frame,split-.032f,split+.032f,b+trim,t-trim,.043f,.092f);
                if (triple)
                    Box(Paint,frame,x+w*.163f-.032f,x+w*.163f+.032f,b+trim,t-trim,.043f,.092f);
                if (stair || id%6 == 2 || tall)
                {
                    float y = tall ? b+.74f : t-.42f;
                    Box(Paint,frame,l+trim,r-trim,y-.026f,y+.026f,.092f,.109f);
                }
                // Folded sheet-metal drip and nose, dark underside at the plaster line.
                Box(Metal,Slate,l-.096f,r+.096f,b-.108f,b-.04f,.135f,.206f);
                Quad(Metal,0xC0C2B9,P(l-.11f,b-.06f,.266f),P(l-.11f,b,.102f),
                     P(r+.11f,b,.102f),P(r+.11f,b-.06f,.266f));
                Box(Metal,0xA7ADAA,l-.11f,r+.11f,b-.106f,b-.06f,.205f,.266f);
            }

            void Panel(float l, float r, int row, float x, float width, int id, int paint,
                       bool balcony = false, bool stair = false, bool door = false)
            {
                seed = ((id*73 + 437)%997)/997f;
                float b = row*Floor, t = row==4 ? Top : b+Floor;
                const float bevel = .0175f;
                Rim(Stone,0x918B7F,l,r,b,t,bevel,.133f,Face);
                l+=bevel; r-=bevel; b+=bevel; t-=bevel;
                if (door || width==0)
                {
                    Sheet(Stucco,paint,l,r,b,t,Face);
                    return;
                }
                float left = x-width*.5f, right = x+width*.5f;
                float sill = row*Floor+(balcony ? .193f : stair ? .565f : warm ? .842f : .805f);
                float lintel = row*Floor+(stair ? 2.1f : warm ? 2.312f : 2.355f);
                Sheet(Stucco,paint,l,left,b,t,Face);
                Sheet(Stucco,paint,right,r,b,t,Face);
                Sheet(Drips,paint,left,right,b,sill,Face);
                Sheet(Stucco,paint,left,right,lintel,t,Face);
                Sash(x,width,sill,lintel,id,stair,balcony);
            }

            void Balcony(float x, float w, int row, int stack, bool enclosed)
            {
                float y = row*Floor+.04f;
                float l = x-w*.5f, r = x+w*.5f, d = warm ? 1.006f : .927f;
                int infill = stack%3==1 ? (warm ? 0x9A6D58 : 0x668280) :
                             (row+stack)%4==2 ? 0xA9A290 : warm ? 0xC9B79C : 0xB0BDB7;
                int bar = enclosed ? (stack%2==0 ? Ivory : 0xB3AE9B) : Iron;
                Box(Stone,0x9E978A,l-.044f,r+.044f,y-.135f,y,.143f,d+.025f);
                Box(Metal,Zinc,l-.052f,r+.052f,y-.074f,y+.008f,d+.025f,d+.053f);
                // Setbacks leave a line of daylight below the steel screen.
                float lo = y+(enclosed ? .008f : .128f), hi = y+.94f;
                Box(Ribbed,infill,l+.024f,r-.024f,lo,hi,d-.04f,d,true);
                foreach (float s in new[] { l, r })
                {
                    Box(Ribbed,infill,s-.019f,s+.019f,lo,hi,Face,d-.045f,true);
                    Box(Paint,bar,s-.026f,s+.026f,y,enclosed ? y+2.775f : y+1.083f,
                        d-.045f,d+.012f,true);
                    Box(Metal,bar,s-.026f,s+.026f,y+1.035f,y+1.085f,Face,d-.045f,true);
                }
                Box(Paint,bar,l-.033f,r+.033f,y+1.035f,y+1.09f,d-.06f,d+.032f,true);
                if (!enclosed)
                {
                    for (int j=1; j<6; ++j)
                    {
                        float u = l+w*j/6;
                        Box(Paint,bar,u-.013f,u+.013f,y+.008f,y+1.035f,d,d+.024f,true);
                    }
                    Box(Metal,bar,l,r,lo-.034f,lo,d-.044f,d+.014f,true);
                    return;
                }
                // Winter glazing, opaque study glass. Side panes are perpendicular to the street.
                float head = y+2.767f;
                if (row==4)
                    Box(Metal,Slate,l-.05f,r+.05f,head,head+.05f,Face,d+.052f);
                int count = warm ? 4 : 3;
                for (int j=0; j<count; ++j)
                {
                    float a = l+w*j/count;
                    Sheet(Glass,0x68808A,a,a+w/count,hi,head,d-.017f);
                    if (j>0)
                        Box(Paint,bar,a-.023f,a+.023f,hi,head,d-.027f,d+.018f,true);
                }
                Quad(Glass,Pane,P(l,hi,Face),P(l,head,Face),P(l,head,d-.025f),P(l,hi,d-.025f));
                Quad(Glass,Pane,P(r,hi,d-.025f),P(r,head,d-.025f),P(r,head,Face),P(r,hi,Face));
                Box(Paint,bar,l,r,head-.055f,head,d-.038f,d+.023f,true);
                if ((row+stack)%3==0)
                    Box(Paint,bar,l,r,head-.41f,head-.37f,d+.018f,d+.041f,true);
            }
            void Begin(Vector3 a, Vector3 b, float leftGrade, float rightGrade,
                       Vector3? prev = null, Vector3? next = null, float start = 0, float end = 0)
            {
                origin = a;
                length = (b-a).magnitude;
                along = (b-a)/length;
                outward = Vector3.Cross(Vector3.up,along);
                Vector3 Miter(Vector3 direction)
                {
                    var other = Vector3.Cross(Vector3.up,direction.normalized);
                    return (outward+other)/(1+Vector3.Dot(outward,other));
                }
                joinLeft = prev.HasValue; joinRight = next.HasValue;
                leftJoin = joinLeft ? Miter(a-prev.Value) : outward;
                rightJoin = joinRight ? Miter(next.Value-b) : outward;
                baseLeft = leftGrade; baseRight = rightGrade;
                rampStart = start; rampEnd = end>start ? end : length;
                seed = warm ? .35f : .76f;
                // Foundations extend into the original ground, never past the cache bottom.
                Box(Stone,Verge,0,length,-1.496f,.008f,.012f,.167f);
                Box(Stone,0xA19A8D,0,length,.008f,.112f,.146f,.186f);
                Box(Metal,Slate,0,length,.106f,.133f,.144f,.198f);
                Box(Recess,0x605D54,0,length,Top-.22f,Top-.075f,Face,.169f);
                Box(Stone,Chalk,0,length,Top-.152f,Top,.146f,.239f);
                Box(Metal,warm ? 0x885349 : 0x8A928E,0,length,Top-.078f,Top,.239f,.269f);
            }

            void Edge(float x)
            {
                Box(Stucco,Chalk,x-.091f,x+.091f,.134f,Top-.22f,.013f,.192f);
            }

            void Vent(float x)
            {
                Box(Recess,Shade,x-.342f,x+.342f,-.29f,-.064f,.166f,.18f);
                for (int k=0; k<4; ++k)
                {
                    float y = -.264f+k*.051f;
                    Box(Metal,0x8A8D84,x-.309f,x+.309f,y,y+.019f,.18f,.203f);
                }
            }

            void Leader(float x, float grade)
            {
                // Faceted zinc leader with socket collars, wall ties and a darker boot.
                void Pipe(float b, float t, float radius, int rgb)
                {
                    const int count = 10;
                    Vector3 Point(int k, float y)
                    {
                        float a = 2*Mathf.PI*k/count;
                        return P(x+Mathf.Sin(a)*radius,y,.255f+Mathf.Cos(a)*radius);
                    }
                    for (int k=0; k<count; ++k)
                        Quad(Metal,rgb,Point(k,b),Point(k,t),Point(k+1,t),Point(k+1,b));
                }
                float low = grade+.17f;
                Pipe(low,.66f,.067f,Slate);
                Pipe(.66f,Top-.19f,.059f,Zinc);
                Pipe(Top-.19f,Top-.026f,.084f,Slate);
                for (int j=0; j<5; ++j)
                {
                    float y = j*Floor+.655f;
                    Pipe(y,y+.068f,.072f,0x747F7D);
                    Box(Metal,Slate,x-.031f,x+.031f,y+.012f,y+.056f,Face,.197f);
                }
                Pipe(low-.037f,low,.075f,Iron);
            }

            void Entry(float x, float foot)
            {
                // Preserve the marker axis. A tall transom absorbs the difference between
                // the fixed proxy base and grade. No opening, steps or walkable geometry.
                float threshold = foot+.115f, head = threshold+2.08f;
                int enamel = warm ? 0x586963 : 0x476968;
                float cap = 2.29f;
                Box(Stone,Verge,x-1.065f,x+1.065f,foot-.075f,cap,.121f,.213f);
                Box(Recess,Shade,x-.807f,x+.807f,threshold,cap-.078f,.213f,.229f);
                Box(Paint,enamel,x-.727f,x+.727f,threshold,head,.229f,.262f);
                Box(Metal,Iron,x-.723f,x+.723f,head,head+.058f,.229f,.278f);
                Box(Metal,Zinc,x-.731f,x+.731f,threshold+.016f,threshold+.185f,.262f,.278f);
                Box(Metal,Iron,x+.228f,x+.253f,threshold+.185f,head,.262f,.274f);
                Sheet(Glass,Pane,x-.61f,x+.116f,threshold+.99f,head-.132f,.277f);
                Box(Metal,Zinc,x+.135f,x+.165f,threshold+.82f,threshold+1.215f,.263f,.332f);
                if (cap-head>.2f)
                {
                    Sheet(Glass,Pane,x-.715f,x+.715f,head+.062f,cap-.102f,.251f);
                    Box(Paint,enamel,x-.031f,x+.031f,head+.058f,cap-.078f,.231f,.28f);
                }
                Box(Stone,0x8E8A7F,x-.867f,x+.867f,foot-.09f,threshold,.209f,.406f);
                Box(Stone,Chalk,x-1.246f,x+1.246f,cap-.026f,cap+.103f,.136f,.903f);
                Box(Metal,accent,x-1.27f,x+1.27f,cap+.03f,cap+.132f,.903f,.938f);
                foreach (int s in new[] { -1,1 })
                {
                    float u = x+s*.915f;
                    Box(Paint,accent,u-.052f,u+.052f,threshold,cap-.06f,.213f,.268f);
                    Box(Metal,Iron,u-.036f,u+.036f,cap-.144f,cap-.026f,.246f,.774f);
                }
            }

            void Boulevard(Vector3 node)
            {
                float entry = Vector3.Dot(node-origin,along);
                // Midpoints between the four mapped courtyard entries set the section breaks.
                float[] cuts = { 0,19.085f,36.387f,53.684f,length };
                float[] first = { 0,3.98f,7.84f,10.56f,13.48f,16.28f,19.085f };
                for (int s=0; s<4; ++s)
                {
                    float u = cuts[s], step = (cuts[s+1]-u)/6;
                    if (s>0)
                    {
                        Box(Stone,0x9D9181,u-.054f,u+.054f,.135f,Top-.22f,.124f,.193f);
                        if (s!=2) Leader(u,s==1 ? -1.351f : -.564f);
                    }
                    for (int k=0; k<6; ++k)
                    {
                        float a = s==0 ? first[k] : u+k*step;
                        float b = s==0 ? first[k+1] : u+(k+1)*step;
                        bool entrance = s==0 && k==1;
                        float x = entrance ? entry : (a+b)*.5f;
                        bool stack = (k==1 || k==4) && !entrance;
                        float w = k==0 || k==5 ? 1.98f : k==2 || k==3 ? 1.365f : 1.54f;
                        for (int j=0; j<5; ++j)
                        {
                            int id = 35*s+5*k+j;
                            bool balcony = stack && j!=0;
                            int paint = stack ? 0xAF9D87 : (k==2 || k==3) ? 0xC9BEA6 :
                                        id%19==0 ? 0xC9C0AC : Cement;
                            Panel(a,b,j,x,balcony ? 1.925f : w,id,paint,balcony,false,entrance && j==0);
                            if (balcony)
                            {
                                int stackID = 2*s+(k==1 ? 0 : 1);
                                bool closed = (stackID*9+j*7)%11<4;
                                Balcony(x,2.475f,j,stackID,closed);
                            }
                        }
                        if (k==0 || k==3) Vent(x);
                    }
                }
                Edge(.091f); Edge(length-.091f);
                Leader(.44f,-1.351f);
                Leader(length-.44f,-.35f);
                Entry(entry,-1.351f);
            }

            void Return(bool turn)
            {
                // Two unequal widths on the warm end. The pale end has a solid middle pier.
                float[] cuts = turn
                    ? new[] { 0,2.34f,5.43f,8.96f,length }
                    : new[] { 0,3.30f,6.361f,9.42f,length };
                for (int k=0; k<4; ++k)
                {
                    float l = cuts[k], r = cuts[k+1];
                    bool opening = turn ? k==1 || k==3 : k==0 || k==3;
                    float x = (l+r)*.5f;
                    for (int j=0; j<5; ++j)
                    {
                        int paint = opening ? (warm ? 0xC5BAA6 : 0xC6C4B5)
                            : (warm ? Cement : 0xB5B4A8);
                        Panel(l,r,j,x,opening ? (turn && k==3 ? 1.95f : 1.47f) : 0,
                              251+5*k+j,paint);
                    }
                    if (opening) Vent(x);
                }
                float axis = cuts[2];
                Box(Stone,accent,axis-.146f,axis+.146f,.134f,Top-.224f,.129f,.192f);
                Box(Paint,Chalk,axis-.053f,axis+.053f,.134f,Top-.222f,.192f,.213f);
                Edge(.091f); Edge(length-.091f);
                if (!turn) Leader(length-.456f,-1.224f);
            }

            void Passage(Vector3 node)
            {
                float entry = Vector3.Dot(node-origin,along);
                float a = entry-1.665f, b = entry+1.665f;
                for (int side=0; side<2; ++side)
                {
                    float off = side==0 ? 0 : b;
                    float step = side==0 ? a/5 : (length-b)/5;
                    for (int k=0; k<5; ++k)
                    {
                        int pair = side==0 ? k : 4-k;
                        float l = off+k*step, r = off+(k+1)*step;
                        float x = (l+r)*.5f+(side==0 ? .134f : -.134f);
                        float w = pair==1 || pair==3 ? 2.075f : 1.515f;
                        for (int j=0; j<5; ++j)
                        {
                            bool balcony = pair==1 && j>0;
                            int paint = pair==1 ? 0xA9B3A9 : pair==4 ? 0xC7C5B8 : 0xBCB9AB;
                            Panel(l,r,j,x,balcony ? 2.1f : w,340+side*50+k*5+j,paint,balcony);
                            if (balcony) Balcony(x,2.91f,j,8+side,(j+side)%3!=0);
                        }
                        if (pair==0 || pair==3) Vent(x);
                    }
                }
                for (int j=0; j<5; ++j)
                    Panel(a,b,j,entry,1.68f,440+j,0x91A19A,false,true,j==0);
                Edge(.091f); Edge(length-.091f);
                Edge(a); Edge(b);
                Leader(.54f,-.350f); Leader(length-.55f,-1.33f);
                Entry(entry,-.414f);
            }

            // Source vertex IDs, not post-Midway triangle offsets. Do not translate twice.
            public void Build(Vector3[] v, bool forty)
            {
                warm = forty;
                accent = warm ? 0x97594D : 0x64827E;
                if (forty)
                {
                    Begin(v[775],v[780],-1.351f,-.35f,next:v[786],start:36.9f,end:58.1f);
                    Boulevard(v[774]);
                    Begin(v[780],v[786],-.35f,-.35f,prev:v[775]);
                    Return(true);
                }
                else
                {
                    Begin(v[721],v[697],-.35f,-1.35f,next:v[696],start:19.56f,end:40.67f);
                    Passage(v[720]);
                    Begin(v[697],v[696],-1.35f,-1.224f,v[721],v[702]);
                    Return(false);
                    // Only the first 2.45 m of the east return project past the next
                    // envelope in lenina-8. Stop at a vertical joint before the occlusion.
                    Begin(v[696],v[696]+(v[702]-v[696]).normalized*2.45f,-1.224f,-1.107f,prev:v[697]);
                    for (int j=0; j<5; ++j)
                        Panel(0,length,j,1.23f,0,510+j,Cement);
                    Edge(.091f); Edge(length-.091f);
                }
            }
        }
    }
}

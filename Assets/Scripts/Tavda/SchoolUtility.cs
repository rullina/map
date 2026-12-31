using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Private Q01 visual option. No terrain, physics, study or source mesh edits.
    internal sealed class SchoolUtility : MonoBehaviour
    {
        const string Root = "U48 wooden supports";
        const string Roads = "q01_roads_seams_nw";
        static readonly Vector3 Origin = new Vector3(-1219f, 35.626f, -356f);
        // Gate 2047562343 in road-local space. All five feet lie on the same flat.
        static readonly Vector3 Gate = new Vector3(-10.5f, .37324f, 39.54f);
        static readonly Vector3 Along = new Vector3(.96273877f, 0, .27043310f);
        static readonly Vector3 Street = new Vector3(-.27043310f, 0, .96273877f);
        static readonly Vector3 Y = Vector3.up;
        static Vector3 At(float s, float t) => Gate + s * Along + t * Street;

        // s along улица Пушкина, t out from the gate, then height, top offsets,
        // butt and tip radii, bow along the street. Artistic dimensions in metres.
        readonly struct Pole
        {
            public readonly Vector3 foot, lean;
            public readonly float height, butt, tip, bow;
            public Pole(float s, float t, float h, float ds, float dt, float r, float end, float curve)
            {
                foot = At(s, t);
                lean = Along * ds + Street * dt;
                height = h; butt = r; tip = end; bow = curve;
            }

            public Vector3 Point(float h)
            {
                float f = h / height;
                return foot + h * Y + f * lean + 4f * f * (1f - f) * bow * Along;
            }
            public float R(float h) => Mathf.Lerp(butt, tip, h / height);
        }

        static readonly Pole Fork = new Pole(-54f, 12.93f, 8.05f, .09f, -.84f, .129f, .086f, -.029f);
        static readonly Pole West = new Pole(-22.3f, 12.17f, 8.54f, .12f, -.19f, .131f, .089f, .052f);
        static readonly Pole East = new Pole(27.36f, 13.24f, 8.82f, -.52f, .12f, .142f, .097f, -.036f);
        static readonly Pole Lean = new Pole(22.65f, 1.65f, 6.74f, -.13f, -.54f, .115f, .076f, .033f);
        static readonly Vector3 Stay = At(-54.06f, 10.81f);

        static Color Tint(byte r, byte g, byte b) => ((Color)new Color32(r,g,b,255)).linear;
        static readonly Color Iron = Tint(70, 60, 51), Tie = Tint(58, 49, 42),
            Zinc = Tint(114, 113, 105), Glaze = Tint(112, 128, 127),
            Concrete = Tint(185, 176, 157), Cable = Tint(49, 47, 46);

        Shader finish;
        MeshRenderer supports, spans;
        Material solid, strand;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != Roads || !SchoolLook.Active || owned == null ||
                keys == null || keys.Length != 9 || keys[0] != "gravel_road" ||
                keys[7] != "sidewalk_grey" || keys[8] != "unpaved_estimate" ||
                (part.transform.position - Origin).sqrMagnitude > .000001f ||
                part.transform.Find(Root)) return;
            var filter = part.GetComponent<MeshFilter>();
            var view = part.GetComponent<MeshRenderer>();
            var source = filter ? filter.sharedMesh : null;
            // SchoolTracks can already have appended its own slot.
            if (!view || !source || !owned.Contains(source) || source.vertexCount != 3438 || source.subMeshCount < 9 ||
                source.GetIndexCount(0) != 459 || source.GetIndexCount(7) != 522) return;
            var shader = Resources.Load<Shader>("SchoolUtility");
            if (!shader || !shader.isSupported)
            {
                Debug.LogWarning("[School40] U48 skipped. Check Resources/SchoolUtility.shader.", part);
                return;
            }

            var body = new Batch();
            var line = new Batch();
            body.Timber(Fork, -.19f, Tint(114, 98, 81), .16f);
            body.Bracing();
            body.Footed(West, 1.41f, Tint(106, 94, 80), .39f);
            body.Footed(East, 1.72f, Tint(125, 110, 93), .68f);
            body.Footed(Lean, 1.22f, Tint(132, 118, 101), .82f);
            // A small side fixing only. The destination of the fine gate lead is unknown.
            body.Pin(Lean, .94f, 1f, false);
            foreach (int sign in new[] { -1, 1 })
            {
                bool thin = sign > 0;
                float drop = thin ? .30f : .71f;
                Vector3 a = body.Pin(Fork, drop, sign, true);
                Vector3 b = body.Pin(West, drop, sign, true);
                Vector3 c = body.Pin(East, drop, sign, true);
                float diameter = thin ? .012f : .023f;
                line.Span(a, b, thin ? .42f : .64f, diameter, 32);
                line.Span(b, c, thin ? .83f : 1.16f, diameter, 52);
            }

            var node = new GameObject(Root) { layer = part.layer, isStatic = true };
            node.SetActive(false);
            node.transform.SetParent(part.transform, false);
            var owner = node.AddComponent<SchoolUtility>();
            owner.finish = shader;
            owner.supports = body.Attach(node, owned, view.enabled, false);
            var wires = new GameObject("U48 two spans") { layer = part.layer, isStatic = true };
            wires.transform.SetParent(node.transform, false);
            owner.spans = line.Attach(wires, owned, view.enabled, true);
            node.SetActive(true);
        }

        // A discarded, never-enabled district owns the meshes but needs no materials.
        void OnEnable()
        {
            if (solid || !finish || !supports || !spans) return;
            solid = new Material(finish) { name = "U48 timber and fittings" };
            strand = new Material(finish) { name = "U48 aerial cable", renderQueue = (int)RenderQueue.Transparent };
            strand.SetInt("_Dst", (int)BlendMode.OneMinusSrcAlpha);
            strand.SetInt("_Write", 0);
            strand.SetInt("_Cull", (int)CullMode.Off);
            strand.SetOverrideTag("RenderType", "Transparent");
            strand.SetShaderPassEnabled("ShadowCaster", false);
            strand.SetShaderPassEnabled("DepthOnly", false);
            strand.SetShaderPassEnabled("DepthNormals", false);
            supports.sharedMaterial = solid;
            spans.sharedMaterial = strand;
        }

        void OnDestroy()
        {
            Release(solid);
            Release(strand);
        }

        static void Release(Material mat)
        {
            if (!mat) return;
            if (Application.isPlaying) Destroy(mat);
            else DestroyImmediate(mat);
        }

        sealed class Batch
        {
            readonly List<Vector3> p = new List<Vector3>(), n = new List<Vector3>();
            readonly List<Vector4> data = new List<Vector4>();
            readonly List<Color> tint = new List<Color>();
            readonly List<int> indices = new List<int>();

            int V(Vector3 point, Vector3 normal, Color color, Vector4 uv = default)
            {
                p.Add(point); n.Add(normal); data.Add(uv); tint.Add(color);
                return p.Count - 1;
            }

            void Tri(int a, int b, int c)
            {
                indices.Add(a); indices.Add(b); indices.Add(c);
            }

            void Quad(int a, int b, int c, int d)
            {
                Tri(a, b, c); Tri(a, c, d);
            }

            void Bridge(int a, int b, int sides)
            {
                for (int i = 0; i < sides; ++i) Quad(a+i, a+i+1, b+i+1, b+i);
            }

            void Cap(int start, int sides, Vector3 center, Vector3 normal, Color color, bool top, int stride = 1)
            {
                int k = V(center, normal, color);
                for (int i = 0; i < sides; ++i) V(p[start+i*stride], normal, color);
                for (int i = 0; i < sides; ++i)
                {
                    int j = k + 1 + i, next = k + 1 + (i+1)%sides;
                    if (top) Tri(k, j, next);
                    else Tri(k, next, j);
                }
            }

            // Ring order satisfies cross(u,v) = axis, including the backs and end grain.
            void Rod(Vector3 a, Vector3 b, float r, Color color, int sides = 8)
            {
                Vector3 axis = (b-a).normalized;
                Vector3 u = Vector3.Cross(axis, Mathf.Abs(axis.y) < .9f ? Y : Along).normalized;
                Vector3 v = Vector3.Cross(axis, u);
                int start = p.Count;
                for (int end = 0; end < 2; ++end)
                    for (int i = 0; i <= sides; ++i)
                    {
                        float d = (i%sides) * (2f*Mathf.PI/sides);
                        Vector3 outward = Mathf.Cos(d)*u + Mathf.Sin(d)*v;
                        V((end == 0 ? a : b) + r*outward, outward, color);
                    }
                int last = start + sides + 1;
                Bridge(start, last, sides);
                Cap(start, sides, a, -axis, color, false);
                Cap(last, sides, b, axis, color, true);
            }

            public void Timber(Pole pole, float low, Color color, float seed)
            {
                const int sides = 16;
                int first = p.Count, prev = first;
                // Slight ovality and a worn lip on the cut. The seam shares its position.
                for (int k = 0; k <= 11; ++k)
                {
                    bool lip = k == 11;
                    float h = lip ? pole.height : Mathf.Lerp(low, pole.height-.018f, k*.1f);
                    Vector3 center = pole.Point(h);
                    Vector3 slope = (pole.lean + 4f*pole.bow*(1-2*h/pole.height)*Along)/pole.height;
                    int ring = p.Count;
                    for (int i = 0; i <= sides; ++i)
                    {
                        float x = (float)i/sides;
                        float d = 2f*Mathf.PI*((i%sides)/(float)sides + seed);
                        Vector3 outDir = Mathf.Cos(d)*Along - Mathf.Sin(d)*Street;
                        float r = pole.R(h) * (1 + .024f*Mathf.Sin(3*d+.31f*h) + .012f*Mathf.Cos(7*d+seed));
                        float ny = (pole.butt-pole.tip)/pole.height - Vector3.Dot(outDir, slope);
                        Vector3 normal = (outDir + Y*(ny + (lip ? .65f : 0))).normalized;
                        V(center + outDir*(r - (lip ? .011f : 0)), normal, color, new Vector4(x,h,1,seed));
                    }
                    if (k > 0) Bridge(prev, ring, sides);
                    prev = ring;
                }
                Cap(first, sides, pole.Point(low), -Y, color*.6f, false);
                Cap(prev, sides, pole.Point(pole.height), Y, color*1.16f, true);
            }

            public void Bracing()
            {
                // One raking leg into the west timber, pinned through the lap.
                const float join = 7.03f;
                Vector3 delta = Fork.Point(join) - .047f*Street - Stay;
                var strut = new Pole(-54.06f, 10.81f, join, Vector3.Dot(delta, Along),
                                     Vector3.Dot(delta, Street), .105f, .071f, .019f);
                Timber(strut, -.18f, Tint(101, 86, 72), .57f);
                Vector3 joint = Fork.Point(join-.19f) - .048f*Street;
                Rod(joint-.142f*Along, joint+.142f*Along, .018f, Iron);
                for (int sign = -1; sign <= 1; sign += 2)
                {
                    Vector3 side = sign*Along;
                    Rod(joint+.058f*side, joint+.114f*side, .043f, Tie, 10);
                    Rod(joint+.114f*side, joint+.132f*side, .031f, Zinc, 6);
                }
            }

            public void Footed(Pole pole, float high, Color color, float seed)
            {
                Timber(pole, .165f, color, seed);
                // A chamfered concrete sister post in contact with the timber.
                float back = pole.butt-.022f, front = back+.193f;
                const float w = .103f, cut = .013f;
                var loop = new[] {
                    new Vector2(-w+cut,back), new Vector2(-w,back+cut),
                    new Vector2(-w,front-cut), new Vector2(-w+cut,front),
                    new Vector2(w-cut,front), new Vector2(w,front-cut),
                    new Vector2(w,back+cut), new Vector2(w-cut,back)
                };
                Vector3 bottom = pole.Point(-.21f), top = pole.Point(high);
                int start = p.Count;
                float run = 0;
                for (int i = 0; i < loop.Length; ++i)
                {
                    Vector2 a = loop[i], b = loop[(i+1)%loop.Length];
                    Vector3 u = Along*a.x + Street*a.y, v = Along*b.x + Street*b.y;
                    Vector3 normal = Vector3.Cross(v-u,top-bottom).normalized;
                    float next = run + (v-u).magnitude;
                    int j = V(bottom+u,normal,Concrete,new Vector4(run,-.21f,2,seed));
                    V(bottom+v,normal,Concrete,new Vector4(next,-.21f,2,seed));
                    V(top+v,normal,Concrete,new Vector4(next,high,2,seed));
                    V(top+u,normal,Concrete,new Vector4(run,high,2,seed));
                    Quad(j,j+1,j+2,j+3);
                    run = next;
                }
                Vector3 mid = Street*((back+front)*.5f);
                Cap(start,8,bottom+mid,-Y,Concrete,false,4);
                Cap(start+3,8,top+mid,Y,Concrete,true,4);

                foreach (float h in new[] { .42f, high-.165f })
                {
                    Wrap(pole,h,front,-.009f);
                    Wrap(pole,h,front,.009f);
                    Vector3 end = pole.Point(h) + Street*(front+.009f);
                    Rod(end-.055f*Along-.015f*Y, end+.045f*Along+.012f*Y, .012f, Iron, 6);
                }
            }

            // Twin slightly skewed bindings turn around the timber and both stub corners.
            void Wrap(Pole pole, float h, float front, float shift)
            {
                var path = new Vector3[15];
                Vector3 c = pole.Point(h) + Y*shift;
                float r = pole.R(h)+.002f;
                for (int i = 0; i <= 10; ++i)
                {
                    float a = i*Mathf.PI/10f;
                    path[i] = c + r*(Mathf.Cos(a)*Along - Mathf.Sin(a)*Street);
                }
                path[11] = c - .108f*Along + (front-.011f)*Street;
                path[12] = c - .093f*Along + (front+.005f)*Street;
                path[13] = c + .093f*Along + (front+.005f)*Street;
                path[14] = c + .108f*Along + (front-.011f)*Street;
                for (int i = 0; i < path.Length; ++i)
                    path[i] += Y*(.105f*Vector3.Dot(path[i]-c,Along));
                int first = p.Count;
                for (int i = 0; i <= path.Length; ++i)
                {
                    Vector3 axis = (path[(i+1)%15]-path[(i+14)%15]).normalized;
                    Vector3 u = Vector3.Cross(axis,Y).normalized, v = Vector3.Cross(axis,u);
                    int j = p.Count;
                    for (int k = 0; k <= 6; ++k)
                    {
                        float a = (k%6)*Mathf.PI/3f;
                        Vector3 dir = Mathf.Cos(a)*u + Mathf.Sin(a)*v;
                        V(path[i%15]+dir*.0075f,dir,Tie);
                    }
                    if (j != first) Bridge(j-7,j,6);
                }
            }

            public Vector3 Pin(Pole pole, float drop, float sign, bool spool)
            {
                float h = pole.height - drop;
                Vector3 side = Street*sign, basePoint = pole.Point(h-.077f);
                float reach = spool ? .232f : .184f;
                Vector3 elbow = basePoint + side*reach;
                Rod(basePoint, elbow + side*.012f, .015f, Iron);
                Rod(basePoint + side*(pole.R(h)-.013f),basePoint + side*(pole.R(h)+.018f),.034f,Tie,10);
                Rod(elbow - Y*.012f, elbow + Y*.111f, .014f, Zinc);
                Vector3 seat = elbow + Y*.077f;
                if (spool)
                {
                    Rod(seat-Y*.051f,seat+Y*.042f,.032f,Glaze,12);
                    Rod(seat-Y*.041f,seat-Y*.016f,.049f,Glaze,12);
                    Rod(seat+Y*.017f,seat+Y*.036f,.044f,Glaze,12);
                    Rod(seat-Y*.012f,seat+Y*.012f,.036f,Tie,12);
                }
                else
                {
                    Rod(seat-Y*.024f,seat+Y*.019f,.027f,Zinc,10);
                    Rod(seat-Y*.009f,seat+Y*.005f,.032f,Tie,10);
                }
                return seat + side*.034f;
            }

            // Store a nondegenerate strip, exact lateral offsets and analytic tangents.
            // The shader rotates the strip about the sag curve for pixel coverage.
            public void Span(Vector3 a, Vector3 b, float sag, float diameter, int steps)
            {
                Vector3 d = b-a;
                Vector3 across = Vector3.Cross(d,Y).normalized;
                for (int i = 0; i <= steps; ++i)
                {
                    float t = (float)i/steps;
                    Vector3 center = Vector3.Lerp(a,b,t) - Y*(4*sag*t*(1-t));
                    Vector3 tangent = (d - Y*(4*sag*(1-2*t))).normalized;
                    int j = p.Count;
                    for (int sign = -1; sign <= 1; sign += 2)
                    {
                        Vector3 off = (.5f*diameter*sign)*across;
                        V(center+off,tangent,Cable,new Vector4(off.x,off.z,3,sign*diameter));
                    }
                    if (i != 0) Quad(j-2,j-1,j+1,j);
                }
            }

            public MeshRenderer Attach(GameObject node, List<Mesh> owned, bool visible, bool wire)
            {
                var mesh = new Mesh { name = node.name };
                owned.Add(mesh);
                mesh.SetVertices(p);
                mesh.SetNormals(n);
                mesh.SetColors(tint);
                mesh.SetUVs(0, data);
                mesh.SetTriangles(indices,0,true);
                if (wire)
                {
                    Bounds box = mesh.bounds;
                    box.Expand(.7f);
                    mesh.bounds = box;
                }
                node.AddComponent<MeshFilter>().sharedMesh = mesh;
                var view = node.AddComponent<MeshRenderer>();
                view.enabled = visible;
                view.receiveShadows = !wire;
                view.shadowCastingMode = wire ? ShadowCastingMode.Off : ShadowCastingMode.On;
                return view;
            }
        }
    }
}

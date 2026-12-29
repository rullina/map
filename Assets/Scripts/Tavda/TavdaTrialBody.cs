using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Visual only. Metres, ground datum at mid-wheelbase, nose along local +Z.
    internal static class TavdaTrialBody
    {
        // Each call appends a child. The caller owns its mesh, material, base map
        // and one mask (bound twice). Release those when retiring the trial.
        internal static void Build(Transform parent, Shader shader)
        {
            if (!parent || !shader) throw new System.ArgumentNullException(!parent ? nameof(parent) : nameof(shader));
            var body = new Body();
            body.Shell();
            body.Doors();
            body.Fascias();
            var created = new List<Object>(5);
            try
            {
                body.Fit(parent, shader, created);
            }
            catch
            {
                // Only release allocations made by this failed runtime build.
                for (int i = created.Count - 1; i >= 0; --i) Object.Destroy(created[i]);
                throw;
            }
        }

        // Columns of a private, opaque Lit palette. Height within a column grades
        // the road film, metallic paint and glass without extra material slots.
        enum Finish
        {
            Paint, Skirt, Seal, Trim, Well, Silver, Screen, Side, Smoke,
            Lamp, Amber, Ruby, Red, Mirror, Dust, Chip
        }

        static Material Livery(Shader shader, List<Object> created)
        {
            const int rows = 16;
            int count = (int)Finish.Chip + 1;
            var albedo = new Color32[count * rows];
            var mask = new Color32[albedo.Length];
            Color32 Rgb(int c) => new Color32((byte)(c >> 16), (byte)(c >> 8), (byte)c, 255);
            void Band(Finish id, int bottom, int top, byte metal, byte gloss)
            {
                for (int y = 0; y < rows; ++y)
                {
                    int pixel = y * count + (int)id;
                    float t = y / (rows - 1f);
                    albedo[pixel] = Color32.Lerp(Rgb(bottom), Rgb(top), t);
                    byte ao = id == Finish.Well ? (byte)92 : id == Finish.Seal ? (byte)182 : (byte)255;
                    mask[pixel] = new Color32(metal, ao, 0, gloss);
                }
            }
            Band(Finish.Paint,  0x556161, 0x397481,  86, 177);
            Band(Finish.Skirt,  0x4d504d, 0x315963,  42,  96);
            Band(Finish.Seal,   0x131718, 0x171c20,   0,  62);
            Band(Finish.Trim,   0x343635, 0x292f32,   0,  95);
            Band(Finish.Well,   0x211f1d, 0x101317,   0,  38);
            Band(Finish.Silver, 0x929da1, 0xc2c8cb, 155, 198);
            Band(Finish.Screen, 0x21353f, 0x63828a,  24, 236);
            Band(Finish.Side,   0x172930, 0x435e68,  20, 231);
            Band(Finish.Smoke,  0x131d25, 0x344956,  22, 224);
            Band(Finish.Lamp,   0xaab3b2, 0xedead9,  48, 218);
            Band(Finish.Amber,  0xc35618, 0xffad40,  15, 208);
            Band(Finish.Ruby,   0x6a1116, 0x972026,  16, 207);
            Band(Finish.Red,    0xb51e23, 0xe33832,  14, 218);
            Band(Finish.Mirror, 0x657b80, 0xb2c5ca, 134, 239);
            Band(Finish.Dust,   0x746c5f, 0x656561,   0,  44);
            Band(Finish.Chip,   0x929285, 0x8c9696,  54,  96);

            Texture2D Map(Color32[] pixels, bool linear)
            {
                var map = new Texture2D(count, rows, TextureFormat.RGBA32, false, linear)
                {
                    name = linear ? "Saloon finish" : "Saloon colours",
                    wrapMode = TextureWrapMode.Clamp,
                    filterMode = FilterMode.Bilinear
                };
                created.Add(map);
                map.SetPixels32(pixels);
                map.Apply(false, true);
                return map;
            }
            var mat = new Material(shader) { name = "Saloon enamel" };
            created.Add(mat);
            mat.SetTexture("_BaseMap", Map(albedo, false));
            // Match the Lit variant retained by Map's KirovaLit. Use the shader's
            // flat default normal and pack ambient occlusion in the green channel.
            var finish = Map(mask, true);
            mat.SetTexture("_MetallicGlossMap", finish);
            mat.SetTexture("_OcclusionMap", finish);
            mat.SetFloat("_Surface", 0);
            mat.SetFloat("_BumpScale", 0);
            mat.EnableKeyword("_NORMALMAP");
            mat.EnableKeyword("_OCCLUSIONMAP");
            mat.SetFloat("_Smoothness", .93f);
            mat.EnableKeyword("_METALLICSPECGLOSSMAP");
            return mat;
        }

        sealed class Body
        {
            const float Axle = 1.275f, End = 1.92f;
            const float Front = .972f, Rear = -1.489f;
            readonly List<Vector3> points = new List<Vector3>();
            readonly List<Vector3> normals = new List<Vector3>();
            readonly List<Vector2> uv = new List<Vector2>();
            readonly List<int> indices = new List<int>();
            // Share normals along each surface, split at creases and changes of finish.
            readonly Dictionary<(Vector3, Finish, int), int> lookup =
                new Dictionary<(Vector3, Finish, int), int>();

            int Vertex(Vector3 p, Finish finish, int crease)
            {
                var key = (p, finish, crease);
                if (lookup.TryGetValue(key, out int index)) return index;
                index = points.Count;
                lookup.Add(key, index);
                points.Add(p);
                normals.Add(Vector3.zero);
                float h = Mathf.InverseLerp(.20f, .56f, p.y);
                if (finish == Finish.Side || finish == Finish.Smoke || finish == Finish.Screen)
                    h = Mathf.InverseLerp(.91f, 1.37f, p.y);
                else if (finish == Finish.Lamp || finish == Finish.Amber ||
                         finish == Finish.Red || finish == Finish.Ruby)
                    h = Mathf.InverseLerp(.53f, .81f, p.y);
                uv.Add(new Vector2(((int)finish + .5f) / (1 + (int)Finish.Chip), (.5f + 15 * h) / 16));
                return index;
            }

            void Tri(int a, int b, int c)
            {
                if (a == b || b == c || a == c) return; // End fans meet on the centre line.
                indices.Add(a);
                indices.Add(b);
                indices.Add(c);
            }

            static Vector3 Reflect(Vector3 v) => new Vector3(-v.x, v.y, v.z);

            // Author the right half. Preserve the diagonal and reverse winding on reflection.
            void Quad(Finish f, Vector3 a, Vector3 b, Vector3 c, Vector3 d, int crease = 0, bool flip = false)
            {
                if (flip) (b, d) = (d, b);
                void Add(Vector3 p, Vector3 q, Vector3 r, Vector3 s)
                {
                    int i = Vertex(p, f, crease), j = Vertex(q, f, crease);
                    int k = Vertex(r, f, crease), l = Vertex(s, f, crease);
                    // A narrow pillar must not change the highlight on the wing below it.
                    // Give each incident panel one vote, independent of area and diagonal.
                    Vector3 n = Vector3.Cross(r - p, s - q);
                    n *= 1f / Mathf.Sqrt(n.sqrMagnitude);
                    normals[i] += n;
                    if (j != i) normals[j] += n;
                    if (k != j) normals[k] += n;
                    if (l != k && l != i) normals[l] += n;
                    Tri(i, j, k);
                    Tri(i, k, l);
                }
                Add(a, b, c, d);
                Add(Reflect(a), Reflect(d), Reflect(c), Reflect(b));
            }

            internal void Fit(Transform parent, Shader shader, List<Object> created)
            {
                var mesh = new Mesh { name = "Saloon shell" };
                created.Add(mesh);
                mesh.SetVertices(points);
                mesh.SetUVs(0, uv);
                mesh.SetTriangles(indices, 0);
                // Palette UVs are constant across some faces. Supply a basis there too.
                var tangents = new Vector4[normals.Count];
                for (int i = 0; i < normals.Count; ++i)
                {
                    var n = normals[i].normalized;
                    normals[i] = n;
                    var axis = Mathf.Abs(n.y) < .95f ? Vector3.up : Vector3.forward;
                    var t = Vector3.Cross(axis, n).normalized;
                    tangents[i] = new Vector4(t.x, t.y, t.z, 1);
                }
                mesh.SetNormals(normals);
                mesh.tangents = tangents;
                mesh.RecalculateBounds();
                var node = new GameObject("Trial saloon") { layer = parent.gameObject.layer };
                created.Add(node);
                node.transform.SetParent(parent, false);
                node.AddComponent<MeshFilter>().sharedMesh = mesh;
                node.AddComponent<MeshRenderer>().sharedMaterial = Livery(shader, created);
            }

            static float Sqr(float x) => x * x;
            static float RoundEnd(float z) => Sqr(Mathf.Max(0, Mathf.Abs(z) - 1.5f));
            static float Swage(float z) => .804f - .018f * z - .16f * RoundEnd(z);
            static float Breadth(float z, float y) =>
                .848f - .14f * Sqr(y - .51f) - .29f * RoundEnd(z);

            static Vector3 Belt(float z) =>
                new Vector3(.776f - .009f * z * z - .36f * RoundEnd(z),
                            .916f - .019f * z - (z > 0 ? .52f : .22f) * RoundEnd(z), z);

            // The floor ends at the inner wheel house. Its outer edge follows a
            // smaller arc than the surrounding wing. Nothing bridges a tyre opening.
            static Vector3[] Ring(float zi, float yi, float z, float y, float flare)
            {
                float floor = .159f + .27f * RoundEnd(zi);
                float crown = Swage(z);
                Vector3 top = Belt(z);
                float width = Breadth(zi, yi);
                Vector3 SideRow(float u)
                {
                    float h = Mathf.Lerp(y, crown, u);
                    return new Vector3(Breadth(z, h), h, z);
                }
                Vector3 Roll(float u, float x) =>
                    new Vector3(x, Mathf.Lerp(yi, y, u), Mathf.Lerp(zi, z, u));

                return new[]
                {
                    new Vector3(0, floor, zi), new Vector3(.436f, floor, zi),
                    new Vector3(.436f, yi - .012f, zi),
                    new Vector3(width - .029f, yi - .012f, zi),
                    new Vector3(width - .009f, yi, zi),
                    Roll(.21f, Mathf.Lerp(width, .865f - .22f * RoundEnd(zi), flare)),
                    Roll(.63f, width + .009f * flare),
                    SideRow(0), SideRow(.29f), SideRow(.52f), SideRow(.79f), SideRow(1),
                    new Vector3(Breadth(z, crown) - .008f, crown + .024f, z),
                    new Vector3(top.x + .028f, top.y - .025f, z), top
                };
            }

            static Vector3[] EndRing(int e)
            {
                float z = e * End;
                float rise = e > 0 ? 0 : .07f;
                Vector3 P(float x, float y) => new Vector3(x, y, z);
                var top = Belt(z);
                return new[]
                {
                    P(0, .206f), P(.436f, .206f), P(.436f, .237f), P(.682f, .237f),
                    P(.720f, .255f), P(.746f, .284f), P(.758f, .334f), P(.774f, .410f),
                    P(.787f, .442f), P(.787f, .500f), P(.776f, .529f), P(.763f, .568f + rise),
                    P(.748f, top.y - .091f), P(.721f, top.y - .030f), top
                };
            }

            static readonly Finish[] Skin =
            {
                Finish.Well, Finish.Well, Finish.Well, Finish.Trim, Finish.Skirt, Finish.Paint, Finish.Paint,
                Finish.Paint, Finish.Paint, Finish.Paint, Finish.Paint, Finish.Paint, Finish.Paint, Finish.Paint
            };

            internal void Shell()
            {
                var rings = new List<Vector3[]> { EndRing(-1) };
                void Sill(float z)
                {
                    float lift = .30f * RoundEnd(z);
                    rings.Add(Ring(z, .193f + lift, z, .265f + lift, 0));
                }
                void Arch(float centre)
                {
                    void Foot(int e) => rings.Add(Ring(centre + e * .405f, .201f,
                                                       centre + e * .463f, .263f, .46f));
                    Foot(-1);
                    void Arc(float i)
                    {
                        float t = i * Mathf.PI / 12;
                        float dz = Mathf.Sin(t), dy = Mathf.Cos(t);
                        float z = Mathf.Round((centre + .428f * dz) * 1000) / 1000f;
                        rings.Add(Ring(centre + .391f * dz, .323f + .421f * dy, z, .323f + .428f * dy, 1));
                    }
                    for (int i = -6; i <= 6; ++i)
                    {
                        Arc(i);
                        if (centre < 0 && i == 0) Arc(.29f); // C-pillar seal
                    }
                    Foot(1);
                }
                Sill(-1.801f);
                Arch(-Axle);
                foreach (float z in new[] { -.755f, -.49f, -.236f, -.213f, -.162f, -.112f, -.09f,
                                            .124f, .41f, .65f, .781f }) Sill(z);
                Arch(Axle);
                Sill(1.801f);
                rings.Add(EndRing(1));

                for (int i = 1; i < rings.Count; ++i)
                {
                    Vector3[] a = rings[i - 1], b = rings[i];
                    for (int j = 0; j < Skin.Length; ++j)
                    {
                        int crease = j < 4 ? j + 1 : j < 7 ? 5 : j < 11 ? 6 : 7;
                        Quad(Skin[j], a[j], a[j + 1], b[j + 1], b[j], crease);
                    }
                    float back = a[14].z, front = b[14].z;
                    if (front <= Rear + .0001f || back >= Front - .0001f)
                        Deck(back, front, false);
                    else
                    {
                        SideGlass(back, front);
                        Deck(back, front, true);
                    }
                }
                for (int e = -1; e <= 1; e += 2)
                {
                    CloseEnd(e, e > 0 ? rings[rings.Count - 1] : rings[0]);
                    Screen(e);
                }
            }

            // The same transverse samples close the boot, bonnet, roof and windscreens.
            static readonly float[] Span = { 0, .24f, .47f, .650f, .662f, .78f, .86f, .91f, .923f, .978f, 1 };
            static readonly float[] Rise = { 0, .023f, .052f, .086f, .28f, .55f, .76f, .856f, .907f, .96f, 1 };

            static Vector3 Rail(float z)
            {
                float q = z < -.213f ? -.205f + .52f * (z + .213f) :
                          z < -.112f ? z + .008f : .441f * (z - .124f);
                float t = Sqr(q / (q > 0 ? .46f : .96f));
                return new Vector3(.621f - .039f * t, 1.398f - .049f * t, q);
            }

            static Vector3 Top(float z, float u, bool roof)
            {
                var p = roof ? Rail(z) : Belt(z);
                float crown = (roof ? .042f : .034f) * (1 - u * u);
                if (!roof && z > 0) crown += .009f * Mathf.Clamp01((z - Front) * 4) *
                    Mathf.Clamp01(1 - 7 * Mathf.Abs(u - .78f));
                return new Vector3(p.x * u, p.y + crown, p.z);
            }

            // Narrow shut lines meet the boot seam and outer edge of the bonnet.
            static Finish DeckFinish(float z, int i) =>
                i == (z < 0 ? 4 : 8) ? Finish.Seal : Finish.Paint;

            void Deck(float a, float b, bool roof)
            {
                for (int i = 1; i < Span.Length; ++i)
                {
                    float u = Span[i - 1], v = Span[i];
                    var f = roof ? Finish.Paint : DeckFinish(a, i);
                    Quad(f, Top(a, u, roof), Top(b, u, roof), Top(b, v, roof), Top(a, v, roof), 8);
                }
            }

            static Vector3 Cabin(float z, float t)
            {
                if (t == 1) return Rail(z); // Share the exact roof edge, including float rounding.
                var p = Vector3.Lerp(Belt(z), Rail(z), t);
                p.x += .078f * t * (1 - t);
                return p;
            }

            // Glazing sits down inside solid A, B and C posts, with a fixed rear quarter light.
            void SideGlass(float a, float b)
            {
                Vector3 P(float z, float v)
                {
                    var p = Cabin(z, v);
                    bool pane = (z > -1.26f && z < -.86f) || (z > -.85f && z < -.23f) ||
                                (z > -.1f && z < .855f);
                    if (pane && v >= .086f && v <= .856f) p.x -= .011f;
                    return p;
                }
                float z = .5f * (a + b);
                for (int i = 1; i < Rise.Length; ++i)
                {
                    float v = Rise[i - 1], w = Rise[i];
                    var f = Finish.Paint;
                    if (z > -1.275f && z < .862f)
                    {
                        if (i == 1) f = Finish.Silver;
                        else if (i <= 8)
                        {
                            f = Finish.Seal;
                            if (i >= 4 && i <= 7)
                            {
                                if ((z > -1.24f && z < -.86f) || (z > -.846f && z < -.236f)) f = Finish.Smoke;
                                if (z > -.09f && z < .847f) f = Finish.Side;
                                if (z > -.213f && z < -.112f) f = Finish.Trim;
                            }
                        }
                    }
                    Quad(f, P(a, v), P(a, w), P(b, w), P(b, v), 9);
                }
            }

            static Vector3 Pane(int e, float u, float v)
            {
                float z = e > 0 ? Front : Rear;
                if (u == 1) return Cabin(z, v);
                if (v == 1) return Top(z, u, true);
                var p = Vector3.Lerp(Top(z, u, false), Top(z, u, true), v);
                float bulge = (1 - v) * v;
                p.x += .078f * bulge * u;
                p.z += e * .16f * bulge * (1 - u * u);
                return p;
            }

            void Screen(int e)
            {
                for (int i = 1; i < Span.Length; ++i)
                for (int j = 1; j < Rise.Length; ++j)
                {
                    float a = Span[i - 1], b = Span[i], v = Rise[j - 1], w = Rise[j];
                    Finish f = e > 0 ? Finish.Screen : Finish.Side;
                    if (j == 9 && e > 0) f = Finish.Side;
                    if (i == 9 || j <= 2 || j == 10) f = Finish.Seal;
                    if (i > 9) f = Finish.Paint;
                    Quad(f, Pane(e, a, v), Pane(e, b, v), Pane(e, b, w), Pane(e, a, w), 10, e < 0);
                }
            }

            // Plan-view wrap and the bumper overhang vary independently down the face.
            static readonly float[] Depth =
            {
                .087f, .087f, .087f, .087f, .110f, .136f, .141f, .158f,
                .180f, .180f, .165f, .141f, .119f, .096f, .071f
            };

            static Vector3 Cap(int e, Vector3[] ring, float u, int row)
            {
                var p = ring[row];
                float k = 1 - u * u * (.24f + .76f * Sqr(u * u) * u * u);
                p.x *= u;
                p.z += e * Depth[row] * k;
                if (row == 14) p.y += .018f * (1 - u * u);
                return p;
            }

            void CloseEnd(int e, Vector3[] ring)
            {
                for (int i = 1; i < Span.Length; ++i)
                {
                    float a = Span[i - 1], b = Span[i];
                    Vector3 P(float u, int j) => Cap(e, ring, u, j);
                    for (int j = 0; j < Skin.Length; ++j)
                    {
                        var f = j == 8 ? Finish.Trim : j == 4 ? Finish.Skirt : Skin[j];
                        int crease = j < 4 ? j + 1 : j < 7 ? 11 : j < 10 ? 12 : 13;
                        Quad(f, P(b, j), P(b, j + 1), P(a, j + 1), P(a, j), crease, e < 0);
                    }
                    Quad(DeckFinish(e, i), Top(e * End, a, false), P(a, 14), P(b, 14),
                         Top(e * End, b, false), 8, e < 0);
                }
            }


            // Project door furniture onto the actual shoulder and swage breaks.
            static Vector3 Panel(float z, float h, float extra)
            {
                float line = Swage(z);
                var top = Belt(z);
                float x = Breadth(z, Mathf.Min(h, line));
                if (h > line)
                {
                    x -= .008f * Mathf.InverseLerp(line, line + .024f, h);
                    x = Mathf.Lerp(x, top.x + .028f, Mathf.InverseLerp(line + .024f, top.y - .025f, h));
                    x = Mathf.Lerp(x, top.x, Mathf.InverseLerp(top.y - .025f, top.y, h));
                }
                return new Vector3(x + extra, h, z);
            }

            void Gap(float z, float next, float y, float upper)
            {
                const float r = .004f;
                Quad(Finish.Seal, Panel(z - r, y, .003f), Panel(next - r, upper, .003f),
                     Panel(next + r, upper, .003f), Panel(z + r, y, .003f));
            }

            void DoorEdge(float z, float start)
            {
                float line = Swage(z);
                var top = Belt(z);
                float y = start;
                foreach (float h in new[] { line, line + .024f, top.y - .025f, top.y })
                {
                    Gap(z, z, y, h);
                    y = h;
                }
            }

            void Moulding(float a, float b)
            {
                Vector3 P(float z, float h, float depth) => Panel(z, h - .012f * z, depth);
                Quad(Finish.Trim, P(a, .462f, .002f), P(a, .474f, .012f),
                     P(b, .474f, .012f), P(b, .462f, .002f));
                Quad(Finish.Trim, P(a, .474f, .012f), P(a, .508f, .011f),
                     P(b, .508f, .011f), P(b, .474f, .012f));
                Quad(Finish.Silver, P(a, .508f, .011f), P(a, .514f, .002f),
                     P(b, .514f, .002f), P(b, .508f, .011f));
            }

            void Handle(float z)
            {
                Vector3 P(float u, float v, float d) => Panel(z + u, .752f - .018f * z + v, d);
                // A bevelled pull over a dark finger cup.
                Quad(Finish.Seal, P(-.082f, -.024f, .003f), P(-.097f, .023f, .003f),
                     P(.093f, .023f, .003f), P(.073f, -.024f, .003f));
                Quad(Finish.Trim, P(-.079f, -.005f, .007f), P(-.080f, .015f, .014f),
                     P(.078f, .015f, .014f), P(.068f, -.005f, .007f));
                Quad(Finish.Paint, P(-.079f, .006f, .019f), P(-.074f, .021f, .016f),
                     P(.077f, .021f, .016f), P(.066f, .006f, .019f));
                Quad(Finish.Silver, P(-.068f, .021f, .016f), P(-.061f, .026f, .004f),
                     P(.068f, .026f, .004f), P(.072f, .021f, .016f));
            }

            internal void Doors()
            {
                Gap(-.755f, -.793f, .29f, .343f);
                Gap(-.793f, -.810f, .343f, .449f);
                Gap(-.810f, -.853f, .449f, .552f);
                Gap(-.853f, -.935f, .552f, .664f);
                Gap(-.935f, -1.041f, .664f, .748f);
                Gap(-1.041f, -1.166f, .748f, .798f);
                DoorEdge(-1.166f, .798f);
                for (int i = 0; i < 2; ++i)
                {
                    float a = i == 0 ? -.162f : .752f;
                    float b = i == 0 ? -.162f : .783f;
                    Gap(a, b, .29f, .55f);
                    DoorEdge(b, .55f);
                }
                Quad(Finish.Seal, Panel(-.755f, .284f, .003f), Panel(-.755f, .292f, .003f),
                     Panel(.756f, .292f, .003f), Panel(.756f, .284f, .003f));
                Vector3 Post(float z, float v) => Cabin(z, v) + new Vector3(.003f, 0, 0);
                for (int i = 1; i < Rise.Length - 1; ++i)
                {
                    float v = Rise[i - 1], w = Rise[i];
                    Quad(Finish.Seal, Post(-.167f, v), Post(-.167f, w), Post(-.157f, w), Post(-.157f, v));
                }
                Quad(Finish.Trim, Post(.545f, .062f), Post(.672f, .386f),
                     Post(.837f, .155f), Post(.843f, .062f));
                Moulding(-.813f, -.170f);
                Moulding(-.154f, .782f);
                Handle(-.940f);
                Handle(-.016f);
                Mirror();
            }

            void Mirror()
            {
                // Swept housings, with the inboard end bedded in the sail.
                var rim = new[]
                {
                    new Vector2(-.075f, -.028f), new Vector2(-.052f, -.049f),
                    new Vector2(.048f, -.045f), new Vector2(.077f, -.025f),
                    new Vector2(.077f, .024f), new Vector2(.053f, .047f),
                    new Vector2(-.048f, .049f), new Vector2(-.075f, .033f)
                };
                Vector3 P(int i, float r, float depth)
                {
                    float x = rim[i].x * r;
                    return new Vector3(.788f + x, 1.06f + rim[i].y * r, .576f + depth - x * .26f);
                }
                for (int i = 0; i < rim.Length; ++i)
                {
                    int j = (i + 1) % rim.Length;
                    Quad(Finish.Mirror, P(i, 0, 0), P(j, .82f, 0), P(i, .82f, 0), P(i, 0, 0));
                    Quad(Finish.Trim, P(i, .82f, 0), P(j, .82f, 0), P(j, 1, -.006f), P(i, 1, -.006f));
                    Quad(Finish.Trim, P(i, 1, -.006f), P(j, 1, -.006f), P(j, 1, .020f), P(i, 1, .020f), 14);
                    var f = i < 3 ? Finish.Trim : Finish.Paint;
                    Quad(f, P(i, 1, .020f), P(j, 1, .020f), P(j, .72f, .077f), P(i, .72f, .077f), 15);
                    Quad(f, P(i, .72f, .077f), P(j, .72f, .077f), P(j, 0, .093f), P(i, 0, .093f), 15);
                }
            }

            // Trim follows the same sampled bumper surface as the underlying rings.
            // u is a fraction of half-width, h the fractional end-ring row.
            void Fascia(int e)
            {
                var ring = EndRing(e);
                // Clip in the (width, row) plane against each triangular facet.
                // This keeps a lens flush even across the curved bumper corners.
                var input = new Vector2[10];
                var output = new Vector2[10];
                int Clip(int n, float x, float y, float bias)
                {
                    if (n == 0) return 0;
                    int count = 0;
                    var a = input[n - 1];
                    float da = a.x * x + a.y * y + bias;
                    for (int i = 0; i < n; ++i)
                    {
                        var b = input[i];
                        float db = b.x * x + b.y * y + bias;
                        if (da * db < 0)
                            output[count++] = Vector2.Lerp(a, b, da / (da - db));
                        if (db >= 0) output[count++] = b;
                        a = b;
                        da = db;
                    }
                    (input, output) = (output, input);
                    return count;
                }

                void Band(Finish f, float left, float right, float bottom, float top,
                          float depth, float drift = 0, float rake = 0)
                {
                    float l = left == 0 ? 0 : left + drift, r = right + drift;
                    for (int i = 1; i < Span.Length; ++i)
                    {
                        float a = Span[i - 1], b = Span[i];
                        if (b <= Mathf.Min(left, l) || a >= Mathf.Max(right, r)) continue;
                        for (int j = Mathf.FloorToInt(bottom); j < top + rake; ++j)
                        for (int half = 0; half <= 1; ++half)
                        {
                            Vector2 Local(float u, float h) => new Vector2((u - a) / (b - a), h - j);
                            input[0] = Local(left, bottom);
                            input[1] = Local(right, bottom + rake);
                            input[2] = Local(r, top + rake);
                            input[3] = Local(l, top);
                            int sign = 1 - 2 * half;
                            int n = Clip(4, sign, 0, half);
                            n = Clip(n, 0, sign, half);
                            n = Clip(n, -sign, -sign, sign);
                            if (n < 3) continue;
                            var p = Cap(e, ring, half == 0 ? a : b, j + half);
                            var du = Cap(e, ring, half == 0 ? b : a, j + half) - p;
                            var dv = Cap(e, ring, half == 0 ? a : b, j + 1 - half) - p;
                            p.z += e * depth;
                            Vector3 At(Vector2 t) => p + du * ((t.x - half) * sign) + dv * ((t.y - half) * sign);
                            var origin = At(input[0]);
                            for (int k = 2; k < n; ++k)
                            {
                                var q = At(input[k - 1]);
                                var s = At(input[k]);
                                if (Vector3.Cross(q - origin, s - origin).sqrMagnitude < 1e-15f) continue;
                                Quad(f, origin, q, s, origin, 16, e < 0);
                            }
                        }
                    }
                }

                if (e > 0)
                {
                    // Tapered reflectors, clear main beam, amber corner and a narrow lower brow.
                    Band(Finish.Seal,   .383f, .919f, 10.84f, 12.16f, .0014f, .051f, .52f);
                    Band(Finish.Silver, .404f, .887f, 10.98f, 12.02f, .0031f, .055f, .50f);
                    Band(Finish.Lamp,   .419f, .580f, 11.08f, 12.01f, .0045f, .044f, .145f);
                    Band(Finish.Lamp,   .601f, .795f, 11.22f, 12.18f, .0049f, .038f, .185f);
                    Band(Finish.Amber,  .817f, .899f, 11.38f, 12.33f, .0049f, .044f, .144f);
                    Band(Finish.Lamp,   .444f, .833f, 12.03f, 12.14f, .0056f, .004f, .377f);
                    Band(Finish.Silver, .463f, .524f, 11.42f, 11.71f, .0057f, .012f, .045f);
                    Band(Finish.Silver, .657f, .724f, 11.59f, 11.89f, .0060f, .014f, .057f);

                    Band(Finish.Silver, 0, .306f, 10.86f, 12.15f, .0014f, .077f);
                    Band(Finish.Seal,   0, .287f, 11.02f, 12.00f, .0031f, .071f);
                    for (int i = 0; i < 3; ++i)
                        Band(Finish.Trim, 0, .292f + i * .017f, 11.21f + i * .24f, 11.28f + i * .24f, .0049f);
                    Band(Finish.Silver, 0, .323f, 11.466f, 11.509f, .0056f);

                    Band(Finish.Seal, 0, .525f, 5.22f, 6.82f, .0017f, -.047f);
                    Band(Finish.Trim, 0, .494f, 6.03f, 6.18f, .0031f);
                    Band(Finish.Trim, .607f, .871f, 5.33f, 6.79f, .0021f, .045f);
                    Band(Finish.Seal, .664f, .821f, 5.47f, 6.63f, .0039f, .016f);
                    Band(Finish.Lamp, .690f, .796f, 5.68f, 6.44f, .0049f, .014f);
                }
                else
                {
                    // Two-piece tail lamps flank the boot shut line and unlettered recess.
                    Band(Finish.Ruby, .398f, .944f, 10.90f, 12.51f, .0014f, .031f, .161f);
                    Band(Finish.Red,  .418f, .925f, 11.01f, 11.48f, .0031f, .014f, .151f);
                    Band(Finish.Lamp, .441f, .621f, 11.54f, 11.85f, .0031f, .011f, .055f);
                    Band(Finish.Amber,.645f, .936f, 11.61f, 11.91f, .0035f, .008f, .092f);
                    Band(Finish.Red,  .436f, .941f, 11.98f, 12.39f, .0028f, .011f, .143f);
                    Band(Finish.Seal, .624f, .637f, 10.47f, 13.78f, .0042f, .028f);
                    Band(Finish.Seal, 0, .635f, 10.44f, 10.52f, .0021f);
                    Band(Finish.Skirt,0, .351f, 10.91f, 11.85f, .0017f, .036f);
                    Band(Finish.Trim, 0, .319f, 11.03f, 11.72f, .0031f);
                    Band(Finish.Silver,0,.186f, 11.80f, 11.92f, .0042f);
                    Band(Finish.Ruby, .672f, .875f, 6.09f, 6.52f, .0021f, -.007f);
                }
            }

            internal void Fascias()
            {
                Fascia(1);
                Fascia(-1);
                // Scuttle wipers and the high rear stop lamp follow the camber of the glass.
                for (int i = 1; i <= 6; ++i)
                {
                    float a = Mathf.Max(.065f, Span[i - 1]), b = Span[i];
                    Vector3 Blade(float u, float d)
                    {
                        var p = Pane(1, u, .076f + u * .05f + d);
                        p.z += .006f;
                        return p;
                    }
                    Quad(Finish.Trim, Blade(a, 0), Blade(b, 0), Blade(b, .024f), Blade(a, .024f));
                }
                Vector3 Arm(float u, float v) => Pane(1, u, v) + new Vector3(0, 0, .009f);
                Quad(Finish.Trim, Arm(.163f, .017f), Arm(.237f, .017f),
                     Arm(.478f, .119f), Arm(.433f, .119f));
                var rear = new Vector3(0, 0, -.005f);
                Quad(Finish.Ruby, Pane(-1, 0, .064f) + rear, Pane(-1, 0, .139f) + rear,
                     Pane(-1, .184f, .139f) + rear, Pane(-1, .184f, .064f) + rear);
                Quad(Finish.Amber, Panel(.955f, .719f, .003f), Panel(.968f, .747f, .003f),
                     Panel(1.051f, .744f, .003f), Panel(1.042f, .716f, .003f));
                Wear();
            }

            void Wear()
            {
                // Salt streaks trail the front arch. A few chips break the rub strip.
                void Streak(Finish f, float z, float y, float length, float rise, float width, float d)
                {
                    Quad(f, Panel(z, y, d), Panel(z + .009f, y + width, d),
                         Panel(z + length, y + rise + width * .25f, d), Panel(z + length + .006f, y + rise, d));
                }
                Streak(Finish.Dust, .493f, .314f, .245f, .024f, .007f, .004f);
                Streak(Finish.Dust, .592f, .344f, .132f, .037f, .005f, .004f);
                Streak(Finish.Dust, .698f, .391f, .043f, .013f, .007f, .004f);
                Streak(Finish.Dust, -.695f, .332f, .182f, -.022f, .007f, .004f);
                Streak(Finish.Chip, -.554f, .487f, .085f, .009f, .005f, .014f);
                Streak(Finish.Chip, -.584f, .486f, .020f, .003f, .004f, .014f);
            }
        }
    }
}

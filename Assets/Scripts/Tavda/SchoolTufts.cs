using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // School40 preview only. All shapes use metres along a fence run, up and towards the street.
    public sealed class SchoolTufts : MonoBehaviour
    {
        const string Child = "U49 fence verge";
        static readonly Vector3 Gate = new Vector3(-10.5f, 0, 39.54f);
        static readonly Vector3 Up = Vector3.up;
        Material foliage;
        MeshRenderer west, east, ground;
        Transform vegetation;

        // Pin the visible terrain triangles, including order and local XYZ. All nine
        // triangles touching the two envelopes have exactly the same Y in this bake.
        static bool Grade(Mesh mesh, string[] keys, out float y)
        {
            y = 0;
            if (!mesh || !mesh.isReadable || mesh.vertexCount != 2951 || mesh.subMeshCount != 8 ||
                keys == null || keys.Length != 8 || keys[0] != "terrain_grass") return false;
            var v = mesh.vertices;
            var ids = mesh.GetTriangles(0);
            if (ids.Length != 5205) return false;
            uint tag = 2166136261u;
            void Mix(int k) => tag = unchecked((tag ^ (uint)k) * 16777619u);
            foreach (int k in ids)
            {
                Mix(k);
                Mix(BitConverter.SingleToInt32Bits(v[k].x));
                Mix(BitConverter.SingleToInt32Bits(v[k].y));
                Mix(BitConverter.SingleToInt32Bits(v[k].z));
            }
            y = v[ids[3 * 1118]].y;
            return tag == 0x665188a1u;
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q01_ground" || owned == null || part.transform.Find(Child)) return;
            var t = part.transform;
            if ((t.position - new Vector3(-1219, 35, -356)).sqrMagnitude > 1e-6f ||
                (t.lossyScale - Vector3.one).sqrMagnitude > 1e-8f ||
                Quaternion.Angle(t.rotation, Quaternion.identity) > .001f ||
                !part.TryGetComponent<MeshRenderer>(out var surface) ||
                !part.TryGetComponent<MeshFilter>(out var filter) ||
                !Grade(filter.sharedMesh, keys, out float y)) return;
            var shader = Resources.Load<Shader>("SchoolTufts");
            if (!shader || !shader.isSupported) return;

            // Make the material owner active once even if the district starts inactive.
            var root = new GameObject(Child) { layer = part.layer };
            int first = owned.Count;
            try
            {
                var owner = root.AddComponent<SchoolTufts>();
                root.SetActive(false);
                root.transform.SetParent(t, false);
                owner.ground = surface;
                owner.foliage = new Material(shader) { name = "U49 soft foliage" };
                var batch = new Batch();
                owner.west = batch.Build(false, y, root, owner.foliage, owned);
                owner.east = batch.Build(true, y, root, owner.foliage, owned);
                root.SetActive(true);
            }
            catch (Exception ex)
            {
                root.SetActive(false);
                Discard(root);
                while (owned.Count > first)
                {
                    Discard(owned[owned.Count - 1]);
                    owned.RemoveAt(owned.Count - 1);
                }
                Debug.LogWarning("[U49] Skipped fence verge. " + ex.Message, part);
            }
        }

        // V controls the vegetation GameObject. Its mesh renderer can be switched
        // independently by dated studies. Never change either of those states.
        void OnEnable()
        {
            if (!ground) return;
            var tile = ground.transform.parent;
            vegetation = tile ? tile.Find("q01_vegetation") : null;
            LateUpdate();
        }

        void LateUpdate()
        {
            if (!ground) return;
            bool show = ground.enabled && (!vegetation || vegetation.gameObject.activeSelf);
            if (west && west.enabled != show) west.enabled = show;
            if (east && east.enabled != show) east.enabled = show;
        }

        static void Discard(UnityEngine.Object obj)
        {
            if (Application.isPlaying) Destroy(obj);
            else DestroyImmediate(obj);
        }

        void OnDestroy()
        {
            if (foliage) Discard(foliage);
        }

        sealed class Batch
        {
            readonly List<Vector3> vertices = new List<Vector3>(60000);
            readonly List<Vector3> normals = new List<Vector3>(60000);
            readonly List<Color32> colors = new List<Color32>(60000);
            readonly List<int> indices = new List<int>(120000);
            Vector3 origin, along, street;
            float end;
            uint state;

            float R(float low = 0, float high = 1)
            {
                state = unchecked(1664525u * state + 1013904223u);
                return low + (high - low) * ((state >> 8) * (1f / 16777216f));
            }

            static Vector3 Dir(float a) => new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
            static Vector3 Crosswise(Vector3 d) => new Vector3(-d.z, 0, d.x);
            static Color Tint(byte r, byte g, byte b) => new Color32(r, g, b, 255);

            Vector3 Rotate(Vector3 v) => along * v.x + Up * v.y + street * v.z;

            // Each run uses two disjoint convex masks. Every face stays in one of
            // them, including the full width of leaves, seed heads and basal fans.
            void V(Vector3 p, Vector3 n, Color tint, float rib = .5f)
            {
                if (!(p.x >= 2.55f && p.x <= end && p.y >= -.02f && p.y <= 1.86f &&
                      ((p.z >= .105f && p.z <= 1.82f) ||
                       (p.z <= -.14f && p.z >= -2.08f && p.x >= 4.80f))))
                    throw new InvalidOperationException("Plant outside the verified strip");
                tint.a = rib;
                vertices.Add(origin + Rotate(p));
                normals.Add(Rotate(n));
                colors.Add(tint);
            }

            void Tri(int a, int b, int c)
            {
                indices.Add(a);
                indices.Add(b);
                indices.Add(c);
            }

            void Strip(int i)
            {
                Tri(i, i+1, i+2);
                Tri(i+2, i+1, i+3);
            }

            // Opaque two-sided tapered filaments. Stems get a second plane so
            // they stay connected when viewed down the fence or through the mesh.
            void Filament(Vector3 a, Vector3 b, Vector3 side, Color c, Color tip, float taper)
            {
                int i = vertices.Count;
                V(a - side, Up, c, 0);
                V(a + side, Up, c, 1);
                V(b - side * taper, Up, tip, 0);
                V(b + side * taper, Up, tip, 1);
                Strip(i);
            }

            void Stem(Vector3 a, Vector3 b, float radius, Color c, Color tip, float taper)
            {
                Filament(a, b, Vector3.right * radius, c, tip, taper);
                Filament(a, b, Vector3.forward * radius, c, tip, taper);
            }

            // One bent ribbon per blade. The outer blades bow and turn at the end.
            void Blade(Vector3 p, float h, Vector3 d, Color c)
            {
                float spread = R(.17f, .44f);
                Vector3 bend = d * (h * spread);
                Vector3 side = Crosswise(d) * R(.0041f, .0092f);
                Vector3 n = (Up + d * R(.22f, .95f)).normalized;
                Vector3 a = p + bend * .11f + Up * (.41f * h);
                Vector3 b = p + bend * .48f + Up * (.77f * h);
                Vector3 tip = p + bend + Up * (h * (1.17f - .63f * spread));
                Vector3 turned = (side + d * R(-.003f, .003f)) * .60f;
                int i = vertices.Count;
                V(p - side * .58f, n, c * .42f, 0);
                V(p + side * .58f, n, c * .53f, 1);
                V(a - side, n, c * .86f, 0);
                V(a + side, n, c * .97f, 1);
                V(b - turned, n, c, 0);
                V(b + turned, n, c * 1.10f, 1);
                V(tip, n, c * 1.14f);
                Strip(i);
                Strip(i+2);
                Tri(i+4, i+5, i+6);
            }

            // Loose, tapering spray with staggered lateral rays and pointed grains.
            void Panicle(Vector3 root, Vector3 dir, float h, float dry)
            {
                Color straw = Color.Lerp(Tint(153, 170, 85), Tint(209, 177, 102), dry) * R(.85f, 1.04f);
                Vector3 lean = dir * (h * R(.075f, .195f));
                Vector3 joint = root + Up * (h * .42f) + lean * .16f;
                Vector3 neck = root + Up * (h * .77f) + lean * .53f;
                Vector3 tip = root + Up * h + lean;
                Stem(root, joint, .0027f, straw * .42f, straw * .74f, .78f);
                Stem(joint, neck, .0021f, straw * .74f, straw * .93f, .78f);
                Stem(neck, tip, .00165f, straw * .93f, straw, .52f);
                float phase = R(0, 6.283f);
                for (int j = 0; j < 7; j++)
                {
                    float k = j / 7f;
                    Vector3 d = Dir(phase + 2.4f * j);
                    Vector3 a = Vector3.Lerp(neck, tip, k);
                    Vector3 ray = (d * R(.034f, .093f) + Up * R(.06f, .14f)) * (h * (1 - .72f * k));
                    Vector3 b = a + ray;
                    Color glume = straw * R(.90f, 1.16f);
                    Filament(a, b, Crosswise(d) * .0014f, straw, glume, .67f);
                    Vector3 side = Crosswise(d) * R(.0024f, .0041f);
                    Vector3 awn = (Up + d * .35f) * R(.010f, .023f);
                    int i = vertices.Count;
                    V(b - ray * .42f, Up, straw * .84f);
                    V(b - side, Up, glume, 0);
                    V(b + side, Up, glume, 1);
                    V(b + awn, Up, glume * 1.1f);
                    Tri(i, i+1, i+2);
                    Tri(i+2, i+1, i+3);
                }
            }

            // Elliptical pockets, low at the edge. Dry and flowering fractions
            // are independent so green stems can also carry warm seed heads.
            void Pocket(float s, float z, float length, float depth, int fans, float height,
                        float dry, float flowering)
            {
                float phase = R(0, 6.283f);
                for (int j = 0; j < fans; j++)
                {
                    float r = Mathf.Sqrt((j + .5f) / fans);
                    Vector3 v = Dir(phase + j * 2.4f + R(-.145f, .145f)) * r;
                    Vector3 p = new Vector3(s + v.x * length, -.008f, z + v.z * depth);
                    float h = height * (1 - .38f * r * r) * R(.77f, 1.06f);
                    float sun = Mathf.Clamp01(dry + R(-.26f, .26f));
                    Color fresh = Color.Lerp(Tint(80, 120, 54), Tint(148, 164, 70), R());
                    Color c = Color.Lerp(fresh, Tint(172, 149, 79), sun) * R(.85f, 1.06f);
                    float fan = R(0, 6.283f);
                    for (int k = 0; k < 10; k++)
                    {
                        Vector3 d = Dir(fan + 2.4f * k + R(-.36f, .36f));
                        Vector3 foot = p + d * R(.004f, .033f);
                        float rise = h * R(.61f, 1.08f);
                        Color blade = k == 0 ? Color.Lerp(c, Tint(173, 143, 73), .68f) : c;
                        Blade(foot, rise, d, blade * R(.81f, 1.10f));
                    }
                    if (R() < flowering)
                        Panicle(p, Dir(fan), h * R(1.15f, 1.45f) + .05f, Mathf.Clamp01(sun + .19f));
                }
            }

            // Asymmetric pointed leaves. The midrib is smoothed in the shader.
            void Leaf(Vector3 p, Vector3 d, float size, Color c)
            {
                Vector3 axis = d * size + Up * (size * R(-.36f, .83f));
                Vector3 side = (Crosswise(d) + Up * R(-.69f, .69f)) * (size * R(.213f, .348f));
                Vector3 n = (Vector3.Cross(side, axis).normalized + Up * .58f).normalized;
                Vector3 a = p + axis * .32f + Up * (size * .12f);
                Vector3 b = p + axis * .68f + Up * (size * .135f);
                int i = vertices.Count;
                V(p, n, c * .67f);
                V(a - side, n, c * .86f, 0);
                V(a + side * .94f, n, c * 1.02f, 1);
                V(b - side * .76f, n, c, 0);
                V(b + side * .82f, n, c * 1.10f, 1);
                V(p + axis, n, c * 1.13f);
                Tri(i, i+1, i+2);
                Strip(i+1);
                Tri(i+3, i+4, i+5);
            }

            // Overlapping sprays fill only the supported sections behind the mesh.
            // The lobes describe a group silhouette, not an inferred plant count.
            void Thicket(float s, float z, float length, float depth, float height, int canes)
            {
                float phase = R(0, 6.283f);
                for (int j = 0; j < canes; j++)
                {
                    float r = Mathf.Sqrt((j + .5f) / canes);
                    float angle = phase + 2.4f * j + R(-.18f, .18f);
                    Vector3 outward = Dir(angle);
                    Vector3 offset = new Vector3(outward.x * length, 0, outward.z * depth) * r;
                    float rise = height * (1 - .38f * r * r) * R(.78f, 1.035f);
                    Color wood = Tint(97, 82, 54) * R(.68f, .96f);
                    Color c = Color.Lerp(Tint(49, 83, 45), Tint(109, 134, 53), R());
                    Vector3 axis = new Vector3(s, -.013f, z);
                    Vector3 basePoint = axis + offset * .49f;
                    Vector3 point = basePoint;
                    Vector3 shoulder = axis + Up * rise + offset;
                    float width = R(.005f, .012f);
                    for (int k = 0; k < 4; k++)
                    {
                        float t = .21f + .26f * k + .042f * outward.x * (1 - .3f * k);
                        Vector3 d = Dir(angle + 2.40f * k);
                        Vector3 node = Vector3.Lerp(basePoint, shoulder, t) + d * .043f;
                        Color tone = Color.Lerp(wood, c, t);
                        Stem(point, node, width, wood, tone, .72f);
                        point = node;
                        width *= .72f;
                        wood = tone;
                        Vector3 shoot = node + d * R(.091f, .166f) + Up * R(.046f, .12f);
                        Filament(node, shoot, Crosswise(d) * .0031f, tone, c, .4f);
                        Color leaf = c * (.64f + .33f * t + .10f * r);
                        for (int pair = 0; pair < 3; pair++)
                        {
                            Vector3 at = Vector3.Lerp(node, shoot, .14f + pair * .41f);
                            float turn = angle + 2.4f * k;
                            float spread = R(.86f, 1.43f) - pair * .21f;
                            Leaf(at, Dir(turn - spread), R(.075f, .12f), leaf * R(.81f, 1.12f));
                            Leaf(at, Dir(turn + spread), R(.071f, .11f), leaf * R(.86f, 1.15f));
                        }
                    }
                }
            }

            void East()
            {
                // p85 / p110. Open by the hinge, full green fans off the second post,
                // two lighter outliers towards the trodden edge and a low tail.
                Pocket(3.16f, .49f, .28f, .16f,  8, .28f, .27f, .13f);
                Pocket(4.11f, .71f, .69f, .34f, 28, .43f, .11f, .25f);
                Pocket(4.78f, 1.23f, .56f, .27f, 14, .29f, .30f, .21f);
                Pocket(5.40f, .61f, .74f, .26f, 32, .47f, .14f, .34f);
                Pocket(6.16f, .96f, .59f, .33f, 19, .39f, .06f, .42f);
                Pocket(6.84f, .48f, .34f, .13f, 10, .32f, .10f, .20f);
                Pocket(7.86f, .65f, .44f, .29f, 18, .35f, .24f, .38f);
                Pocket(8.86f, .80f, .98f, .41f, 40, .49f, .05f, .28f);
                Pocket(9.38f, 1.32f, .43f, .23f, 10, .27f, .19f, .33f);
                Pocket(10.17f, .77f, .55f, .31f, 18, .39f, .16f, .28f);
                Pocket(11.21f, .60f, .65f, .23f, 22, .32f, .22f, .17f);

                // Sparse under-rail volunteers break the outline of the wider fans.
                Pocket(4.65f, .32f, .41f, .07f, 10, .36f, .19f, .27f);
                Pocket(5.94f, .31f, .68f, .08f, 13, .37f, .06f, .40f);
                Pocket(8.32f, .30f, .52f, .06f, 11, .34f, .18f, .28f);
                Pocket(9.80f, .33f, .64f, .09f, 13, .31f, .08f, .31f);

                Thicket(6.07f, -1.13f, .67f, .46f, 1.07f, 40);
                Thicket(7.03f, -.96f, .45f, .35f, .78f, 23);
                Thicket(9.81f, -1.15f, .94f, .49f, 1.28f, 49);
                Thicket(10.98f, -1.07f, .61f, .39f, .94f, 31);
            }

            void West()
            {
                // p285. Drier interrupted edge. A few high stems catch the light
                // against denser, uneven inner foliage further from the entrance.
                Pocket(3.12f, .47f, .31f, .13f,  6, .28f, .52f, .51f);
                Pocket(4.02f, .63f, .42f, .26f, 11, .34f, .65f, .62f);
                Pocket(4.81f, .50f, .37f, .14f, 13, .37f, .57f, .71f);
                Pocket(5.64f, .98f, .55f, .25f, 13, .31f, .35f, .45f);
                Pocket(6.29f, .67f, .88f, .33f, 30, .45f, .70f, .87f);
                Pocket(7.08f, .77f, .53f, .31f, 16, .43f, .67f, .73f);
                Pocket(8.32f, .51f, .35f, .16f,  9, .33f, .47f, .33f);
                Pocket(9.16f, .74f, .74f, .38f, 24, .43f, .56f, .76f);
                Pocket(9.82f, 1.21f, .39f, .22f,  9, .29f, .28f, .24f);
                Pocket(10.53f, .75f, .87f, .36f, 29, .41f, .44f, .75f);
                Pocket(11.78f, .55f, .46f, .20f, 14, .36f, .27f, .54f);

                Pocket(4.43f, .32f, .42f, .08f,  7, .32f, .58f, .54f);
                Pocket(6.35f, .31f, .68f, .06f, 13, .36f, .64f, .81f);
                Pocket(7.51f, .34f, .41f, .08f,  7, .29f, .45f, .61f);
                Pocket(9.95f, .30f, .79f, .07f, 14, .32f, .49f, .52f);

                Thicket(5.84f, -1.16f, .61f, .42f, .87f, 27);
                Thicket(6.95f, -1.03f, .77f, .49f, 1.32f, 42);
                Thicket(8.24f, -1.21f, .71f, .47f, 1.46f, 41);
                Thicket(9.60f, -1.02f, .55f, .44f, .97f, 26);
                Thicket(11.19f, -1.14f, .87f, .53f, 1.26f, 44);
            }

            public MeshRenderer Build(bool eastSide, float y, GameObject root, Material mat, List<Mesh> owned)
            {
                vertices.Clear();
                normals.Clear();
                colors.Clear();
                indices.Clear();
                origin = Gate + Up * y;
                // SchoolMeshFence.Run. The two street normals differ at the gate.
                Vector3 tangent = eastSide ? new Vector3(.96187964f, 0, .27347315f)
                                           : new Vector3(.95940304f, 0, .28203867f);
                along = eastSide ? tangent : -tangent;
                street = Crosswise(tangent);
                end = eastSide ? 12.18f : 12.58f;
                state = eastSide ? 85049u : 285049u;
                if (eastSide) East();
                else West();

                string label = eastSide ? "U49 east" : "U49 west";
                var mesh = new Mesh { name = label };
                owned.Add(mesh);
                if (vertices.Count >= ushort.MaxValue) mesh.indexFormat = IndexFormat.UInt32;
                mesh.SetVertices(vertices);
                mesh.SetNormals(normals);
                mesh.SetColors(colors);
                mesh.SetTriangles(indices, 0);
                mesh.UploadMeshData(true);
                var child = new GameObject(label) { layer = root.layer, isStatic = true };
                child.transform.SetParent(root.transform, false);
                child.AddComponent<MeshFilter>().sharedMesh = mesh;
                var renderer = child.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = mat;
                renderer.shadowCastingMode = ShadowCastingMode.TwoSided;
                renderer.receiveShadows = true;
                return renderer;
            }
        }
    }
}

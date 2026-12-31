using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // School40 private study. No collider. The district owns the mesh, the child owns its material.
    internal sealed class SchoolRail : MonoBehaviour
    {
        const string Label = "U45 low white rail";
        static readonly Vector3 Junction = new Vector3(-11.87f, .37324f, 43.39f);
        Shader finish;
        Material enamel;

        // A cancelled inactive district need never allocate a material.
        void OnEnable()
        {
            if (enamel || !finish) return;
            enamel = new Material(finish) { name = Label };
            GetComponent<MeshRenderer>().sharedMaterial = enamel;
        }

        void OnDestroy()
        {
            if (!enamel) return;
            if (Application.isPlaying) Destroy(enamel);
            else DestroyImmediate(enamel);
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q01_roads_seams_nw" || part.transform.Find(Label) ||
                keys == null || keys.Length != 9 || keys[0] != "gravel_road" ||
                keys[7] != "sidewalk_grey" || owned == null) return;

            // SchoolTracks may already have split the road into ten render slots.
            var filter = part.GetComponent<MeshFilter>();
            Mesh source = filter ? filter.sharedMesh : null;
            if (!source || !source.isReadable || source.vertexCount != 3438 ||
                source.subMeshCount < 9 || source.GetIndexCount(7) != 522 ||
                !owned.Contains(source)) return;
            Vector3[] v = source.vertices;
            if (!Anchor(v[982], -25.39970f, 40.15400f) ||
                !Anchor(v[1027], -12.16548f, 44.34537f) ||
                !Anchor(v[1028], -10.45182f, 44.86270f) ||
                !Anchor(v[125], 1.15848f, 48.12679f)) return;

            var shader = Resources.Load<Shader>("SchoolRail");
            if (!shader || !shader.isSupported)
            {
                Debug.LogWarning("[School40] SchoolRail shader unavailable", part);
                return;
            }

            var batch = new Steel();
            batch.Run(West, Short, true, false);
            batch.Run(West, LongWest, false, false);
            batch.Run(East, LongEast, false, true);
            var mesh = new Mesh { name = Label };
            owned.Add(mesh);
            batch.Fill(mesh);

            var child = new GameObject(Label) { layer = part.layer, isStatic = true };
            child.SetActive(false);
            child.transform.SetParent(part.transform, false);
            child.transform.localPosition = Junction;
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            child.AddComponent<MeshRenderer>();
            child.AddComponent<SchoolRail>().finish = shader;
            child.SetActive(true);
        }

        static bool Anchor(Vector3 p, float x, float z) =>
            (p - new Vector3(x, Junction.y, z)).sqrMagnitude < 1e-6f;

        // Both axes point east. Stations follow way 130553494 on either side of 163764145.
        static readonly Vector3 West = new Vector3(.95333121f, 0, .30192648f);
        static readonly Vector3 East = new Vector3(.95732771f, 0, .28900459f);
        const float Setback = 1.14f;
        const float Sill = .091f;

        readonly struct Post
        {
            public readonly float station, head, rail, rust, lean, drift;

            // Signed station in metres. The other five values are design choices in mm.
            public Post(float s, int top, int seat, int loss, int outwards, int along)
            {
                station = s;
                head = top * .001f;
                rail = seat * .001f;
                rust = loss * .001f;
                lean = outwards * .001f;
                drift = along * .001f;
            }

            public Vector3 At(float y, Vector3 axis, Vector3 road) =>
                axis * (station + drift * (y / head)) + Vector3.up * y +
                road * (Setback + lean * (y / head));
        }

        // p285: high hollow mouth, short crossed bay, then a break in the run.
        static readonly Post[] Short = {
            new Post(-3.74f, 689, 613, 169, 10, -8),
            new Post(-2.48f, 758, 594, 286, -9, 14)
        };
        static readonly Post[] LongWest = {
            new Post(-20.51f, 666, 615, 98, 7, -5),
            new Post(-18.43f, 681, 628, 40, 1, 9),
            new Post(-16.31f, 653, 602, 79, 12, -8),
            new Post(-14.20f, 665, 609, 121, 6, -4),
            new Post(-12.08f, 681, 628, 64, -13, 2),
            new Post(-9.96f, 663, 612, 106, -7, -6),
            new Post(-7.83f, 646, 607, 69, 5, 16),
            new Post(-5.71f, 640, 598, 173, 38, -26)
        };
        // p110/p85: rusted gate-side upright and a folded, incomplete top member.
        static readonly Post[] LongEast = {
            new Post(2.55f, 642, 594, 319, 54, -36),
            new Post(4.69f, 681, 625, 111, 10, 6),
            new Post(6.80f, 667, 618, 74, -11, 7),
            new Post(8.91f, 664, 609, 52, -6, 11),
            new Post(11.04f, 649, 592, 92, 5, -4),
            new Post(13.17f, 692, 613, 65, 2, 2),
            new Post(15.31f, 674, 621, 43, -6, -5),
            new Post(17.44f, 655, 607, 131, 11, 14),
            new Post(19.56f, 659, 607, 67, -4, -2),
            new Post(21.68f, 671, 620, 89, 3, 1)
        };

        sealed class Steel
        {
            readonly List<Vector3> pos = new List<Vector3>(10640);
            readonly List<Vector3> normals = new List<Vector3>(10640);
            readonly List<Vector4> wear = new List<Vector4>(10640);
            readonly List<int> tri = new List<int>(13536);

            public void Fill(Mesh mesh)
            {
                mesh.SetVertices(pos);
                mesh.SetNormals(normals);
                mesh.SetUVs(0, wear);
                mesh.SetTriangles(tri, 0);
            }

            public void Run(Vector3 axis, Post[] row, bool crossed, bool torn)
            {
                Vector3 road = Vector3.Cross(axis, Vector3.up);
                for (int j = 0; j < row.Length; ++j)
                {
                    Post p = row[j];
                    Piece(p.At(-.14f, axis, road), p.At(p.head, axis, road), road,
                          .027f, .027f, .0035f, p.rust, p.rail);
                    if (j == 0) continue;
                    Post a = row[j - 1];
                    Vector3 lo = a.At(Sill, axis, road);
                    Vector3 hi = p.At(Sill, axis, road);
                    Vector3 left = a.At(a.rail, axis, road);
                    Vector3 right = p.At(p.rail, axis, road);
                    // Seat the member axes in the upright wall.
                    Vector3 inset = axis * .025f;
                    Piece(lo + inset, hi - inset, road, .009f, .010f, .0014f, -1, 0);

                    void Rod(Vector3 from, Vector3 to, float offset = 0)
                    {
                        Vector3 shift = road * offset;
                        Piece(from + shift, to + shift, road, .0075f, .0075f, .0044f, -2, 0);
                    }

                    bool broken = torn && j == 1;
                    if (!broken)
                        Piece(left + inset, right - inset, road, .013f, .014f, .002f, -1, 0);
                    if (crossed)
                    {
                        Rod(lo + inset, right - inset, -.0068f);
                        Rod(left + inset, hi - inset, .0068f);
                        continue;
                    }

                    Vector3 crownA = Vector3.Lerp(left, right, .25f);
                    Vector3 crownB = Vector3.Lerp(left, right, .75f);
                    Vector3 centre = Vector3.Lerp(lo, hi, .5f);
                    if (broken)
                    {
                        // The kink and the unconnected V remain on the road side of the walk.
                        crownA += road * .054f - Vector3.up * .046f + axis * .043f;
                        crownB += road * .026f - Vector3.up * .051f;
                        Vector3 tip = Vector3.Lerp(left, right, .436f)
                            + road * .061f - Vector3.up * .123f;
                        Piece(tip, crownB + axis * .004f, road, .013f, .014f, .002f, -1, 0);
                        Piece(crownB, right - inset, road, .013f, .014f, .002f, -1, 0);
                    }
                    Rod(lo + inset, crownA);
                    Rod(crownA, centre);
                    Rod(centre, crownB);
                    Rod(crownB, hi - inset);
                }
            }

            // Eight flat faces give square tubing rolled corners and thin rods a rounded section.
            readonly Vector3[] outer = new Vector3[8], inner = new Vector3[8];
            static void Section(Vector3[] ring, Vector3 u, Vector3 v, float h, float w, float c)
            {
                Vector3 a = u * h, b = v * w, x = a - u * c, y = b - v * c;
                ring[0] = a + y; ring[1] = x + b; ring[2] = b - x; ring[3] = y - a;
                ring[4] = -a - y; ring[5] = -x - b; ring[6] = x - b; ring[7] = a - y;
            }

            void Piece(Vector3 a, Vector3 b, Vector3 road, float h, float w, float chamfer,
                       float loss, float joint)
            {
                Vector3 d = (b - a).normalized;
                Vector3 u = Vector3.Cross(road, d).normalized;
                Vector3 v = Vector3.Cross(d, u);
                Section(outer, u, v, h, w, chamfer);
                bool hollow = loss >= 0;
                if (hollow) Section(inner, u, v, h - .003f, w - .003f, .002f);
                float length = (b - a).magnitude;
                var start = new Vector4(0, length, loss, joint);
                var end = new Vector4(length, 0, loss, joint);
                var darkA = new Vector4(0, length, loss, -1);
                var darkB = new Vector4(length, 0, loss, -1);
                for (int i = 0; i < 8; i++)
                {
                    int k = (i + 1) & 7;
                    Vector3 r = outer[i], s = outer[k];
                    Quad(a + r, a + s, b + s, b + r, start, end);
                    if (hollow)
                    {
                        Vector3 t = inner[i], q = inner[k];
                        Quad(a + q, a + t, b + t, b + q, darkA, darkB);
                        Quad(b + r, b + s, b + q, b + t, end, end);
                        Quad(a + s, a + r, a + t, a + q, start, start);
                    }
                    else
                    {
                        Cap(b, b + r, b + s, d, end);
                        Cap(a, a + s, a + r, -d, start);
                    }
                }
            }

            void Vertex(Vector3 p, Vector3 normal, Vector4 zone)
            {
                pos.Add(p);
                normals.Add(normal);
                wear.Add(zone);
            }

            void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector4 e, Vector4 f)
            {
                int i = pos.Count;
                // Normalize edges first. The lip chamfers are only a few square millimetres.
                Vector3 n = Vector3.Cross((b - a).normalized, (d - a).normalized).normalized;
                Vertex(a, n, e); Vertex(b, n, e); Vertex(c, n, f); Vertex(d, n, f);
                tri.Add(i); tri.Add(i+1); tri.Add(i+2);
                tri.Add(i); tri.Add(i+2); tri.Add(i+3);
            }

            void Cap(Vector3 a, Vector3 b, Vector3 c, Vector3 n, Vector4 zone)
            {
                int i = pos.Count;
                Vertex(a, n, zone); Vertex(b, n, zone); Vertex(c, n, zone);
                tri.Add(i); tri.Add(i+1); tri.Add(i+2);
            }
        }
    }
}

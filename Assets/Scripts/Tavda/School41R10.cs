using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Private G1 render mesh, after SchoolLatch. The Q01M input and collision copy stay intact.
    internal static class School41R10
    {
        const string Child = "School entrance canopy R10";
        const int Steel = 9, Zinc = 10, Ochre = 33;
        const int FirstPost = 3784, FirstDeck = 64193;
        const float C = .96267927f, S = .27064483f;
        static readonly Vector3 Entry = new Vector3(-6.44f, .96423705f, 26.14f);

        // Unreflected Unity basis in the exported buffer. X follows the facade, Z points out.
        static Vector3 Turn(Vector3 v) => new Vector3(C * v.x - S * v.z, v.y, S * v.x + C * v.z);
        static Vector3 Tile(Vector3 mm) => Entry + Turn(mm * .001f);

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!SchoolLook.Active || !part || part.name != "q01_g1_school1" ||
                owned == null || keys == null || keys.Length != 34 ||
                keys[Steel] != "metal_fence_dark" || keys[Zinc] != "metal_pole" ||
                keys[Ochre] != "yellow_canopy" || part.transform.Find(Child) ||
                !part.transform.Find("School joinery")) return;

            var filter = part.GetComponent<MeshFilter>();
            var source = filter ? filter.sharedMesh : null;
            var collider = part.GetComponent<MeshCollider>();
            var renderer = part.GetComponent<MeshRenderer>();
            if (!source || !source.isReadable || !owned.Contains(source) || !renderer ||
                (collider && collider.sharedMesh == source) || source.vertexCount != 64268 ||
                source.subMeshCount != keys.Length || source.GetIndexCount(Ochre) != 111 ||
                (part.transform.TransformPoint(Entry) -
                 new Vector3(-1225.38f, 36.549237f, -330.69f)).sqrMagnitude > 1e-6f) return;

            var mats = renderer.sharedMaterials;
            if (mats.Length != keys.Length || !mats[Ochre] || !mats[Steel] || !mats[Zinc]) return;
            var yellow = source.GetTriangles(Ochre);
            var points = source.vertices;
            if (!Fit(points, yellow) || !PostsPresent(source.GetTriangles(Steel))) return;

            var form = new Form();
            form.Build();
            var mesh = new Mesh { name = "Q01 canopy pans and bearings R10" };
            owned.Add(mesh);
            mesh.SetVertices(form.vertices);
            mesh.SetNormals(form.normals);
            mesh.subMeshCount = 3;
            for (int i = 0; i < 3; i++) mesh.SetTriangles(form.triangles[i], i, false);
            mesh.RecalculateBounds();

            var child = new GameObject(Child) { isStatic = part.isStatic, layer = part.layer };
            child.transform.SetParent(part.transform, false);
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            child.AddComponent<MeshRenderer>().sharedMaterials =
                new[] { mats[Ochre], mats[Steel], mats[Zinc] };

            // Fit changed a private array only. Keep both posts, all dark indices and
            // the original yellow gable. The new deck replaces the other 36 faces.
            source.vertices = points;
            source.SetTriangles(yellow, 36, 3, Ochre, false);
        }

        // Other installers can trim the same steel slot (e.g. the gate).
        // Verify only the ordered post quads. A consumed post must never get a floating cap.
        static bool PostsPresent(int[] ids)
        {
            int next = FirstPost;
            for (int i = 0; i < ids.Length; i += 3)
            {
                if (ids[i] < FirstPost || ids[i] >= FirstPost + 40) continue;
                if (i + 5 >= ids.Length || ids[i] != next || ids[i+1] != next+1 ||
                    ids[i+2] != next+2 || ids[i+3] != next || ids[i+4] != next+2 ||
                    ids[i+5] != next+3) return false;
                next += 4;
                i += 3;
            }
            return next == FirstPost + 40;
        }

        static bool Fit(Vector3[] v, int[] yellow)
        {
            // Fail closed on a different bake or a modified yellow slot.
            int j = 0;
            for (int i = FirstDeck; i < v.Length;)
            {
                bool gable = i == 64217;
                if (yellow[j++] != i || yellow[j++] != i+1 || yellow[j++] != i+2) return false;
                if (!gable && (yellow[j++] != i || yellow[j++] != i+2 || yellow[j++] != i+3))
                    return false;
                i += gable ? 3 : 4;
            }
            bool Near(int index, int x, int y, int z) =>
                (v[index] - Tile(new Vector3(x,y,z))).sqrMagnitude < 2.5e-9f;
            if (!Near(64193,-1980,2840,-20) || !Near(64199,1980,2990,2540) ||
                !Near(64218,0,3720,2550) || !Near(64228,-1450,2270,820) ||
                !Near(64252,1830,2270,820)) return false;

            // Each 120 mm post has four wall quads and a top. No shared rail vertices.
            for (int k = 0; k < 40; k++)
            {
                int id = FirstPost + k;
                int side = k < 20 ? -1 : 1;
                int face = k % 20 / 4, corner = k % 4;
                bool top = face == 4 || corner == 1 || corner == 2;
                int xz = face == 4 ? 3 - corner : (face + corner / 2) % 4;
                int x = side*1940 + (xz == 1 || xz == 2 ? 60 : -60);
                if (!Near(id, x, top ? 2950 : 0, xz < 2 ? 2300 : 2420)) return false;
                if (top) v[id].y = Entry.y + .001f * Form.Seat;
            }
            return true;
        }

        // Fabrication sketch in mm. All dimensions beyond the existing fit are estimates.
        sealed class Form
        {
            internal const int Seat = 2724;
            const int Paint = 0, Iron = 1, Galv = 2;
            internal readonly List<Vector3> vertices = new List<Vector3>(2048);
            internal readonly List<Vector3> normals = new List<Vector3>(2048);
            internal readonly List<int>[] triangles =
                { new List<int>(1024), new List<int>(1024), new List<int>(1536) };

            internal void Build()
            {
                Deck();
                Bearing(-1);
                Bearing(1);
            }

            void Deck()
            {
                // Six shallow pressings end before U18's 36 mm front return.
                // Leave flat lands for all three seam covers and both wall brackets.
                var section = new List<Vector3> { new Vector3(-1980,2840,0) };
                foreach (int x in new[] { -1320, -660, -330, 330, 660, 1320 })
                {
                    section.Add(new Vector3(x-19,2840,0));
                    section.Add(new Vector3(x-7,2850,0));
                    section.Add(new Vector3(x+7,2850,0));
                    section.Add(new Vector3(x+19,2840,0));
                }
                section.Add(new Vector3(1980,2840,0));
                int[] depths = { -20, 52, 2476, 2504, 2540 };
                Vector3 Pan(Vector3 p, int z) =>
                    new Vector3(p.x, z == 52 || z == 2476 ? p.y : 2840, z);
                for (int i = 1; i < section.Count; i++)
                {
                    var a = section[i-1];
                    var b = section[i];
                    for (int t = 1; t < depths.Length; t++)
                    {
                        int z0 = depths[t-1], z1 = depths[t];
                        // Split the ends of the pressed ribs along the high corner.
                        var p = Pan(a,z0); var q = Pan(b,z0);
                        var r = Pan(b,z1); var s = Pan(a,z1);
                        if (p.y + r.y == q.y + s.y)
                            Face(Paint,p,q,r,s,Vector3.down);
                        else if (p.y + r.y > q.y + s.y)
                        {
                            Tri(Paint,p,q,r,Vector3.down);
                            Tri(Paint,p,r,s,Vector3.down);
                        }
                        else
                        {
                            Tri(Paint,q,r,s,Vector3.down);
                            Tri(Paint,q,s,p,Vector3.down);
                        }
                    }
                }

                // Close the pan edge below the first bend, including all split edges.
                for (int sign = -1; sign <= 1; sign += 2)
                {
                    int z = sign < 0 ? -20 : 2540;
                    var lip = new List<Vector3>();
                    foreach (var p in section) lip.Add(Pan(p,z));
                    lip.Add(new Vector3(1980,2856,z));
                    lip.Add(new Vector3(-1980,2856,z));
                    Fan(Paint,lip,new Vector3(0,2848,z),Vector3.forward*sign);

                    int x = sign*1980;
                    lip.Clear();
                    foreach (int depth in depths) lip.Add(new Vector3(x,2840,depth));
                    lip.Add(new Vector3(x,2856,2540));
                    lip.Add(new Vector3(x,2856,-20));
                    Fan(Paint,lip,new Vector3(x,2848,1260),Vector3.right*sign);
                }

                // 150 mm overall. Miter the same double fold around both corners.
                // The upper shoulder returns to z=2540 at the existing gable closure.
                Vector3[] Band(int y, int recess)
                {
                    int w = 1980-recess, d = 2540-recess;
                    return new[] { new Vector3(-w,y,-20), new Vector3(w,y,-20),
                                   new Vector3(w,y,d), new Vector3(-w,y,d) };
                }
                var edge = Band(2856,0);
                void Bend(int level, int inset)
                {
                    var next = Band(level,inset);
                    for (int i = 0; i < 4; i++)
                    {
                        int k = (i+1)%4;
                        Face(Paint,edge[i],edge[k],next[k],next[i],
                             Vector3.Cross(Vector3.up,edge[k]-edge[i]));
                    }
                    edge = next;
                }
                Bend(2864,0); Bend(2873,8); Bend(2886,8); Bend(2895,0);
                Bend(2944,0); Bend(2949,5); Bend(2955,5); Bend(2960,0);
                Bend(2990,0);
                Face(Paint,edge[0],edge[1],edge[2],edge[3],Vector3.up);
            }

            void Bearing(int side)
            {
                Vector3 P(int x, int y, int z) => new Vector3(x*side,y,z);
                var outboard = Vector3.right * side;
                // Preserve the bearing width and U18 cleat face. Trim the lower nose.
                Prism(Paint,outboard*380,P(1450,2270,-20),P(1450,2270,558),
                    P(1450,2280,590),P(1450,2494,810),P(1450,2520,820),
                    P(1450,2840,820),P(1450,2840,-20));

                // 12 mm end plate on the free 104 mm strip beside the existing cleat.
                Prism(Iron,Vector3.forward*12,P(1736,2840,820),P(1736,2672,820),
                    P(1748,2660,820),P(1812,2660,820),P(1824,2672,820),P(1824,2840,820));
                Bolt(P(1780,2697,832),Vector3.forward);
                Channel(side);

                // A plate bears directly on the post. Two webs carry its inboard overhang.
                Prism(Iron,Vector3.up*16,P(1708,Seat,2276),P(1724,Seat,2260),
                    P(2000,Seat,2260),P(2016,Seat,2276),P(2016,Seat,2444),
                    P(2000,Seat,2460),P(1724,Seat,2460),P(1708,Seat,2444));
                foreach (int z in new[] { 2318, 2380 })
                    Prism(Iron,Vector3.forward*10,P(1726,Seat,z),P(1726,2707,z),
                        P(1864,2576,z),P(1880,2576,z),P(1880,Seat,z));
                foreach (int z in new[] { 2292, 2416 })
                {
                    Bolt(P(1772,Seat,z),Vector3.down);
                    Bolt(P(1772,2749,z),Vector3.up);
                }
            }

            // Extrude an inward-facing C section, with a closed front end.
            void Channel(int side)
            {
                Vector3 P(int x, int y) => new Vector3(x*side,y,832);
                var p = new[] { P(1744,2740),P(1816,2740),P(1816,2749),P(1816,2831),
                    P(1816,2840),P(1744,2840),P(1744,2831),P(1807,2831),
                    P(1807,2749),P(1744,2749) };
                var run = Vector3.forward * 1604;
                for (int i = 0; i < p.Length; i++)
                {
                    var a = p[i]; var b = p[(i+1)%p.Length];
                    Face(Paint,a,b,b+run,a+run,Vector3.Cross(b-a,run)*side);
                }
                void End(int a, int b, int c, int d)
                {
                    Face(Paint,p[a],p[b],p[c],p[d],Vector3.back);
                    Face(Paint,p[a]+run,p[b]+run,p[c]+run,p[d]+run,Vector3.forward);
                }
                End(0,1,2,8); End(8,2,3,7); End(4,5,6,7);
                Tri(Paint,p[0],p[8],p[9],Vector3.back);
                Tri(Paint,p[0]+run,p[8]+run,p[9]+run,Vector3.forward);
                Tri(Paint,p[4],p[7],p[3],Vector3.back);
                Tri(Paint,p[4]+run,p[7]+run,p[3]+run,Vector3.forward);
                Prism(Paint,Vector3.forward*8,p[0]+run,p[1]+run,p[4]+run,p[5]+run);
            }

            void Bolt(Vector3 root, Vector3 axis)
            {
                void Ring(int sides, float radius, int height)
                {
                    var points = new Vector3[sides];
                    for (int k = 0; k < sides; k++)
                    {
                        float t = k*(2f*Mathf.PI/sides);
                        points[k] = root + radius * (Vector3.right*Mathf.Cos(t) +
                            Vector3.Cross(axis,Vector3.right)*Mathf.Sin(t));
                    }
                    Prism(Galv,axis*height,points);
                    root += axis*height;
                }
                Ring(10,17,4);
                Ring(6,12,10);
            }

            void Prism(int mat, Vector3 delta, params Vector3[] p)
            {
                Vector3 center = Vector3.zero;
                foreach (var v in p) center += v;
                center /= p.Length;
                for (int i = 0; i < p.Length; i++)
                {
                    var a = p[i]; var b = p[(i+1)%p.Length];
                    Face(mat,a,b,b+delta,a+delta,a-center);
                }
                for (int i = 2; i < p.Length; i++)
                {
                    Tri(mat,p[0],p[i-1],p[i],-delta);
                    Tri(mat,p[0]+delta,p[i-1]+delta,p[i]+delta,delta);
                }
            }

            void Fan(int mat, List<Vector3> p, Vector3 center, Vector3 outward)
            {
                for (int i = 0; i < p.Count; i++)
                    Tri(mat,center,p[i],p[(i+1)%p.Count],outward);
            }

            void Tri(int mat, Vector3 a, Vector3 b, Vector3 c, Vector3 outward) =>
                Face(mat,a,b,c,a,outward);

            void Face(int mat, Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 outward)
            {
                var n = Vector3.Cross(b-a,c-a).normalized;
                bool reverse = Vector3.Dot(n,outward) < 0;
                n = Turn(reverse ? -n : n);
                int k = vertices.Count;
                var ids = triangles[mat];
                vertices.Add(Tile(a)); vertices.Add(Tile(b)); vertices.Add(Tile(c));
                normals.Add(n); normals.Add(n); normals.Add(n);
                ids.Add(k); ids.Add(k + (reverse ? 2 : 1)); ids.Add(k + (reverse ? 1 : 2));
                if (d == a) return;
                vertices.Add(Tile(d)); normals.Add(n);
                ids.Add(k); ids.Add(k + (reverse ? 3 : 2)); ids.Add(k + (reverse ? 2 : 3));
            }
        }
    }
}

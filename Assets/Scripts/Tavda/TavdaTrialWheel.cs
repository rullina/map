using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    internal static class TavdaTrialWheel
    {
        const int Rubber = 0, Alloy = 1, Graphite = 2, Steel = 3;
        const float Tau = 2f * Mathf.PI;
        static Mesh wheel;
        static Material[] finishes;

        internal static GameObject Build(Transform parent, Shader shader, bool right)
        {
            if (!shader) throw new System.ArgumentNullException(nameof(shader));
            if (!wheel) wheel = new Geometry().Create();
            if (finishes == null || System.Array.Exists(finishes, m => !m || m.shader != shader))
            {
                finishes = new[]
                {
                    Finish(shader, "Tyre", 47, 49, 51, 0f, .18f),
                    Finish(shader, "Satin alloy", 198, 202, 205, .68f, .57f),
                    Finish(shader, "Graphite", 61, 66, 72, .42f, .32f),
                    Finish(shader, "Turned steel", 126, 130, 132, .61f, .41f)
                };
            }

            var root = new GameObject(right ? "TrialWheel_R" : "TrialWheel_L");
            root.transform.SetParent(parent, false);
            if (parent) root.layer = parent.gameObject.layer;
            var visual = new GameObject("Tyre and rim") { layer = root.layer };
            visual.transform.SetParent(root.transform, false);
            // Only the mesh turns 180 degrees around Y. Both pivots roll about the same X.
            if (!right) visual.transform.localRotation = new Quaternion(0f, 1f, 0f, 0f);
            visual.AddComponent<MeshFilter>().sharedMesh = wheel;
            visual.AddComponent<MeshRenderer>().sharedMaterials = finishes;
            return root;
        }

        static Material Finish(Shader shader, string name, byte r, byte g, byte b, float metal, float gloss)
        {
            var m = new Material(shader) { name = name };
            m.SetColor("_BaseColor", new Color32(r, g, b, 255));
            m.SetFloat("_Metallic", metal);
            m.SetFloat("_Smoothness", gloss);
            return m;
        }

        // Profiles and offsets in mm. +X faces outboard on the right wheel.
        sealed class Geometry
        {
            readonly List<Vector3> vertices = new List<Vector3>();
            readonly List<Vector3> normals = new List<Vector3>();
            readonly List<int>[] faces = { new List<int>(), new List<int>(), new List<int>(), new List<int>() };

            internal Mesh Create()
            {
                Tyre();
                Rim();
                var mesh = new Mesh { name = "Trial wheel 630 x 195", subMeshCount = faces.Length };
                mesh.SetVertices(vertices);
                mesh.SetNormals(normals);
                for (int i = 0; i < faces.Length; i++) mesh.SetTriangles(faces[i], i, false);
                mesh.RecalculateBounds();
                return mesh;
            }

            void Tyre()
            {
                // Two moulding lines on each sidewall, a continuous centre rib and four drains.
                Turn(Rubber, 96, Vector3.zero,
                    (-78,193), (-86,210), (-87,218), (-91,227), (-92.6f,228), (-92,230),
                    (-96,244), (-97.5f,257), (-96,275), (-96.6f,277), (-95,278), (-90,294),
                    (-83,301), (-75,305), (-53,307), (-16,308), (-14,314), (-12,315),
                    (12,315), (14,314), (16,308), (53,307), (75,305), (83,301),
                    (90,294), (95,278), (96.6f,277), (96,275), (97.5f,257), (96,244),
                    (92,230), (92.6f,228), (91,227), (87,218), (86,210), (78,193));

                var middle = new (float x, float r)[] { (19,304), (22,314.8f), (47,314), (49,304) };
                var shoulder = new (float x, float r)[] {
                    (53,302), (56,313), (72,312), (83,307), (90,298), (87,290)
                };
                for (int i = 0; i < Pitches; i++)
                {
                    // Half a pitch of stagger across the centre. Rotate, never reflect the blocks.
                    float a = Tau * i / Pitches;
                    Block(middle, a, 1);
                    Block(middle, a + HalfPitch, -1);
                    Block(shoulder, a + .037f, 1);
                    Block(shoulder, a + .037f + HalfPitch, -1);
                }
            }

            const int Pitches = 48;
            const float HalfPitch = Tau / (2 * Pitches);

            void Block((float x, float r)[] section, float angle, int side)
            {
                var start = new Vector3[section.Length];
                var end = new Vector3[section.Length];
                for (int i = 0; i < section.Length; i++)
                {
                    var (x, r) = section[i];
                    float skew = angle + x * .0011f;
                    float half = HalfPitch - .001f - (r - 290) * .00028f;
                    start[i] = new Vector3(side * x, r * Mathf.Cos(skew - half), side * r * Mathf.Sin(skew - half));
                    end[i] = new Vector3(side * x, r * Mathf.Cos(skew + half), side * r * Mathf.Sin(skew + half));
                }
                Bridge(start, end, Rubber);
                Cap(start, Rubber, false);
                Cap(end, Rubber, true);
            }

            void Rim()
            {
                // Barrel, rolled outer flange, brake rotor and bell.
                Turn(Graphite, 80, Vector3.zero, (-84,187), (-84,201), (-80,204), (-76,196),
                    (76,196), (80,198), (80,176), (51,173), (41,178), (-76,178));
                Turn(Alloy, 80, Vector3.zero, (68,181), (74,193), (79,202), (84,205),
                    (88,203), (88,198), (85,193), (85,181), (82,177), (77,174), (72,174));
                Turn(Steel, 80, Vector3.zero, (-15,63), (-15,130), (-13,133), (1,133),
                    (3,131), (3,128), (2,127), (3,126), (3,87), (1,85), (1,63));
                Turn(Graphite, 60, Vector3.zero, (-42,0), (-42,45), (-27,50), (-20,75),
                    (10,75), (23,66), (50,68), (57,73), (65,68), (65,0));

                // Raised hub shoulder and a recessed, unbranded centre cap.
                Turn(Alloy, 60, Vector3.zero, (55,66), (58,74), (63,75), (68,70), (68,65), (63,62));
                Turn(Alloy, 48, Vector3.zero, (62,0), (62,30), (68,31), (72,28), (72,24), (70,22), (70,0));
                Turn(Graphite, 48, Vector3.zero, (69,0), (69,22), (71,21), (72,18), (72,0));
                for (int i = 0; i < 5; i++)
                {
                    float a = Tau * i / 5;
                    Spoke(a, 1);
                    Spoke(a, -1);
                    Lug(Radial(a + Tau / 10) * 49, a);
                }

                // Valve stem and dust cap on the outer lip.
                var valve = Radial(Tau / 10) * 186;
                Turn(Rubber, 12, valve, (83,0), (83,5), (87,5), (89,3), (94,3), (94,0));
                Turn(Graphite, 12, valve, (92,0), (92,4), (95,4), (96,3), (96,0));
            }

            void Spoke(float angle, int side)
            {
                Vector3[] Slice(float r, float spread, float front, float w)
                {
                    var radial = Radial(angle + side * spread);
                    var across = Vector3.Cross(Vector3.right, radial);
                    var centre = radial * r + Vector3.right * front;
                    Vector3 P(float x, float t) => centre + Vector3.right * x + across * t;
                    return new[] { P(-20,-w+3), P(-17,-w), P(-3,-w), P(0,-w+3),
                                   P(0,w-3), P(-3,w), P(-17,w), P(-20,w-3) };
                }

                var foot = Slice(61, .183f, 61, 10);
                var neck = Slice(85, .144f, 72, 11);
                var arm = Slice(147, .216f, 82, 10);
                var toe = Slice(182, .25f, 78, 15);
                Cap(foot, Graphite, false);
                Bridge(foot, neck, Graphite, true);
                Bridge(neck, arm, Graphite, true);
                Bridge(arm, toe, Graphite, true);
                Cap(toe, Graphite, true);
            }

            void Lug(Vector3 centre, float angle)
            {
                Turn(Steel, 20, centre, (63,10), (63,14), (66,14), (68,13), (68,12), (65,10));
                Vector3[] Hex(float x, float r)
                {
                    var ring = new Vector3[6];
                    for (int i = 0; i < 6; i++)
                        ring[i] = centre + Vector3.right * x + Radial(angle - Tau * i / 6) * r;
                    return ring;
                }
                var bottom = Hex(63, 9.8f);
                var head = Hex(73, 9.8f);
                var bevel = Hex(75, 8);
                Cap(bottom, Steel, false);
                Bridge(bottom, head, Alloy);
                Bridge(head, bevel, Alloy);
                Cap(bevel, Steel, true);
            }

            static Vector3 Radial(float a) => new Vector3(0, Mathf.Cos(a), Mathf.Sin(a));

            // Revolve a closed clockwise (axial, radial) profile. Share smooth corners.
            void Turn(int material, int steps, Vector3 centre, params (float x, float r)[] profile)
            {
                int n = profile.Length;
                var directions = new Vector3[steps];
                for (int j = 0; j < steps; j++) directions[j] = Radial(Tau * j / steps);
                var normal = new Vector2[n];
                var before = new int[n];
                var after = new int[n];
                for (int i = 0; i < n; i++)
                {
                    var a = profile[i];
                    var b = profile[(i + 1) % n];
                    normal[i] = new Vector2(a.r - b.r, b.x - a.x).normalized;
                }

                int Ring(int i, Vector2 v)
                {
                    int start = vertices.Count;
                    var (x, r) = profile[i];
                    for (int j = 0; j < (r == 0 ? 1 : steps); j++)
                        Add(centre + Vector3.right * x + directions[j] * r,
                            Vector3.right * v.x + directions[j] * v.y);
                    return start;
                }

                for (int i = 0; i < n; i++)
                {
                    var prev = normal[(i + n - 1) % n];
                    var next = normal[i];
                    if (profile[i].r == 0)
                        before[i] = after[i] = Ring(i, prev.x == 0 ? next : prev);
                    // Hold the flat rotor face at its 45-degree chamfers.
                    else if (Vector2.Dot(prev, next) > (material == Rubber ? .6f : .8f))
                        before[i] = after[i] = Ring(i, (prev + next).normalized);
                    else
                    {
                        before[i] = Ring(i, prev);
                        after[i] = Ring(i, next);
                    }
                }
                for (int i = 0; i < n; i++)
                {
                    int k = (i + 1) % n;
                    bool a = profile[i].r > 0, b = profile[k].r > 0;
                    for (int j = 0; j < steps; j++)
                    {
                        int next = (j + 1) % steps;
                        int p = after[i] + (a ? j : 0), q = before[k] + (b ? next : 0);
                        if (a) Triangle(material, p, after[i] + next, q);
                        if (b) Triangle(material, p, q, before[k] + j);
                    }
                }
            }

            void Bridge(Vector3[] a, Vector3[] b, int material, bool spoke = false)
            {
                for (int i = 0; i < a.Length; i++)
                {
                    int j = (i + 1) % a.Length;
                    int slot = spoke && i >= 2 && i <= 4 ? Alloy : material;
                    Vector3 normal = Vector3.Cross(b[j] - a[i], a[j] - b[i]).normalized;
                    int first = vertices.Count;
                    Add(a[i], normal);
                    Add(b[i], normal);
                    Add(b[j], normal);
                    Add(a[j], normal);
                    Triangle(slot, first, first + 1, first + 2);
                    Triangle(slot, first, first + 2, first + 3);
                }
            }

            void Cap(Vector3[] loop, int material, bool reverse)
            {
                int first = vertices.Count;
                var normal = Vector3.Cross(loop[1] - loop[0], loop[2] - loop[0]).normalized;
                foreach (var p in loop) Add(p, reverse ? -normal : normal);
                for (int i = 1; i + 1 < loop.Length; i++)
                    Triangle(material, first, first + (reverse ? i + 1 : i), first + (reverse ? i : i + 1));
            }

            void Add(Vector3 position, Vector3 normal)
            {
                vertices.Add(position * .001f);
                normals.Add(normal);
            }

            void Triangle(int slot, int a, int b, int c)
            {
                faces[slot].Add(a);
                faces[slot].Add(b);
                faces[slot].Add(c);
            }
        }
    }
}

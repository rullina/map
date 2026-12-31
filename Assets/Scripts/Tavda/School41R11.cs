using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Private G1 exterior study. Existing roof, window, canopy and collision meshes stay intact.
    internal static class School41R11
    {
        const string Child = "R11 main street eaves";
        const int Zinc = 0, Fold = 1, Iron = 2;
        const float Length = 50.69f;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q01_g1_school1" || !SchoolLook.Active ||
                keys == null || owned == null || part.transform.Find(Child)) return;

            var filter = part.GetComponent<MeshFilter>();
            var parent = part.GetComponent<MeshRenderer>();
            if (!filter || !parent || !filter.sharedMesh) return;
            var mesh = filter.sharedMesh;
            var surfaces = parent.sharedMaterials;
            if (!mesh.isReadable || mesh.vertexCount != 64268 ||
                mesh.subMeshCount < keys.Length || surfaces.Length < keys.Length) return;
            int zinc = Array.IndexOf(keys, "roof_galvanized");
            int fold = Array.IndexOf(keys, "roof_ridge");
            int iron = Array.IndexOf(keys, "metal_pole");
            if (zinc < 0 || fold < 0 || iron < 0 ||
                !surfaces[zinc] || !surfaces[fold] || !surfaces[iron]) return;

            var v = mesh.vertices;
            var edge = new Edge(v[25183], v[25186]);
            if (!edge.Fits(v)) return; // reject a rebake or another school variant
            edge.Street(v);
            var detail = new Mesh { name = Child };
            owned.Add(detail);
            edge.Fill(detail);

            var child = new GameObject(Child) { layer = part.layer, isStatic = part.isStatic };
            child.SetActive(false);
            child.transform.SetParent(part.transform, false);
            child.AddComponent<MeshFilter>().sharedMesh = detail;
            var draw = child.AddComponent<MeshRenderer>();
            draw.sharedMaterials = new[] { surfaces[zinc], surfaces[fold], surfaces[iron] };
            draw.shadowCastingMode = parent.shadowCastingMode;
            draw.receiveShadows = parent.receiveShadows;
            // Warm dark, weathered sheet. Keep the U12 scan on the borrowed slot.
            var tint = new MaterialPropertyBlock();
            tint.SetColor("_BaseColor", new Color32(100, 67, 57, 255));
            draw.SetPropertyBlock(tint, Iron);
            child.SetActive(true);
        }

        sealed class Edge
        {
            readonly List<Vector3> points = new List<Vector3>(8192);
            readonly List<int>[] ids = { new List<int>(), new List<int>(), new List<int>() };
            readonly Vector3 corner, east, street;
            static readonly Vector3 Up = Vector3.up;

            internal Edge(Vector3 westEnd, Vector3 eastEnd)
            {
                corner = westEnd;
                east = (eastEnd - westEnd).normalized;
                street = Vector3.Cross(east, Up);
            }

            // Metres from the outer SW corner of the main sheet. +d faces улица Пушкина.
            Vector3 P(float s, float h, float d) => corner + east*s + Up*h + street*d;

            internal bool Fits(Vector3[] v)
            {
                bool Near(int i, Vector3 p) => (v[i] - p).sqrMagnitude < .000001f;
                return Near(25183, new Vector3(-48.30766f, 8.16924f, 14.67069f)) &&
                    Near(25186, new Vector3(.49055f, 8.16924f, 28.38968f)) &&
                    Near(25180, P(0, 0, -12.48f)) && Near(25177, P(Length, 0, -12.48f)) &&
                    Near(25182, P(5.2416f, 2.27f, -6.24f)) && Near(25181, P(Length-5.2416f, 2.27f, -6.24f)) &&
                    Near(29682, P(.13f, .005f, -.13f)) && Near(29680, P(Length-.13f, -.205f, -.13f)) &&
                    Near(25200, P(0, .020f, -8.38f)) && Near(25209, P(Length+.005f, .020f, -8.41f));
            }

            void Face(int slot, Vector3 a, Vector3 b, Vector3 c, Vector3? d = null)
            {
                int i = points.Count;
                points.Add(a); points.Add(b); points.Add(c);
                var t = ids[slot];
                t.Add(i); t.Add(i+1); t.Add(i+2);
                if (!d.HasValue) return;
                points.Add(d.Value);
                t.Add(i); t.Add(i+2); t.Add(i+3);
            }

            void Cap(int slot, Vector3[] ring, bool reverse)
            {
                for (int i = 1; i < ring.Length-1; ++i)
                    if (reverse) Face(slot, ring[0], ring[i+1], ring[i]);
                    else Face(slot, ring[0], ring[i], ring[i+1]);
            }

            // Closed convex section, CCW in (out, up). End faces belong only at the two ends.
            void Run(int slot, Vector3[] a, Vector3[] b, bool start = true, bool end = true)
            {
                for (int i = 0; i < a.Length; ++i)
                {
                    int j = (i+1) % a.Length;
                    Face(slot, a[i], b[i], b[j], a[j]);
                }
                if (start) Cap(slot, a, false);
                if (end) Cap(slot, b, true);
            }

            void Fascia()
            {
                // Close the 130 mm opening. Top fold meets the exact edge and the back
                // tucks 22 mm into the limestone. Mitres return up to the two wing starts.
                Vector3[] Section(bool right, float? back)
                {
                    Vector3 At(float d, float h) => P(right ? Length+d : -d, h, back ?? d);
                    return new[] { At(-.152f,.002f), At(-.152f,-.057f), At(-.040f,-.075f),
                        At(.010f,-.075f), At(.016f,-.065f), At(.016f,-.015f), At(0,0) };
                }
                var west = Section(false, null);
                var eastEnd = Section(true, null);
                Run(Zinc, Section(false, -8.38f), west, true, false);
                Run(Zinc, west, eastEnd, false, false);
                Run(Zinc, eastEnd, Section(true, -8.41f), false, true);
            }

            void Hip(Vector3 a, Vector3 b)
            {
                // A low folded cover follows the actual intersection of the existing slopes.
                Vector3 line = (b-a).normalized;
                Vector3 across = Vector3.Cross(line, Up).normalized;
                Vector3 normal = Vector3.Cross(across, line);
                Vector3[] Section(Vector3 at, float width)
                {
                    Vector3 At(float x, float y) => at + (across*x + normal*y)*width;
                    return new[] { At(-.095f,-.037f), At(.095f,-.037f), At(.095f,-.016f),
                        At(.016f,.026f), At(-.016f,.026f), At(-.095f,-.016f) };
                }
                var nose = Section(a + line*.19f, 1);
                Run(Zinc, Section(a, .14f), nose, true, false);
                Run(Zinc, nose, Section(b, 1), false, true);
            }

            // Nested open half-round sections. Rings at the end plates stop below the hem.
            static readonly Vector2[] Bowl = {
                new Vector2(-.083f,0), new Vector2(-.078f,-.034f), new Vector2(-.058f,-.060f),
                new Vector2(-.032f,-.077f), new Vector2(0,-.083f), new Vector2(.032f,-.077f),
                new Vector2(.058f,-.060f), new Vector2(.078f,-.034f), new Vector2(.083f,0),
                new Vector2(.083f,.033f)
            };

            void Trough(float a, float b, float outer, float inner, int slot)
            {
                Vector3 At(float x, int i, float k) =>
                    P(x, -.063f + Bowl[i].y*k, .037f + Bowl[i].x*k);
                for (int i = 0; i < Bowl.Length-1; ++i)
                {
                    int j = i+1;
                    Face(slot, At(a,i,outer), At(b,i,outer), At(b,j,outer), At(a,j,outer));
                    Face(slot, At(a,i,inner), At(a,j,inner), At(b,j,inner), At(b,i,inner));
                    Face(slot, At(a,i,outer), At(a,j,outer), At(a,j,inner), At(a,i,inner));
                    Face(slot, At(b,i,outer), At(b,i,inner), At(b,j,inner), At(b,j,outer));
                }
                int n = Bowl.Length-1;
                Face(slot, At(a,0,outer), At(a,0,inner), At(b,0,inner), At(b,0,outer));
                Face(slot, At(a,n,outer), At(b,n,outer), At(b,n,inner), At(a,n,inner));
            }

            void Gutter()
            {
                const float a = .035f, b = Length-.035f;
                Trough(a, b, 1, .897f, Iron);
                Vector3[] Stop(float x)
                {
                    var ring = new Vector3[Bowl.Length];
                    for (int i = 0; i < ring.Length; ++i)
                        ring[i] = P(x, -.063f + Bowl[i].y*.95f, .037f + Bowl[i].x*.95f);
                    return ring;
                }
                Run(Iron, Stop(a-.007f), Stop(a+.008f));
                Run(Iron, Stop(b-.008f), Stop(b+.007f));
                // Rolled bead, tucked into the front lip.
                Vector3[] Bead(float x) => new[] { P(x,-.042f,.115f), P(x,-.042f,.134f),
                    P(x,-.035f,.141f), P(x,-.024f,.137f), P(x,-.019f,.124f), P(x,-.024f,.115f) };
                Run(Fold, Bead(a), Bead(b));
                for (int i = 0; i <= 33; ++i)
                {
                    float s = .18f + (Length-.36f)*i/33;
                    float w = i % 3 == 0 ? .034f : .017f;
                    Trough(s-w, s+w, 1.104f, .942f, Fold);
                }
            }

            void Drop(float s, float level)
            {
                const int n = 12;
                // Angle from vertical down towards the street, with a turned-back mouth.
                Vector3[] Ring(float h, float d, float r, float angle = 0)
                {
                    float t = angle*Mathf.Deg2Rad;
                    Vector3 axis = street*Mathf.Cos(t) + Up*Mathf.Sin(t);
                    var center = P(s,h,d);
                    var loop = new Vector3[n];
                    for (int i = 0; i < n; ++i)
                    {
                        float u = (2*Mathf.PI/n)*i;
                        loop[i] = center + r*(east*Mathf.Cos(u) + axis*Mathf.Sin(u));
                    }
                    return loop;
                }
                void Connect(int slot, Vector3[] a, Vector3[] b)
                {
                    for (int i = 0; i < n; ++i)
                    {
                        int j = (i+1)%n;
                        Face(slot, a[i], a[j], b[j], b[i]);
                    }
                }
                var last = Ring(-.105f,.037f,.082f);
                Cap(Iron, last, true);
                void To(float h, float d, float r, float angle = 0, int slot = Iron)
                {
                    var next = Ring(h,d,r,angle);
                    Connect(slot,last,next);
                    last = next;
                }
                To(-.122f,.037f,.098f);
                To(-.153f,.037f,.098f,0,Fold);
                To(-.232f,.037f,.056f);
                To(-.285f,.037f,.056f,-20);
                To(-.489f,-.149f,.056f,-20);
                To(-.551f,-.149f,.056f);
                To(level+.155f,-.149f,.056f);
                To(level+.090f,-.129f,.056f,32);
                To(level+.012f,-.032f,.056f,52);
                To(level,-.016f,.061f,52,Fold);
                To(level,-.016f,.046f,52,Fold);
                To(level+.062f,-.093f,.046f,52,Iron);
                Cap(Fold,last,false);

                // Three wall fixings, in the solid piers. Clips clear the raised sill course.
                foreach (float h in new[] { -.78f, -3.10f, level+.53f })
                {
                    var upper = Ring(h+.027f,-.149f,.066f);
                    var lower = Ring(h-.027f,-.149f,.066f);
                    Connect(Fold, upper, lower);
                    Cap(Fold, upper, true);
                    Cap(Fold, lower, false);
                    Vector3[] Tab(float x) => new[] { P(x,h-.016f,-.30f), P(x,h-.016f,-.204f),
                        P(x,h+.016f,-.204f), P(x,h+.016f,-.30f) };
                    Run(Fold, Tab(s-.024f), Tab(s+.024f));
                }
            }

            internal void Street(Vector3[] v)
            {
                Fascia();
                Hip(v[25183], v[25182]);
                Hip(v[25186], v[25181]);
                Gutter();
                // July 2020 reading only. The corner and the gap after W6 are approximate.
                // No repetition into the unseen eastern bays.
                Drop(.29f+.30f, -7.10f);
                Drop(.29f+6*(43.11924f/14), -6.82f);
            }

            internal void Fill(Mesh mesh)
            {
                mesh.SetVertices(points);
                mesh.subMeshCount = ids.Length;
                for (int i = 0; i < ids.Length; ++i) mesh.SetTriangles(ids[i], i, false);
                mesh.RecalculateNormals();
                mesh.RecalculateBounds();
            }
        }
    }
}

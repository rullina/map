using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Tavda3D
{
    // Private Q01 comparison, 163764143. Only the street end is evidenced.
    // All construction is in the source MeshFilter's frame, including the roof seams.
    internal sealed class SchoolGable : MonoBehaviour
    {
        const int Sheet = 0, Fold = 1, Wall = 2, Panel = 3;
        Material finish;

        // Delay allocation until first activation. Inactive, discarded tiles own no material.
        void Awake()
        {
            var shader = Resources.Load<Shader>("SchoolGable");
            if (!shader || !shader.isSupported) return; // shared, opaque fallback
            var renderer = GetComponent<MeshRenderer>();
            var m = renderer.sharedMaterials;
            if (!m[Wall].HasProperty("_NormalMap")) return;
            finish = new Material(shader) { name = "Q01 gym end finish" };
            finish.SetColor("_BaseColor", m[Wall].GetColor("_BaseColor"));
            finish.SetColor("_Panel", m[Panel].GetColor("_BaseColor"));
            finish.SetTexture("_BaseMap", m[Wall].GetTexture("_BaseMap"));
            finish.SetTexture("_NormalMap", m[Wall].GetTexture("_NormalMap"));
            m[Wall] = m[Panel] = finish;
            renderer.sharedMaterials = m;
        }

        void OnDestroy()
        {
            if (finish) Destroy(finish);
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q01_g1_school1" || part.transform.Find("Gym street end")) return;
            var mesh = part.GetComponent<MeshFilter>().sharedMesh;
            var mats = part.GetComponent<MeshRenderer>().sharedMaterials;
            var collider = part.GetComponent<MeshCollider>();
            if (mesh.vertexCount != 64268 || mesh.subMeshCount != keys.Length ||
                mats.Length != keys.Length || (collider && collider.sharedMesh == mesh))
                throw new InvalidDataException("U32 requires the staged school render mesh");

            int Index(string key)
            {
                int i = Array.IndexOf(keys, key);
                if (i < 0 || !mats[i]) throw new InvalidDataException("U32 missing " + key);
                return i;
            }

            var v = mesh.vertices;
            var end = new End(v);
            var edits = new Dictionary<int, List<int>>();
            // No triangle offsets: another end of the school may already be compacted.
            void Filter(string key, int windows, int plaster = 0, int roof = 0)
            {
                int sub = Index(key);
                var ids = mesh.GetTriangles(sub);
                var keep = new List<int>(ids.Length);
                for (int i = 0; i < ids.Length; i += 3)
                {
                    int a = ids[i], b = ids[i+1], c = ids[i+2];
                    if (key == "roof_galvanized" || key == "roof_ridge")
                    {
                        if (key == "roof_galvanized" ? a == 25275 && b == 25276 && c == 25277 :
                            a == 25439 && ((b == 25440 && c == 25441) || (b == 25441 && c == 25442)))
                        {
                            --roof;
                            continue;
                        }
                    }
                    else
                    {
                        Vector3 x = end.Coordinates(v[a]), y = end.Coordinates(v[b]), z = end.Coordinates(v[c]);
                        int bay = end.Bay(x);
                        if (bay >= 0 && end.Bay(y) == bay && end.Bay(z) == bay)
                        {
                            --windows;
                            continue;
                        }
                        if (end.Skin(x) && end.Skin(y) && end.Skin(z))
                        {
                            // Resurface the exact shallow render, preserving its silhouette and returns.
                            end.Plaster(v[a], v[b], v[c], x, y, z);
                            --plaster;
                            continue;
                        }
                    }
                    keep.Add(a); keep.Add(b); keep.Add(c);
                }
                if (windows != 0 || plaster != 0 || roof != 0)
                    throw new InvalidDataException("U32 unexpected gym geometry in " + key);
                edits.Add(sub, keep);
            }

            Filter("glass_s1", 16);
            Filter("trim_limestone", 56);
            Filter("trim_window_white", 56);
            const string trim = "trim_window_sch_";
            Filter(trim + "bead", 128);
            Filter(trim + "haze", 8);
            Filter(trim + "lining", 24);
            Filter(trim + "return", 128);
            Filter(trim + "shade", 8);
            Filter(trim + "sky", 8);
            Filter(trim + "wash", 80, 88);
            Filter(trim + "chalk", 0, 88);
            Filter(trim + "runoff", 0, 88);
            Filter("roof_galvanized", 0, 0, 1);
            Filter("roof_ridge", 0, 0, 2);

            var surfaces = new[] { mats[Index("roof_galvanized")], mats[Index("roof_ridge")],
                                   mats[Index("wall_s1_white")], mats[Index("door_dark")] };
            end.Roof(v);
            var detail = end.Build(owned);
            var child = new GameObject("Gym street end") { layer = part.layer, isStatic = part.isStatic };
            child.SetActive(false);
            child.transform.SetParent(part.transform, false);
            child.AddComponent<MeshFilter>().sharedMesh = detail;
            child.AddComponent<MeshRenderer>().sharedMaterials = surfaces;
            child.AddComponent<SchoolGable>();
            // All selection checks precede the first write. Source arrays and collider stay intact.
            foreach (var edit in edits) mesh.SetTriangles(edit.Value, edit.Key, false);
            child.SetActive(true);
        }

        sealed class End
        {
            readonly Vector3 foot, along, outward;
            readonly float width;
            readonly List<Vector3> vertices = new List<Vector3>(4600);
            readonly List<Vector3> normals = new List<Vector3>(4600);
            readonly List<Vector3> uv = new List<Vector3>(4600);
            readonly List<int>[] sub = { new List<int>(), new List<int>(), new List<int>(), new List<int>() };

            internal End(Vector3[] v)
            {
                foot = v[24930];
                var edge = v[24929] - foot;
                width = edge.magnitude;
                along = edge / width;
                outward = Vector3.Cross(along, Vector3.up);
                if (Mathf.Abs(width - 15.30074f) > .001f ||
                    (v[25276] - v[25274]).sqrMagnitude > 1e-9f ||
                    (v[25277] - v[25269]).sqrMagnitude > 1e-9f ||
                    (v[25275] - v[25268]).sqrMagnitude > 1e-9f ||
                    (Coordinates(v[25275]) - new Vector3(7.66205f, 8.195f, -6.36656f)).sqrMagnitude > 1e-6f)
                    throw new InvalidDataException("U32 gym anchors changed");
            }

            internal Vector3 Coordinates(Vector3 p)
            {
                Vector3 d = p - foot;
                return new Vector3(Vector3.Dot(d, along), d.y, Vector3.Dot(d, outward));
            }

            internal int Bay(Vector3 p)
            {
                if (p.y < 3.129f || p.y > 5.871f || p.z < -.011f || p.z > .263f) return -1;
                int i = Mathf.FloorToInt(p.x * 4f / width);
                return i >= 0 && i < 4 && Mathf.Abs(p.x - (i + .5f) * width * .25f) <= 1.076f ? i : -1;
            }

            internal bool Skin(Vector3 p) => p.x >= -.001f && p.x <= width + .001f &&
                p.y >= -.001f && p.y <= 6.551f && p.z > .014f && p.z < .022f;

            void Vertex(Vector3 p, Vector3 n, Vector3 tex)
            {
                vertices.Add(p); normals.Add(n); uv.Add(tex);
            }

            void Tri(int group, Vector3 a, Vector3 b, Vector3 c,
                     Vector3 x = default, Vector3 y = default, Vector3 z = default)
            {
                var n = Vector3.Cross(b-a, c-a).normalized;
                int i = vertices.Count;
                Vertex(a, n, x); Vertex(b, n, y); Vertex(c, n, z);
                sub[group].Add(i); sub[group].Add(i+1); sub[group].Add(i+2);
            }

            void Quad(int group, Vector3 a, Vector3 b, Vector3 c, Vector3 d,
                      Vector3 x = default, Vector3 y = default, Vector3 z = default, Vector3 w = default)
            {
                Tri(group, a,b,c,x,y,z);
                Tri(group, a,c,d,x,z,w);
            }

            internal void Plaster(Vector3 a, Vector3 b, Vector3 c, Vector3 x, Vector3 y, Vector3 z)
            {
                x.z = y.z = z.z = -1f;
                Tri(Wall,a,b,c,x,y,z);
            }

            internal void Roof(Vector3[] v)
            {
                var left = v[25276];
                var right = v[25277];
                var start = v[25275];
                var mid = (left + right) * .5f;
                var peak = new Vector3(mid.x, start.y, mid.z);
                var u = (right-left).normalized;
                var forward = Vector3.Cross(u, Vector3.up);
                // Two infill triangles meet the untouched slopes on their original hip edges.
                Tri(Sheet, left, peak, start);
                Tri(Sheet, start, peak, right);
                Vector3 shift = peak - start + forward * .031f;
                for (int i = 0; i < 4; ++i)
                {
                    Vector3 a = v[25439+i], b = v[25439+(i+1)%4];
                    Quad(Fold, a,b,b+shift,a+shift);
                }
                Quad(Fold,v[25439]+shift,v[25440]+shift,v[25441]+shift,v[25442]+shift);

                // Bent sheet at the rakes. Its return overlaps the recessed face, hiding daylight.
                var section = new[] { Vector3.zero, forward*.018f-Vector3.up*.017f,
                    forward*.018f-Vector3.up*.089f, -forward*.008f-Vector3.up*.107f,
                    -forward*.236f-Vector3.up*.107f, -forward*.236f };
                for (int i = 0; i < section.Length-1; ++i)
                {
                    Vector3 a = section[i], b = section[i+1];
                    int material = i <= 1 ? Sheet : Fold;
                    Quad(material,left+a,left+b,peak+b,peak+a);
                    Quad(material,peak+a,peak+b,right+b,right+a);
                    if (i == 0) continue;
                    Tri(Fold, left,left+b,left+a);
                    Tri(Fold, right,right+a,right+b);
                }

                // A vertical rhythm is visible. Pitch, small folds and depth are estimates.
                float half = (right-left).magnitude * .5f;
                float rise = peak.y - mid.y;
                const int count = 80;
                float boundary = -7.55f;
                for (int i = 0; i < count; ++i)
                {
                    float x0 = boundary;
                    boundary = (i+1-count/2) * (15.10f/count);
                    if (i != count/2-1 && i != count-1) boundary += .012f*Mathf.Sin(i*2.17f);
                    float x1 = boundary;
                    float tone = .99f + .08f*Mathf.Sin(i*1.437f) + .055f*Mathf.Cos(i*2.63f);
                    float z = -.194f + .002f*Mathf.Cos(i*2.7f);
                    float x = x0, depth = -.222f, value = .51f;
                    void Strip(float nx, float nz, float light)
                    {
                        float h = rise*(1f-Mathf.Abs(x)/half)-.072f;
                        float nh = rise*(1f-Mathf.Abs(nx)/half)-.072f;
                        var p = mid + u*x + forward*depth;
                        var q = mid + u*nx + forward*nz;
                        Quad(Panel, p-Vector3.up*.008f, q-Vector3.up*.008f, q+Vector3.up*nh, p+Vector3.up*h,
                            new Vector3(x,-.008f,value),new Vector3(nx,-.008f,light),
                            new Vector3(nx,nh,light),new Vector3(x,h,value));
                        x = nx; depth = nz; value = light;
                    }
                    Strip(x0+.008f,z-.005f,tone*.82f);
                    Strip(x0+.015f,z,tone);
                    Strip(x1-.012f,z,tone*.98f);
                    Strip(x1-.005f,z-.004f,tone*.84f);
                    Strip(x1,-.222f,.51f);
                }
            }

            internal Mesh Build(List<Mesh> owned)
            {
                var mesh = new Mesh { name = "Q01 gym street end" };
                owned.Add(mesh);
                mesh.SetVertices(vertices);
                mesh.SetNormals(normals);
                mesh.SetUVs(0, uv);
                mesh.subMeshCount = sub.Length;
                for (int i = 0; i < sub.Length; ++i) mesh.SetTriangles(sub[i], i, false);
                mesh.RecalculateBounds();
                return mesh;
            }
        }
    }
}

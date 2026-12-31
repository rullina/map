using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Q01, School36 G1 only. W1 is the westernmost street window.
    internal static class SchoolWest
    {
        const string White = "trim_window_white", Stone = "trim_limestone";
        const string Trim = "trim_window_sch_", Bead = Trim + "bead", Wash = Trim + "wash";
        const string Child = "School west W3 W5 W6";

        // In the original MeshFilter frame. Parent translation applies exactly once.
        // Staged outline points 20 -> 21, relative to (-1218.94, 35.585, -356.83).
        static readonly Vector3 Step = new Vector3(41.51f, 0, 11.67f) / 14;
        static readonly float Pitch = Step.magnitude;
        static readonly Vector3 Along = Step.normalized;
        static readonly Vector3 Out = new Vector3(-Along.z, 0, Along.x);
        static readonly Vector3 W3 = new Vector3(-47.95f, 1.75424f, 14.47f) + 2.5f * Step;
        static Vector3 Local(float x, float y, float d) => Along*x + Vector3.up*y + Out*d;

        // Require all three corners inside one envelope. This keeps the continuous
        // plaster skin, sill course and both neighbours even on a reordered index list.
        static int Bay(Vector3 point, string key)
        {
            var q = point - W3;
            float x = Vector3.Dot(q, Along), d = Vector3.Dot(q, Out), h = q.y;
            if (Mathf.Abs(x-Pitch) < .871f && h > -.141f && h < 2.201f &&
                d > -.011f && d < .263f) return 4;
            if (key == White && h > -.001f && h < 2.061f && Mathf.Abs(d-.085f) < .001f ||
                key == Bead && h > 1.619f && h < 2.021f && d > .032f && d < .086f)
            {
                if (Mathf.Abs(x-2*Pitch) < .322f) return 5;
                if (Mathf.Abs(x-3*Pitch) < .322f) return 6;
            }
            return 0;
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q01_g1_school1" || part.transform.Find(Child)) return;
            var src = part.GetComponent<MeshFilter>().sharedMesh;
            var mats = part.GetComponent<MeshRenderer>().sharedMaterials;
            if (src.vertexCount != 64268 || src.subMeshCount != keys.Length || mats.Length != keys.Length)
                throw new InvalidDataException("SchoolWest requires the School36 G1 mesh");

            var pos = src.vertices;
            var edits = new List<(int slot, int[] ids, int count)>();
            void Select(string key, int fourth, int each = 0)
            {
                int slot = Array.IndexOf(keys, key);
                if (slot < 0) throw new InvalidDataException(key);
                int[] ids = src.GetTriangles(slot);  // Private copy, never Part.indices.
                int write = 0, w4 = 0, w5 = 0, w6 = 0;
                for (int j = 0; j < ids.Length; j += 3)
                {
                    int a = ids[j], b = ids[j+1], c = ids[j+2];
                    int bay = Bay(pos[a], key);
                    if (bay != 0 && Bay(pos[b], key) == bay && Bay(pos[c], key) == bay)
                    {
                        if (bay == 4) w4++;
                        else if (bay == 5) w5++;
                        else w6++;
                        continue;
                    }
                    ids[write++] = a; ids[write++] = b; ids[write++] = c;
                }
                if (w4 != fourth || w5 != each || w6 != each)
                    throw new InvalidDataException("SchoolWest profile mismatch " + key);
                edits.Add((slot, ids, write));
            }
            Select("glass_s1", 4);
            Select(Stone, 14);
            Select(Bead, 32, 8);
            Select(Trim+"haze", 2);
            Select(Trim+"lining", 6);
            Select(Trim+"return", 20);
            Select(Trim+"shade", 2);
            Select(Trim+"sky", 2);
            Select(Wash, 14);
            Select(White, 14, 4);

            // HQ omits the 48 displaced U20 stops before Mount. Reuse its paint.
            Material Get(string key) => mats[Array.IndexOf(keys, key)];
            var paint = Get(Stone);
            var joinery = part.transform.Find("School joinery");
            if (joinery)
                foreach (var m in joinery.GetComponent<MeshRenderer>().sharedMaterials)
                    if (m && m.name == "Q01_in_wood") { paint = m; break; }

            var build = new Detail();
            build.Pediment();
            build.Frame(2 * Pitch);
            build.Frame(3 * Pitch);
            var mesh = build.Bake(owned);
            var extra = new GameObject(Child) { layer = part.layer };
            extra.transform.SetParent(part.transform, false);
            extra.AddComponent<MeshFilter>().sharedMesh = mesh;
            var render = extra.AddComponent<MeshRenderer>();
            render.sharedMaterials = new[] { Get(Stone), Get(Wash), Get(White), Get(Bead), paint };
            render.shadowCastingMode = ShadowCastingMode.On;
            render.receiveShadows = true;
            // The independently built MeshCollider and the bounds stay intact.
            foreach (var e in edits) src.SetTriangles(e.ids, 0, e.count, e.slot, false);
        }

        sealed class Detail
        {
            const int StoneFace = 0, Light = 1, Sash = 2, Seal = 3, Paint = 4;
            readonly List<Vector3> vertices = new List<Vector3>();
            readonly List<Vector3> normals = new List<Vector3>();
            readonly List<int>[] indices = { new(), new(), new(), new(), new() };
            static Vector3 P(float x, float h, float d) => new Vector3(x,h,d);

            // Work in the right-handed wall frame before adding the module offset.
            void Face(int mat, Vector3 a, Vector3 b, Vector3 c, Vector3? d = null)
            {
                Vector3 n = Vector3.Cross(b-a, c-a).normalized;
                var normal = Local(n.x,n.y,n.z);
                void Add(Vector3 v)
                {
                    vertices.Add(W3 + Local(v.x,v.y,v.z));
                    normals.Add(normal);
                }
                int i = vertices.Count;
                Add(a); Add(b); Add(c);
                var ids = indices[mat];
                ids.Add(i); ids.Add(i+1); ids.Add(i+2);
                if (!d.HasValue) return;
                Add(d.Value);
                ids.Add(i); ids.Add(i+2); ids.Add(i+3);
            }

            // Successive rectangular sections. Small flares return around both ends.
            void Course(float x, float back, params (float h, float half, float front, int tint)[] levels)
            {
                Vector3[] ring = null;
                foreach (var r in levels)
                {
                    float a = x-r.half, b = x+r.half, h = r.h;
                    var next = new[] { P(a,h,back), P(a,h,r.front), P(b,h,r.front), P(b,h,back) };
                    if (ring == null) Face(StoneFace,next[3],next[2],next[1],next[0]);
                    else for (int i = 0; i < 4; i++)
                    {
                        int j = (i+1)%4;
                        Face(r.tint,ring[i],ring[j],next[j],next[i]);
                    }
                    ring = next;
                }
                Face(Light,ring[0],ring[1],ring[2],ring[3]);
            }

            internal void Pediment()
            {
                // Short, eased corbels clear the retained 850 mm half-head.
                foreach (int sign in new[] { -1, 1 })
                    Course(sign*.965f, .008f,
                        (1.676f,.065f,.089f,StoneFace), (1.701f,.080f,.117f,Light),
                        (1.746f,.080f,.117f,Light), (1.758f,.070f,.105f,StoneFace),
                        (1.902f,.070f,.130f,Light), (1.970f,.074f,.157f,Light),
                        (2.021f,.082f,.204f,Light), (2.054f,.091f,.218f,StoneFace),
                        (2.067f,.101f,.245f,Light), (2.122f,.101f,.245f,Light),
                        (2.175f,.103f,.234f,StoneFace));

                // Local return into the right support. Fade it back into the wall.
                Course(1.013f,.006f,
                    (1.257f,.095f,.010f,StoneFace), (1.424f,.100f,.063f,Light),
                    (2.009f,.100f,.063f,Light), (2.098f,.110f,.083f,Light),
                    (2.191f,.110f,.091f,StoneFace));

                // Keep the existing sloping head as a recessed lower step.
                Course(0,.004f,
                    (2.155f,1.102f,.248f,StoneFace), (2.177f,1.126f,.269f,Light),
                    (2.220f,1.126f,.269f,Light), (2.229f,1.119f,.258f,StoneFace),
                    (2.243f,1.119f,.258f,StoneFace), (2.257f,1.153f,.304f,Light),
                    (2.285f,1.153f,.304f,Light), (2.294f,1.145f,.291f,Light));

                // Solid recessed tympanum. The two rakes share the ridge section.
                var l = P(-1.094f,2.273f,.009f);
                var r = P( 1.094f,2.273f,.009f);
                var h = P(0,2.590f,.009f);
                // Leave a 49 mm reveal. A deeper recess loses the whole field
                // to the rake shadow at the staged sky's oblique incidence.
                var z = P(0,0,.186f);
                Face(Light,l+z,r+z,h+z);
                Face(Light,h,r,l);
                Face(StoneFace,l,r,r+z,l+z);
                Face(StoneFace,r,h,h+z,r+z);
                Face(StoneFace,h,l,l+z,h+z);

                Vector3[] Section(float u, float rise) => new[] {
                    P(u,2.265f+rise,.005f), P(u,2.265f+rise,.212f),
                    P(u,2.279f+rise,.244f), P(u,2.319f+rise,.244f),
                    P(u,2.337f+rise,.005f) };
                var left = Section(-1.127f,0);
                var peak = Section(0,.308f);
                var right = Section(1.127f,0);
                for (int i = 0; i < 5; i++)
                {
                    int j = (i+1)%5, tint = i == 0 ? StoneFace : Light;
                    Face(tint,left[i],peak[i],peak[j],left[j]);
                    Face(tint,peak[i],right[i],right[j],peak[j]);
                }
                for (int i = 1; i <= 3; i++)
                {
                    Face(Light,left[0],left[i],left[i+1]);
                    Face(Light,right[0],right[i+1],right[i]);
                }
            }

            internal void Frame(float x)
            {
                void Bar(float u, float lo, float hi)
                {
                    float a = x+u-.034f, b = x+u+.034f;
                    Face(Sash,P(a,lo,.085f),P(b,lo,.085f),P(b,hi,.085f),P(a,hi,.085f));
                }
                // Frontage runs opposite the generator. Split behind the 80 mm rail.
                Bar(-.2736f,0,1.58f);
                Bar( .2128f,0,1.58f);
                Bar(0,1.58f,2.06f);
                foreach (int side in new[] { -1, 1 })
                {
                    float u = x+side*.034f, v = x+side*.047f;
                    float a = side > 0 ? v : u, b = side > 0 ? u : v;
                    float da = side > 0 ? .033f : .085f, db = side > 0 ? .085f : .033f;
                    Face(Seal,P(a,1.62f,da),P(a,2.02f,da),P(b,2.02f,db),P(b,1.62f,db));

                    // Match U20's shoulders and 2.5 mm clearance to the horizontal seals.
                    float left = side < 0 ? x-.726f : x+.034f;
                    float right = side < 0 ? x-.034f : x+.726f;
                    Stop(left-.016f,left-.002f,1.6225f,2.0175f,.085f,.097f);
                    Stop(right+.002f,right+.016f,1.6225f,2.0175f,.085f,.097f);
                    Stop(left-.016f,right+.016f,1.606f,1.620f,.094f,.103f);
                    Stop(left-.016f,right+.016f,2.020f,2.034f,.094f,.103f);
                }
            }

            // Open backing seats directly on the white face without a coincident cap.
            void Stop(float a, float b, float lo, float hi, float seat, float front)
            {
                var p = P(a,lo,front);
                var q = P(b,lo,front);
                var r = P(b,hi,front);
                var s = P(a,hi,front);
                var z = P(0,0,seat-front);
                Face(Paint,p,q,r,s);
                Face(Paint,p,p+z,q+z,q);
                Face(Paint,q,q+z,r+z,r);
                Face(Paint,r,r+z,s+z,s);
                Face(Paint,s,s+z,p+z,p);
            }

            internal Mesh Bake(List<Mesh> owned)
            {
                var mesh = new Mesh { name = Child };
                owned.Add(mesh);
                mesh.SetVertices(vertices);
                mesh.SetNormals(normals);
                mesh.subMeshCount = indices.Length;
                for (int i=0; i<indices.Length; i++) mesh.SetTriangles(indices[i],i,false);
                mesh.RecalculateBounds();
                return mesh;
            }
        }
    }
}

using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // School36 G1 only. The posts, gate assembly and S09 mounting shoes stay in the bake.
    public sealed class SchoolMeshFence : MonoBehaviour
    {
        const string Part = "q01_g1_school1";
        const float Trim = 2.23f;
        const int Bays = 4;
        // 2047562343 at the baked grade, relative to (-1218.94, 35.585, -356.83).
        static readonly Vector3 Gate = new Vector3(-10.56f, .41424f, 40.37f);
        static readonly Vector3 WorldGate = new Vector3(-1229.5f, 35.99924f, -316.46f);
        Material wire;

        readonly struct Run
        {
            public readonly Vector3 east, street;
            public readonly float pitch;
            public readonly int side;

            public Run(int sign, float x, float z, float spacing)
            {
                side = sign;
                east = new Vector3(x, 0, z);
                street = new Vector3(-z, 0, x);
                pitch = spacing;
            }

            // Require the whole triangle to fit one rail/picket envelope.
            // Both thin sheets and the capped pickets nearest the gate occur in G1.
            public int Bay(Vector3 a, Vector3 b, Vector3 c)
            {
                if (!InPlane(a) || !InPlane(b) || !InPlane(c)) return -1;
                float x = side * Vector3.Dot(a, east) - Trim;
                float y = side * Vector3.Dot(b, east) - Trim;
                float z = side * Vector3.Dot(c, east) - Trim;
                int bay = Mathf.FloorToInt((x + y + z) / (3 * pitch));
                if ((uint)bay >= Bays) return -1;
                if (Mathf.Min(x, Mathf.Min(y, z)) < bay * pitch - .0001f ||
                    Mathf.Max(x, Mathf.Max(y, z)) > (bay + 1) * pitch + .0001f) return -1;
                return bay;
            }

            bool InPlane(Vector3 p) => p.y >= .1199f && p.y <= 1.7001f &&
                                       Mathf.Abs(Vector3.Dot(p, street)) < .0221f;
        }

        static readonly Run West = new Run(-1, .95940304f, .28203867f, 2.63138791f);
        static readonly Run East = new Run( 1, .96187964f, .27347315f, 2.53288852f);

        static List<int> Retained(Mesh source, int slot)
        {
            var pos = source.vertices;
            var indices = source.GetTriangles(slot);
            var keep = new List<int>(indices.Length);
            var count = new int[2 * Bays];
            var rails = new int[2 * Bays];
            for (int i = 0; i < indices.Length; i += 3)
            {
                Vector3 a = pos[indices[i]] - Gate, b = pos[indices[i+1]] - Gate, c = pos[indices[i+2]] - Gate;
                int bay = West.Bay(a, b, c);
                if (bay < 0)
                {
                    bay = East.Bay(a, b, c);
                    if (bay >= 0) bay += Bays;
                }
                if (bay < 0)
                {
                    keep.Add(indices[i]);
                    keep.Add(indices[i+1]);
                    keep.Add(indices[i+2]);
                    continue;
                }
                count[bay]++;
                if (a.y > .23f && a.y < 1.62f && b.y > .23f && b.y < 1.62f && c.y > .23f && c.y < 1.62f)
                    rails[bay]++;
            }
            for (int i = 0; i < count.Length; ++i)
                if (rails[i] != 12 || count[i] != (i % Bays == 0 ? 100 : 44))
                    throw new InvalidOperationException("School fence bay mismatch " + i);
            return keep;
        }

        // Closed, mitred steel section. The first two coordinates inset a corner from
        // the post and rail. The third measures depth towards the street, in metres.
        static readonly Vector3[] Section = {
            new Vector3(0,0,-.019f), new Vector3(0,0,.019f),
            new Vector3(.003f,.003f,.022f), new Vector3(.034f,.067f,.022f),
            new Vector3(.037f,.070f,.019f), new Vector3(.037f,.070f,.009f),
            new Vector3(.042f,.075f,.009f), new Vector3(.044f,.077f,.007f),
            new Vector3(.044f,.077f,-.007f), new Vector3(.042f,.075f,-.009f),
            new Vector3(.037f,.070f,-.009f), new Vector3(.037f,.070f,-.019f),
            new Vector3(.034f,.067f,-.022f), new Vector3(.003f,.003f,-.022f)
        };

        sealed class Assembly
        {
            readonly List<Vector3> vertices = new List<Vector3>(1824);
            readonly List<Vector3> normals = new List<Vector3>(1824);
            readonly List<Vector4> uv = new List<Vector4>(1824);
            readonly List<int> frame = new List<int>(), channel = new List<int>(), net = new List<int>();

            void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, List<int> tris)
            {
                int j = vertices.Count;
                Vector3 n = Vector3.Cross(b-a, c-a).normalized;
                vertices.Add(a); vertices.Add(b); vertices.Add(c); vertices.Add(d);
                for (int i = 0; i < 4; ++i) normals.Add(n);
                tris.Add(j); tris.Add(j+1); tris.Add(j+2);
                tris.Add(j); tris.Add(j+2); tris.Add(j+3);
            }

            public void Add(Run run, int bay)
            {
                // Seat inside each existing post face by about 1-2.4 mm. The nested gate post
                // is wider and has a slightly different bearing.
                float start = Trim + bay * run.pitch;
                float near = run.side * (start + (bay == 0 ? .098f : .049f));
                float far = run.side * (start + run.pitch - .049f);
                float left = Mathf.Min(near, far), right = Mathf.Max(near, far);
                Vector3 Point(int corner, Vector3 s)
                {
                    float x = corner == 0 || corner == 3 ? left + s.x : right - s.x;
                    float y = corner < 2 ? .24f + s.y : 1.61f - s.y;
                    return Gate + x * run.east + y * Vector3.up + s.z * run.street;
                }
                for (int i = 0; i < Section.Length; ++i)
                {
                    Vector3 a = Section[i], b = Section[(i+1) % Section.Length];
                    for (int j = 0; j < 4; ++j)
                    {
                        int next = (j+1) % 4;
                        Quad(Point(j,a), Point(next,a), Point(next,b), Point(j,b),
                             i >= 5 && i < 10 ? channel : frame);
                        for (int k = 0; k < 4; ++k) uv.Add(Vector4.zero);
                    }
                }
                // One two-sided sheet, buried 2 mm in the retaining channel.
                var inset = new Vector3(.042f, .075f, 0);
                Quad(Point(0,inset), Point(1,inset), Point(2,inset), Point(3,inset), net);
                float dx = (right-left)*.5f - inset.x, dy = (1.61f-.24f)*.5f - inset.y;
                uv.Add(new Vector4(-dx,-dy,-1,-1)); uv.Add(new Vector4(dx,-dy,1,-1));
                uv.Add(new Vector4(dx,dy,1,1)); uv.Add(new Vector4(-dx,dy,-1,1));
            }

            public void Fill(Mesh mesh)
            {
                mesh.SetVertices(vertices);
                mesh.SetNormals(normals);
                mesh.SetUVs(0, uv);
                mesh.subMeshCount = 3;
                mesh.SetTriangles(frame, 0, false);
                mesh.SetTriangles(channel, 1, false);
                mesh.SetTriangles(net, 2, false);
                mesh.RecalculateBounds();
            }
        }

        static void Paint(MeshRenderer renderer, int index, Color32 tint, float sheen)
        {
            var block = new MaterialPropertyBlock();
            block.SetColor("_BaseColor", tint);
            block.SetFloat("_Sheen", sheen);
            block.SetFloat("_InvMean", 1.919f);
            renderer.SetPropertyBlock(block, index);
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != Part) return;
            var mesh = part.GetComponent<MeshFilter>().sharedMesh;
            var solid = part.GetComponent<MeshCollider>();
            int slot = Array.IndexOf(keys, "metal_fence_dark");
            if (slot < 0 || mesh.subMeshCount != keys.Length || !mesh.isReadable ||
                (solid && solid.sharedMesh == mesh) ||
                (part.transform.TransformPoint(Gate) - WorldGate).sqrMagnitude > 1e-6f)
                throw new InvalidOperationException("Unexpected School36 G1 fence input");

            var keep = Retained(mesh, slot);
            Material steel = part.GetComponent<MeshRenderer>().sharedMaterials[slot];
            var shader = Resources.Load<Shader>("SchoolFenceWire");
            if (!steel || !shader || !shader.isSupported)
                throw new InvalidOperationException("Missing school fence finish or SchoolFenceWire shader");

            var panels = new Assembly();
            for (int i = 0; i < Bays; ++i)
            {
                panels.Add(West, i);
                panels.Add(East, i);
            }
            // Activate the material owner before parenting under a possibly inactive district.
            var child = new GameObject("School fence sections") { layer = part.layer };
            var owner = child.AddComponent<SchoolMeshFence>();
            try
            {
                child.transform.SetParent(part.transform, false);
                owner.wire = new Material(shader) { name = "Q01 woven steel" };
                var insert = new Mesh { name = "School fence frames and wire" };
                owned.Add(insert);
                panels.Fill(insert);
                child.AddComponent<MeshFilter>().sharedMesh = insert;
                var view = child.AddComponent<MeshRenderer>();
                view.sharedMaterials = new[] { steel, steel, owner.wire };
                view.shadowCastingMode = ShadowCastingMode.On;
                Paint(view, 0, new Color32(113, 63, 49, 255), .30f);
                Paint(view, 1, new Color32(79, 50, 40, 255), .21f);
                mesh.SetTriangles(keep, slot, false);
            }
            catch
            {
                Discard(child);
                throw;
            }
        }

        static void Discard(UnityEngine.Object asset)
        {
            if (Application.isPlaying) Destroy(asset);
            else DestroyImmediate(asset);
        }

        void OnDestroy()
        {
            if (wire) Discard(wire);
        }
    }
}

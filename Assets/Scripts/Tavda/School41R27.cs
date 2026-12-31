using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Studied Q06 only. Continue the visible south edge of 93323550 to its
    // shared Q05 corner with 134742267. No turn up the garage boundary.
    internal sealed class School41R27 : MonoBehaviour
    {
        const string Label = "R27 mapped edge 93323550";
        const int Posts = 0, Panels = 2, Grass = 5;
        TavdaWorldBootstrap world;
        MeshRenderer source, view;

        static bool Matches(Mesh mesh, int slot, int n, uint expected)
        {
            if (!mesh || !mesh.isReadable || mesh.subMeshCount <= slot ||
                mesh.GetIndexCount(slot) != n) return false;
            var v = mesh.vertices;
            uint hash = 2166136261u;
            static uint Mix(uint h, float a) => unchecked((h ^ (uint)BitConverter.SingleToInt32Bits(a)) * 16777619u);
            foreach (int i in mesh.GetTriangles(slot))
            {
                var p = v[i];
                hash = Mix(Mix(Mix(hash, p.x), p.y), p.z);
            }
            return hash == expected;
        }

        // Coordinates in retained Q06 metres. The first 0.147 m are level.
        // This plane fits the remaining Q05 grass faces to <0.01 mm in the cache.
        // It also seats each post corner separately, without an assumed buried depth.
        static Vector3 Seat(Vector3 p)
        {
            p.y = Mathf.Max(.99977112f, 1.79100339f + .04932807f * (p.x - 162.315175f)
                                                   + .04931173f * (p.z - 26.499412f));
            return p;
        }

        static void Build(Mesh mesh)
        {
            var verts = new List<Vector3>(176);
            var posts = new List<int>(180);
            var panels = new List<int>(84);
            void Quad(List<int> dst, Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                int k = verts.Count;
                verts.Add(a); verts.Add(b); verts.Add(c); verts.Add(d);
                dst.Add(k); dst.Add(k+1); dst.Add(k+2);
                dst.Add(k); dst.Add(k+2); dst.Add(k+3);
            }

            // Match the adjacent two-sided sheet, post section and height convention.
            var low = Vector3.up * .10f;
            var high = Vector3.up * 1.25f;
            void Bay(Vector3 a, Vector3 b)
            {
                Quad(panels, b+low, b+high, a+high, a+low);
                Quad(panels, a+low, a+high, b+high, b+low);
            }

            var start = new Vector3(149.92f, .99977112f, 22.668703f);
            var end = new Vector3(162.315175f, 1.79100339f, 26.499412f);
            var prev = new Vector3(150.060872f, .99977112f, 22.712240f);
            Bay(start, prev);
            var ring = new[] { Vector3.right, Vector3.forward, Vector3.left, Vector3.back };
            var top = new Vector3[4];
            // The start already has a post. Six spans satisfy Q06's 2.5 m maximum.
            for (int i = 1; i <= 6; i++)
            {
                var p = Seat(Vector3.Lerp(start, end, i / 6f));
                Bay(prev, p);
                prev = p;
                for (int k = 0; k < 4; k++)
                    top[k] = p + ring[k] * .061f + Vector3.up * 1.38f;
                for (int k = 0; k < 4; k++)
                {
                    int j = (k+1) % 4;
                    Quad(posts, Seat(top[k]), top[k], top[j], Seat(top[j]));
                }
                Quad(posts, top[0], top[3], top[2], top[1]);
            }
            mesh.SetVertices(verts);
            mesh.subMeshCount = 2;
            mesh.SetTriangles(posts, 0, false);
            mesh.SetTriangles(panels, 1, false);
            mesh.RecalculateBounds();
            mesh.RecalculateNormals();
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "Retained q06_details.bytes" || owned == null ||
                keys == null || keys.Length != 11 || keys[Posts] != "metal_fence_dark" ||
                keys[Panels] != "q6_fence" || part.transform.Find(Label) ||
                Array.IndexOf(Environment.GetCommandLineArgs(), "-noSchool41R27") >= 0) return;
            var t = part.transform;
            var original = part.GetComponent<MeshFilter>()?.sharedMesh;
            var host = part.GetComponent<MeshRenderer>();
            var mats = host ? host.sharedMaterials : null;
            if (t.position != new Vector3(-1219,28,-656) || t.rotation != Quaternion.identity ||
                t.lossyScale != Vector3.one || !original || original.vertexCount != 17145 ||
                !owned.Contains(original) || mats == null || mats.Length < keys.Length ||
                !mats[Posts] || !mats[Panels] || !Matches(original, Posts, 7530, 0x451e9c21u) ||
                !Matches(original, Panels, 3084, 0xec2b1106u))
            {
                Debug.LogWarning("[R27] Changed retained fence. Skipped.", part);
                return;
            }
            var mesh = new Mesh { name = Label };
            owned.Add(mesh);
            Build(mesh);
            var child = new GameObject(Label) { layer = part.layer };
            child.SetActive(false);
            child.transform.SetParent(t, false);
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            var display = child.AddComponent<MeshRenderer>();
            display.enabled = false;
            display.sharedMaterials = new[] { mats[Posts], mats[Panels] };
            var binding = child.AddComponent<School41R27>();
            binding.source = host;
            binding.view = display;
            child.SetActive(true);
        }

        // Both tiles exist on district activation. Q05 is loaded after this part.
        bool Ground(string path, Vector3 origin, int count, uint hash)
        {
            var t = world.ActiveGroup.Find(path);
            return t && t.position == origin && t.rotation == Quaternion.identity &&
                   t.lossyScale == Vector3.one &&
                   Matches(t.GetComponent<MeshFilter>()?.sharedMesh, Grass, count, hash);
        }

        void Awake()
        {
            world = GetComponentInParent<TavdaWorldBootstrap>();
            if (!world || !world.ActiveGroup ||
                !Ground("Q06/q06_ground", new Vector3(-1219,28,-656), 3666, 0xc216d04fu) ||
                !Ground("Q05/q05_ground", new Vector3(-919,28,-656), 3531, 0x48cae999u))
            {
                enabled = false;
                Debug.LogWarning("[R27] Ground unavailable or changed. Skipped.", this);
            }
        }

        void OnEnable() => LateUpdate();
        void OnDisable() { if (view) view.enabled = false; }
        void LateUpdate()
        {
            var study = world ? world.Studies : null;
            bool show = study != null && study.Enabled && study.Current == 0 && study.ActiveParcel < 0 &&
                        world.NeighborhoodDetail && source && source.enabled && !source.forceRenderingOff;
            if (view.enabled != show) view.enabled = show;
        }
    }
}

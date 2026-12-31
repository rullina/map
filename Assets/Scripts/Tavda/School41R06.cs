using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    internal static class School41R06
    {
        const int Herb = 1, First = 37 * 3, Count = 20 * 3;

        static uint Mix(uint h, float value) =>
            unchecked((h ^ (uint)BitConverter.SingleToInt32Bits(value)) * 16777619u);

        // After CorridorGreen. Keep its hidden groups and the separately built collider.
        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q05_sites" || owned == null || keys == null ||
                keys.Length != 7 || keys[Herb] != "q05_herb") return;
            var tr = part.transform;
            if (!tr.parent || tr.parent.name != "Q05" || tr.position != new Vector3(-919, 28, -656) ||
                tr.rotation != Quaternion.identity || tr.lossyScale != Vector3.one) return;

            var filter = part.GetComponent<MeshFilter>();
            var renderer = part.GetComponent<MeshRenderer>();
            var src = filter ? filter.sharedMesh : null;
            if (!renderer || !src || !src.isReadable || src.vertexCount != 6171 ||
                src.subMeshCount != keys.Length || src.GetTopology(Herb) != MeshTopology.Triangles ||
                src.GetIndexCount(Herb) != 149 * 3) return;

            // Reuse the loaded district material, including its world-space wear and lighting fields.
            var ground = tr.parent.Find("q05_ground");
            var surface = ground ? ground.GetComponent<MeshRenderer>() : null;
            if (!surface || ground.position != tr.position) return;
            var grass = Array.Find(surface.sharedMaterials, m => m && m.name == "Q01_terrain_grass");
            var mats = renderer.sharedMaterials;
            if (!grass || !grass.HasProperty("_Kind") || grass.GetFloat("_Kind") != 1f ||
                mats.Length != keys.Length || !mats[Herb] || mats[Herb].name != "Q01_q05_herb") return;

            // Pin the ordered local positions and index run, including both sides of 128848220/1.
            var ids = src.GetTriangles(Herb);
            var vertices = src.vertices;
            uint hash = 2166136261u;
            for (int i = 0; i < ids.Length; ++i)
            {
                if (ids[i] != 111 + i) return;
                var p = vertices[ids[i]];
                hash = Mix(Mix(Mix(hash, p.x), p.y), p.z);
            }
            if (hash != 0xc346db72u) return;

            // Partition once. No overlay, vertex edits, material instances or new renderer.
            var keep = new int[ids.Length - Count];
            Array.Copy(ids, keep, First);
            Array.Copy(ids, First + Count, keep, First, keep.Length - First);
            int extra = mats.Length;
            Array.Resize(ref mats, extra + 1);
            mats[extra] = grass;
            var display = UnityEngine.Object.Instantiate(src);
            owned.Add(display);
            display.name = "q05_sites R06";
            display.subMeshCount = mats.Length;
            display.SetTriangles(keep, Herb, false);
            display.SetTriangles(ids, First, Count, extra, false);
            filter.sharedMesh = display;
            renderer.sharedMaterials = mats;
        }
    }
}

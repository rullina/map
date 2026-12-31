using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // School40 q06_ground, plate side of the 370735035 / 231316186 join only.
    internal static class School41R05
    {
        const int Slab = 2;
        const string CacheKey = "r05-q06_ground/q6_slab";

        static bool Matches(Mesh mesh)
        {
            if (!mesh || !mesh.isReadable || mesh.vertexCount != 6216 ||
                mesh.subMeshCount < 7 || mesh.subMeshCount > 8 || mesh.GetIndexCount(Slab) != 102) return false;
            var v = mesh.vertices;
            uint h = 2166136261u;
            unchecked
            {
                foreach (int i in mesh.GetTriangles(Slab))
                {
                    var p = v[i];
                    h = (h ^ (uint)BitConverter.SingleToInt32Bits(p.x)) * 16777619u;
                    h = (h ^ (uint)BitConverter.SingleToInt32Bits(p.y)) * 16777619u;
                    h = (h ^ (uint)BitConverter.SingleToInt32Bits(p.z)) * 16777619u;
                }
            }
            return h == 0x7c688a5du;
        }

        // Mount after SchoolSlope. Its optional eighth slot and deferred bind stay intact.
        internal static void Install(GameObject part, string[] keys, List<Mesh> owned,
            Dictionary<string, Material> cache)
        {
            if (!part || part.name != "q06_ground" || keys == null || keys.Length != 7 ||
                keys[Slab] != "q6_slab" || keys[0] != "gravel_road" || owned == null || cache == null ||
                (part.transform.position - new Vector3(-1219, 28, -656)).sqrMagnitude > .000001f ||
                Array.IndexOf(Environment.GetCommandLineArgs(), "-school41-no-r05") >= 0) return;

            var filter = part.GetComponent<MeshFilter>();
            var renderer = part.GetComponent<MeshRenderer>();
            if (!filter || !renderer || !owned.Contains(filter.sharedMesh) || !Matches(filter.sharedMesh)) return;
            var slots = renderer.sharedMaterials;
            if (slots.Length != filter.sharedMesh.subMeshCount || !slots[Slab] || !slots[0] ||
                !slots[Slab].shader || slots[Slab].shader.name != "Universal Render Pipeline/Lit" ||
                !slots[0].HasProperty("_BaseMap") || !slots[0].HasProperty("_Kind") ||
                !slots[0].HasProperty("_Metres") || slots[0].GetFloat("_Kind") != 4 ||
                Mathf.Abs(slots[0].GetFloat("_Metres") - 2.10f) > .0001f) return;
            Texture dust = slots[0].GetTexture("_BaseMap");
            if (!dust) return;

            // Reuse Bootstrap's existing lifetime and its already resident gravel texture.
            if (!cache.TryGetValue(CacheKey, out var finish) || !finish)
            {
                var shader = Resources.Load<Shader>("School41R05");
                if (!shader || !shader.isSupported)
                {
                    Debug.LogWarning("[School41] R05 unavailable; retaining q6_slab", part);
                    return;
                }
                finish = new Material(shader) { name = CacheKey };
                cache[CacheKey] = finish;
                finish.SetColor("_BaseColor", slots[Slab].GetColor("_BaseColor"));
                finish.SetFloat("_Smoothness", slots[Slab].GetFloat("_Smoothness"));
                finish.SetTexture("_R05Grit", dust);
            }
            slots[Slab] = finish;
            renderer.sharedMaterials = slots;
        }
    }
}

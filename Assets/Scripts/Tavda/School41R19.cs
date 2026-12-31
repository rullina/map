using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Q01.13 yard envelopes in the shared SchoolGrove suffix. No dated study is edited.
    internal static class School41R19
    {
        const string Label = "R19 yard foliage";
        const string Geometry = "32F3C5033983481AE52C4BE8581DC4816B285CE4EACCDB9B55B1FC336BC14363";
        const string Payload = "0958B41DB24B71F5FEC749E6FF9EA6EAAC401458C2CA58B39CDF6664BCC66A93";
        static readonly string[] Slots = {
            "bark_trunk", "bush_green", "foliage_dark", "foliage_green", "foliage_lime", "foliage_olive"
        };
        static readonly int[] First = { -1, 21990, 38856, 64596, -1, 102882 };
        const int Stride = 60 * 3, Begin = 17 * Stride, End = 22 * Stride;

        static void Check(byte[] bytes, string expected)
        {
            using var hash = SHA256.Create();
            if (BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-", "") != expected)
                throw new InvalidDataException("Recheck R19 source or payload");
        }

        // Two untouched intervals per non-empty submesh. Preserve every vertex ID and winding.
        // [17,22) = P40_crown_rear plus P40A_crown_near, middle, far, end.
        static int[][] Keep(string[] keys, int[][] visible, Vector3[] xyz)
        {
            if (keys == null || keys.Length != Slots.Length || visible.Length != Slots.Length ||
                xyz.Length != 107202) throw new InvalidDataException("Unexpected Q01 layout");
            var kept = new int[Slots.Length][];
            using var data = new MemoryStream(43200);
            using var writer = new BinaryWriter(data);
            for (int i = 0; i < Slots.Length; ++i)
            {
                int[] ids = visible[i];
                if (keys[i] != Slots[i] || ids.Length != (First[i] < 0 ? 0 : 24 * Stride))
                    throw new InvalidDataException("Unexpected yard slot " + i);
                for (int j = 0; j < ids.Length; ++j)
                    if (ids[j] != First[i] + j) throw new InvalidDataException("Changed yard indices");
                if (ids.Length == 0) { kept[i] = ids; continue; }
                for (int j = Begin; j < End; ++j)
                {
                    var p = xyz[ids[j]];
                    writer.Write(p.x); writer.Write(p.y); writer.Write(p.z);
                }
                kept[i] = new int[ids.Length - (End - Begin)];
                Array.Copy(ids, kept[i], Begin);
                Array.Copy(ids, End, kept[i], Begin, ids.Length - End);
            }
            writer.Flush();
            Check(data.ToArray(), Geometry);
            return kept;
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!SchoolLook.Active || !part || part.name != "q01_vegetation" || owned == null ||
                !part.transform.parent || part.transform.parent.name != "Q01") return;
            var grove = part.transform.Find("School grove");
            // The dated fallback and the pre-Grove Q01M render path must remain complete.
            if (!grove || !grove.gameObject.activeSelf || grove.Find(Label)) return;
            GameObject root = null;
            Mesh render = null;
            try
            {
                var filter = part.GetComponent<MeshFilter>();
                var original = filter ? filter.sharedMesh : null;
                var view = part.GetComponent<MeshRenderer>();
                var solid = part.GetComponent<MeshCollider>();
                if (!original || !original.isReadable || !view || original.subMeshCount != Slots.Length ||
                    original.indexFormat != IndexFormat.UInt32 || (solid && solid.sharedMesh == original) ||
                    (part.transform.position - new Vector3(-1219, 35, -356)).sqrMagnitude > .000001f)
                    throw new InvalidDataException("Unexpected vegetation source");
                var materials = view.sharedMaterials;
                var visible = new int[Slots.Length][];
                if (materials.Length != Slots.Length) throw new InvalidDataException("Changed yard materials");
                for (int i = 0; i < Slots.Length; ++i)
                {
                    if (!materials[i] || materials[i].name != "Q01_" + Slots[i] ||
                        original.GetTopology(i) != MeshTopology.Triangles || original.GetBaseVertex(i) != 0)
                        throw new InvalidDataException("Changed yard surface " + i);
                    visible[i] = original.GetIndices(i);
                }
                int[][] kept = Keep(keys, visible, original.vertices);

                // Share the grove's alpha/shadow material and its lifetime. No new texture or shader.
                var canopy = grove.Find("Canopy");
                var surface = canopy ? canopy.GetComponent<MeshRenderer>()?.sharedMaterial : null;
                if (!surface || !surface.shader || !surface.shader.isSupported ||
                    surface.shader.name != "Tavda3D/URP/SchoolFoliage" ||
                    surface.GetTexture("_BaseMap")?.name != "grove1.png" ||
                    !Mathf.Approximately(surface.GetFloat("_Cutoff"), .40f))
                    throw new InvalidDataException("Missing grove canopy material");

                var asset = Resources.Load<TextAsset>("School41R19");
                if (!asset) throw new InvalidDataException("Missing School41R19.bytes");
                var bytes = asset.bytes;
                Check(bytes, Payload);
                using var input = new BinaryReader(new MemoryStream(bytes, false));
                if (input.ReadUInt32() != 0x31393152) throw new InvalidDataException("Wrong R19 header");

                // Create the owner while active, including on district builds under an inactive group.
                root = new GameObject(Label) { layer = part.layer, isStatic = true };
                var owner = root.AddComponent<SchoolGroveOwner>();
                root.SetActive(false);
                root.transform.SetParent(grove, false);
                var levels = new LOD[2];
                var bounds = new Bounds();
                for (int i = 0; i < levels.Length; ++i)
                {
                    var mesh = SchoolGrove.ReadMesh(input, owner, Label + " LOD" + i, input.BaseStream.Length);
                    SchoolGrove.Attach(root, mesh, surface, view.enabled);
                    var layer = root.transform.GetChild(i).GetComponent<MeshRenderer>();
                    levels[i] = new LOD(i == 0 ? .09f : 0f, new Renderer[] { layer });
                    if (i == 0) bounds = mesh.bounds;
                    else bounds.Encapsulate(mesh.bounds);
                }
                if (input.BaseStream.Position != input.BaseStream.Length)
                    throw new InvalidDataException("Trailing R19 data");
                var lod = root.AddComponent<LODGroup>();
                lod.SetLODs(levels);
                lod.localReferencePoint = bounds.center;
                lod.size = bounds.size.y;

                // Publish only after both levels and the separate retained mesh are ready.
                render = UnityEngine.Object.Instantiate(original);
                render.name = "Q01 retained yard foliage";
                for (int i = 0; i < kept.Length; ++i)
                    if (kept[i].Length != 0) render.SetTriangles(kept[i], i, false);
                for (int i = 0; i < kept.Length; ++i)
                    if (!render.GetIndices(i).AsSpan().SequenceEqual(kept[i]))
                        throw new InvalidDataException("Retained yard index mismatch");
                owned.Add(render);
                root.SetActive(true);
                filter.sharedMesh = render;
            }
            catch (Exception e)
            {
                if (root) { root.SetActive(false); SchoolGroveOwner.Discard(root); }
                if (render) { owned.Remove(render); SchoolGroveOwner.Discard(render); }
                Debug.LogWarning("[School41R19] Original yard retained. " + e.Message, part);
            }
        }
    }
}

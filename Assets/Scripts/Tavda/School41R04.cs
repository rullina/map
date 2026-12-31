using System;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Visual child of the existing July replacement. Its parent owns the date and V switches.
    internal static class School41R04
    {
        const string Label = "R04 July verge";
        const string Pin = "17CB2A1D2A519B171644A73C5B6981A93AB0615C703F509008BE7C995EBBCA61";

        static Material Shared(Transform tile, string path)
        {
            var t = tile.Find(path);
            return t ? t.GetComponent<MeshRenderer>()?.sharedMaterial : null;
        }

        internal static void Install(Transform group)
        {
            if (!SchoolLook.Active || !group || !BitConverter.IsLittleEndian) return;
            var tile = group.Find("Q01");
            var gate = tile ? tile.Find("q01_vegetation/plants-gate") : null;
            if (!gate || gate.Find(Label)) return;
            GameObject root = null;
            try
            {
                var src = gate.GetComponent<MeshFilter>()?.sharedMesh;
                var ground = tile.Find("q01_ground");
                var grass = ground ? ground.GetComponent<MeshFilter>()?.sharedMesh : null;
                if (!src || src.vertexCount != 89583 || src.subMeshCount != 6 ||
                    !grass || grass.vertexCount != 2951 || grass.subMeshCount != 8 ||
                    grass.GetIndexCount(0) != 5205 ||
                    (gate.position - new Vector3(-1219, 35, -356)).sqrMagnitude > 1e-6f ||
                    (ground.position - gate.position).sqrMagnitude > 1e-6f ||
                    (gate.lossyScale - Vector3.one).sqrMagnitude > 1e-8f ||
                    Quaternion.Angle(gate.rotation, Quaternion.identity) > .001f)
                    throw new InvalidDataException("Q01 layout changed");

                var herbs = Shared(tile, "q01_ground/R16 school verge/R16 west");
                if (!herbs) herbs = Shared(tile, "q01_ground/U49 fence verge/U49 west");
                var leaf = Shared(tile, "q01_vegetation/School grove/Canopy");
                if (!herbs || herbs.shader.name != "Tavda3D/URP/SchoolTufts" ||
                    !leaf || leaf.shader.name != "Tavda3D/URP/SchoolFoliage" ||
                    leaf.GetTexture("_BaseMap")?.name != "grove1.png" ||
                    !Mathf.Approximately(leaf.GetFloat("_Cutoff"), .40f))
                    throw new InvalidDataException("Missing grass or canopy material");
                var asset = Resources.Load<TextAsset>("School41R04");
                if (!asset) throw new InvalidDataException("Missing School41R04.bytes");
                var bytes = asset.bytes;
                using (var hash = SHA256.Create())
                    if (BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-", "") != Pin)
                        throw new InvalidDataException("Recheck R04 mesh data");
                using var input = new BinaryReader(new MemoryStream(bytes, false));
                if (input.ReadUInt32() != 0x31343052) throw new InvalidDataException("Wrong R041 header");

                // Create the owner while active, even under an initially disabled district.
                root = new GameObject(Label) { layer = gate.gameObject.layer, isStatic = true };
                var owner = root.AddComponent<SchoolGroveOwner>();
                root.SetActive(false);
                root.transform.SetParent(gate, false);
                var levels = new LOD[2];
                var bounds = new Bounds();
                for (int i = 0; i < 2; ++i)
                {
                    var views = new Renderer[2];
                    for (int j = 0; j < 2; ++j)
                    {
                        string label = Label + (j == 0 ? " grass " : " leaves ") + i;
                        var mesh = SchoolGrove.ReadMesh(input, owner, label, bytes.Length);
                        SchoolGrove.Attach(root, mesh, j == 0 ? herbs : leaf, true);
                        var r = root.transform.GetChild(2 * i + j).GetComponent<MeshRenderer>();
                        r.shadowCastingMode = i == 0 && j == 1 ? ShadowCastingMode.On : ShadowCastingMode.Off;
                        r.lightProbeUsage = LightProbeUsage.Off;
                        r.reflectionProbeUsage = ReflectionProbeUsage.Off;
                        views[j] = r;
                        if (i == 0 && j == 0) bounds = mesh.bounds;
                        else bounds.Encapsulate(mesh.bounds);
                    }
                    levels[i] = new LOD(i == 0 ? .245f : .085f, views);
                }
                if (input.BaseStream.Position != bytes.Length) throw new InvalidDataException("Trailing R04 bytes");
                var lod = root.AddComponent<LODGroup>();
                lod.SetLODs(levels);
                lod.localReferencePoint = bounds.center;
                lod.size = bounds.size.magnitude;
                root.SetActive(true);
            }
            catch (Exception e)
            {
                if (root) { root.SetActive(false); SchoolGroveOwner.Discard(root); }
                Debug.LogWarning("[School41R04] Skipped verge. " + e.Message, gate);
            }
        }
    }
}

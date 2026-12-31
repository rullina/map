using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Render-only Q05/Q06 detail. The caller already baked the separate physical mesh.
    public sealed class CorridorGreen : MonoBehaviour
    {
        // Little-endian bit i selects original bark run i. check_retained.py verifies
        // all 22-triangle stems and 16-triangle crowns in the paired cache.
        private static readonly byte[] RetainedBits = Convert.FromBase64String("vRt/W/i7Om6/qW/E+MrhlC+7d+82hYpuWGxo9073");
        private const string PairedDigest = "75CCDFA09DE678BA0506886344C6F8B584247B66433CEB5AA5E26308CCA36DB9";
        private sealed class Pack
        {
            public List<Mesh> owner;
            public readonly List<UnityEngine.Object> assets = new List<UnityEngine.Object>(5);
            public readonly Material[] materials = new Material[3];
            public Mesh[,] meshes;
            public long recordStart;
            public int users;
        }
        private Pack pack;
        private static readonly VertexAttributeDescriptor[] Layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.Float32, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2)
        };

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || owned == null) return;
            bool paired = part.name == "Retained q06_optional.bytes";
            string module = paired ? "q06_optional" : part.name;
            int trees;
            switch (module)
            {
                case "q05_sites": trees = 11; break;
                case "q05_garden": trees = 2; break;
                case "q06_optional": trees = 240; break;
                default: return;
            }
            if (part.GetComponentInChildren<CorridorGreen>(true)) return;
            GameObject root = null;
            CorridorGreen owner = null;
            var pending = new List<Mesh>(40);
            int initial = owned.Count;
            var filter = part.GetComponent<MeshFilter>();
            var original = filter ? filter.sharedMesh : null;
            try
            {
                var source = part.GetComponent<MeshRenderer>();
                if (!source || !original || !original.isReadable || !BitConverter.IsLittleEndian)
                    throw new InvalidDataException("Unsupported corridor source");
                string assets = Application.streamingAssetsPath;
                string folder = Path.Combine(assets, "school40");
                string path = Path.Combine(folder, "corridor", module + ".bin");
                using var r = new BinaryReader(File.OpenRead(path));
                if (r.BaseStream.Length > 25L * 1024 * 1024 || r.ReadUInt32() != 0x31304743)
                    throw new InvalidDataException("Unknown corridor data");
                byte[] expected = r.ReadBytes(32);
                using (var hash = SHA256.Create())
                using (var raw = File.OpenRead(Path.Combine(assets, "quarters", module + ".bytes")))
                {
                    if (!hash.ComputeHash(raw).AsSpan().SequenceEqual(expected))
                        throw new InvalidDataException("Source revision changed");
                }
                if (paired)
                {
                    using var retained = File.OpenRead(Path.Combine(assets, "Paired", "Q06", "q06_optional.bytes"));
                    using var hash = SHA256.Create();
                    if (BitConverter.ToString(hash.ComputeHash(retained)).Replace("-", "") != PairedDigest)
                        throw new InvalidDataException("Paired Q06 revision changed");
                }
                var origin = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                int sourceVertices = r.ReadInt32();
                if (paired && sourceVertices != 21568) throw new InvalidDataException("Wrong full Q06 input");
                if (!((part.transform.position - origin).sqrMagnitude < .000001f) ||
                    (paired ? 13208 : sourceVertices) != original.vertexCount || r.ReadInt32() != original.subMeshCount ||
                    keys == null || keys.Length != original.subMeshCount)
                    throw new InvalidDataException("Source layout changed");
                int variants = r.ReadInt32();
                if (variants < 1 || variants > 12 || r.ReadInt32() != trees)
                    throw new InvalidDataException("Unexpected tree count");

                // Match whole source groups. Q05 pine in other parts can also denote structural timber.
                var cuts = module == "q06_optional"
                    ? new[] { "q6_bark", "q6_leaf", "q6_gold" }
                    : new[] { "q05_pine", "q05_leaves", "q05_tips" };
                var keep = new SubMeshDescriptor[keys.Length];
                for (int i = 0; i < keep.Length; ++i) keep[i] = original.GetSubMesh(i);
                foreach (string key in cuts)
                {
                    int index = r.ReadInt32(), count = r.ReadInt32();
                    if (paired)
                    {
                        int expectedFull = key == "q6_bark" ? 15840 : key == "q6_leaf" ? 9456 : 2064;
                        if (count != expectedFull) throw new InvalidDataException("Q06 source groups changed");
                        count = key == "q6_bark" ? 9570 : key == "q6_leaf" ? 5808 : 1152;
                    }
                    if (index < 0 || index >= keys.Length || keys[index] != key || r.ReadString() != key ||
                        keep[index].topology != MeshTopology.Triangles || keep[index].indexCount != count || count <= 0)
                        throw new InvalidDataException("Unexpected source group " + key);
                    keep[index].indexCount = 0;
                }

                var shader = Resources.Load<Shader>("SchoolFoliage");
                if (!shader || !shader.isSupported) throw new InvalidDataException("SchoolFoliage shader missing");
                // Activate the owner once before attaching it under a potentially inactive district.
                root = new GameObject("Corridor trees") { layer = part.layer, isStatic = true };
                owner = root.AddComponent<CorridorGreen>();
                root.SetActive(false);
                root.transform.SetParent(part.transform, false);
                // Neighborhood builds the studied branch before the previous one. Reuse
                // prototypes only between the two siblings of this tile and mesh owner.
                Pack shared = null;
                var neighborhood = part.transform.parent ? part.transform.parent.parent : null;
                if (module == "q06_optional" && neighborhood && neighborhood.name == "Q06")
                {
                    var peer = neighborhood.Find(paired
                        ? "Q06 previous/q06_optional/Corridor trees"
                        : "Q06 studied/Retained q06_optional.bytes/Corridor trees");
                    var other = peer ? peer.GetComponent<CorridorGreen>() : null;
                    if (other && other.pack != null && other.pack.owner == owned &&
                        other.pack.meshes.GetLength(0) == variants && other.pack.recordStart == r.BaseStream.Length - 28L * trees)
                        shared = other.pack;
                }
                owner.pack = shared ?? new Pack { owner = owned };
                ++owner.pack.users;
                if (shared != null) r.BaseStream.Position = shared.recordStart;
                else
                {
                    var bark = owner.Texture(folder, "U08.png", TextureWrapMode.Repeat);
                    var foliage = owner.Texture(folder, "grove1.png", TextureWrapMode.Clamp);
                    var materials = owner.pack.materials;
                    for (int i = 0; i < 3; ++i)
                    {
                        var mat = materials[i] = owner.Own(new Material(shader));
                        mat.name = "Corridor " + i;
                        mat.SetTexture("_BaseMap", i == 0 ? bark : foliage);
                        mat.SetFloat("_Cutoff", i == 0 ? 0f : (i == 1 ? .40f : .39f));
                        Color wood = ((Color)new Color32(96, 77, 61, 255)).linear * 1.9f;
                        mat.SetVector("_Tint", i == 0 ? wood : Color.white);
                    }
                    var meshes = owner.pack.meshes = new Mesh[variants,3];
                    for (int i = 0; i < variants; i++)
                        for (int k = 0; k < 3; k++)
                        {
                            var m = new Mesh { name = "Corridor " + i + "." + k };
                            pending.Add(m);
                            ReadMesh(r, m);
                            meshes[i,k] = m;
                        }
                    owner.pack.recordStart = r.BaseStream.Position;
                }
                int installed = 0;
                for (int j = 0; j < trees; j++)
                {
                    int variant = r.ReadInt32();
                    var pos = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                    float height = r.ReadSingle(), radius = r.ReadSingle(), yaw = r.ReadSingle();
                    if (variant < 0 || variant >= variants || !(pos.sqrMagnitude < 200000f &&
                        height > 4 && height < 26 && radius > 1 && radius < 10 && Math.Abs(yaw) <= 180))
                        throw new InvalidDataException("Invalid tree anchor");

                    if (paired && (RetainedBits[j >> 3] & (1 << (j & 7))) == 0) continue;
                    ++installed;
                    var anchor = new GameObject("Stem " + j) { layer = part.layer, isStatic = true };
                    var tr = anchor.transform;
                    tr.SetParent(root.transform, false);
                    tr.localPosition = pos;
                    tr.localRotation = Quaternion.Euler(0, yaw, 0);
                    var renderers = new Renderer[3];
                    for (int k = 0; k < 3; k++)
                    {
                        var model = new GameObject(owner.pack.meshes[variant,k].name) { layer = part.layer, isStatic = true };
                        model.transform.SetParent(tr, false);
                        model.transform.localScale = new Vector3(radius, height, radius);
                        model.AddComponent<MeshFilter>().sharedMesh = owner.pack.meshes[variant,k];
                        var view = model.AddComponent<MeshRenderer>();
                        view.sharedMaterial = owner.pack.materials[k];
                        view.enabled = source.enabled;
                        view.receiveShadows = true;
                        view.shadowCastingMode = ShadowCastingMode.On;
                        renderers[k] = view;
                    }
                    var group = anchor.AddComponent<LODGroup>();
                    group.SetLODs(new[] {
                        new LOD(.115f, new[] { renderers[0], renderers[1] }),
                        new LOD(.001f, new[] { renderers[2] })
                    });
                    group.localReferencePoint = new Vector3(0, height * .5f, 0);
                    group.size = height;
                }
                if (installed != (paired ? 145 : trees) || r.BaseStream.Position != r.BaseStream.Length)
                    throw new InvalidDataException("Trailing corridor data");
                // A private display copy keeps even a shared collider's source mesh intact.
                var display = Instantiate(original);
                pending.Add(display);
                display.name = original.name + " retained";
                display.SetSubMeshes(keep, MeshUpdateFlags.DontRecalculateBounds);
                owned.AddRange(pending);
                filter.sharedMesh = display;
                root.SetActive(true);
                Debug.Log("[CorridorGreen] " + part.name + " installed " + installed + " trees", part);
            }
            catch (Exception e)
            {
                if (root) root.SetActive(false);
                if (filter && original) filter.sharedMesh = original;
                if (owned.Count > initial) owned.RemoveRange(initial, owned.Count - initial);
                if (owner) owner.Release();
                if (root) Discard(root);
                foreach (Mesh m in pending) if (m) Discard(m);
                Debug.LogWarning("[CorridorGreen] Retaining " + part.name + ". " + e.Message, part);
            }
        }

        private static void ReadMesh(BinaryReader r, Mesh mesh)
        {
            int n = r.ReadInt32(), k = r.ReadInt32();
            if (n < 3 || n > 20000 || k < 3 || k > 60000 || k % 3 != 0)
                throw new InvalidDataException("Invalid corridor mesh dimensions");
            var writable = Mesh.AllocateWritableMeshData(1);
            try
            {
                var data = writable[0];
                data.SetVertexBufferParams(n, Layout);
                data.SetIndexBufferParams(k, IndexFormat.UInt16);
                var bytes = data.GetVertexData<byte>().AsSpan();
                if (bytes.Length != 48*n) throw new InvalidDataException("Corridor stride");
                Read(r.BaseStream, bytes);
                var rows = MemoryMarshal.Cast<byte, float>(bytes);
                for (int i = 0; i < rows.Length; i += 12)
                {
                    float normal = rows[i+3]*rows[i+3] + rows[i+4]*rows[i+4] + rows[i+5]*rows[i+5];
                    if (!(Math.Abs(rows[i]) < 1.01f && Math.Abs(rows[i+2]) < 1.01f &&
                          rows[i+1] > -.1f && rows[i+1] < 1.01f && normal > .99f && normal < 1.01f))
                        throw new InvalidDataException("Corridor vertex");
                    for (int j = 6; j < 12; ++j)
                        if (!(rows[i+j] >= 0f && rows[i+j] < 8f)) throw new InvalidDataException("Corridor attribute");
                }
                var indices = data.GetIndexData<ushort>().AsSpan();
                Read(r.BaseStream, MemoryMarshal.AsBytes(indices));
                foreach (ushort index in indices)
                    if (index >= n) throw new InvalidDataException("Corridor index");
                data.subMeshCount = 1;
                data.SetSubMesh(0, new SubMeshDescriptor(0, k), MeshUpdateFlags.DontValidateIndices);
            }
            catch
            {
                writable.Dispose();
                throw;
            }
            Mesh.ApplyAndDisposeWritableMeshData(writable, mesh);
            mesh.RecalculateBounds();
            mesh.UploadMeshData(true);
        }

        private static void Read(Stream stream, Span<byte> bytes)
        {
            while (bytes.Length > 0)
            {
                int n = stream.Read(bytes.Slice(0, Math.Min(bytes.Length, 131072)));
                if (n == 0) throw new EndOfStreamException();
                bytes = bytes.Slice(n);
            }
        }

        private Texture2D Texture(string dir, string name, TextureWrapMode wrap)
        {
            var tex = Own(new Texture2D(2, 2, TextureFormat.RGBA32, true, false));
            if (!tex.LoadImage(File.ReadAllBytes(Path.Combine(dir, name)), true) || tex.width != 512 || tex.height != 512)
                throw new InvalidDataException("Invalid " + name);
            tex.name = name;
            tex.wrapMode = wrap;
            tex.filterMode = FilterMode.Trilinear;
            tex.anisoLevel = 2;
            return tex;
        }

        private T Own<T>(T asset) where T : UnityEngine.Object
        {
            pack.assets.Add(asset);
            return asset;
        }
        private static void Discard(UnityEngine.Object obj)
        {
            if (Application.isPlaying) Destroy(obj);
            else DestroyImmediate(obj);
        }
        private void Release()
        {
            var old = pack;
            pack = null;
            if (old == null || --old.users != 0) return;
            var resources = old.assets;
            for (int i = resources.Count - 1; i >= 0; i--) if (resources[i]) Discard(resources[i]);
            resources.Clear();
        }
        private void OnDestroy() => Release();
    }
}

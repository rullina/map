using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    public static class SchoolGrove
    {
        // Life39/TimberIndex/selection.json. For each material the union of all cuts
        // is one contiguous prefix in the ORIGINAL Q01M triangle stream.
        static readonly (string key, int remove, int keep)[] Cuts =
        {
            ("Q01_bark_trunk",    4218,    0),
            ("Q01_bush_green",    4740, 1440),
            ("Q01_foliage_dark",  4182, 1440),
            ("Q01_foliage_green", 7140, 1440),
            ("Q01_foliage_lime",  4488,    0),
            ("Q01_foliage_olive", 6834, 1440)
        };

        // The distant group shares the V16 atlas, with its own alpha threshold.
        static readonly (int id, string label, float cutoff)[] Batches =
        {
            (0, "Timber", 0f), (1, "Canopy", .40f), (2, "Shrub stems", 0f),
            (3, "Shrub leaves", .42f), (1, "Distant grove", .39f)
        };

        const string SourceDigest = "B5EA636F6536C291261F0884C2C3DEC88A9BA99C4E9EE2247C5E976233ADE508";
        const int Stride = 48;
        static readonly VertexAttributeDescriptor[] Layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.Float32, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2)
        };

        [StructLayout(LayoutKind.Sequential)]
        struct FileVertex
        {
            public Vector3 position, normal;
            public Vector2 uv;
            public Color color;
        }

        [StructLayout(LayoutKind.Sequential)]
        struct MeshVertex
        {
            public Vector3 position, normal;
            public Color color;
            public Vector2 uv;
        }

        public static void Install(GameObject original)
        {
            if (!original || original.GetComponentInChildren<SchoolGroveOwner>(true)) return;
            GameObject root = null;
            try
            {
                var folder = Path.Combine(Application.streamingAssetsPath, "school40");
                using var input = new BinaryReader(File.OpenRead(Path.Combine(folder, "grove.bin")));
                if (!BitConverter.IsLittleEndian || input.BaseStream.Length > 55L * 1024 * 1024 ||
                    input.ReadInt32() != Batches.Length)
                    throw new InvalidDataException("Unexpected grove header");

                var source = original.GetComponent<MeshFilter>()?.sharedMesh;
                var renderer = original.GetComponent<MeshRenderer>();
                var retained = YardRanges(original, source, renderer);
                var shader = Resources.Load<Shader>("SchoolFoliage");
                if (!shader || !shader.isSupported) throw new InvalidDataException("SchoolFoliage shader");

                root = new GameObject("School grove") { layer = original.layer, isStatic = true };
                var owner = root.AddComponent<SchoolGroveOwner>();
                root.SetActive(false);
                root.transform.SetParent(original.transform, false);
                var maps = new Texture2D[]
                {
                    Texture(owner, folder, "U08.png", 512, 512, true),
                    Texture(owner, folder, "grove1.png", 512, 512, false),
                    Texture2D.whiteTexture,
                    Texture(owner, folder, "grove3.png", 64, 128, false)
                };
                // V15 stores grayscale light factors. Restore the original trunk tint
                // and normalize the neutral U08 multiplier (mean sRGB about 190/255).
                Color bark = ((Color)new Color32(96, 77, 61, 255)).linear * 1.9f;
                string nearPath = Path.Combine(folder, "near.0.bin");
                if (!File.Exists(nearPath)) nearPath = Path.Combine(folder, "near.bin");
                bool adaptive = File.Exists(nearPath);
                string gatePath = Path.Combine(folder, "gate.bin");
                bool dated = adaptive && File.Exists(gatePath);
                var materials = new Material[Batches.Length];
                for (int i = 0; i < Batches.Length; ++i)
                {
                    var batch = Batches[i];
                    if (input.ReadInt32() != batch.id) throw new InvalidDataException("Unexpected grove batch");
                    bool distant = adaptive && i == Batches.Length - 1;
                    // Only the two mixed permanent batches need a mutable index buffer.
                    var mesh = ReadMesh(input, owner, batch.label, input.BaseStream.Length, distant || (dated && i < 2));
                    var material = materials[i] = owner.Own(new Material(shader));
                    material.name = "School " + batch.label;
                    material.SetTexture("_BaseMap", maps[batch.id]);
                    material.SetFloat("_Cutoff", batch.cutoff);
                    material.SetVector("_Tint", batch.id == 0 ? bark : Color.white);

                    Attach(root, mesh, material, renderer.enabled);
                    if (distant) SchoolGroveLod.TryAttach(root, nearPath, mesh, materials, renderer.enabled);
                }
                if (input.BaseStream.Position != input.BaseStream.Length)
                    throw new InvalidDataException("Trailing grove data");

                if (dated) SchoolGroveLod.TryGate(root, gatePath);

                // No other mesh or collider is rebound. One render-only descriptor
                // update keeps the original yard vertices, indices and material slots.
                root.SetActive(true);
                source.SetSubMeshes(retained);
            }
            catch (Exception e)
            {
                if (root)
                {
                    root.SetActive(false);
                    SchoolGroveOwner.Discard(root);
                }
                Debug.LogWarning("[SchoolGrove] Keeping original Q01 vegetation. " + e.Message, original);
            }
        }

        // Call after the normal study replacement and September visibility logic.
        // Suppress the gate's coarse renderer only. Its pollard child and collider
        // must keep the original gate object's lifetime under the V switch.
        internal static void SelectGate(GameObject gate, bool july)
        {
            if (!gate || gate.name != "plants-gate" || !gate.transform.parent) return;
            var yard = gate.transform.parent;
            var grove = yard.Find("School grove");
            var coarse = gate.GetComponent<MeshRenderer>();
            var renderer = yard.GetComponent<MeshRenderer>();
            if (!grove || !coarse || !renderer || !grove.TryGetComponent<SchoolGroveLod>(out var lod)) return;
            bool applied = lod.SetGate(july);
            coarse.forceRenderingOff = july && applied;
            if (!july) return;
            // The unmodified suffix of plants-gate is the original yard's
            // remaining 5,760 triangles. Only the renderer is restored here.
            renderer.enabled = applied;
            grove.gameObject.SetActive(applied);
        }

        static SubMeshDescriptor[] YardRanges(GameObject original, Mesh mesh, MeshRenderer renderer)
        {
            if (original.name != "q01_vegetation" ||
                (original.transform.position - new Vector3(-1219, 35, -356)).sqrMagnitude > .000001f ||
                !mesh || !renderer || !mesh.isReadable || mesh.vertexCount != 107202 ||
                mesh.subMeshCount != Cuts.Length || original.GetComponent<MeshCollider>()?.sharedMesh == mesh)
                throw new InvalidDataException("Unexpected Q01 vegetation mesh or origin");

            using var file = File.OpenRead(Path.Combine(Application.streamingAssetsPath, "quarters", "q01_vegetation.bytes"));
            using var hash = SHA256.Create();
            if (BitConverter.ToString(hash.ComputeHash(file)).Replace("-", "") != SourceDigest)
                throw new InvalidDataException("Recheck vegetation ranges for the changed Q01M cache");

            var materials = renderer.sharedMaterials;
            if (materials.Length != Cuts.Length) throw new InvalidDataException("Q01 vegetation material count");
            var retained = new SubMeshDescriptor[Cuts.Length];
            for (int i = 0; i < Cuts.Length; ++i)
            {
                var cut = Cuts[i];
                var part = mesh.GetSubMesh(i);
                if (!materials[i] || materials[i].name != cut.key || part.topology != MeshTopology.Triangles ||
                    part.indexCount != (cut.remove + cut.keep) * 3)
                    throw new InvalidDataException("Unexpected Q01 group " + cut.key);
                part.indexStart += cut.remove * 3;
                part.indexCount = cut.keep * 3;
                retained[i] = part;
            }
            return retained;
        }

        static Texture2D Texture(SchoolGroveOwner owner, string folder, string name, int width, int height, bool tile)
        {
            var bytes = File.ReadAllBytes(Path.Combine(folder, name));
            var map = owner.Own(new Texture2D(2, 2, TextureFormat.RGBA32, true, false));
            if (!map.LoadImage(bytes, true) || map.width != width || map.height != height)
                throw new InvalidDataException("Invalid " + name);
            map.name = name;
            map.wrapMode = tile ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
            map.filterMode = FilterMode.Trilinear;
            map.anisoLevel = 2;
            return map;
        }

        internal static void Attach(GameObject root, Mesh mesh, Material material, bool visible)
        {
            var child = new GameObject(mesh.name) { layer = root.layer, isStatic = true };
            child.transform.SetParent(root.transform, false);
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            var view = child.AddComponent<MeshRenderer>();
            view.sharedMaterial = material;
            view.enabled = visible;
            view.receiveShadows = true;
            view.shadowCastingMode = ShadowCastingMode.On;
        }

        internal static Mesh ReadMesh(BinaryReader input, SchoolGroveOwner owner, string label,
            long end, bool dynamic = false)
        {
            int count = input.ReadInt32(), indices = input.ReadInt32();
            var stream = input.BaseStream;
            if (count < 3 || indices < 3 || indices % 3 != 0 ||
                (long)Stride * count + 4L * indices > end - stream.Position)
                throw new InvalidDataException("Invalid grove mesh size: " + label);

            var mesh = owner.Own(new Mesh());
            mesh.name = label;
            if (dynamic) mesh.MarkDynamic();
            var writable = Mesh.AllocateWritableMeshData(1);
            try
            {
                var data = writable[0];
                data.SetVertexBufferParams(count, Layout);
                data.SetIndexBufferParams(indices, IndexFormat.UInt32);
                var vertices = data.GetVertexData<MeshVertex>().AsSpan();
                ReadFully(stream, MemoryMarshal.AsBytes(vertices));
                // Unity orders COLOR before TEXCOORD0. Swizzle in place, leaving
                // Unity-local XYZ, normals, UV orientation and linear RGBA unchanged.
                var rows = MemoryMarshal.Cast<MeshVertex, FileVertex>(vertices);
                for (int i = 0; i < count; ++i)
                {
                    var row = rows[i];
                    var c = row.color;
                    if (!(row.position.sqrMagnitude < 1000000f && row.normal.sqrMagnitude < 4f &&
                          row.uv.sqrMagnitude < 1e8f && c.r >= 0f && c.g >= 0f && c.b >= 0f &&
                          c.r + c.g + c.b < 32f && c.a >= 0f && c.a <= 1f))
                        throw new InvalidDataException("Invalid grove vertex: " + label);
                    vertices[i] = new MeshVertex
                    {
                        position = row.position, normal = row.normal, color = c, uv = row.uv
                    };
                }

                var ids = data.GetIndexData<int>().AsSpan();
                ReadFully(stream, MemoryMarshal.AsBytes(ids));
                foreach (int index in ids)
                    if ((uint)index >= (uint)count) throw new InvalidDataException("Invalid grove index: " + label);
                data.subMeshCount = 1;
                data.SetSubMesh(0, new SubMeshDescriptor(0, indices), MeshUpdateFlags.DontValidateIndices);
            }
            catch
            {
                writable.Dispose();
                throw;
            }
            Mesh.ApplyAndDisposeWritableMeshData(writable, mesh);
            mesh.RecalculateBounds();
            mesh.UploadMeshData(!dynamic);
            return mesh;
        }

        static void ReadFully(Stream stream, Span<byte> bytes)
        {
            while (bytes.Length > 0)
            {
                int n = stream.Read(bytes.Slice(0, Math.Min(131072, bytes.Length)));
                if (n == 0) throw new EndOfStreamException("Truncated grove mesh");
                bytes = bytes.Slice(n);
            }
        }
    }
}

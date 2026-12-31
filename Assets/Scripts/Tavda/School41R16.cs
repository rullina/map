using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Private Q01 preview. Static in both studies, inside the gate-side grass only.
    public sealed class School41R16 : MonoBehaviour
    {
        const string Label = "R16 school verge";
        static readonly VertexAttributeDescriptor[] Layout = {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4)
        };

        MeshRenderer ground, west, east;
        Material foliage;
        Transform vegetation;

        static uint Mix(uint h, uint word) => unchecked((h ^ word) * 16777619u);

        static uint Tag(ReadOnlySpan<byte> bytes)
        {
            uint h = 2166136261u;
            foreach (byte b in bytes) h = Mix(h, b);
            return h;
        }

        static bool MatchesGround(GameObject part, string[] keys)
        {
            var t = part.transform;
            if (keys == null || keys.Length != 8 || keys[0] != "terrain_grass" ||
                (t.position - new Vector3(-1219,35,-356)).sqrMagnitude > 1e-6f ||
                (t.lossyScale - Vector3.one).sqrMagnitude > 1e-8f ||
                Quaternion.Angle(t.rotation, Quaternion.identity) > .001f ||
                !part.TryGetComponent<MeshFilter>(out var filter)) return false;
            var src = filter.sharedMesh;
            if (!src || !src.isReadable || src.vertexCount != 2951 ||
                src.subMeshCount != 8 || src.GetIndexCount(0) != 5205) return false;
            var v = src.vertices;
            uint h = 2166136261u;
            foreach (int i in src.GetTriangles(0))
            {
                h = Mix(h, (uint)i);
                h = Mix(h, unchecked((uint)BitConverter.SingleToInt32Bits(v[i].x)));
                h = Mix(h, unchecked((uint)BitConverter.SingleToInt32Bits(v[i].y)));
                h = Mix(h, unchecked((uint)BitConverter.SingleToInt32Bits(v[i].z)));
            }
            return h == 0x665188a1u;
        }

        // SchoolMeadow.LoadPatch, immediately after Read(input, bytes). The source is
        // no longer CPU-readable at Install time. Only the four-corner sprays change.
        internal static void AdjustSprays(string patchName, Span<byte> vertices)
        {
            if (!SchoolLook.Active || !BitConverter.IsLittleEndian) return;
            string key;
            uint pin;
            switch (patchName)
            {
                case "Meadow 2": key = "School41R16Cards2"; pin = 0xf03b7bc8u; break;
                case "Meadow 3": key = "School41R16Cards3"; pin = 0x9d1362acu; break;
                case "Meadow 4": key = "School41R16Cards4"; pin = 0x6586e2b9u; break;
                default: return;
            }

            try
            {
                var asset = Resources.Load<TextAsset>(key);
                if (!asset) return;
                byte[] edits = asset.bytes;
                if (edits.Length < 20 || Tag(edits) != pin ||
                    BitConverter.ToUInt32(edits, 0) != 0x43363152u ||
                    BitConverter.ToInt32(edits, 4) != vertices.Length) return;
                int cards = BitConverter.ToInt32(edits, 8), count = BitConverter.ToInt32(edits, 16);
                if (cards < 1 || cards > vertices.Length / 128 || count < 1 || count > cards ||
                    20 + count * 44 != edits.Length ||
                    Tag(vertices.Slice(0, cards * 128)) != BitConverter.ToUInt32(edits, 12)) return;

                // Validate every target before the first write. One card is 4 x 32 bytes.
                for (int k = 20; k < edits.Length; k += 44)
                    if (BitConverter.ToUInt32(edits, k) >= (uint)cards) return;
                for (int k = 20; k < edits.Length; k += 44)
                {
                    int start = BitConverter.ToInt32(edits, k) * 128;
                    edits.AsSpan(k+4, 12).CopyTo(vertices.Slice(start+64, 12));
                    edits.AsSpan(k+16, 12).CopyTo(vertices.Slice(start+96, 12));
                    for (int j = 0; j < 4; j++)
                        edits.AsSpan(k+28+j*4, 4).CopyTo(vertices.Slice(start+32*j+24, 4));
                }
            }
            catch (Exception e)
            {
                Debug.LogWarning("[R16] " + patchName + " skipped. " + e.Message);
            }
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!SchoolLook.Active || !BitConverter.IsLittleEndian || !part || part.name != "q01_ground" ||
                owned == null || part.transform.Find(Label) ||
                !part.TryGetComponent<MeshRenderer>(out var surface)) return;
            int first = owned.Count;
            GameObject root = null;
            try
            {
                if (!MatchesGround(part, keys)) return;
                var shader = Resources.Load<Shader>("SchoolTufts");
                var asset = Resources.Load<TextAsset>("School41R16");
                if (!shader || !shader.isSupported || !asset) return;
                var data = asset.bytes;
                if (data.Length != 2148954 || BitConverter.ToUInt32(data,0) != 0x47363152u ||
                    Tag(data) != 0x2613db4cu) throw new InvalidDataException("R16 geometry mismatch");

                // Activate the material owner before parenting under an inactive tile.
                root = new GameObject(Label) { layer = part.layer };
                var owner = root.AddComponent<School41R16>();
                root.SetActive(false);
                root.transform.SetParent(part.transform, false);
                owner.ground = surface;
                owner.foliage = new Material(shader) { name = Label };
                int offset = 4;
                owner.west = owner.Bank("R16 west", data, ref offset, owned);
                owner.east = owner.Bank("R16 east", data, ref offset, owned);
                if (offset != data.Length) throw new InvalidDataException("R16 trailing bytes");
                root.SetActive(true);
            }
            catch (Exception e)
            {
                if (root)
                {
                    root.SetActive(false);
                    Discard(root);
                }
                while (owned.Count > first)
                {
                    Discard(owned[owned.Count-1]);
                    owned.RemoveAt(owned.Count-1);
                }
                Debug.LogWarning("[R16] Verge skipped. " + e.Message, part);
            }
        }

        MeshRenderer Bank(string label, byte[] data, ref int offset, List<Mesh> owned)
        {
            int n = BitConverter.ToInt32(data, offset), k = BitConverter.ToInt32(data, offset+4);
            offset += 8;
            if (n < 3 || n >= 65535 || k < 3 || k > 90000 || k % 3 != 0 ||
                offset + n*28 + k*2 > data.Length) throw new InvalidDataException("R16 bank size");
            var indices = new ushort[k];
            Buffer.BlockCopy(data, offset + n*28, indices, 0, k*2);
            foreach (ushort i in indices)
                if (i >= n) throw new InvalidDataException("R16 bank index");
            var mesh = new Mesh { name = label };
            owned.Add(mesh);
            mesh.SetVertexBufferParams(n, Layout);
            if (mesh.GetVertexBufferStride(0) != 28) throw new InvalidDataException("R16 vertex stride");
            mesh.SetVertexBufferData(data, offset, 0, n*28);
            offset += n*28 + k*2;
            mesh.SetIndexBufferParams(k, IndexFormat.UInt16);
            mesh.SetIndexBufferData(indices, 0, 0, k);
            mesh.subMeshCount = 1;
            mesh.SetSubMesh(0, new SubMeshDescriptor(0, k));
            mesh.RecalculateBounds();
            mesh.UploadMeshData(true);

            var child = new GameObject(label) { layer = gameObject.layer, isStatic = true };
            child.transform.SetParent(transform, false);
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            var view = child.AddComponent<MeshRenderer>();
            view.sharedMaterial = foliage;
            view.shadowCastingMode = ShadowCastingMode.Off;
            view.receiveShadows = true;
            view.lightProbeUsage = LightProbeUsage.Off;
            view.reflectionProbeUsage = ReflectionProbeUsage.Off;
            var group = child.AddComponent<LODGroup>();
            group.SetLODs(new[] { new LOD(.22f, new Renderer[] { view }) });
            group.localReferencePoint = mesh.bounds.center;
            group.size = mesh.bounds.size.magnitude;
            return view;
        }

        void OnEnable()
        {
            if (!ground) return;
            var tile = ground.transform.parent;
            vegetation = tile ? tile.Find("q01_vegetation") : null;
            LateUpdate();
        }

        void LateUpdate()
        {
            if (!ground) return;
            bool show = ground.enabled && (!vegetation || vegetation.gameObject.activeSelf);
            if (west && west.enabled != show) west.enabled = show;
            if (east && east.enabled != show) east.enabled = show;
        }

        static void Discard(UnityEngine.Object target)
        {
            if (Application.isPlaying) Destroy(target);
            else DestroyImmediate(target);
        }

        void OnDestroy()
        {
            if (foliage) Discard(foliage);
        }
    }
}

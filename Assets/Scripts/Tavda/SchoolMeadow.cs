using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Optional, visual-only local detail for the School40 Q01 ground mesh.
    public sealed class SchoolMeadow : MonoBehaviour
    {
        private readonly List<UnityEngine.Object> assets = new List<UnityEngine.Object>(16);
        private static readonly VertexAttributeDescriptor[] Layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.UNorm16, 2)
        };

        public static void Install(GameObject ground)
        {
            if (!ground || ground.name != "q01_ground" || ground.GetComponentInChildren<SchoolMeadow>(true)) return;
            GameObject root = null;
            SchoolMeadow owner = null;
            try
            {
                var source = ground.GetComponent<MeshFilter>()?.sharedMesh;
                var renderer = ground.GetComponent<MeshRenderer>();
                if (!source || !renderer || source.vertexCount != 2951 || source.subMeshCount != 8 ||
                    (ground.transform.position - new Vector3(-1219, 35, -356)).sqrMagnitude > 0.000001f)
                    throw new InvalidDataException("Unexpected Q01 ground");
                var shader = Resources.Load<Shader>("SchoolMeadow");
                if (!shader || !shader.isSupported) throw new InvalidDataException("SchoolMeadow shader unavailable");
                string path = Path.Combine(Application.streamingAssetsPath, "school40", "meadow", "meadow.bin");
                using var input = new BinaryReader(File.OpenRead(path));
                if (!BitConverter.IsLittleEndian || input.BaseStream.Length > 25000000 ||
                    input.ReadUInt32() != 0x3130444D) throw new InvalidDataException("Unknown meadow file");
                int count = input.ReadInt32(), vertices = input.ReadInt32(), triangles = input.ReadInt32();
                if (count < 1 || count > 64 || vertices < 3 || vertices > 600000 ||
                    triangles < 1 || triangles > 200000 ||
                    input.BaseStream.Length != 16L + 512*512*4 + count*8 + vertices*32 + triangles*6)
                    throw new InvalidDataException("Invalid meadow dimensions");

                // Enable the owner once before parenting, including when the quarter starts inactive.
                root = new GameObject("School meadow") { layer = ground.layer, isStatic = true };
                owner = root.AddComponent<SchoolMeadow>();
                root.SetActive(false);
                root.transform.SetParent(ground.transform, false);
                var atlas = owner.Own(new Texture2D(512, 512, TextureFormat.RGBA32, true, true));
                atlas.name = "School meadow blades";
                atlas.wrapMode = TextureWrapMode.Clamp;
                atlas.filterMode = FilterMode.Trilinear;
                atlas.anisoLevel = 2;
                atlas.SetPixelData(input.ReadBytes(512*512*4),0);
                atlas.Apply(true, true);
                var material = owner.Own(new Material(shader));
                material.name = "School meadow";
                material.SetTexture("_BaseMap", atlas);
                for (int i = 0; i < count; i++)
                {
                    int n = input.ReadInt32(), k = input.ReadInt32();
                    if (n < 3 || n >= 65535 || n > vertices || k < 3 || k % 3 != 0 || k / 3 > triangles)
                        throw new InvalidDataException("Invalid meadow patch size");
                    var patch = owner.Own(new Mesh());
                    patch.name = "Meadow " + i;
                    LoadPatch(input.BaseStream, patch, n, k);
                    var child = new GameObject(patch.name) { layer = root.layer, isStatic = true };
                    child.transform.SetParent(root.transform, false);
                    child.AddComponent<MeshFilter>().sharedMesh = patch;
                    var view = child.AddComponent<MeshRenderer>();
                    view.sharedMaterial = material;
                    view.shadowCastingMode = ShadowCastingMode.Off;
                    view.receiveShadows = true;
                    view.enabled = renderer.enabled;
                    vertices -= n;
                    triangles -= k / 3;
                }
                if (vertices != 0 || triangles != 0 || input.BaseStream.Position != input.BaseStream.Length)
                    throw new InvalidDataException("Unexpected end of meadow");
                root.SetActive(true);
                Debug.Log("[SchoolMeadow] Installed " + count + " patches", ground);
            }
            catch (Exception ex)
            {
                if (root) root.SetActive(false);
                if (owner) owner.Release();
                if (root) Discard(root);
                Debug.LogWarning("[SchoolMeadow] Using original ground. " + ex.Message, ground);
            }
        }

        private static void LoadPatch(Stream input, Mesh mesh, int n, int k)
        {
            var writable = Mesh.AllocateWritableMeshData(1);
            try
            {
                var patch = writable[0];
                patch.SetVertexBufferParams(n, Layout);
                patch.SetIndexBufferParams(k, IndexFormat.UInt16);
                var bytes = patch.GetVertexData<byte>().AsSpan();
                if (bytes.Length != n*32) throw new InvalidDataException("Meadow stride");
                Read(input, bytes);
                School41R16.AdjustSprays(mesh.name, bytes);
                var rows = MemoryMarshal.Cast<byte, float>(bytes);
                for (int i = 0; i < rows.Length; i += 8)
                {
                    float norm = rows[i+3]*rows[i+3] + rows[i+4]*rows[i+4] + rows[i+5]*rows[i+5];
                    if (!(Math.Abs(rows[i]) < 80 && Math.Abs(rows[i+1]) < 8 && Math.Abs(rows[i+2]) < 75 &&
                          norm > 0.99f && norm < 1.01f)) throw new InvalidDataException("Meadow vertex");
                }
                var indices = patch.GetIndexData<ushort>().AsSpan();
                Read(input, MemoryMarshal.AsBytes(indices));
                foreach (ushort index in indices)
                    if (index >= n) throw new InvalidDataException("Meadow index");
                patch.subMeshCount = 1;
                patch.SetSubMesh(0, new SubMeshDescriptor(0, k), MeshUpdateFlags.DontValidateIndices);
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

        private static void Read(Stream input, Span<byte> bytes)
        {
            while (bytes.Length > 0)
            {
                int n = input.Read(bytes);
                if (n == 0) throw new EndOfStreamException();
                bytes = bytes.Slice(n);
            }
        }

        private T Own<T>(T item) where T : UnityEngine.Object
        {
            assets.Add(item);
            return item;
        }

        private static void Discard(UnityEngine.Object obj)
        {
            if (Application.isPlaying) Destroy(obj);
            else DestroyImmediate(obj);
        }

        private void Release()
        {
            for (int i = assets.Count - 1; i >= 0; i--) if (assets[i]) Discard(assets[i]);
            assets.Clear();
        }

        private void OnDestroy() => Release();
    }
}

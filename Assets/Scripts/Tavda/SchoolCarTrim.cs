using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Original fittings for the six S24 preview shells. Never edit a collision mesh.
    internal static class SchoolCarTrim
    {
        const string Resource = "SchoolCarTrimGeometry";
        const string Label = "School car trim";
        const string Digest = "87EF950111884F130CDC24BF2F3A30791B56F4FFCECA4708414341B6BBDF113E";
        const int Header = 8 + 44 * 6;
        static readonly VertexAttributeDescriptor[] Layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2)
        };

        static string Hex(byte[] bytes) => BitConverter.ToString(bytes).Replace("-", "");

        // Called after the original LODs have been assigned and before RecalculateBounds.
        internal static void Install(MeshRenderer near, string sourceHash, LODGroup group,
                                     List<UnityEngine.Object> owned)
        {
            if (!near || !group || owned == null || near.transform.parent != group.transform ||
                near.transform.Find(Label)) return;
            var key = group.gameObject.name;
            if (key.Length != 6 || !key.StartsWith("V01-0", StringComparison.Ordinal) ||
                key[5] < '1' || key[5] > '6') return;
            string part = key + "-visual";
            if (near.gameObject.name != part) return;
            Mesh mesh = null;
            GameObject child = null;
            try
            {
                var levels = group.GetLODs();
                if (levels.Length == 0 || levels[0].renderers.Length != 1 || levels[0].renderers[0] != near)
                    throw new InvalidDataException("unexpected near LOD");
                var source = near.GetComponent<MeshFilter>().sharedMesh;
                var mats = near.sharedMaterials;
                if (!source || source.name != part + ".bytes" || source.subMeshCount != 7 ||
                    mats.Length != 7 || mats[2].name != "V01_seal" || mats[3].name != "V01_satin" ||
                    mats[4].name != "V01_lens")
                    throw new InvalidDataException("unexpected body or finishes");

                var asset = Resources.Load<TextAsset>(Resource);
                if (!asset) throw new FileNotFoundException(Resource);
                byte[] bytes = asset.bytes;
                using var sha = SHA256.Create();
                if (bytes.Length != 931376 || Hex(sha.ComputeHash(bytes)) != Digest)
                    throw new InvalidDataException("trim resource hash");
                using var input = new BinaryReader(new MemoryStream(bytes, false));
                if (input.ReadUInt32() != 0x31305443 || input.ReadInt32() != 6)
                    throw new InvalidDataException("trim header");
                input.BaseStream.Position = 8 + 44 * (key[5] - '1');
                if (!String.Equals(Hex(input.ReadBytes(32)), sourceHash, StringComparison.OrdinalIgnoreCase) ||
                    input.ReadInt32() != source.vertexCount)
                    throw new InvalidDataException("body fingerprint");
                int start = input.ReadInt32(), size = input.ReadInt32();
                if (start < Header || size < 16 || start > bytes.Length - size)
                    throw new InvalidDataException("trim extent");
                input.BaseStream.Position = start;
                int n = input.ReadInt32();
                var counts = new int[3];
                int total = 0;
                for (int k = 0; k < counts.Length; k++)
                {
                    int count = input.ReadInt32();
                    if (count < 3 || count > 65535 || count % 3 != 0)
                        throw new InvalidDataException("trim indices");
                    counts[k] = count;
                    total += count;
                }
                if (n < 3 || n > 65535 || 16 + n*36 + total*4 != size)
                    throw new InvalidDataException("trim size");
                int[] ix = new int[total];
                Buffer.BlockCopy(bytes, start + 16 + n*36, ix, 0, total*4);
                foreach (int i in ix)
                    if ((uint)i >= (uint)n) throw new InvalidDataException("trim vertex");
                mesh = new Mesh { name = key + " fittings" };
                mesh.SetVertexBufferParams(n, Layout);
                if (mesh.GetVertexBufferStride(0) != 36) throw new InvalidDataException("trim stride");
                mesh.SetVertexBufferData(bytes, start + 16, 0, n*36);
                mesh.SetIndexBufferParams(total, IndexFormat.UInt32);
                mesh.SetIndexBufferData(ix, 0, 0, total);
                mesh.subMeshCount = 3;
                int pos = 0;
                for (int i = 0; i < 3; i++)
                {
                    mesh.SetSubMesh(i, new SubMeshDescriptor(pos, counts[i]));
                    pos += counts[i];
                }
                mesh.RecalculateBounds();
                mesh.UploadMeshData(true);
                child = new GameObject(Label);
                child.layer = near.gameObject.layer;
                child.transform.SetParent(near.transform, false);
                child.AddComponent<MeshFilter>().sharedMesh = mesh;
                var trim = child.AddComponent<MeshRenderer>();
                trim.sharedMaterials = new[] { mats[2], mats[3], mats[4] };
                trim.shadowCastingMode = near.shadowCastingMode;
                trim.receiveShadows = near.receiveShadows;
                trim.enabled = near.enabled;
                levels[0].renderers = new Renderer[] { near, trim };
                owned.Add(mesh);
                group.SetLODs(levels);
            }
            catch (Exception e)
            {
                if (child)
                {
                    child.SetActive(false);
                    UnityEngine.Object.Destroy(child);
                }
                if (mesh)
                {
                    owned.Remove(mesh);
                    UnityEngine.Object.Destroy(mesh);
                }
                Debug.LogWarning("[SchoolCarTrim] " + key + " skipped: " + e.Message, near);
            }
        }
    }
}

using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;
using UObject = UnityEngine.Object;

namespace Tavda3D
{
    // Call once from TavdaStudies.Model, after its original group.RecalculateBounds().
    // Only the baked, non-solid T11/T13 strip models are eligible. No camera callback.
    internal static class School41R30
    {
        const float Switch = .038f;
        const int Header = 68, Record = 18;
        const string Label = "R30 folded leaves";

        readonly struct Spec
        {
            internal readonly int count;
            internal readonly string source, baked;
            internal Spec(int leaves, string input, string output)
            {
                count = leaves;
                source = input;
                baked = output;
            }
        }

        static Spec Identify(string key)
        {
            switch (key)
            {
                case "T11-N1": return new Spec(22179, "270b0b694cffac2ee408df768bc5170a9db84815b4489bad5e46ea986509313c",
                    "a8c8c91b2c36b25cde8b2eb87a47185581991860dc8b4d1e2bf8e14c27161e12");
                case "T11-S1": return new Spec(33161, "74be681ed745bbde7a6523a7a54fc6c43e71618689464f024e3ce3ec8c93721a",
                    "1345f81a0b606353a0ca4dd793867fec1ab82931fa8111fc0402a43d151b69a2");
                case "T11-S2": return new Spec(23493, "398c4942b22e697d4c7fdee5f1d9caca3e1e9205fb6fdd836a066b28935a6d0f",
                    "edeecd41c43c4c34e44e008850900d7f994eab52b77dd39167ae0480a66199cd");
                case "T11-W1": return new Spec(30712, "81f073f3deea2b6c27977711a10b5d11bf94d7cf4e94b2313b1cb108c090679c",
                    "f1a70c33dd74ae3d64b4affbd2e696f817df1c13d6ba41a97322449a6ffe6f58");
                case "T13-A": return new Spec(45064, "da7ce274159b5b9237bb0bb988a45fde1e51a805a08ddc75b79f8c7b3e120faf",
                    "17c79eb95a1b9df32df8b40ecdef612c12af9b159b9721881cf8fb039223481a");
                case "T13-B": return new Spec(15347, "600f98b76e8abac5ed3801362fe4bfda3c080b3348d24027810a3bd738664ac7",
                    "6879a961a2b42f5ba5a6cd307f6cfa4330ae076a1575b77cbf1db17d239e5366");
                default: return default;
            }
        }

        [StructLayout(LayoutKind.Sequential)]
        struct Vertex
        {
            public Vector3 p, n;
            public Color32 color;
            public uint zeroUV;
        }

        static readonly VertexAttributeDescriptor[] Layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.UNorm16, 2)
        };

        static Vector3 Delta(byte[] data, int i) =>
            new Vector3(data[i]-128, data[i+1]-128, data[i+2]-128) * .0009f;
        static Vector3 Point(byte[] data, int i) =>
            new Vector3(BitConverter.ToSingle(data, i), BitConverter.ToSingle(data, i+4),
                        BitConverter.ToSingle(data, i+8));
        static Vector3 Clamp(Vector3 p, Vector3 lo, Vector3 hi) => Vector3.Min(hi,Vector3.Max(lo,p));
        static string Hex(byte[] data, int start = 0) =>
            BitConverter.ToString(data,start,32).Replace("-","").ToLowerInvariant();

        static void Decode(Mesh mesh, Spec spec, byte[] bytes, Bounds original)
        {
            if (!BitConverter.IsLittleEndian || bytes.Length != Header + Record*spec.count ||
                BitConverter.ToUInt32(bytes,0) != 0x4c303352 || BitConverter.ToInt32(bytes,4) != 1 ||
                Hex(bytes,8) != spec.source || BitConverter.ToInt32(bytes,40) != spec.count)
                throw new InvalidDataException("R30 header");
            using (var sha = SHA256.Create())
                if (Hex(sha.ComputeHash(bytes)) != spec.baked)
                    throw new InvalidDataException("R30 checksum");
            var lo = Point(bytes,44);
            var hi = Point(bytes,56);
            var step = (hi-lo)/65535f;
            if ((original.min-lo).sqrMagnitude > 1e-8f || (original.max-hi).sqrMagnitude > 1e-8f)
                throw new InvalidDataException("R30 local bounds");
            var writable = Mesh.AllocateWritableMeshData(1);
            try
            {
                var m = writable[0];
                m.SetVertexBufferParams(spec.count*4, Layout);
                m.SetIndexBufferParams(spec.count*6, IndexFormat.UInt32);
                var v = m.GetVertexData<Vertex>();
                var t = m.GetIndexData<int>();
                if (v.Length != spec.count*4) throw new InvalidDataException("R30 vertex stride");
                for (int i=0; i<spec.count; ++i)
                {
                    int b = Header+Record*i, j=4*i, k=6*i;
                    var c = lo+Vector3.Scale(step,new Vector3(BitConverter.ToUInt16(bytes,b),
                        BitConverter.ToUInt16(bytes,b+2),BitConverter.ToUInt16(bytes,b+4)));
                    var axis = Delta(bytes,b+6);
                    var p0 = Clamp(c-axis,lo,hi);
                    var p1 = Clamp(c+Delta(bytes,b+9),lo,hi);
                    var p2 = Clamp(c+axis,lo,hi);
                    var p3 = Clamp(c+Delta(bytes,b+12),lo,hi);
                    var a = Vector3.Cross(p1-p0,p2-p0);
                    var d = Vector3.Cross(p2-p0,p3-p0);
                    var n = (a+d).normalized;
                    var tint = new Color32(bytes[b+15],bytes[b+16],bytes[b+17],255);
                    v[j] = new Vertex {p=p0,n=n,color=tint};
                    v[j+1] = new Vertex {p=p1,n=a.normalized,color=tint};
                    v[j+2] = new Vertex {p=p2,n=n,color=tint};
                    v[j+3] = new Vertex {p=p3,n=d.normalized,color=tint};
                    t[k]=j; t[k+1]=j+1; t[k+2]=j+2;
                    t[k+3]=j; t[k+4]=j+2; t[k+5]=j+3;
                }
                m.subMeshCount = 1;
                m.SetSubMesh(0,new SubMeshDescriptor(0,spec.count*6)
                    { bounds=original, firstVertex=0, vertexCount=spec.count*4 },
                    MeshUpdateFlags.DontRecalculateBounds);
            }
            catch
            {
                writable.Dispose();
                throw;
            }
            Mesh.ApplyAndDisposeWritableMeshData(writable,mesh);
            mesh.bounds = original;
            mesh.UploadMeshData(true);
        }

        internal static void Install(MeshRenderer near, string hash, LODGroup group, List<UObject> owned)
        {
            if (!near || !group || owned == null || near.transform.parent != group.transform) return;
            var key = group.gameObject.name;
            var spec = Identify(key);
            if (spec.count == 0 || group.transform.Find(Label)) return;
            Mesh mesh = null;
            GameObject child = null;
            TextAsset blob = null;
            LOD[] previous = null;
            bool changed = false;
            var center = group.localReferencePoint;
            var size = group.size;
            try
            {
                previous = group.GetLODs();
                if (previous.Length != 1 || previous[0].renderers.Length != 1 ||
                    previous[0].renderers[0] != near || previous[0].screenRelativeTransitionHeight != .003f ||
                    group.fadeMode != LODFadeMode.None || size <= 0 || near.name != key ||
                    !string.Equals(hash,spec.source,StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("changed source or LODs");
                var original = near.GetComponent<MeshFilter>().sharedMesh;
                bool t11 = key.StartsWith("T11-",StringComparison.Ordinal);
                var mat = near.sharedMaterial;
                if (!original || original.name != key+".bytes" || original.subMeshCount != 1 ||
                    original.vertexCount != (t11 ? 8 : 7)*spec.count ||
                    original.GetIndexCount(0) != (t11 ? 24 : 18)*spec.count ||
                    near.GetComponent<Collider>() || near.sharedMaterials.Length != 1 ||
                    !mat || !mat.shader || mat.shader.name != "Tavda3D/URP/FieldSurface" ||
                    mat.GetFloat("_Leaf") != 1 || mat.GetFloat("_Cull") != 0 || mat.GetFloat("_Cutoff") != 0)
                    throw new InvalidDataException("changed leaf contract");
                blob = Resources.Load<TextAsset>("School41R30"+key.Replace("-",""));
                if (!blob) throw new FileNotFoundException("missing R30 leaf data");
                mesh = new Mesh { name=key+" folded" };
                Decode(mesh,spec,blob.bytes,original.bounds);
                child = new GameObject(Label) { layer=near.gameObject.layer };
                child.SetActive(false);
                child.transform.SetParent(group.transform,false);
                child.AddComponent<MeshFilter>().sharedMesh = mesh;
                var far = child.AddComponent<MeshRenderer>();
                far.sharedMaterial = mat;
                far.shadowCastingMode = near.shadowCastingMode;
                far.receiveShadows = near.receiveShadows;
                far.renderingLayerMask = near.renderingLayerMask;
                far.enabled = near.enabled;
                owned.Add(mesh);
                changed = true;
                group.SetLODs(new[] { new LOD(Switch,new Renderer[] {near}),
                    new LOD(previous[0].screenRelativeTransitionHeight,new Renderer[] {far}) });
                group.localReferencePoint = center;
                group.size = size;
                child.SetActive(true);
            }
            catch (Exception e)
            {
                if (child) child.SetActive(false);
                if (changed)
                {
                    group.SetLODs(previous);
                    group.localReferencePoint = center;
                    group.size = size;
                }
                if (child) UObject.Destroy(child);
                if (mesh) { owned.Remove(mesh); UObject.Destroy(mesh); }
                Debug.LogWarning("[School41R30] "+key+" original retained. "+e.Message,near);
            }
            finally
            {
                // Dedicated records, no material or mesh holds a reference to the TextAsset.
                if (blob) Resources.UnloadAsset(blob);
            }
        }
    }
}

using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // July only. The gate object owns study selection and inherits V from q01_vegetation.
    internal sealed class School41R16July : MonoBehaviour
    {
        const string Label = "R16 July grass";
        static readonly VertexAttributeDescriptor[] Layout = {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.UNorm16, 2)
        };
        Texture2D blades;
        Material mat;

        static uint Step(uint h, int word) => unchecked((h ^ (uint)word) * 16777619u);

        static bool Supported(Transform gate)
        {
            var yard = gate.parent;
            if (!yard || yard.name != "q01_vegetation" || !yard.parent || yard.parent.name != "Q01" ||
                (gate.position - new Vector3(-1219,35,-356)).sqrMagnitude > 1e-6f ||
                (gate.lossyScale - Vector3.one).sqrMagnitude > 1e-8f ||
                Quaternion.Angle(gate.rotation,Quaternion.identity) > .001f) return false;
            var ground = yard.parent.Find("q01_ground");
            if (!ground || (ground.position-gate.position).sqrMagnitude > 1e-6f ||
                (ground.lossyScale-Vector3.one).sqrMagnitude > 1e-8f ||
                Quaternion.Angle(ground.rotation,Quaternion.identity) > .001f ||
                !ground.TryGetComponent<MeshFilter>(out var filter)) return false;
            var mesh = filter.sharedMesh;
            if (!mesh || !mesh.isReadable || mesh.vertexCount != 2951 ||
                mesh.subMeshCount != 8 || mesh.GetIndexCount(0) != 5205) return false;
            var v = mesh.vertices;
            uint h = 2166136261u;
            foreach (int i in mesh.GetTriangles(0))
            {
                h = Step(h,i);
                h = Step(h,BitConverter.SingleToInt32Bits(v[i].x));
                h = Step(h,BitConverter.SingleToInt32Bits(v[i].y));
                h = Step(h,BitConverter.SingleToInt32Bits(v[i].z));
            }
            return h == 0x665188a1u;
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "plants-gate" || !SchoolLook.Active || !BitConverter.IsLittleEndian ||
                keys == null || keys.Length != 6 || keys[0] != "bark_trunk" || keys[5] != "foliage_olive" ||
                owned == null || part.transform.Find(Label)) return;
            GameObject root = null;
            int start = owned.Count;
            try
            {
                if (!Supported(part.transform)) throw new InvalidDataException("Q01 surface changed");
                var shader = Resources.Load<Shader>("SchoolMeadow");
                var resource = Resources.Load<TextAsset>("School41R16July");
                if (!shader || !shader.isSupported || !resource) throw new InvalidDataException("Missing resources");
                var bytes = resource.bytes;
                uint h = 2166136261u;
                foreach (byte b in bytes) h = Step(h,b);
                if (bytes.Length != 2465852 || h != 0xaa84a0beu || BitConverter.ToUInt32(bytes,0) != 0x4136314au)
                    throw new InvalidDataException("Unexpected July grass data");

                // Let the owner become active once before joining the inactive district.
                root = new GameObject(Label) { layer = part.layer };
                var owner = root.AddComponent<School41R16July>();
                root.SetActive(false);
                root.transform.SetParent(part.transform,false);
                owner.Load(bytes,shader,owned);
                root.SetActive(true);
            }
            catch (Exception ex)
            {
                if (root) { root.SetActive(false); Discard(root); }
                while (owned.Count > start)
                {
                    Discard(owned[owned.Count-1]);
                    owned.RemoveAt(owned.Count-1);
                }
                Debug.LogWarning("[R16 July] Skipped. " + ex.Message,part);
            }
        }

        void Load(byte[] data, Shader shader, List<Mesh> owned)
        {
            // Six hand-filtered levels preserve coverage at medium distance.
            blades = new Texture2D(512,512,TextureFormat.RGBA32,6,true) {
                name = Label, filterMode = FilterMode.Trilinear, anisoLevel = 2,
                wrapMode = TextureWrapMode.Clamp
            };
            int offset = 16;
            for (int level=0; level<6; level++)
            {
                int size = 512 >> level;
                blades.SetPixelData(data,level,offset);
                offset += size*size*4;
            }
            blades.Apply(false,true);
            mat = new Material(shader) { name = Label };
            mat.SetTexture("_BaseMap",blades);

            for (int side=0; side<2; side++)
            {
                int n = BitConverter.ToInt32(data,offset);
                int k = BitConverter.ToInt32(data,offset+4);
                offset += 8;
                if (n < 4 || n >= 65535 || n%4 != 0 || k != n/4*6 || offset+32*n+2*k > data.Length)
                    throw new InvalidDataException("Invalid grass bank");
                var indices = new ushort[k];
                Buffer.BlockCopy(data,offset+32*n,indices,0,2*k);
                foreach (ushort i in indices)
                    if (i >= n) throw new InvalidDataException("Invalid grass index");
                var mesh = new Mesh { name = side==0 ? "July west" : "July east" };
                owned.Add(mesh);
                mesh.SetVertexBufferParams(n,Layout);
                if (mesh.GetVertexBufferStride(0) != 32) throw new InvalidDataException("Grass stride");
                mesh.SetVertexBufferData(data,offset,0,32*n);
                mesh.SetIndexBufferParams(k,IndexFormat.UInt16);
                mesh.SetIndexBufferData(indices,0,0,k);
                offset += 32*n + 2*k;
                mesh.subMeshCount = 1;
                mesh.SetSubMesh(0,new SubMeshDescriptor(0,k));
                mesh.RecalculateBounds();
                mesh.UploadMeshData(true);
                var bank = new GameObject(mesh.name) { layer = gameObject.layer, isStatic = true };
                bank.transform.SetParent(transform,false);
                bank.AddComponent<MeshFilter>().sharedMesh = mesh;
                var view = bank.AddComponent<MeshRenderer>();
                view.sharedMaterial = mat;
                view.shadowCastingMode = ShadowCastingMode.Off;
                view.receiveShadows = true;
                view.reflectionProbeUsage = ReflectionProbeUsage.Off;
                var lod = bank.AddComponent<LODGroup>();
                lod.SetLODs(new[] { new LOD(.30f,new Renderer[] {view}) });
                lod.localReferencePoint = mesh.bounds.center;
                lod.size = mesh.bounds.size.magnitude;
            }
            if (offset != data.Length) throw new InvalidDataException("Extra July grass data");
        }

        static void Discard(UnityEngine.Object item)
        {
            if (Application.isPlaying) Destroy(item);
            else DestroyImmediate(item);
        }

        void OnDestroy()
        {
            if (mat) Discard(mat);
            if (blades) Discard(blades);
        }
    }
}

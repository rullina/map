using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Tavda3D
{
    // One render-only child of the July 2020 gate replacement. Its parent owns
    // all date and vegetation switches. The original collision mesh stays intact.
    internal sealed class SchoolPollard : MonoBehaviour
    {
        const string Label = "U46 pollard 2020-07";
        const int Vertices = 36919, Indices = 210492;
        static readonly Vector3 Root = new Vector3(-1218.84746f, 35.99924f, -312.05905f);
        static readonly Vector3 ToGate = new Vector3(-.99867512f, 0f, -.05145874f);
        Material bark;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "plants-gate" || owned == null || part.transform.Find(Label)) return;
            var parent = part.transform.parent;
            var source = part.GetComponent<MeshFilter>()?.sharedMesh;
            var shell = part.GetComponent<MeshCollider>();
            if (!parent || parent.name != "q01_vegetation" || !parent.parent || parent.parent.name != "Q01" ||
                (part.transform.position - new Vector3(-1219, 35, -356)).sqrMagnitude > .000001f ||
                (part.transform.lossyScale - Vector3.one).sqrMagnitude > .000001f ||
                Quaternion.Angle(part.transform.rotation, Quaternion.identity) > .01f ||
                !source || source.vertexCount != 89583 || source.subMeshCount != 6 ||
                !shell || !shell.sharedMesh || shell.sharedMesh == source ||
                keys == null || keys.Length != 6 || keys[0] != "bark_trunk" ||
                keys[5] != "foliage_olive" || source.GetIndexCount(0) != 10431) return;

            var shader = Resources.Load<Shader>("SchoolPollard");
            var file = Resources.Load<TextAsset>("SchoolPollardGeometry");
            var bytes = file ? file.bytes : null;
            if (!shader || !shader.isSupported || !Valid(bytes))
            {
                Debug.LogWarning("U46 skipped. Check SchoolPollard shader and SchoolPollardGeometry.");
                return;
            }

            var mesh = Decode(bytes);
            owned.Add(mesh);
            var child = new GameObject(Label) { layer = part.layer };
            // Start the owner once before joining the still inactive district.
            // Even a never-selected date needs a valid material and a teardown.
            var owner = child.AddComponent<SchoolPollard>();
            owner.bark = new Material(shader) { name = Label };
            child.SetActive(false);
            child.transform.SetParent(part.transform, false);
            child.transform.SetPositionAndRotation(Root, Quaternion.LookRotation(ToGate, Vector3.up));
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            child.AddComponent<MeshRenderer>().sharedMaterial = owner.bark;
            child.SetActive(true);
        }

        void OnDestroy()
        {
            if (!bark) return;
            if (Application.isPlaying) Destroy(bark);
            else DestroyImmediate(bark);
        }

        static bool Valid(byte[] data)
        {
            if (data == null || data.Length != 12 + Vertices * 20 + Indices * 2) return false;
            uint mark = 2166136261u;
            foreach (byte b in data) mark = unchecked((mark ^ b) * 16777619u);
            return mark == 0x91a3ed07u;
        }

        // U461. Little-endian data with one smooth normal across split UVs.
        static Mesh Decode(byte[] bytes)
        {
            using var r = new BinaryReader(new MemoryStream(bytes, false));
            if (r.ReadUInt32() != 0x31363455u || r.ReadInt32() != Vertices || r.ReadInt32() != Indices)
                throw new InvalidDataException(Label);
            var positions = new Vector3[Vertices];
            var normals = new Vector3[Vertices];
            var grain = new List<Vector3>(Vertices);
            var cuts = new List<Vector4>(Vertices);
            for (int i = 0; i < Vertices; ++i)
            {
                positions[i] = new Vector3(r.ReadInt16(), r.ReadInt16(), r.ReadInt16()) / 6000f;
                normals[i] = new Vector3(r.ReadSByte(), r.ReadSByte(), r.ReadSByte()).normalized;
                float visibility = r.ReadByte() / 255f;
                grain.Add(new Vector3(r.ReadInt16() / 4096f, r.ReadInt16() / 4096f, visibility));
                cuts.Add(new Vector4(r.ReadInt16() / 14000f, r.ReadInt16() / 14000f,
                                     r.ReadByte() / 255f, r.ReadByte() / 255f));
            }
            var indices = new int[Indices];
            for (int i = 0; i < Indices; ++i) indices[i] = r.ReadUInt16();
            var mesh = new Mesh { name = Label, vertices = positions, normals = normals };
            mesh.SetUVs(0, grain);
            mesh.SetUVs(1, cuts);
            mesh.SetTriangles(indices, 0, true);
            mesh.UploadMeshData(true);
            return mesh;
        }
    }
}

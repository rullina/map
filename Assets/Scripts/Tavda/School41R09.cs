using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Tavda3D
{
    // Exterior of 291268462. One material for the shell and the removable S02 sleeves.
    // Both backing meshes and both dated handle variants remain intact.
    [DisallowMultipleComponent]
    internal sealed class School41R09 : MonoBehaviour
    {
        const string Shell = "q01_g1_school1", Optional = "q01_optional";
        const string Door = "R09 entrance", Pulls = "R09 pull fittings";
        static readonly Vector3 Facade = new Vector3(41.51f, 0, 11.67f).normalized;
        static readonly Quaternion Facing = Quaternion.LookRotation(Vector3.Cross(Facade, Vector3.up));
        static readonly Vector3 Datum = new Vector3(-1225.38f, 36.54924f, -330.69f);

        Shader shader;
        Material finish;
        MeshRenderer fittings;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || (part.name != Shell && part.name != Optional) || !SchoolLook.Active ||
                owned == null || keys == null || !part.transform.parent) return;
            bool pulls = part.name == Optional;
            string childName = pulls ? Pulls : Door;
            if (part.transform.Find(childName)) return;

            // The frozen manifest constructs G1 before optional. parking-clear swaps the
            // parent's renderer, never this child. It carries exactly the same S02 pulls.
            School41R09 owner = null;
            if (pulls)
            {
                var door = part.transform.parent.Find(Shell + "/" + Door);
                if (!door) return;
                owner = door.GetComponent<School41R09>();
                if (!owner || owner.fittings) return;
            }

            var anchor = pulls ? new Vector3(-6.38f, 1.54924f, 25.31f)
                               : new Vector3(-6.44f, .96424f, 26.14f);
            var filter = part.GetComponent<MeshFilter>();
            Mesh source = filter ? filter.sharedMesh : null;
            if (!source || !owned.Contains(source) || !source.isReadable ||
                (part.transform.TransformPoint(anchor) - Datum).sqrMagnitude > .000001f ||
                (part.transform.TransformVector(Facade) - Facade).sqrMagnitude > 1e-8f ||
                (part.transform.TransformVector(Vector3.up) - Vector3.up).sqrMagnitude > 1e-8f ||
                (part.transform.TransformVector(Facing * Vector3.forward) - Facing * Vector3.forward).sqrMagnitude > 1e-8f ||
                !Fits(source, keys, anchor, pulls)) return;

            var paint = pulls ? owner.shader : Resources.Load<Shader>("School41R09Finish");
            if (!paint || !paint.isSupported) return;
            var mesh = Read(pulls);
            if (!mesh) return;
            owned.Add(mesh);
            var child = new GameObject(childName) { layer = part.layer, isStatic = part.isStatic };
            child.SetActive(false);
            child.transform.SetParent(part.transform, false);
            child.transform.localPosition = anchor;
            child.transform.localRotation = Facing;
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            var view = child.AddComponent<MeshRenderer>();
            var lod = child.AddComponent<LODGroup>();
            lod.SetLODs(new[] { new LOD(pulls ? .032f : .055f, new Renderer[] { view }) });
            lod.localReferencePoint = mesh.bounds.center;
            lod.size = pulls ? 1.41f : 2.71f;

            if (pulls)
            {
                owner.fittings = view;
                owner.ShowFittings(owner.isActiveAndEnabled);
            }
            else
            {
                owner = child.AddComponent<School41R09>();
                owner.shader = paint;
            }
            child.SetActive(true);
        }

        static bool Fits(Mesh source, string[] keys, Vector3 anchor, bool pulls)
        {
            if (source.subMeshCount != keys.Length ||
                source.vertexCount != (pulls ? 21829 : 64268)) return false;
            if (pulls)
            {
                if (keys.Length != 18 || keys[14] != "handle" || source.GetIndexCount(14) != 1320) return false;
            }
            else if (keys.Length != 34 || keys[5] != "glass_s1" || keys[14] != "porch_concrete" ||
                     keys[17] != "school_door" || keys[31] != "trim_window_white" ||
                     source.GetIndexCount(17) != 30) return false;

            // Read only during construction. A changed fit leaves the original visible.
            var p = source.vertices;
            bool At(int i, float x, float y, float z) =>
                (p[i] - (anchor + Facing * new Vector3(x, y, z))).sqrMagnitude < 1e-8f;
            if (pulls) return At(17771, -.67f, .8275f, .3025f) && At(18415, .67f, 1.1625f, .3025f) &&
                At(17502, -.650552f, .77805f, .198f) && At(18714, .68945f, 1.21194f, .198f);
            return At(25467, 1.19f, 0, .2f) && At(25469, -1.19f, 2.69f, .2f) &&
                At(3228, -.14f, .84f, .22f) && At(3234, .14f, 2.30f, .22f) &&
                At(64088, -1.165f, 0, .305f) && At(64111, 1.165f, 2.72f, .305f) &&
                At(25064, -2.07f, .015f, 2.52f) && At(25066, 2.07f, .015f, 0);
        }

        // build.py writes little-endian R091, two counts, XYZ, normal, RGBA8, UInt16 indices.
        static Mesh Read(bool pulls)
        {
            var file = Resources.Load<TextAsset>(pulls ? "School41R09Pulls" : "School41R09Entry");
            if (!file) return null;
            var data = file.bytes;
            if (data.Length != (pulls ? 121720 : 35232)) return null;
            uint tag = 2166136261u;
            foreach (byte b in data) tag = unchecked((tag ^ b) * 16777619u);
            if (tag != (pulls ? 0xfb08cb20u : 0x12e7390au)) return null;
            using var r = new BinaryReader(new MemoryStream(data, false));
            if (r.ReadUInt32() != 0x31393052u) return null;
            int n = r.ReadUInt16(), count = r.ReadUInt16() * 3;
            if (8 + n * 28 + count * 2 != data.Length) return null;
            var p = new Vector3[n];
            var normal = new Vector3[n];
            var color = new Color32[n];
            var indices = new int[count];
            for (int k = 0; k < n; ++k)
            {
                p[k] = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                normal[k] = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                color[k] = new Color32(r.ReadByte(), r.ReadByte(), r.ReadByte(), r.ReadByte());
            }
            for (int k = 0; k < count; ++k)
            {
                indices[k] = r.ReadUInt16();
                if (indices[k] >= n) return null;
            }
            var mesh = new Mesh { name = pulls ? Pulls : Door };
            mesh.vertices = p;
            mesh.normals = normal;
            mesh.colors32 = color;
            mesh.SetTriangles(indices, 0);
            return mesh;
        }

        // The district is initially inactive. Allocate only when the shell first appears.
        void Awake()
        {
            finish = new Material(shader) { name = "R09 school entrance" };
            GetComponent<MeshRenderer>().sharedMaterial = finish;
        }

        void ShowFittings(bool show)
        {
            if (!fittings) return;
            if (finish) fittings.sharedMaterial = finish;
            fittings.forceRenderingOff = !show || !finish;
        }

        void OnEnable() => ShowFittings(true);
        void OnDisable() => ShowFittings(false);

        void OnDestroy()
        {
            if (!finish) return;
            if (Application.isPlaying) Destroy(finish);
            else DestroyImmediate(finish);
        }
    }
}

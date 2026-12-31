using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;

namespace Tavda3D
{
    // Private July 2020 interpretation. One instance per TavdaStudies district.
    // The pole, fence, opening and adjacent SchoolAcross house are independent.
    internal sealed class School41Opposite
    {
        readonly MeshFilter filter;
        readonly Mesh normal, july;

        School41Opposite(MeshFilter filter, Mesh normal, Mesh july)
        {
            this.filter = filter;
            this.normal = normal;
            this.july = july;
        }

        internal void Select(bool enabled, int frame)
        {
            if (!filter || !normal || !july) return;
            var active = filter.sharedMesh;
            if (active != normal && active != july) return;
            var desired = enabled && frame == 2 ? july : normal;
            if (active != desired) filter.sharedMesh = desired;
        }

        static void Check(bool valid, string info)
        {
            if (!valid) throw new InvalidDataException("School41Opposite " + info);
        }

        // SchoolAcross has already validated the full G2 cache. Recheck the
        // retained buffer here before applying any zero-based triangle ranges.
        static byte[] Signature(Mesh mesh, Vector3[] points)
        {
            using var memory = new MemoryStream(98304);
            using var writer = new BinaryWriter(memory);
            for (int i = 0; i < 5151; i++)
            {
                var v = points[i];
                writer.Write(v.x); writer.Write(v.y); writer.Write(v.z);
            }
            for (int i = 0; i < 22; i++)
            {
                var t = mesh.GetTriangles(i);
                writer.Write(t.Length);
                foreach (int index in t) writer.Write(index);
            }
            writer.Flush();
            memory.Position = 0;
            using var hash = SHA256.Create();
            return hash.ComputeHash(memory);
        }

        static bool Matches(byte[] a, byte[] b)
        {
            if (a.Length != b.Length) return false;
            for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false;
            return true;
        }

        // Call once in TavdaStudies.Build after the base modules exist.
        // Set includeBlue to false to withhold the unconfirmed depth study.
        internal static School41Opposite Install(Transform group, List<Mesh> owned, bool includeBlue = true)
        {
            var part = group.Find("Q01/q01_g2_nw_row");
            if (!part) return null;
            var filter = part.GetComponent<MeshFilter>();
            var source = filter ? filter.sharedMesh : null;
            var collider = part.GetComponent<MeshCollider>();
            Check(source && source.isReadable && source.name == "Across painted lap study" &&
                source.vertexCount == 9305 && source.subMeshCount == 23 &&
                (!collider || collider.sharedMesh != source) &&
                (part.position - new Vector3(-1289.299f,34.999f,-255.637f)).sqrMagnitude < .000001f, "G2 layout");
            var mats = part.GetComponent<MeshRenderer>().sharedMaterials;
            Check(mats.Length == 23 && mats[22] && mats[22].shader.name == "Tavda3D/URP/SchoolAcross", "paint slot");

            var resource = Resources.Load<TextAsset>("School41Opposite");
            Check(resource, "missing geometry");
            var bytes = resource.bytes;
            using var stream = new MemoryStream(bytes,false);
            using var input = new BinaryReader(stream);
            Check(bytes.Length >= 84 && input.ReadInt32() == 0x3134504F && input.ReadInt32() == 1, "OP41");
            int n = input.ReadInt32(), count = input.ReadInt32(), house = input.ReadInt32();
            Check(n > 0 && n < 65535 - source.vertexCount && count > 0 && count < 25000 &&
                house > 0 && house < count && bytes.Length == 84 + 44*n + 6*count, "budget");
            var old = source.vertices;
            Check(Matches(input.ReadBytes(32),Signature(source,old)), "G2 changed");
            using (var hash = SHA256.Create())
                Check(Matches(input.ReadBytes(32),hash.ComputeHash(bytes,84,bytes.Length - 84)), "geometry checksum");

            var points = new List<Vector3>(old);
            var normals = new List<Vector3>(source.normals);
            var colors = new List<Color32>(source.colors32);
            var uv = new List<Vector2>(source.uv);
            var style = new List<Vector2>(source.uv2);
            Check(normals.Count == old.Length && colors.Count == old.Length &&
                uv.Count == old.Length && style.Count == old.Length, "channels");
            float F() => input.ReadSingle();
            for (int i = 0; i < n; i++)
            {
                points.Add(new Vector3(F(),F(),F()));
                normals.Add(new Vector3(F(),F(),F()));
                colors.Add(new Color32(input.ReadByte(),input.ReadByte(),input.ReadByte(),input.ReadByte()));
                uv.Add(new Vector2(F(),F()));
                style.Add(new Vector2(F(),F()));
            }
            // Slot 22 retains all of 873129311. Only 873129310 changes.
            var paint = new List<int>(source.GetTriangles(22));
            int end = (includeBlue ? count : house) * 3;
            for (int i = 0; i < end; i++)
            {
                int t = input.ReadUInt16();
                Check(t < n,"index");
                paint.Add(t + old.Length);
            }

            var result = UnityEngine.Object.Instantiate(source);
            owned.Add(result);
            result.name = "School41 G2 July 2020";
            result.SetVertices(points); result.SetNormals(normals);
            result.SetColors(colors); result.SetUVs(0,uv); result.SetUVs(1,style);
            void Remove(int slot, int first, int length)
            {
                var keep = new List<int>(source.GetTriangles(slot));
                keep.RemoveRange(first*3,length*3);
                result.SetTriangles(keep,slot,false);
            }
            Remove(4,123,12);  // fascia
            Remove(5,150,8);   // front panes
            Remove(12,96,12);  // ridge
            Remove(14,6,4);    // steel roof
            Remove(16,750,40); // front trim
            Remove(20,18,10);  // log shell and gables
            result.SetTriangles(paint,22,true);
            return new School41Opposite(filter,source,result);
        }
    }
}

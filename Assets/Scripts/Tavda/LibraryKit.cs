using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Private school preview. Replace the reading-side row on a render-only copy.
    // The original Q01M mesh, the existing MeshCollider and all other rows stay intact.
    public sealed class LibraryKit : MonoBehaviour
    {
        const string Label = "Library bookcases";
        const string Pin = "76035109FFA125DA1BCBB27A48C3ACB9426A15A4E56D0CFE11536A275538A644";
        readonly List<UnityEngine.Object> owned = new List<UnityEngine.Object>(12);
        MeshFilter source;
        Mesh original, trimmed;

        public static void Install(GameObject floor)
        {
            if (!floor || floor.name != "q01_floor_1")
                throw new ArgumentException("LibraryKit needs Q01 floor 1", nameof(floor));
            if (floor.transform.Find(Label)) return;
            // Create while active. OnDestroy must also run if the cutaway is never opened.
            var item = new GameObject(Label) { layer = floor.layer };
            var owner = item.AddComponent<LibraryKit>();
            try
            {
                item.transform.SetParent(floor.transform, false);
                owner.Attach(floor);
                Debug.Log("[School40] LibraryKit mounted 4 cases, 4656 triangles, original collision");
            }
            catch (Exception e)
            {
                item.SetActive(false);
                owner.Release();
                Discard(item);
                Debug.LogWarning("[School40] LibraryKit skipped, original row preserved. " + e.Message);
            }
        }

        static void Require(bool ok, string problem)
        {
            if (!ok) throw new InvalidDataException(problem);
        }

        T Own<T>(T asset) where T : UnityEngine.Object
        {
            owned.Add(asset);
            return asset;
        }

        static string Digest(byte[] bytes)
        {
            using var hash = SHA256.Create();
            return BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-", "");
        }

        void Attach(GameObject floor)
        {
            source = floor.GetComponent<MeshFilter>();
            original = source.sharedMesh;
            Require(original && original.isReadable &&
                    (floor.transform.position - new Vector3(-1219,35,-356)).sqrMagnitude < .000001f,
                    "Floor anchor changed");
            var path = Path.Combine(Application.streamingAssetsPath, "school40", "library", "library.bytes");
            var bytes = File.ReadAllBytes(path);
            Require(Digest(bytes) == Pin, "Unexpected library asset");
            using var reader = new BinaryReader(new MemoryStream(bytes, false));
            Require(reader.ReadUInt32() == 0x31304B4C, "Library format");
            string expected = BitConverter.ToString(reader.ReadBytes(32)).Replace("-", "");
            Require(reader.ReadInt32() == original.vertexCount &&
                    reader.ReadInt32() == original.subMeshCount, "Floor layout changed");

            // Check actual in-memory positions and index order, independent of material setup.
            using var stream = new MemoryStream(1800000);
            using var writer = new BinaryWriter(stream);
            foreach (Vector3 p in original.vertices)
            {
                writer.Write(p.x); writer.Write(p.y); writer.Write(p.z);
            }
            var indices = new int[original.subMeshCount][];
            for (int s = 0; s < indices.Length; ++s)
            {
                var list = indices[s] = original.GetTriangles(s);
                writer.Write(list.Length);
                foreach (int index in list) writer.Write(index);
            }
            writer.Flush();
            Require(Digest(stream.ToArray()) == expected, "Floor geometry changed");
            trimmed = Own(Instantiate(original));
            trimmed.name = original.name + " (library preview)";
            int cuts = reader.ReadInt32(), removed = 0;
            for (int j = 0; j < cuts; ++j)
            {
                int s = reader.ReadInt32(), n = reader.ReadInt32();
                var kept = new List<int>(indices[s]);
                // Offsets are in the source array. Apply cuts in reverse order.
                var ranges = new (int start, int count)[n];
                for (int k = 0; k < n; ++k)
                    ranges[k] = (reader.ReadInt32(), reader.ReadInt32());
                for (int k = n - 1; k >= 0; --k)
                {
                    kept.RemoveRange(ranges[k].start, ranges[k].count);
                    removed += ranges[k].count;
                }
                trimmed.SetTriangles(kept, s, false);
            }
            Require(removed == 2364 * 3, "Incomplete shelf replacement");
            var birch = Own(new Texture2D(2, 2, TextureFormat.RGB24, true, false) { name = "Shelf birch" });
            Require(birch.LoadImage(reader.ReadBytes(reader.ReadInt32()), true), "Invalid shelf texture");
            var lit = Resources.Load<Material>("Q01_Lit");
            Require(lit && lit.shader && lit.shader.isSupported, "Q01_Lit unavailable");
            var mesh = Own(new Mesh { name = Label });
            int count = reader.ReadInt32();
            var positions = new Vector3[count];
            var normals = new Vector3[count];
            var uv = new Vector2[count];
            Vector3 Triple() => new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());
            for (int i = 0; i < count; ++i)
            {
                positions[i] = Triple();
                normals[i] = Triple();
                uv[i] = new Vector2(reader.ReadSingle(), reader.ReadSingle());
            }
            mesh.vertices = positions;
            mesh.normals = normals;
            mesh.uv = uv;
            var materials = new Material[reader.ReadInt32()];
            mesh.subMeshCount = materials.Length;
            for (int i = 0; i < materials.Length; ++i)
            {
                string name = reader.ReadString();
                var mat = materials[i] = Own(new Material(lit.shader) { name = name });
                var rgb = Triple();
                var color = new Color(rgb.x, rgb.y, rgb.z, reader.ReadSingle());
                mat.SetFloat("_Smoothness", reader.ReadSingle());
                mat.SetFloat("_Metallic", reader.ReadSingle());
                if (name == "wood_birch_worn")
                {
                    mat.SetTexture("_BaseMap", birch);
                    color = Color.white;
                }
                if (name == "glass_window_pane")
                {
                    mat.SetOverrideTag("RenderType", "Transparent");
                    mat.SetFloat("_Surface", 1);
                    mat.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
                    mat.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
                    mat.SetFloat("_ZWrite", 0);
                    mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                    mat.renderQueue = (int)RenderQueue.Transparent;
                    mat.SetShaderPassEnabled("ShadowCaster", false);
                    mat.SetShaderPassEnabled("DepthOnly", false);
                    mat.SetShaderPassEnabled("DepthNormals", false);
                }
                mat.SetColor("_BaseColor", color);
                var faces = new int[reader.ReadInt32()];
                for (int j = 0; j < faces.Length; ++j) faces[j] = reader.ReadUInt16();
                mesh.SetTriangles(faces, i, false);
            }
            Require(reader.BaseStream.Position == reader.BaseStream.Length, "Trailing library data");
            mesh.RecalculateBounds();
            gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
            gameObject.AddComponent<MeshRenderer>().sharedMaterials = materials;
            // Last step only. If staging failed the original shelf remains visible.
            source.sharedMesh = trimmed;
        }

        static void Discard(UnityEngine.Object o)
        {
            if (!o) return;
            if (Application.isPlaying) Destroy(o);
            else DestroyImmediate(o);
        }

        void Release()
        {
            if (source && trimmed && source.sharedMesh == trimmed) source.sharedMesh = original;
            for (int i = owned.Count - 1; i >= 0; --i) Discard(owned[i]);
            owned.Clear();
        }

        void OnDestroy() => Release();
    }
}

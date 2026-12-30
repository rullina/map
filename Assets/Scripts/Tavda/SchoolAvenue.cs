using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;

namespace Tavda3D
{
    // Four U43 interpreted canopy centres only. These are not measured tree bases.
    internal static class SchoolAvenue
    {
        private const string GroundHash = "1D31C9C5CB49949AE676B4E48674948B98CA761232D72E81A71F8504B657BDBF";
        private const string PlantHash = "900003C7573F3819E14DB7DEC5E11F1B05C85C8F068D1E40B8AF6DE37B942B9D";
        private const string Label = "Q16 canopy preview";
        private static readonly int[] Picks = { 1, 5, 6, 7 };

        internal static void Install(GameObject go, string[] keys, List<Mesh> owned)
        {
            if (!go || go.name != "q16_ground" || go.transform.Find(Label)) return;
            GameObject root = null;
            try
            {
                var src = go.GetComponent<MeshFilter>()?.sharedMesh;
                var sourceView = go.GetComponent<MeshRenderer>();
                if (!src || src.vertexCount != 8520 || !sourceView || keys == null ||
                    src.subMeshCount != keys.Length || Array.IndexOf(keys, "terrain_grass") < 0 ||
                    (go.transform.position - new Vector3(-619,24,-656)).sqrMagnitude > .000001f)
                    throw new InvalidDataException("Unexpected Q16 ground");
                string path = Application.streamingAssetsPath;
                string folder = Path.Combine(path, "school40");
                using (var ground = File.OpenRead(Path.Combine(path, "quarters", "q16_ground.bytes")))
                    Verify(ground, GroundHash);
                using var input = new BinaryReader(File.OpenRead(Path.Combine(folder, "avenue", "avenue.bin")));
                if (input.BaseStream.Length != 3440608 || !BitConverter.IsLittleEndian)
                    throw new InvalidDataException("Unexpected avenue payload");
                Verify(input.BaseStream, PlantHash);
                input.BaseStream.Position = 0;
                if (input.ReadInt32() != 0x31305641 || input.ReadInt32() != Picks.Length)
                    throw new InvalidDataException("Unexpected avenue header");
                var shader = Resources.Load<Shader>("SchoolFoliage");
                if (!shader || !shader.isSupported) throw new InvalidDataException("SchoolFoliage unavailable");

                // SchoolGrove.ReadMesh registers every mesh with this dedicated child owner.
                // Do not register those meshes again with the district's owned list.
                root = new GameObject(Label) { layer = go.layer, isStatic = true };
                var owner = root.AddComponent<SchoolGroveOwner>();
                root.SetActive(false);
                root.transform.SetParent(go.transform, false);
                var wood = Map(owner, folder, "U08.png", TextureWrapMode.Repeat);
                var spray = Map(owner, folder, "grove1.png", TextureWrapMode.Clamp);
                var surfaces = new Material[3];
                for (int i = 0; i < 3; i++)
                {
                    var m = surfaces[i] = owner.Own(new Material(shader));
                    m.name = "Avenue material " + i;
                    m.SetTexture("_BaseMap", i == 0 ? wood : spray);
                    m.SetFloat("_Cutoff", i == 0 ? 0 : (i == 1 ? .4f : .39f));
                    Color tint = ((Color)new Color32(96,77,61,255)).linear * 1.9f;
                    m.SetVector("_Tint", i == 0 ? tint : Color.white);
                }

                foreach (int pick in Picks)
                {
                    if (input.ReadInt32() != pick) throw new InvalidDataException("Unexpected U43 record");
                    var p = new Vector3((float)(input.ReadDouble()+619), (float)(input.ReadDouble()-24),
                        (float)(input.ReadDouble()+656));
                    float height = (float)input.ReadDouble(), diameter = (float)input.ReadDouble();
                    if (!(height > 8 && height < 17 && diameter > 5 && diameter < 11))
                        throw new InvalidDataException("Unexpected preview envelope");
                    var anchor = new GameObject("U43 T0" + pick) { layer = go.layer, isStatic = true };
                    anchor.transform.SetParent(root.transform, false);
                    anchor.transform.localPosition = p;

                    var views = new Renderer[3];
                    for (int j = 0; j < 3; j++)
                    {
                        var mesh = SchoolGrove.ReadMesh(input, owner, anchor.name + "." + j, input.BaseStream.Length);
                        SchoolGrove.Attach(anchor, mesh, surfaces[j], sourceView.enabled);
                        views[j] = anchor.transform.GetChild(j).GetComponent<MeshRenderer>();
                    }
                    var lod = anchor.AddComponent<LODGroup>();
                    lod.SetLODs(new[] {
                        new LOD(.10f, new[] { views[0], views[1] }),
                        new LOD(.003f, new[] { views[2] })
                    });
                    lod.localReferencePoint = Vector3.up * (height * .5f);
                    lod.size = height;
                }
                if (input.BaseStream.Position != input.BaseStream.Length)
                    throw new InvalidDataException("Trailing avenue data");
                root.SetActive(true);
                Debug.Log("[SchoolAvenue] Q16 installed 4 visual U43 candidates", go);
            }
            catch (Exception e)
            {
                if (root)
                {
                    root.SetActive(false);
                    SchoolGroveOwner.Discard(root);
                }
                Debug.LogWarning("[SchoolAvenue] Keeping original ground. " + e.Message, go);
            }
        }

        private static void Verify(Stream stream, string expected)
        {
            using var sha = SHA256.Create();
            if (BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "") != expected)
                throw new InvalidDataException("Avenue data changed");
        }

        private static Texture2D Map(SchoolGroveOwner owner, string folder, string file, TextureWrapMode wrap)
        {
            var map = owner.Own(new Texture2D(2,2,TextureFormat.RGBA32,true,false));
            if (!map.LoadImage(File.ReadAllBytes(Path.Combine(folder,file)),true) || map.width != 512 || map.height != 512)
                throw new InvalidDataException("Unexpected " + file);
            map.name = file;
            map.wrapMode = wrap;
            map.filterMode = FilterMode.Trilinear;
            map.anisoLevel = 2;
            return map;
        }
    }
}

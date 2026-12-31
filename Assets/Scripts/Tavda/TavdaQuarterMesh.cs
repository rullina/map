using System;
using System.Buffers;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Q01M v1, baked by tools/Q01/generate.py alongside OBJ+MTL.
    // Local Unity metres. Explicit winding, normals and sRGB tints avoid OBJ importer variation.
    internal static class TavdaQuarterMesh
    {
        internal sealed class Part
        {
            internal Vector3[] vertices, normals;
            internal int[][] indices;
            internal string[] names;
            internal Color32[] colors;
        }

        internal static Part Read(string filename, int expected)
        {
            using var file = new BinaryReader(new MemoryStream(File.ReadAllBytes(filename)));
            if (file.ReadUInt32() != 0x4d313051 || file.ReadInt32() != 1)
                throw new InvalidDataException("Unknown Q01 mesh " + filename);
            int n = file.ReadInt32(), s = file.ReadInt32();
            if (n < 3 || n > 1000000 || s < 1 || s > 512) throw new InvalidDataException(filename);
            var part = new Part {
                vertices = new Vector3[n], normals = new Vector3[n], indices = new int[s][],
                names = new string[s], colors = new Color32[s]
            };
            for (int i = 0; i < n; i++)
            {
                part.vertices[i] = new Vector3 { x=file.ReadSingle(), y=file.ReadSingle(), z=file.ReadSingle() };
                part.normals[i] = new Vector3 { x=file.ReadSingle(), y=file.ReadSingle(), z=file.ReadSingle() };
            }
            int total = 0;
            for (int i = 0; i < s; i++)
            {
                part.names[i] = file.ReadString();
                part.colors[i] = new Color32 { r=file.ReadByte(), g=file.ReadByte(), b=file.ReadByte(), a=255 };
                int cnt = file.ReadInt32();
                if (cnt < 3 || cnt % 3 != 0 || cnt > 3000000) throw new InvalidDataException(filename);
                int[] ids = part.indices[i] = new int[cnt];
                for (int j = 0; j < cnt; j++)
                {
                    ids[j] = file.ReadInt32();
                    if ((uint)ids[j] >= (uint)n) throw new InvalidDataException("Bad index " + filename);
                }
                total += cnt / 3;
            }
            if (total != expected || file.BaseStream.Position != file.BaseStream.Length)
                throw new InvalidDataException("Wrong triangle count or unexpected data " + filename);
            return part;
        }

        internal static void ReadFloor(Dictionary<string,object> manifest,out Vector3[] vertices,out int[] indices)
        {
            var coords=(List<object>)manifest["walk_vertices"];
            var ids=(List<object>)manifest["walk_triangles"];
            if (coords.Count<3 || coords.Count>65000 || ids.Count<3 || ids.Count%3!=0)
                throw new InvalidDataException("Invalid Q01 floor size.");
            vertices=new Vector3[coords.Count];
            for(int i=0;i<coords.Count;i++){
                var p=(List<object>)coords[i];
                vertices[i]=new Vector3 { x=Convert.ToSingle(p[0]),y=Convert.ToSingle(p[1]),z=Convert.ToSingle(p[2]) };
            }
            indices=new int[ids.Count];
            for(int i=0;i<ids.Count;i++){
                int k=Convert.ToInt32(ids[i]);
                if ((uint)k >= (uint)vertices.Length) throw new InvalidDataException("Invalid Q01 floor index.");
                indices[i]=k;
            }
        }

        static bool Solid(string name)
        {
            // The welded walk surface already covers all terrain, courts, paths and roads.
            if (name.StartsWith("yard_") || name == "terrain_grass" || name == "stadium_grass" || name == "stadium_track_clay" ||
                name == "paving_asphalt" || name == "sidewalk_grey" || name == "gravel_road" ||
                name == "sand_road" || name == "unpaved_estimate" || name == "road_shoulder") return false;
            if (name.StartsWith("paint_q14_"))
                return name=="paint_q14_Plinth" || name=="paint_q14_Siding" || name=="paint_q14_GateFrame" ||
                       name=="paint_q14_Panel" || name=="paint_q14_Paling" || name=="paint_q14_Blue";
            if (name.StartsWith("q07_") && (name=="q07_canopy" || name=="q07_leaves" || name=="q07_reed" || name=="q07_moss")) return false;
            if (name=="q08_leaf" || name=="q08_hedge" || name=="q08_olive") return false;
            return !(name.StartsWith("print_") || name.StartsWith("bloom_") || name.StartsWith("foliage_") || name.StartsWith("bush_") ||
                     name.StartsWith("paint_") || name.StartsWith("trim_window") ||
                     name == "court_net" || name == "road_worn" || name == "glass_s1");
        }

        // Only the private collider index list is writable. Keep distinct source IDs
        // even for coincident positions, preserving source order and triangle winding.
        static void SetCollision(Mesh collision, Vector3[] source, List<int> physical)
        {
            var remap = ArrayPool<int>.Shared.Rent(source.Length);
            try
            {
                Array.Clear(remap, 0, source.Length);
                int count = 0;
                foreach (int id in physical)
                {
                    if (remap[id] != 0) continue;
                    remap[id] = 1;
                    count++;
                }
                if (count == source.Length) collision.vertices = source;
                else
                {
                    var positions = ArrayPool<Vector3>.Shared.Rent(count);
                    try
                    {
                        int next = 0;
                        for (int i = 0; i < source.Length; i++)
                        {
                            if (remap[i] == 0) continue;
                            remap[i] = next;
                            positions[next++] = source[i];
                        }
                        collision.SetVertices(positions, 0, count);
                    }
                    finally { ArrayPool<Vector3>.Shared.Return(positions); }
                    for (int i = 0; i < physical.Count; i++)
                        physical[i] = remap[physical[i]];
                }
            }
            finally { ArrayPool<int>.Shared.Return(remap); }
            collision.SetTriangles(physical, 0);
        }

        internal static GameObject InstantiatePart(Part data, Transform parent, string name, Vector3 origin,
            Shader lit, Shader tri, Dictionary<string, Material> cache, List<Mesh> owned, bool colliders)
        {
            if (lit == null) throw new InvalidOperationException("Missing Universal Render Pipeline/Lit");
            var go = new GameObject(name) { isStatic = true };
            go.transform.SetParent(parent, false);
            go.transform.position = origin;
            // Read validates each index against vertex count. Leave 0xffff unused in 16-bit buffers.
            var format = data.vertices.Length <= ushort.MaxValue ? IndexFormat.UInt16 : IndexFormat.UInt32;
            var mesh = new Mesh { name = name, indexFormat = format };
            owned.Add(mesh);
            mesh.vertices = data.vertices;
            mesh.normals = data.normals;
            var mats = new Material[data.indices.Length];
            mesh.subMeshCount = mats.Length;
            var physical = new List<int>();
            for (int i = 0; i < mats.Length; i++)
            {
                mesh.SetTriangles(data.indices[i], i, false);
                string key = data.names[i];
                if (colliders && Solid(key)) physical.AddRange(data.indices[i]);
                if (SchoolLook.Active && (name.StartsWith("q01_",StringComparison.Ordinal) || name=="parking-clear"))
                {
                    var surface=SchoolLook.Surface(name,key,data.colors[i],cache);
                    if(surface){mats[i]=surface;continue;}
                }
                bool ground = name.EndsWith("_ground", StringComparison.Ordinal) || name == "q01_roads_seams_nw";
                string cacheKey = (ground ? "ground|" : "Q01M|") + key;
                if (!cache.TryGetValue(cacheKey, out var mat) || mat == null)
                {
                    mat = ground ? TavdaGround.Create(key) : null;
                    if (mat)
                    {
                        cache[cacheKey] = mats[i] = mat;
                        continue;
                    }
                    string file = key.StartsWith("roof_") ? "roof_albedo.png" :
                        key == "paving_asphalt" || key == "sidewalk_grey" || key.Contains("concrete") ? "asphalt_albedo.png" :
                        key.Contains("road") || key == "unpaved_estimate" ? "soil_rock_albedo.png" :
                        key == "wall_brick_red" ? "wall_brick_albedo.png" :
                        key == "yard_green" || key == "yard_olive" || key == "yard_edge" ? "grass_ground_diff_1k.jpg" :
                        key.StartsWith("yard_") ? "soil_rock_albedo.png" :
                        key == "stadium_grass" ? "grass_albedo.png" : null;
                    Texture2D albedo = file != null && tri != null ? TavdaTextureLoader.LoadTexture(file) : null;
                    mat = new Material(albedo != null ? tri : lit) { name = "Q01_" + key };
                    mat.SetColor("_BaseColor", data.colors[i]);
                    mat.SetFloat("_Smoothness", key == "glass_s1" ? .77f : key.Contains("metal") ? .4f : .14f);
                    if (albedo != null)
                    {
                        mat.SetTexture("_BaseMap", albedo);
                        mat.SetFloat("_TileScale", key.Contains("road") ? .21f : .31f);
                        mat.SetFloat("_TexStrength", .35f);
                    }
                    cache[cacheKey] = mat;
                }
                mats[i] = mat;
            }
            mesh.RecalculateBounds();
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterials = mats;
            if (physical.Count > 0)
            {
                // Use visible positions for solid objects, separate from the continuous floor.
                var collision = new Mesh { name = name + "_collision", indexFormat = IndexFormat.UInt32 };
                owned.Add(collision);
                SetCollision(collision, data.vertices, physical);
                go.AddComponent<MeshCollider>().sharedMesh = collision;
            }
            if(SchoolLook.Active) {
                // The original handles are checked before the flower layer clones this mesh.
                if (name=="q01_g1_school1" || name=="q01_optional") School41R09.Install(go,data.names,owned);
                if(name=="q01_optional") SchoolFlowers.Install(go);
                if(name=="parking-clear"){
                    // Entrance bedding plants are separate, always under q01_optional.
                    for(int i=0;i<data.names.Length;i++)
                        if(data.names[i].StartsWith("bloom_",StringComparison.Ordinal)||data.names[i]=="bush_green")
                            mesh.SetTriangles(Array.Empty<int>(),i,false);
                }
                if(name.StartsWith("q01_",StringComparison.Ordinal)) SchoolLook.Finish(go,cache,owned);
                if (name=="q01_vegetation") {
                    School41R19.Install(go,data.names,owned);
                    School41R15.Install(go,data.names,owned);
                }
                if (name=="q01_static_details") School41R20.Install(go,data.names,owned);
                if(name=="q01_g1_school1") SchoolMeshFence.Install(go,data.names,owned);
                if(name=="q01_g1_school1") SchoolWest.Install(go,data.names,owned);
                if(name=="q01_g1_school1") SchoolGable.Install(go,data.names,owned);
                if(name=="q01_roads_seams_nw") SchoolTracks.Install(go,data.names,owned);
                if(name=="q01_optional") SchoolCars.Install(go,data.names,owned);
                if (name=="q01_optional" || name=="parking-clear") School41R17.Install(go,data.names,owned);
                if(name=="q16_46") SchoolL46.Install(go,data.names,owned);
                if (name=="q16_46") School41R23.Install(go,data.names,owned);
                if(name=="q06_optional" || name=="Retained q06_optional.bytes") SchoolLine.Install(go,data.names,owned);
                if(name=="Retained q06_optional.bytes" || name=="q06_optional" || name=="q05_sites" || name=="q05_garden") CorridorGreen.Install(go,data.names,owned);
                if (name=="q05_sites") School41R06.Install(go,data.names,owned);
                if(name=="q05_context") SchoolMidway.Install(go,data.names,owned);
                if (name=="q05_context") School41R22.Install(go,data.names,owned);
                if(name=="q06_ground" || name=="q06_details" || name=="Retained q06_details.bytes") SchoolSlope.Install(go,data.names,owned);
                if (name=="q06_ground") School41R05.Install(go,data.names,owned,cache);
                if(name=="Retained q06_details.bytes") SchoolCornerView.Install(go,data.names,owned);
                if (name=="Retained q06_details.bytes") School41R27.Install(go,data.names,owned);
                if(name=="q16_ground") SchoolAvenue.Install(go,data.names,owned);
                if(name=="q05_context") SchoolCorner44.Install(go,data.names,owned);
                if(name=="q05_context") SchoolPanels.Install(go,data.names,owned);
                if(name=="q05_context") SchoolGarages.Install(go,data.names,owned);
                if(name=="q05_ground" || name=="q16_ground") SchoolEdges.Install(go,data.names,owned);
                if(name=="q05_ground" || name=="q16_ground") SchoolVerge.Install(go,data.names,owned);
                if (name=="q16_ground") School41R25.Install(go,data.names,owned);
                if(name=="q01_roads_seams_nw") SchoolRail.Install(go,data.names,owned);
                if(name=="q01_roads_seams_nw") SchoolFringe.Install(go,owned);
                if(name=="q01_g2_nw_row") SchoolAcross.Install(go,data.names,owned);
                if(name=="plants-gate") SchoolPollard.Install(go,data.names,owned);
                if (name=="plants-gate") School41Birches.Install(go);
                if (name=="plants-gate") School41R16July.Install(go,data.names,owned);
                if(name=="q01_g1_school1") SchoolPatina.Install(go,data.names,owned);
                if(name=="q01_roads_seams_nw") SchoolUtility.Install(go,data.names,owned);
                if(name=="q01_ground") SchoolTufts.Install(go,data.names,owned);
                if (name=="q01_ground") School41R16.Install(go,data.names,owned);
                if(name=="q01_ground") SchoolRoadGreen.Install(go,data.names,owned);
                if(name=="q01_g1_school1") SchoolLatch.Install(go,data.names,owned);
                if (name=="q01_g1_school1") {
                    School41R10.Install(go,data.names,owned);
                    School41R11.Install(go,data.names,owned);
                    School41R18.Install(go,data.names,owned);
                }
            }
            return go;
        }
    }
}

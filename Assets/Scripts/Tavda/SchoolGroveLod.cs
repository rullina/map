using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Matches the Life39 retier pass. The 22 permanent plants live in separate meshes.
    public sealed class SchoolGroveLod : MonoBehaviour
    {
        const int PlantCount = 358, Limit = 16, HeaderSize = 4 + 36 * PlantCount;
        const int TotalBytes = 184383020;
        const string HeaderDigest = "ED73CA793B7AE6B9F2B7632BDFEC5346D5C8ED2AF45C08C35E7E8D56B00C7C07";
        const MeshUpdateFlags Updates = MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices;

        sealed class Plant
        {
            internal int line, kind, first, length, offset, end, part;
            internal Vector3 root;
            internal float height, score;
            internal bool wanted, july;
            internal GameObject detail;
        }

        readonly Plant[] plants = new Plant[PlantCount];
        readonly List<Plant> nearby = new List<Plant>(PlantCount);
        string[] files;
        Material[] materials;
        Mesh distant;
        SubMeshDescriptor range;
        int[] original, visible;
        bool draw, hasEye;
        Vector3 lastEye;

        internal static void TryAttach(GameObject group, string filename, Mesh mesh, Material[] shared, bool draw)
        {
            var lod = group.AddComponent<SchoolGroveLod>();
            try
            {
                lod.files = new[] { filename };
                lod.materials = shared;
                lod.draw = draw;
                lod.range = mesh.GetSubMesh(0);
                lod.ReadHeader();
                lod.original = mesh.GetIndices(0);
                lod.visible = new int[lod.original.Length];
                lod.distant = mesh;
            }
            catch (Exception e)
            {
                lod.enabled = false;
                SchoolGroveOwner.Discard(lod);
                mesh.UploadMeshData(true);
                Debug.LogWarning("[SchoolGrove] Static vegetation only. " + e.Message, group);
            }
        }

        void ReadHeader()
        {
            // The checked-in parts end between whole plants. Keep the original global
            // offsets in the pinned table. Earlier standalone builds have one file.
            string path = files[0];
            if (Path.GetFileName(path) == "near.0.bin")
            {
                files = new string[4];
                for (int i = 0; i < files.Length; ++i)
                    files[i] = Path.Combine(Path.GetDirectoryName(path), $"near.{i}.bin");
            }
            var boundaries = new int[files.Length + 1];
            for (int i = 0; i < files.Length; ++i)
            {
                long length = new FileInfo(files[i]).Length;
                if (length <= 0 || length > TotalBytes)
                    throw new InvalidDataException("Invalid near vegetation part length");
                boundaries[i + 1] = checked(boundaries[i] + (int)length);
            }
            using var file = new BinaryReader(File.OpenRead(path));
            // Pin the line IDs, local stems, file offsets and all 358 index intervals
            // together. Only the 12,892-byte table is needed at district startup.
            using var hash = SHA256.Create();
            byte[] header = file.ReadBytes(HeaderSize);
            if (boundaries[files.Length] != TotalBytes ||
                BitConverter.ToString(hash.ComputeHash(header)).Replace("-", "") != HeaderDigest)
                throw new InvalidDataException("Mismatched near.bin table");
            using var input = new BinaryReader(new MemoryStream(header));
            if (input.ReadInt32() != PlantCount) throw new InvalidDataException("Near plant count");
            int cursor = 0;
            for (int i = 0; i < plants.Length; ++i)
            {
                var plant = plants[i] = new Plant
                {
                    line = input.ReadInt32(), kind = input.ReadInt32(),
                    root = new Vector3(input.ReadSingle(), input.ReadSingle(), input.ReadSingle()),
                    height = input.ReadSingle(), first = input.ReadInt32(),
                    length = input.ReadInt32(), offset = input.ReadInt32()
                };
                if (plant.first != cursor) throw new InvalidDataException("Unexpected far index span");
                cursor += plant.length;
                if (i > 0) plants[i - 1].end = plant.offset;
            }
            plants[PlantCount - 1].end = TotalBytes;
            if (plants[0].offset != HeaderSize) throw new InvalidDataException("Invalid first plant offset");
            int part = 0;
            foreach (var plant in plants)
            {
                if (plant.offset == boundaries[part + 1]) ++part;
                if (part >= files.Length || plant.end <= plant.offset || plant.end > boundaries[part + 1])
                    throw new InvalidDataException("Invalid near vegetation segment");
                plant.part = part;
                plant.offset -= boundaries[part];
                plant.end -= boundaries[part];
            }
            if (cursor != range.indexCount) throw new InvalidDataException("Mismatched far mesh");
            Debug.Log($"[SchoolGrove] {PlantCount} plants in {files.Length} file(s)");
        }

        // DateGrove/gate.bin is pinned to these grove.bin and near.bin plants.
        const string GateDigest = "6BE6745123F7C68E1C37FA65EDDA3B6F14DEDE019BD007C858E48A00DAF2724B";

        sealed class GateBatch
        {
            internal Mesh mesh;
            internal GameObject layer;
            internal SubMeshDescriptor span;
            internal int[] all, kept;

            internal void Apply(bool july)
            {
                // Both permanent shrub batches are absent in this observation.
                if (kept == null) { layer.SetActive(!july); return; }
                int[] indices = july ? kept : all;
                mesh.SetIndexBufferData(indices, 0, 0, indices.Length, Updates);
                var descriptor = span;
                descriptor.indexCount = indices.Length;
                mesh.SetSubMesh(0, descriptor, Updates);
            }
        }

        GateBatch[] dateBatches;
        bool gate;

        internal static void TryGate(GameObject group, string filename)
        {
            try
            {
                if (!group.TryGetComponent<SchoolGroveLod>(out var lod) || !lod.distant)
                    throw new InvalidDataException("No adaptive grove");
                using var stream = File.OpenRead(filename);
                using var hash = SHA256.Create();
                if (stream.Length != 2436 || BitConverter.ToString(hash.ComputeHash(stream)).Replace("-", "") != GateDigest)
                    throw new InvalidDataException("Unexpected July selection");
                stream.Position = 0;
                using var reader = new BinaryReader(stream);
                if (reader.ReadInt32() != 5) throw new InvalidDataException("July batch count");
                var layers = new GateBatch[4];
                int[] sizes = { 62724, 129306, 0, 0 };
                for (int i = 0; i < layers.Length; ++i)
                {
                    var layer = group.transform.GetChild(i).gameObject;
                    var mesh = layer.GetComponent<MeshFilter>().sharedMesh;
                    int full = reader.ReadInt32(), ranges = reader.ReadInt32();
                    if (full != mesh.GetIndexCount(0) || ranges != (i < 2 ? 6 : 0))
                        throw new InvalidDataException("July permanent batch mismatch");
                    var batch = layers[i] = new GateBatch { layer = layer, mesh = mesh };
                    if (ranges == 0) continue;
                    batch.span = mesh.GetSubMesh(0);
                    batch.all = mesh.GetIndices(0);
                    batch.kept = new int[sizes[i]];
                    int cursor = 0;
                    for (int j = 0; j < ranges; ++j)
                    {
                        int first = reader.ReadInt32(), length = reader.ReadInt32();
                        Array.Copy(batch.all, first, batch.kept, cursor, length);
                        cursor += length;
                    }
                    if (cursor != sizes[i]) throw new InvalidDataException("July permanent indices");
                }
                if (reader.ReadInt32() != lod.original.Length || reader.ReadInt32() != 287)
                    throw new InvalidDataException("July distant batch mismatch");
                int next = 0;
                for (int i = 0; i < 287; ++i)
                {
                    int first = reader.ReadInt32(), length = reader.ReadInt32();
                    while (next < lod.plants.Length && lod.plants[next].first < first) ++next;
                    if (next == lod.plants.Length || lod.plants[next].first != first || lod.plants[next].length != length)
                        throw new InvalidDataException("July plant range");
                    lod.plants[next++].july = true;
                }
                lod.dateBatches = layers;
            }
            catch (Exception e)
            {
                // The dated coarse original remains available even if the
                // selection table is missing, corrupt or from a different build.
                Debug.LogWarning("[SchoolGrove] July selection unavailable. " + e.Message, group);
            }
        }

        internal bool SetGate(bool july)
        {
            if (dateBatches == null) return false;
            if (july == gate) return true;
            foreach (var batch in dateBatches) batch.Apply(july);
            gate = july;
            hasEye = false;
            // Existing details can survive a switch. Only the normal camera
            // selection is allowed to allocate or reclaim a near mesh.
            foreach (var p in plants)
                if (p.detail) p.detail.SetActive(!gate || p.july);
            RefreshIndices();
            return true;
        }

        void OnEnable()
        {
            // Direct Camera.Render captures can follow a teleport in the same frame.
            RenderPipelineManager.beginCameraRendering += BeforeCamera;
        }

        void OnDisable()
        {
            RenderPipelineManager.beginCameraRendering -= BeforeCamera;
            hasEye = false;
        }

        void BeforeCamera(ScriptableRenderContext context, Camera camera)
        {
            if (camera.cameraType != CameraType.Game || camera != Camera.main || !draw) return;
            Vector3 eye = transform.InverseTransformPoint(camera.transform.position);
            if (hasEye && (eye - lastEye).sqrMagnitude <= 1.44f) return;
            hasEye = true;
            lastEye = eye;
            try
            {
                Select(eye);
                Swap();
            }
            catch (Exception e)
            {
                enabled = false;
                foreach (var p in plants) Release(p);
                RefreshIndices();
                if (dateBatches == null)
                {
                    distant.UploadMeshData(true);
                    original = visible = null;
                }
                Debug.LogWarning("[SchoolGrove] Restored static vegetation. " + e.Message, this);
            }
        }

        void Select(Vector3 eye)
        {
            nearby.Clear();
            foreach (var p in plants)
            {
                p.wanted = false;
                if (gate && !p.july) continue;
                // Distance to the vertical stem segment keeps a high camera near
                // a tall tree in the same tier as a walker beside its trunk.
                Vector3 d = eye - p.root;
                d.y -= Mathf.Clamp(d.y, 0, p.height);
                float radius = p.kind == 0 ? 14f : 7f;
                p.score = d.sqrMagnitude / (radius * radius);
                if (p.score < (p.detail ? 1.25f * 1.25f : 1f)) nearby.Add(p);
            }
            nearby.Sort((a, b) => a.score == b.score ? a.line.CompareTo(b.line) : a.score.CompareTo(b.score));
            for (int i = 0; i < Math.Min(nearby.Count, Limit); ++i) nearby[i].wanted = true;
        }

        void Swap()
        {
            bool changed = false;
            BinaryReader file = null;
            int openPart = -1;
            try
            {
                // Stage incoming objects hidden. A failed read restores all original
                // far indices and discards both old and staged details in BeforeCamera.
                foreach (var p in plants)
                {
                    if (p.wanted == (p.detail != null)) continue;
                    changed = true;
                    if (!p.wanted) continue;
                    if (openPart != p.part)
                    {
                        file?.Dispose();
                        file = new BinaryReader(File.OpenRead(files[p.part]));
                        openPart = p.part;
                    }
                    ReadPlant(file, p);
                }
            }
            finally { file?.Dispose(); }
            if (!changed) return;

            foreach (var p in plants)
            {
                if (!p.wanted) Release(p);
                else if (!p.detail.activeSelf) p.detail.SetActive(true);
            }
            RefreshIndices();
        }

        void RefreshIndices()
        {
            // One immutable far stream, compacted for the date and near tier.
            int count = 0;
            foreach (var p in plants)
            {
                if (p.detail || (gate && !p.july)) continue;
                Array.Copy(original, p.first, visible, count, p.length);
                count += p.length;
            }
            ShowIndices(visible, count);
        }

        void ShowIndices(int[] indices, int count)
        {
            distant.SetIndexBufferData(indices, 0, 0, count, Updates);
            var span = range;
            span.indexCount = count;
            distant.SetSubMesh(0, span, Updates);
        }

        void ReadPlant(BinaryReader input, Plant p)
        {
            input.BaseStream.Position = p.offset;
            if (input.ReadInt32() != 2) throw new InvalidDataException("Near mesh count");
            var group = p.detail = new GameObject("School plant " + p.line) { layer = gameObject.layer };
            var owner = group.AddComponent<SchoolGroveOwner>();
            group.SetActive(false);
            group.transform.SetParent(transform, false);
            // The file already places vertices relative to the original module.
            for (int i = 0; i < 2; ++i)
            {
                int id = input.ReadInt32();
                if (id != p.kind * 2 + i) throw new InvalidDataException("Near plant material");
                var mesh = SchoolGrove.ReadMesh(input, owner, materials[id].name, p.end);
                SchoolGrove.Attach(group, mesh, materials[id], draw);
            }
            if (input.BaseStream.Position != p.end) throw new InvalidDataException("Near plant size");
        }

        static void Release(Plant p)
        {
            if (!p.detail) return;
            p.detail.SetActive(false);
            SchoolGroveOwner.Discard(p.detail);
            p.detail = null;
        }
    }
}

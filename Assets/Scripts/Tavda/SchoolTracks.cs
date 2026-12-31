using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // School40 private preview. The component owns only the extra renderer material.
    internal sealed class SchoolTracks : MonoBehaviour
    {
        const string Part = "q01_roads_seams_nw";
        const int Shoulder = 4, Paint = 5, Lane = 8, Finish = 9;
        static readonly string[] Layout = {
            "gravel_road", "paint_crossing", "paint_yellow", "paving_asphalt", "road_shoulder",
            "road_worn", "sand_road", "sidewalk_grey", "unpaved_estimate"
        };
        static readonly int[] Counts = { 153, 44, 30, 86, 582, 518, 94, 174, 87 };

        // 93323493 in the road mesh's own XZ frame. The two miters have opposite signs.
        static readonly Vector4 School = Plane(27.44f, 68.36f, 55f, -31.79f);
        static readonly Vector4 Turn = Plane(55f, -31.79f, 52.73f, -45.6f);
        static readonly Vector4 Slope = Plane(52.73f, -45.6f, 83.25f, -148.37f);

        static Vector4 Plane(float x, float z, float endX, float endZ)
        {
            Vector2 n = new Vector2(z - endZ, endX - x).normalized;
            return new Vector4(n.x, n.y, -(x * n.x + z * n.y), 0f);
        }

        static float Offset(Vector4 plane, Vector3 p) => plane.x * p.x + plane.y * p.z + plane.z;

        static bool Inside(Vector3 p, float low, float high)
        {
            // Keep the far approach and every triangle touching the cell boundary unchanged.
            if (p.z <= -147f || p.z >= 67f) return false;
            float d = Mathf.Abs(Mathf.Max(Offset(School, p), Mathf.Min(Offset(Turn, p), Offset(Slope, p))));
            return d >= low - .001f && d <= high + .001f;
        }

        static List<int> Split(Mesh mesh, Vector3[] v, int slot, float low, float high, List<int> selected)
        {
            int[] ids = mesh.GetTriangles(slot);
            var rest = new List<int>(ids.Length);
            for (int i = 0; i < ids.Length; i += 3)
            {
                int a = ids[i], b = ids[i + 1], c = ids[i + 2];
                bool take = Inside(v[a], low, high) && Inside(v[b], low, high) && Inside(v[c], low, high);
                var output = take ? selected : rest;
                if (output == null) continue; // Suppress only the original raised wheel decals.
                output.Add(a);
                output.Add(b);
                output.Add(c);
            }
            return rest;
        }

        Material finish;
        Action bind;

        // The district is assembled inactive. A cancelled load must not leave a native
        // material behind on a component that never receives OnDestroy.
        void OnEnable()
        {
            bind?.Invoke();
            bind = null;
        }

        void OnDestroy()
        {
            if (!finish) return;
            if (Application.isPlaying) Destroy(finish);
            else DestroyImmediate(finish);
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != Part || part.GetComponent<SchoolTracks>() || keys == null ||
                keys.Length != Finish || owned == null) return;

            var filter = part.GetComponent<MeshFilter>();
            var renderer = part.GetComponent<MeshRenderer>();
            if (!filter || !renderer) return;
            var source = filter.sharedMesh;
            var mats = renderer.sharedMaterials;
            if (!source || !source.isReadable || source.vertexCount != 3438 ||
                source.subMeshCount != Finish || mats.Length != Finish || !owned.Contains(source)) return;
            for (int i = 0; i < Finish; i++)
                if (keys[i] != Layout[i] || source.GetIndexCount(i) != 3 * Counts[i]) return;

            var v = source.vertices;
            var selected = new List<int>(450);
            var lane = Split(source, v, Lane, 0f, 2.25f, selected);
            var shoulder = Split(source, v, Shoulder, 2.25f, 2.90f, selected);
            var paint = Split(source, v, Paint, .69f, 1.15f, null);
            if (lane.Count != 31 * 3 || shoulder.Count != 488 * 3 || paint.Count != 427 * 3 ||
                selected.Count != 150 * 3) return;

            // Reuse the district's continuous grade and edge fields. All scans belong to the loader.
            Material ground = mats[Lane];
            var shader = Resources.Load<Shader>("SchoolTracks");
            if (!ground || !ground.HasProperty("_Grade") || !ground.HasProperty("_Coverage") ||
                !ground.HasProperty("_GradeUV") || !ground.HasProperty("_CoverageUV") ||
                !ground.GetTexture("_Grade") || !ground.GetTexture("_Coverage") ||
                !shader || !shader.isSupported)
            {
                Debug.LogWarning("[School40] SchoolTracks missing shader or ground fields", part);
                return;
            }
            var dirt = TavdaTextureLoader.LoadTexture("stony_dirt_path_diff_1k.jpg");
            var dirtN = TavdaTextureLoader.LoadTexture("stony_dirt_path_nor_gl_1k.jpg", true);
            var dirtArm = TavdaTextureLoader.LoadTexture("stony_dirt_path_arm_1k.jpg", true);
            var grit = TavdaTextureLoader.LoadTexture("sandy_gravel_diff_1k.jpg");
            var gritN = TavdaTextureLoader.LoadTexture("sandy_gravel_nor_gl_1k.jpg", true);
            var gritArm = TavdaTextureLoader.LoadTexture("sandy_gravel_arm_1k.jpg", true);
            if (!dirt || !dirtN || !dirtArm || !grit || !gritN || !gritArm)
            {
                Debug.LogWarning("[School40] SchoolTracks missing a ground scan", part);
                return;
            }

            // No writes to the source mesh, collider, loader arrays or shared district materials.
            Mesh render = Instantiate(source);
            owned.Add(render);
            render.name = Part + " School40";
            render.subMeshCount = Finish + 1;
            render.SetTriangles(lane, Lane, false);
            render.SetTriangles(shoulder, Shoulder, false);
            render.SetTriangles(paint, Paint, false);
            render.SetTriangles(selected, Finish, false);
            Array.Resize(ref mats, Finish + 1);
            mats[Finish] = ground;
            filter.sharedMesh = render;
            renderer.sharedMaterials = mats;

            var owner = part.AddComponent<SchoolTracks>();
            owner.bind = () =>
            {
                var mat = owner.finish = new Material(shader) { name = "School40 93323493" };
                mat.SetTexture("_Grade", ground.GetTexture("_Grade"));
                mat.SetTexture("_Coverage", ground.GetTexture("_Coverage"));
                mat.SetVector("_GradeUV", ground.GetVector("_GradeUV"));
                mat.SetVector("_CoverageUV", ground.GetVector("_CoverageUV"));
                mat.SetVector("_School", School);
                mat.SetVector("_Turn", Turn);
                mat.SetVector("_Slope", Slope);
                mat.SetTexture("_Dirt", dirt);
                mat.SetTexture("_DirtN", dirtN);
                mat.SetTexture("_DirtArm", dirtArm);
                mat.SetTexture("_Grit", grit);
                mat.SetTexture("_GritN", gritN);
                mat.SetTexture("_GritArm", gritArm);
                var current = renderer.sharedMaterials;
                current[Finish] = mat;
                renderer.sharedMaterials = current;
            };
            if (owner.isActiveAndEnabled) owner.OnEnable();
        }
    }
}

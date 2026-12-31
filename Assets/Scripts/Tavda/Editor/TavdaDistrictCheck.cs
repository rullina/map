#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Row = System.Collections.Generic.Dictionary<string, object>;

namespace Tavda3D
{
    public static class TavdaDistrictCheck
    {
        [MenuItem("Tavda 3D/District - Check joins and both loading modes")]
        public static void Run()
        {
            foreach (var step in Stages()) { }
        }

        // The batch runner can let Unity release deferred objects between rebuilds.
        internal static System.Collections.Generic.IEnumerable<int> Stages()
        {
            if (!Application.isPlaying) throw new InvalidOperationException("Enter Play Mode first.");
            var root = UnityEngine.Object.FindFirstObjectByType<TavdaWorldBootstrap>();
            var cam = Camera.main.GetComponent<TavdaFreeCameraController>();
            var district = (Row)TavdaMiniJson.Deserialize(File.ReadAllText(
                Path.Combine(Application.streamingAssetsPath,"quarters","district.json")));
            var cells = (List<object>)district["cells"];
            var exits = (List<object>)district["exits"];
            if (exits.Count == 0) throw new Exception("Missing exit test data");
            bool original = root.loadDistrict, wasDetailed = root.Detailed;
            bool previousStudy=root.Studies.Enabled;
            int previousFrame=root.Studies.Current;
            var probe = new GameObject("Temporary seam probe");
            try
            {
                root.loadDistrict = false;
                root.Rebuild();
                if (root.ActiveGroup.childCount != 1 || cam.PlaceOnGround(new Vector3(-900,0,-120)))
                    throw new Exception("School mode leaked district geometry");
                yield return 0;
                root.loadDistrict = true;
                foreach (var pass in TavdaQ01Check.Stages()) yield return pass;
                if (root.ActiveGroup.childCount != cells.Count) throw new Exception("Cell count");
                root.SetStudy(true,0);
                TavdaKirova.Check(root,cam);
                TavdaEast.Check(root);
                if (root.Neighborhoods.Count!=2) throw new Exception("Missing property overlays");
                foreach (var block in root.Neighborhoods) block.Check();
                int modules = 0;
                foreach (string id in cells)
                {
                    var tile = root.ActiveGroup.Find(id);
                    if (!tile || tile.childCount == 0) throw new Exception("Missing " + id);
                    foreach (var child in tile.GetComponentsInChildren<MeshRenderer>(true))
                    {
                        modules++;
                        foreach (var mat in child.sharedMaterials)
                            if (!mat || !mat.shader || !mat.shader.isSupported || ShaderUtil.ShaderHasError(mat.shader))
                                throw new Exception("Invalid shader on " + child.name);
                    }
                }
                foreach (var pose in cam.teleportPoints) cam.MoveTo(pose);
                var controller = probe.AddComponent<CharacterController>();
                controller.height = 1.8f;
                controller.radius = .32f;
                controller.center = Vector3.up * .9f;
                controller.skinWidth = .03f;
                controller.stepOffset = .25f;
                controller.slopeLimit = 45;
                controller.minMoveDistance = 0;
                int failures=0, steps=0;
                float maxMiss=0;
                foreach (List<object> row in exits)
                {
                    var center = new Vector3(Convert.ToSingle(row[3]),0,Convert.ToSingle(row[4]));
                    float angle = Convert.ToSingle(row[5])*Mathf.Deg2Rad;
                    foreach (int sign in new [] {1,-1})
                    {
                        var dir = sign * new Vector3(Mathf.Sin(angle),0,-Mathf.Cos(angle));
                        var start = center - 6*dir;
                        if (!cam.PlaceOnGround(start)) throw new Exception("No ground at " + start);
                        controller.enabled = false;
                        probe.transform.position = cam.transform.position - Vector3.up * 1.6f;
                        controller.enabled = true;
                        Physics.SyncTransforms();
                        controller.Move(Vector3.down * .25f);
                        int lost = 0;
                        for (int i=1; i<=240; i++)
                        {
                            Vector3 target = start + dir*(i*.05f);
                            if (!cam.PlaceOnGround(target)) throw new Exception("Ground gap at " + target);
                            controller.Move(dir*.05f - Vector3.up*.04f);
                            if (!controller.isGrounded || Mathf.Abs(cam.transform.position.y-1.72f-probe.transform.position.y) > .12f)
                                lost++;
                            steps++;
                        }
                        float miss = Vector3.ProjectOnPlane(probe.transform.position-center-6*dir,Vector3.up).magnitude;
                        maxMiss = Mathf.Max(maxMiss,miss);
                        if (lost > 0 || miss > .1f)
                        {
                            failures++;
                            Debug.LogError($"[District] {row[0]}/{row[1]} way {row[2]} dir {sign}, lost {lost}, miss {miss:F3} m at {probe.transform.position}");
                        }
                    }
                }
                Debug.Log($"[District] {cells.Count} cells, {modules} mesh renderers including hidden variants, {cam.teleportPoints.Count} views, {exits.Count*2} legs, {steps} steps, worst XZ miss {maxMiss:F4} m, {failures} failures");
                if (failures != 0) throw new Exception("District traversal failed");
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(probe);
                if (root.loadDistrict != original) { root.loadDistrict = original; root.Rebuild(); }
                root.SetStudy(previousStudy,previousFrame);
                root.ShowKirova(wasDetailed);
                cam.MoveTo(cam.teleportPoints[0]);
            }
        }
    }
}
#endif

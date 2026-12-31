#if UNITY_EDITOR
using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Tavda3D
{
    // Play Mode only. Temporary meshes are never serialized into the scene.
    public static class TavdaQ01Check
    {
        [MenuItem("Tavda 3D/Q01 - Rebuild twice and check")]
        public static void Run()
        {
            foreach (var step in Stages()) { }
        }

        // The batch runner can let Unity release deferred objects between rebuilds.
        internal static System.Collections.Generic.IEnumerable<int> Stages()
        {
            var root = UnityEngine.Object.FindFirstObjectByType<TavdaWorldBootstrap>();
            if (!Application.isPlaying) throw new InvalidOperationException("Press Play before checking Q01.");
            if (root == null) throw new InvalidOperationException("Open Assets/Scenes/TavdaMain.unity");
            if (GraphicsSettings.currentRenderPipeline is not UniversalRenderPipelineAsset urp ||
                urp.scriptableRenderer == null) throw new InvalidOperationException("URP renderer unavailable");
            var rendererData = AssetDatabase.LoadAssetAtPath<UniversalRendererData>("Assets/Settings/TavdaURPRenderer.asset");
            if (!rendererData || !rendererData.rendererFeatures.Exists(feature => feature is TavdaMapView && feature.isActive))
                throw new InvalidOperationException("Tavda Map View is missing or inactive on the Q01 renderer.");
            for (int pass = 1; pass <= 2; pass++)
            {
                root.Rebuild();
                var q=root.ActiveTile;
                if (!q || q.childCount!=12) throw new Exception("Incomplete Q01");
                var gameCamera=Camera.main;
                var cam=gameCamera.GetComponent<TavdaFreeCameraController>();
                foreach(int index in new int[]{4,5,0})
                {
                    var pose=cam.teleportPoints[index];
                    cam.MoveTo(pose);
                    if(pose.VerticalFieldOfView>0 && !Mathf.Approximately(gameCamera.fieldOfView,pose.VerticalFieldOfView))
                        throw new Exception("Incorrect field of view for "+pose.Name);
                    if(q.Find("q01_g1_school1").gameObject.activeSelf!=(pose.StudyFloor==0) ||
                       q.Find("q01_floor_1").gameObject.activeSelf!=(pose.StudyFloor==1) ||
                       q.Find("q01_floor_2").gameObject.activeSelf!=(pose.StudyFloor==2))
                        throw new Exception("Conflicting floor visibility");
                }
                int terrainViews=0;
                foreach (var pose in cam.teleportPoints.GetRange(0,14))
                {
                    if (!pose.FollowGround) continue;
                    cam.MoveTo(pose);
                    var start = cam.transform.position;
                    var ahead = Vector3.ProjectOnPlane(cam.transform.forward, Vector3.up).normalized;
                    if (!cam.FollowingGround || !cam.PlaceOnGround(start + 50 * ahead)
                        || Mathf.Abs(start.y - cam.transform.position.y) < .1f)
                        throw new Exception("No visible relief on " + pose.Name);
                    if (cam.PlaceOnGround(Vector3.zero)) throw new Exception("Follow mode left Q01");
                    terrainViews++;
                }
                cam.MoveTo(cam.teleportPoints[0]);
                if (terrainViews != 3 || cam.FollowingGround) throw new Exception("Terrain preset regression");
                int active=0;
                foreach (Transform child in root.transform) if(child.gameObject.activeSelf) active++;
                if(active!=1) throw new Exception("Expected one active group");
                int faces = 0;
                foreach (Transform t in q)
                {
                    var mesh = t.GetComponent<MeshFilter>().sharedMesh;
                    var collision = t.GetComponent<MeshCollider>();
                    bool roadLayer=t.name=="q01_roads_seams_nw";
                    if (!t.gameObject.isStatic || (roadLayer ? collision!=null : collision==null || collision.sharedMesh==null))
                        throw new Exception("Missing static collision " + t.name);
                    foreach (var mat in t.GetComponent<MeshRenderer>().sharedMaterials)
                        if (!mat || !mat.shader || !mat.shader.isSupported || ShaderUtil.ShaderHasError(mat.shader))
                            throw new Exception("Invalid material on " + t.name);
                    faces += mesh.triangles.Length/3;
                }
                Physics.SyncTransforms();
                var ground=q.Find("q01_ground").GetComponent<MeshCollider>();
                int checks=0;
                foreach (string part in new[]{"q01_roads_seams_nw","q01_ground","q01_g1_school1"})
                {
                    var t=q.Find(part);
                    var mesh=t.GetComponent<MeshFilter>().sharedMesh;
                    var mats=t.GetComponent<MeshRenderer>().sharedMaterials;
                    var points=mesh.vertices;
                    for (int j=0;j<mats.Length;j++)
                    {
                        string key=mats[j].name.Substring(4);
                        if(part=="q01_g1_school1" && !key.StartsWith("stadium_")) continue;
                        if(key.StartsWith("paint_") || key=="road_worn") continue;
                        var ids=mesh.GetTriangles(j);
                        for(int i=0;i<ids.Length;i+=3)
                        {
                            var p=t.TransformPoint((points[ids[i]]+points[ids[i+1]]+points[ids[i+2]])/3f);
                            if (!ground.Raycast(new Ray(p+Vector3.up*5,Vector3.down),out var hit,10) ||
                                Mathf.Abs(hit.point.y-p.y)>.003f)
                                throw new Exception("Surface mismatch at "+p);
                            checks++;
                        }
                    }
                }
                if(checks<500) throw new Exception("Too few terrain checks");
                Debug.Log($"[Q01] Pass {pass}/2: {faces} triangles, {checks} matched collider heights.");
                yield return pass;
            }
        }
    }
}
#endif

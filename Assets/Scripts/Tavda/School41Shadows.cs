using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Tavda3D
{
    // One camera, one render. Preserve the 350 m horizon, light clock and date hierarchy.
    [DisallowMultipleComponent]
    internal sealed class School41Shadows : MonoBehaviour
    {
        static readonly int SingleSky = Shader.PropertyToID("_School41SingleSky");
        static readonly Vector3 Splits = new Vector3(.04f, .135f, .365f);
        Camera city;
        TavdaFreeCameraController flight;
        Light sun;
        UniversalRenderPipelineAsset active;
        Vector3 priorSplits;
        int priorAtlas;
        float priorSky, priorStrength;
        bool keepBaked, noSunShadows, audit;

        internal static void Install(Camera camera, Light source)
        {
            if (!SchoolLook.Active || !camera || !source || source.type != LightType.Directional ||
                !camera.TryGetComponent<TavdaFreeCameraController>(out var controller) ||
                !SystemInfo.supportsShadows || SystemInfo.maxTextureSize < 4096) return;

            string[] args = Environment.GetCommandLineArgs();
            if (Array.IndexOf(args, "-school41ShadowBaseline") >= 0) return;
            if (!camera.TryGetComponent<School41Shadows>(out var pass))
                pass = camera.gameObject.AddComponent<School41Shadows>();
            pass.city = camera;
            pass.flight = controller;
            pass.sun = source;
            pass.keepBaked = Array.IndexOf(args, "-school41KeepBakedAO") >= 0;
            pass.noSunShadows = Array.IndexOf(args, "-school41NoSunShadows") >= 0;
            pass.audit = Array.IndexOf(args, "-school41ShadowAudit") >= 0;
        }

        void OnEnable()
        {
            RenderPipelineManager.beginCameraRendering += Begin;
            RenderPipelineManager.endCameraRendering += End;
        }

        void OnDisable()
        {
            RenderPipelineManager.beginCameraRendering -= Begin;
            RenderPipelineManager.endCameraRendering -= End;
            Restore();
        }

        void Begin(ScriptableRenderContext context, Camera camera)
        {
            Restore();
            if (!city || city != camera || camera.cameraType != CameraType.Game || camera.orthographic ||
                !flight || flight.SchoolFloor || !flight.DistrictLoaded ||
                !flight.Source || !flight.Source.isActiveAndEnabled || flight.Source.Studies?.Enabled != true ||
                !sun || !sun.isActiveAndEnabled || sun.shadows == LightShadows.None || sun.intensity <= 0 ||
                !InSector(city.transform.position)) return;
            if (camera.TryGetComponent<UniversalAdditionalCameraData>(out var data) &&
                (!data.renderShadows || data.renderType != CameraRenderType.Base)) return;

            var profile = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (!profile || !profile.supportsMainLightShadows || profile.shadowCascadeCount != 4 ||
                profile.mainLightRenderingMode != LightRenderingMode.PerPixel || profile.shadowDistance <= 0) return;

            priorSplits = profile.cascade4Split;
            priorAtlas = profile.mainLightShadowmapResolution;
            priorSky = Shader.GetGlobalFloat(SingleSky);
            priorStrength = sun.shadowStrength;
            active = profile;
            profile.mainLightShadowmapResolution = Mathf.Max(priorAtlas, 4096);
            profile.cascade4Split = Vector3.Min(priorSplits, Splits);
            Shader.SetGlobalFloat(SingleSky, keepBaked ? 0f : 1f);
            // Deliberate A/B control. Normal playback never edits the light.
            if (noSunShadows) sun.shadowStrength = 0f;
        }

        void End(ScriptableRenderContext context, Camera camera)
        {
            if (!ReferenceEquals(active, null) && camera == city) Restore();
        }

        void Restore()
        {
            if (ReferenceEquals(active, null)) return;
            var profile = active;
            active = null;
            Shader.SetGlobalFloat(SingleSky, priorSky);
            if (noSunShadows && sun) sun.shadowStrength = priorStrength;
            if (!profile) return;
            int requested = profile.mainLightShadowmapResolution;
            profile.cascade4Split = priorSplits;
            profile.mainLightShadowmapResolution = priorAtlas;
            if (!audit) return;
            audit = false;
            Debug.Log($"[School41Shadows] Atlas request {requested}, restored {profile.mainLightShadowmapResolution}, " +
                $"splits={profile.cascade4Split}, singleSky={!keepBaked}, shadowControl={noSunShadows}, restoredSky={Shader.GetGlobalFloat(SingleSky)}");
        }

        // U26 includes the boundary. Do not test flight.enabled, corridor recording disables controls.
        internal static bool InSector(Vector3 p)
        {
            if (p.y < 12f || p.y > 55f) return false;
            // At |X| near 1969 m one float step is 0.122 mm. lenina-8 lies on this rounding boundary.
            const float edge = .00013f;
            bool inside = false;
            float[] ring = School41ShadowArea.Ring;
            for (int j = 2; j < ring.Length; j += 2)
            {
                float az = ring[j - 1], bz = ring[j + 1];
                if ((az < p.z-edge && bz < p.z-edge) || (az > p.z+edge && bz > p.z+edge)) continue;
                float ax = ring[j - 2], bx = ring[j];
                float dx = bx - ax, dz = bz - az;
                float cross = dx * (p.z - az) - dz * (p.x - ax);
                if (cross*cross <= edge*edge*(dx*dx+dz*dz) &&
                    p.x >= Mathf.Min(ax,bx)-edge && p.x <= Mathf.Max(ax,bx)+edge) return true;
                if ((az > p.z) != (bz > p.z) && (cross > 0f) == (bz > az)) inside = !inside;
            }
            return inside;
        }
    }
}

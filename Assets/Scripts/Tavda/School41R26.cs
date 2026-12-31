using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.RenderGraphModule.Util;
using UnityEngine.Rendering.Universal;

namespace Tavda3D
{
    // One private material on the existing district camera. No Volume or lighting writes.
    [DisallowMultipleComponent]
    internal sealed class School41R26 : MonoBehaviour
    {
        static readonly int MixId = Shader.PropertyToID("_School41StreetMix");
        static bool requested;
        TavdaFreeCameraController flight;
        Material street;
        bool walkReplay;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Install()
        {
            var args = Environment.GetCommandLineArgs();
            requested = Array.IndexOf(args, "-school41R26") >= 0 &&
                        Array.IndexOf(args, "-noSchool41R26") < 0 && SchoolLook.Active;
            if (!requested) return;

            var city = Camera.main;
            if (!city || !city.TryGetComponent<TavdaFreeCameraController>(out var controller) ||
                city.TryGetComponent<School41R26>(out _)) return;

            var shader = Resources.Load<Shader>("School41R26");
            if (!shader || !shader.isSupported)
            {
                Debug.LogWarning("[School41 R26] Street shader unavailable. Keeping the map blit.");
                return;
            }
            var grade = city.gameObject.AddComponent<School41R26>();
            grade.flight = controller;
            grade.walkReplay = Array.IndexOf(args, "-school40Walk") >= 0;
            grade.street = CoreUtils.CreateEngineMaterial(shader);
        }

        void OnDestroy()
        {
            CoreUtils.Destroy(street);
            street = null;
        }

        // gate-west eye XZ, metres. Fade before the overview and the edge of the school area.
        static float Weight(Vector3 eye)
        {
            float dx = eye.x + 1229.36f, dz = eye.z + 312.65f;
            float distance = Mathf.Sqrt(dx * dx + dz * dz);
            float horizontal = Mathf.InverseLerp(96f, 52f, distance);
            float vertical = Mathf.Min(Mathf.InverseLerp(34f, 36f, eye.y),
                                       Mathf.InverseLerp(42f, 39f, eye.y));
            return Mathf.SmoothStep(0f, 1f, horizontal) * Mathf.SmoothStep(0f, 1f, vertical);
        }

        bool Exterior()
        {
            if (!flight || !flight.DistrictLoaded || flight.SchoolFloor || flight.VisitMenu) return false;
            // SchoolRoute.Corridor drives a separate TavdaWalk with normal input disabled.
            if (!flight.enabled && !(walkReplay && SchoolCameraReview.Clean)) return false;
            var world = flight.Source;
            if (!world || !world.isActiveAndEnabled || !world.loadDistrict ||
                world.Daylight == null || world.Daylight.Active) return false;
            var study = world.Studies;
            if (study == null || !study.Enabled || study.Current != 0 || study.ActiveParcel >= 0) return false;
            return world.TryGetComponent<TavdaInteriors>(out var rooms) &&
                   rooms.Current < 0 && !rooms.MenuOpen && !rooms.RoomCamera;
        }

        // Called at the original map blit. False leaves the entire stock path in charge.
        internal static bool TryBlit(RenderGraph graph, ContextContainer frameData,
                                    TextureHandle source, TextureHandle destination)
        {
            if (!requested) return false;
            var data = frameData.Get<UniversalCameraData>();
            var cam = data.camera;
            if (!cam || data.cameraType != CameraType.Game || data.renderType != CameraRenderType.Base ||
                !data.resolveFinalTarget || data.targetTexture || cam.orthographic ||
                !data.isHdrEnabled || data.isHDROutputActive || data.postProcessEnabled ||
                QualitySettings.activeColorSpace != ColorSpace.Linear ||
                !cam.TryGetComponent<School41R26>(out var grade) || !grade.isActiveAndEnabled ||
                !grade.street || !cam.isActiveAndEnabled || cam != Camera.main) return false;

            float mix = Weight(cam.transform.position);
            if (!(mix > 0f) || !grade.Exterior()) return false;

            grade.street.SetFloat(MixId, mix);
            // Same one X reflection and point sampling as TavdaMapView. No extra target or pass.
            var blit = new RenderGraphUtils.BlitMaterialParameters(
                source, destination, new Vector2(-1, 1), Vector2.right, grade.street, 0) { sourceMip = 0 };
            graph.AddBlitPass(blit, passName: "Tavda map view + School41 R26");
            return true;
        }
    }
}

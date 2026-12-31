using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.RenderGraphModule.Util;
using UnityEngine.Rendering.Universal;

namespace Tavda3D
{
    public sealed class TavdaMapView : ScriptableRendererFeature
    {
        private MapViewPass pass;

#if UNITY_STANDALONE_WIN && !UNITY_EDITOR
        // Allow a paired measurement in one build. Preserve the map orientation pass.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void ConfigureContactShadows()
        {
            bool disabled = System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-noTavdaSSAO") >= 0;
            var pipeline = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (!pipeline || pipeline.rendererDataList.Length == 0 || !pipeline.rendererDataList[0] ||
                !pipeline.rendererDataList[0].TryGetRendererFeature<ScreenSpaceAmbientOcclusion>(out var ao))
            {
                Debug.LogWarning("[Tavda] Contact shadows unavailable");
                return;
            }
            if (disabled) ao.SetActive(false);
            Debug.Log($"[Tavda] Contact shadows active={ao.isActive}");
        }
#endif

        public override void Create()
        {
            pass = new MapViewPass
            {
                renderPassEvent = RenderPassEvent.AfterRenderingPostProcessing,
                requiresIntermediateTexture = true
            };
        }

        public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData renderingData)
        {
            var camera = renderingData.cameraData;
            if (camera.cameraType == CameraType.Game && camera.camera.TryGetComponent<TavdaFreeCameraController>(out _))
                renderer.EnqueuePass(pass);
        }

        private sealed class MapViewPass : ScriptableRenderPass
        {
            public override void RecordRenderGraph(RenderGraph renderGraph, ContextContainer frameData)
            {
                var resources = frameData.Get<UniversalResourceData>();
                if (resources.isActiveTargetBackBuffer) return;

                var source = resources.activeColorTexture;
                var descriptor = renderGraph.GetTextureDesc(source);
                descriptor.name = "Tavda map view";
                descriptor.clearBuffer = false;
                descriptor.msaaSamples = MSAASamples.None;
                descriptor.bindTextureMS = false;
                var destination = renderGraph.CreateTexture(descriptor);

                // With +X east and -Z north, Unity's north-facing camera has west on its right.
                if (!School41R26.TryBlit(renderGraph, frameData, source, destination))
                    renderGraph.AddBlitPass(source, destination, new Vector2(-1, 1), Vector2.right,
                        filterMode: RenderGraphUtils.BlitFilterMode.ClampNearest, passName: descriptor.name);
                resources.cameraColor = destination;
            }
        }
    }
}

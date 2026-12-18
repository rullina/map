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
                renderGraph.AddBlitPass(source, destination, new Vector2(-1, 1), Vector2.right,
                    filterMode: RenderGraphUtils.BlitFilterMode.ClampNearest, passName: descriptor.name);
                resources.cameraColor = destination;
            }
        }
    }
}

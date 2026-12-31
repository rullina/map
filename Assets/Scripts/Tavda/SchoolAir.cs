using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Air perspective is an art treatment of the walk, not a measured visibility range.
    // Keep the global setting scoped to the city's camera, even during interior visits.
    internal sealed class SchoolAir : MonoBehaviour
    {
        static readonly Vector2[] Line = {
            new(-1231,-313), new(-1189,-301), new(-1166,-402), new(-1099,-627),
            new(-938,-578), new(-793,-537), new(-782,-552), new(-729,-743), new(-635,-718)
        };
        Camera city;
        float original;
        bool changed;
        void OnEnable()
        {
            city=GetComponent<Camera>();
            RenderPipelineManager.beginCameraRendering+=Begin;
            RenderPipelineManager.endCameraRendering+=End;
        }
        void OnDisable()
        {
            RenderPipelineManager.beginCameraRendering-=Begin;
            RenderPipelineManager.endCameraRendering-=End;
            Restore();
        }
        void Restore()
        {
            if (!changed) return;
            RenderSettings.fogDensity=original;
            changed=false;
        }
        void Begin(ScriptableRenderContext context, Camera cam)
        {
            if (!city || city!=cam) return;
            Restore();
            if (!RenderSettings.fog || RenderSettings.fogMode!=FogMode.ExponentialSquared) return;
            var eye=city.transform.position;
            if (eye.y>79 || eye.y<12) return;
            var pos=new Vector2(eye.x,eye.z);
            float nearest=1e9f;
            for (int i=1; i<Line.Length; i++)
            {
                var delta=Line[i]-Line[i-1];
                var d=pos-Line[i-1];
                nearest=Mathf.Min(nearest,(d-delta*Mathf.Clamp01(Vector2.Dot(d,delta)/delta.sqrMagnitude)).sqrMagnitude);
            }
            float mix=Mathf.InverseLerp(152,66,Mathf.Sqrt(nearest))*Mathf.InverseLerp(79,44,eye.y);
            if (mix<=0) return;
            original=RenderSettings.fogDensity;
            RenderSettings.fogDensity=Mathf.Lerp(original,Mathf.Max(original,.00171f),mix);
            changed=true;
        }
        void End(ScriptableRenderContext context, Camera cam)
        {
            if (cam==city) Restore();
        }
    }
}

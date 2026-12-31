Shader "Hidden/Tavda3D/School41R26"
{
    Properties
    {
        [HideInInspector] _School41StreetMix ("Street mix", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Name "Street"
            Cull Off ZWrite Off ZTest Always Blend Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment StreetFragment
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float _School41StreetMix;
            CBUFFER_END

            float3 StreetLight(float3 c)
            {
                float y = dot(c, float3(0.2126, 0.7152, 0.0722));
                float peak = max(max(c.r, c.g), c.b);
                float chroma = (peak - min(min(c.r, c.g), c.b)) / max(peak, 0.0001);
                // Cool reflected fill on muted surfaces, leaving saturated paint and plants alone.
                float fill = (1.0 - smoothstep(0.16, 0.55, chroma)) * (1.0 - smoothstep(0.40, 0.65, y));
                float body = smoothstep(0.08, 0.42, y) * (1.0 - smoothstep(0.42, 0.68, y));
                // Bright blue is a proxy, independent of camera pitch. No depth or horizon seam.
                float blue = smoothstep(0.035, 0.18, c.b - max(c.r, c.g)) * smoothstep(0.09, 0.21, y);
                c *= 1.0 + fill * float3(-0.012, 0.002, 0.080)
                         + 0.080 * body * (1.0 - blue) - blue * float3(0.135, 0.100, 0.055);

                // C1 shoulder in linear light. Scale all channels together, including HDR glints.
                peak = max(max(c.r, c.g), c.b);
                float tail = max(peak - 0.68, 0.0);
                float rolled = min(peak, 0.68) + 0.32 * tail / (0.32 + tail);
                return c * (rolled / max(peak, 1e-7));
            }

            float4 StreetFragment(Varyings input) : SV_Target
            {
                float4 pixel = FragBlit(input, sampler_PointClamp);
                pixel.rgb = lerp(pixel.rgb, StreetLight(max(pixel.rgb, 0.0)), _School41StreetMix);
                return pixel;
            }
            ENDHLSL
        }
    }
    Fallback Off
}

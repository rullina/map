Shader "Tavda3D/URP/SchoolFenceWire"
{
    Properties
    {
        [MainColor] _BaseColor ("Oxidised wire", Color) = (0.33333, 0.25490, 0.21961, 1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent" }
        Pass
        {
            Name "Woven steel"
            Tags { "LightMode"="UniversalForwardOnly" }
            Cull Off
            ZWrite Off
            ZTest LEqual
            Blend One OneMinusSrcAlpha

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex WireVertex
            #pragma fragment WireFragment
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #define _SURFACE_TYPE_TRANSPARENT 1
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
            CBUFFER_END

            struct Attributes
            {
                float3 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float4 panel : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                float4 panel : TEXCOORD2;
                half fog : TEXCOORD3;
            };

            Varyings WireVertex(Attributes i)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(i.positionOS);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                o.panel = i.panel;
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            // Integral of a periodic pulse train. Keep the integration interval
            // close to zero so fine, resolved wires survive cancellation.
            float2 Integrated(float2 x, float2 duty)
            {
                return floor(x) * duty + min(frac(x), duty);
            }

            float2 Strips(float2 phase, float2 footprint, float2 duty)
            {
                float2 w = clamp(footprint, 0.0001, 2.0);
                float2 p = frac(phase + 0.5) - 0.5 + 0.5 * duty;
                float2 a = (Integrated(p + 0.5*w, duty) - Integrated(p - 0.5*w, duty)) / w;
                return lerp(saturate(a), duty, smoothstep(0.52, 1.02, w));
            }

            half4 WireFragment(Varyings i) : SV_Target
            {
                // Panel-relative metres. Let the middle relax by 5 mm while its edges stay fixed.
                float2 uv = i.panel.xy;
                float2 tension = saturate(1.0 - i.panel.zw * i.panel.zw);
                uv.y += 0.005 * tension.x * tension.y;
                const float2 invPitch = float2(1.0/0.064, 1.0/0.076);
                float2 phase = uv.x * invPitch.x + float2(1,-1) * uv.y * invPitch.y;
                float2 footprint = fwidth(phase);

                float3 view = GetWorldSpaceNormalizeViewDir(i.positionWS);
                float3 sheet = normalize(i.normalWS);
                float3 along = normalize(cross(float3(0,1,0), sheet));
                float vz = dot(view, sheet);
                float side = vz < 0 ? -1.0 : 1.0;
                float3 n = sheet * side;

                // A round wire retains its diameter in projection. Limit the correction
                // very near grazing, where this single sheet cannot resolve wire depth.
                float2 crossView = dot(view, along) * invPitch.x + float2(1,-1) * view.y * invPitch.y;
                float2 slope = crossView / max(abs(vz), 0.15);
                float frequency = length(invPitch);
                float2 duty = 0.0025 * min(sqrt(frequency*frequency + slope*slope), 2.4*frequency);
                float2 coverage = Strips(phase, footprint, duty);
                float alpha = coverage.x + coverage.y - coverage.x * coverage.y;

                // Alternate the upper strand at successive crossings. Fade the relief
                // independently of coverage as the projected cell approaches a pixel.
                float detail = 1 - smoothstep(0.20, 0.68, max(footprint.x, footprint.y));
                float2 wave = cos(PI * phase);
                float twist = side * wave.x * wave.y * detail;
                float2 relief = float2(1,-1) * (0.22 * twist);
                float weave = dot(coverage, relief) + 0.09 * abs(twist) * coverage.x * coverage.y;
                float edge = 0.78 + 0.22 * smoothstep(0.0, 0.09, min(tension.x, tension.y));

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 sky = max(SampleSH(n), half3(0.105,0.121,0.15));
                half direct = (0.24h + 0.48h * saturate(dot(n, sun.direction))) * sun.shadowAttenuation;
                half3 daylight = sky + direct * sun.color;
                half3 color = _BaseColor.rgb * daylight * edge;
                half3 ink = color * (half)(1.0 + weave / max(alpha, 0.00001));
                return half4(MixFog(ink, i.fog) * alpha, alpha);
            }
            ENDHLSL
        }
    }
    FallBack Off
}

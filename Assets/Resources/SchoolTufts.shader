Shader "Tavda3D/URP/SchoolTufts"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull Off
        ZWrite On

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        struct InputVertex
        {
            float3 positionOS : POSITION;
            half3 normalOS : NORMAL;
            half4 tint : COLOR;
        };
        half4 Depth() : SV_Target { return 0; }
        ENDHLSL

        Pass
        {
            Name "Tufts"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Project
            #pragma fragment Shade
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog

            struct SurfacePoint
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                half4 tint : TEXCOORD2;
                half fog : TEXCOORD3;
            };

            SurfacePoint Project(InputVertex v)
            {
                SurfacePoint o;
                o.positionWS = TransformObjectToWorld(v.positionOS);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.tint = v.tint;
                #if !defined(UNITY_COLORSPACE_GAMMA)
                    o.tint.rgb = SRGBToLinear(o.tint.rgb);
                #endif
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 Shade(SurfacePoint i) : SV_Target
            {
                // Growth normals share sky light across both faces. Thin leaves
                // transmit a little warm sunlight towards the observer.
                half3 n = SafeNormalize(i.normalWS);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 sky = max(SampleSH(n), half3(.105h, .121h, .15h));
                half3 view = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half through = pow(saturate(dot(view, -sun.direction)), 4.0h);
                half3 direct = sun.color * (sun.distanceAttenuation * sun.shadowAttenuation);
                half3 response = .13h + .56h * saturate(dot(n, sun.direction))
                               + half3(.31h, .26h, .14h) * through;

                // Interpolated cross-section, no texture. Fade the midrib when
                // the blade width approaches a single pixel.
                half across = i.tint.a * 2.0h - 1.0h;
                half resolution = saturate(1.0h - fwidth(across) * 1.45h);
                half rib = 1.0h - smoothstep(.025h, .19h, abs(across));
                half fold = 1.0h + (.16h * rib - .08h * abs(across)) * resolution;
                half3 lit = i.tint.rgb * fold * (sky + direct * response);
                return half4(MixFog(lit, i.fog), 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex DepthVertex
            #pragma fragment Depth
            float4 DepthVertex(InputVertex v) : SV_POSITION
            {
                return TransformObjectToHClip(v.positionOS);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex ShadowVertex
            #pragma fragment Depth
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightDirection;
            float3 _LightPosition;

            float4 ShadowVertex(InputVertex v) : SV_POSITION
            {
                float3 p = TransformObjectToWorld(v.positionOS);
                float3 n = TransformObjectToWorldNormal(v.normalOS);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 direction = normalize(_LightPosition - p);
                #else
                    float3 direction = _LightDirection;
                #endif
                if (dot(n, direction) < 0) n = -n;
                float4 h = TransformWorldToHClip(ApplyShadowBias(p, n, direction));
                return ApplyShadowClamping(h);
            }
            ENDHLSL
        }
    }
}

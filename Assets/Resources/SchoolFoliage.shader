Shader "Tavda3D/URP/SchoolFoliage"
{
    Properties
    {
        _BaseMap ("Surface", 2D) = "white" {}
        _Tint ("Linear tint", Vector) = (1,1,1,1)
        _Cutoff ("Leaf alpha threshold", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "TransparentCutout" "Queue" = "AlphaTest" }
        Cull Off
        ZWrite On

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        TEXTURE2D(_BaseMap);
        SAMPLER(sampler_BaseMap);
        CBUFFER_START(UnityPerMaterial)
            float4 _Tint;
            float _Cutoff;
        CBUFFER_END

        struct Vertex
        {
            float3 positionOS : POSITION;
            float3 normalOS : NORMAL;
            half4 color : COLOR;
            float2 uv : TEXCOORD0;
        };
        struct Varyings
        {
            float4 positionCS : SV_POSITION;
            float3 positionWS : TEXCOORD0;
            half3 normalWS : TEXCOORD1;
            float2 uv : TEXCOORD2;
            half4 color : TEXCOORD3;
            half fog : TEXCOORD4;
        };

        Varyings Project(Vertex v)
        {
            Varyings o;
            o.positionWS = TransformObjectToWorld(v.positionOS);
            o.positionCS = TransformWorldToHClip(o.positionWS);
            o.normalWS = TransformObjectToWorldNormal(v.normalOS);
            o.fog = ComputeFogFactor(o.positionCS.z);
            o.color = v.color;
            o.uv = v.uv;
            return o;
        }

        half3 Surface(Varyings i)
        {
            half4 sampleColor = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv);
            clip(sampleColor.a * i.color.a - _Cutoff);
            #if defined(UNITY_COLORSPACE_GAMMA)
                sampleColor.rgb = SRGBToLinear(sampleColor.rgb);
            #endif
            return sampleColor.rgb * i.color.rgb * _Tint.rgb;
        }

        half4 Depth(Varyings i) : SV_Target
        {
            Surface(i);
            return 0;
        }
        ENDHLSL

        Pass
        {
            Name "SchoolDaylight"
            Tags { "LightMode" = "UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma editor_sync_compilation
            #pragma vertex Project
            #pragma fragment Daylight
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            half4 Daylight(Varyings i, FRONT_FACE_TYPE face : FRONT_FACE_SEMANTIC) : SV_Target
            {
                half3 albedo = Surface(i);
                half3 n = SafeNormalize(i.normalWS) * IS_FRONT_VFACE(face, 1, -1);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS), i.positionWS, half4(1,1,1,1));
                half3 sky = SampleSH(n);
                half3 energy = sun.color;
                #if defined(UNITY_COLORSPACE_GAMMA)
                    sky = SRGBToLinear(sky);
                    energy = SRGBToLinear(energy);
                #endif
                half3 direct = energy * (sun.distanceAttenuation * sun.shadowAttenuation);
                half ndl = dot(n, sun.direction);
                half3 response = saturate(ndl);
                // Opaque V16 twigs share one texel in the atlas at (7/8, 3/4).
                if (_Cutoff > 0 && any(abs(i.uv - float2(.875, .75)) > .0001))
                {
                    half3 view = GetWorldSpaceNormalizeViewDir(i.positionWS);
                    half through = saturate(-ndl) * (.24h + .38h * pow(saturate(dot(view, -sun.direction)), 4));
                    response = saturate(ndl * .72h + .28h) + half3(1.08h,.94h,.48h) * through;
                }
                half3 lit = albedo * (sky + direct * response);
                #if defined(UNITY_COLORSPACE_GAMMA)
                    lit = LinearToSRGB(lit);
                #endif
                return half4(MixFog(lit, i.fog), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ColorMask 0
            ZTest LEqual
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Shadow
            #pragma fragment Depth
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightDirection;
            float3 _LightPosition;

            Varyings Shadow(Vertex v)
            {
                Varyings o = Project(v);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 dir = SafeNormalize(_LightPosition - o.positionWS);
                #else
                    float3 dir = _LightDirection;
                #endif
                float3 n = dot(dir, o.normalWS) < 0 ? -o.normalWS : o.normalWS;
                o.positionCS = ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(o.positionWS, n, dir)));
                return o;
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Project
            #pragma fragment Depth
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Project
            #pragma fragment Normals
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            half4 Normals(Varyings i, FRONT_FACE_TYPE face : FRONT_FACE_SEMANTIC) : SV_Target
            {
                Surface(i);
                float3 n = SafeNormalize(i.normalWS) * IS_FRONT_VFACE(face, 1, -1);
                #if defined(_GBUFFER_NORMALS_OCT)
                    float2 oct = saturate(PackNormalOctQuadEncode(n) * .5 + .5);
                    return half4(PackFloat2To888(oct), 0);
                #else
                    return half4(n, 0);
                #endif
            }
            ENDHLSL
        }
    }
    Fallback Off
}

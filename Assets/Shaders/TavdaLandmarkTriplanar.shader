Shader "Tavda3D/URP/LandmarkTriplanar"
{
    Properties
    {
        _BaseMap ("Albedo (Triplanar)", 2D) = "white" {}
        _BaseColor ("Base Color", Color) = (1, 1, 1, 1)
        _TileScale ("World Tile Scale (1/m)", Float) = 0.28
        _TexStrength ("Texture Blend Strength", Range(0, 1)) = 0.42
        _GrassVariation ("Grass variation", Range(0, 1)) = 0
        _Smoothness ("Smoothness", Range(0, 1)) = 0.20
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" }
        LOD 200

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float fogFactor : TEXCOORD2;
            };

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float _TileScale;
                float _TexStrength;
                float _Smoothness;
                float _GrassVariation;
            CBUFFER_END

            Varyings vert(Attributes IN)
            {
                Varyings OUT;
                VertexPositionInputs posInputs = GetVertexPositionInputs(IN.positionOS.xyz);
                VertexNormalInputs normInputs = GetVertexNormalInputs(IN.normalOS);
                OUT.positionCS = posInputs.positionCS;
                OUT.positionWS = posInputs.positionWS;
                OUT.normalWS = normInputs.normalWS;
                OUT.fogFactor = ComputeFogFactor(posInputs.positionCS.z);
                return OUT;
            }

            half4 frag(Varyings IN) : SV_Target
            {
                float3 n = normalize(IN.normalWS);
                float3 w = abs(n);
                w = pow(w, 4.0);
                w /= max(w.x + w.y + w.z, 1e-5);

                float2 uvX = IN.positionWS.zy * _TileScale;
                float2 uvY = IN.positionWS.xz * _TileScale;
                float2 uvZ = IN.positionWS.xy * _TileScale;

                half3 texX = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uvX).rgb;
                half3 texY = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uvY).rgb;
                half3 texZ = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uvZ).rgb;
                half3 triCol = texX * w.x + texY * w.y + texZ * w.z;

                // Blend a rotated repeat and a low-frequency sample in continuous world space.
                if (_GrassVariation > 0.5)
                {
                    float2 offsetUV = float2(0.8 * uvY.x - 0.6 * uvY.y, 0.6 * uvY.x + 0.8 * uvY.y);
                    half3 alt = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, offsetUV * 0.93).rgb;
                    half field = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, offsetUV * 0.083).g;
                    triCol = lerp(triCol, alt, saturate(field * 3)) * (0.87 + 0.62 * field);
                }
                half3 albedo = _BaseColor.rgb * lerp(half3(1.0, 1.0, 1.0), triCol * 1.18, _TexStrength);

                float4 shadowCoord = TransformWorldToShadowCoord(IN.positionWS);
                Light mainLight = GetMainLight(shadowCoord);
                half ndotl = saturate(dot(n, mainLight.direction));
                half shadowAtten = mainLight.shadowAttenuation;

                float3 viewDir = normalize(GetWorldSpaceViewDir(IN.positionWS));
                float3 halfVec = normalize(mainLight.direction + viewDir);
                half spec = pow(saturate(dot(n, halfVec)), lerp(8.0, 64.0, _Smoothness)) * _Smoothness * 0.25 * shadowAtten;

                half3 lit = albedo * (mainLight.color * ndotl * shadowAtten + SampleSH(n) * 0.80) + mainLight.color * spec;
                lit = MixFog(lit, IN.fogFactor);
                return half4(lit, 1.0);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On
            ZTest LEqual
            ColorMask 0

            HLSLPROGRAM
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            struct ShadowAttr
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
            };

            struct ShadowVary
            {
                float4 positionCS : SV_POSITION;
            };

            ShadowVary ShadowVert(ShadowAttr IN)
            {
                ShadowVary OUT;
                float3 posWS = TransformObjectToWorld(IN.positionOS.xyz);
                OUT.positionCS = TransformWorldToHClip(posWS);
                return OUT;
            }

            half4 ShadowFrag(ShadowVary IN) : SV_Target
            {
                return 0;
            }
            ENDHLSL
        }
    }
    FallBack "Universal Render Pipeline/Lit"
}

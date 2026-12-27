Shader "Tavda3D/URP/SkyDayStatic"
{
    Properties
    {
        _Daylight ("Linear pure sky", 2D) = "white" {}
        _HorizonColor ("Ural Horizon Haze", Color) = (0.76, 0.86, 0.94, 1)
        _GroundColor ("Ground Bounce", Color) = (0.42, 0.45, 0.40, 1)
        _SolarPreview ("Solar preview", Float) = 0
        _SunDir ("Sun Direction", Vector) = (0.45, 0.72, 0.52, 0)
    }
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" "RenderPipeline"="UniversalPipeline" }
        Cull Off
        ZWrite Off

        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 dir : TEXCOORD0;
            };

            TEXTURE2D(_Daylight); SAMPLER(sampler_Daylight);
            CBUFFER_START(UnityPerMaterial)
                half4 _HorizonColor;
                half4 _GroundColor;
                float4 _SunDir;
                float _SolarPreview;
            CBUFFER_END

            Varyings vert(Attributes IN)
            {
                Varyings OUT;
                OUT.positionCS = TransformObjectToHClip(IN.positionOS.xyz);
                OUT.dir = IN.positionOS.xyz;
                return OUT;
            }

            #include "TavdaDaylight.hlsl"

            half4 frag(Varyings IN) : SV_Target
            {
                return half4(TavdaSkyRadiance(normalize(IN.dir), 0), 1);
            }
            ENDHLSL
        }
    }
}

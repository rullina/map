Shader "Tavda3D/URP/SkyDayStatic"
{
    Properties
    {
        _ZenithColor ("Zenith Azure", Color) = (0.24, 0.50, 0.82, 1)
        _HorizonColor ("Ural Horizon Haze", Color) = (0.76, 0.86, 0.94, 1)
        _GroundColor ("Ground Bounce", Color) = (0.42, 0.45, 0.40, 1)
        _SunColor ("Static Daytime Sun", Color) = (1.0, 0.96, 0.86, 1)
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

            CBUFFER_START(UnityPerMaterial)
                half4 _ZenithColor;
                half4 _HorizonColor;
                half4 _GroundColor;
                half4 _SunColor;
                float4 _SunDir;
            CBUFFER_END

            Varyings vert(Attributes IN)
            {
                Varyings OUT;
                OUT.positionCS = TransformObjectToHClip(IN.positionOS.xyz);
                OUT.dir = IN.positionOS.xyz;
                return OUT;
            }

            half4 frag(Varyings IN) : SV_Target
            {
                float3 d = normalize(IN.dir);
                float h = saturate(d.y);
                half3 sky = lerp(_HorizonColor.rgb, _ZenithColor.rgb, pow(h, 0.55));
                if (d.y < 0.0)
                    sky = lerp(_HorizonColor.rgb, _GroundColor.rgb, saturate(-d.y * 4.0));

                float3 sunD = normalize(_SunDir.xyz);
                float sunDot = saturate(dot(d, sunD));
                half sunHalo = pow(sunDot, 24.0) * 0.25 + smoothstep(0.9985, 0.9996, sunDot) * 1.1;
                sky += _SunColor.rgb * sunHalo;
                return half4(sky, 1.0);
            }
            ENDHLSL
        }
    }
}

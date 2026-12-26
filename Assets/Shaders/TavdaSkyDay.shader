Shader "Tavda3D/URP/SkyDayStatic"
{
    Properties
    {
        _Daylight ("Linear pure sky", 2D) = "white" {}
        _HorizonColor ("Ural Horizon Haze", Color) = (0.76, 0.86, 0.94, 1)
        _GroundColor ("Ground Bounce", Color) = (0.42, 0.45, 0.40, 1)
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
                // Align the measured solar maximum in the original equirectangular sky
                // with the established scene light. Keep the horizon level at all bearings.
                float3 sun = normalize(_SunDir.xyz);
                float a = atan2(d.x,d.z)-atan2(sun.x,sun.z);
                float h = asin(clamp(d.y,-1,1));
                float stretch = (1.57079633-0.83601953)/(1.57079633-asin(sun.y));
                float atSun = asin(sun.y);
                float v = h < atSun ? h * .83601953/atSun : .83601953 + (h-atSun)*stretch;
                float2 uv = float2(.59509277+a*.15915494,.5+v*.31830989);
                float3 radiance = SAMPLE_TEXTURE2D_LOD(_Daylight,sampler_Daylight,uv,.4).rgb;
                // A soft highlight shoulder preserves bright cloud structure in SDR.
                float3 sky = 1.23 * radiance;
                float3 shoulder = max(0,sky-.52);
                sky = min(sky,.52)+.48*shoulder/(.48+shoulder);
                sky = lerp(_HorizonColor.rgb,sky,smoothstep(-.018,.105,h));
                sky = lerp(sky,_GroundColor.rgb,smoothstep(0,.23,-h));
                return half4(sky, 1.0);
            }
            ENDHLSL
        }
    }
}

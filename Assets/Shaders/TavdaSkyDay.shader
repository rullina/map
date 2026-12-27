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

            half4 frag(Varyings IN) : SV_Target
            {
                float3 d = normalize(IN.dir);
                // Align the measured solar maximum in the original equirectangular sky
                // with the established scene light. Keep the horizon level at all bearings.
                float3 sun = normalize(_SunDir.xyz);
                float a = atan2(d.x,d.z)-atan2(sun.x,sun.z);
                float h = asin(clamp(d.y,-1,1));
                // Keep a fixed cloud field. Sample another patch over the photographic disk
                // so only the computed Sun moves and the horizon never stretches at dusk.
                if (_SolarPreview > .5)
                {
                    float2 cloudUV = float2(.48 + atan2(d.x, d.z) * .15915494, .5 + h * .31830989);
                    float2 delta = (cloudUV - float2(.59509277,.7661133)) * float2(4.2,3.14159);
                    half3 source = SAMPLE_TEXTURE2D_LOD(_Daylight,sampler_Daylight,cloudUV,.7).rgb;
                    half3 patch = SAMPLE_TEXTURE2D_LOD(_Daylight,sampler_Daylight,cloudUV+float2(.18,0),.7).rgb;
                    half3 clouds = lerp(patch,source,smoothstep(.13,.48,length(delta)));
                    clouds = 1.18 * clouds / (1 + .75 * clouds);
                    float day = smoothstep(-.15,.21,sun.y);
                    float dusk = 1.0-smoothstep(.01,.25,abs(sun.y));
                    float toward = saturate(dot(d,sun));
                    float3 horizon = lerp(float3(.007,.012,.028), _HorizonColor.rgb, day);
                    float3 result = lerp(float3(.001,.003,.010),clouds,day);
                    result = lerp(horizon,result,smoothstep(-.02,.23,h));
                    result += float3(.62,.17,.045)*dusk*exp(-4*abs(h))*(.18+.82*pow(toward,5));
                    float radius = length(d-sun);
                    float disc = 1-smoothstep(.0042,.0055,radius);
                    float3 tint = lerp(float3(1,.34,.094),float3(1,.94,.86),smoothstep(0,.34,sun.y));
                    result += tint*(disc*3+.24*exp(-radius*8))*smoothstep(-.005,.013,sun.y);
                    result = lerp(result,_GroundColor.rgb*(.018+.982*day),smoothstep(0,.23,-h));
                    return half4(result,1);
                }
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

Shader "Tavda3D/URP/SchoolMeadow"
{
    Properties
    {
        _BaseMap ("Blade reflectance and coverage", 2D) = "white" {}
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="TransparentCutout" "Queue"="AlphaTest" }
        Cull Off
        ZWrite On
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        TEXTURE2D(_BaseMap);
        SAMPLER(sampler_BaseMap);

        struct Attributes
        {
            float3 positionOS : POSITION;
            half3 normalOS : NORMAL;
            half4 color : COLOR;
            float2 uv : TEXCOORD0;
        };
        struct Varyings
        {
            float4 positionCS : SV_POSITION;
            float3 positionWS : TEXCOORD0;
            half3 normalWS : TEXCOORD1;
            float2 uv : TEXCOORD2;
            half3 tint : TEXCOORD3;
            half fog : TEXCOORD4;
        };
        Varyings Project(Attributes v)
        {
            Varyings o;
            o.positionWS = TransformObjectToWorld(v.positionOS);
            o.positionCS = TransformWorldToHClip(o.positionWS);
            o.normalWS = TransformObjectToWorldNormal(v.normalOS);
            o.tint = v.color.rgb;
            #if !defined(UNITY_COLORSPACE_GAMMA)
                o.tint = SRGBToLinear(o.tint);
            #endif
            o.uv = v.uv;
            o.fog = ComputeFogFactor(o.positionCS.z);
            return o;
        }
        half3 Albedo(Varyings i)
        {
            half4 blade = SAMPLE_TEXTURE2D_BIAS(_BaseMap, sampler_BaseMap, i.uv, -0.32);
            clip(blade.a - 0.38h);
            return i.tint * blade.rgb;
        }
        half4 Depth(Varyings i) : SV_Target
        {
            Albedo(i);
            return 0;
        }
        ENDHLSL
        Pass
        {
            Name "Meadow"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Project
            #pragma fragment Shade
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            half4 Shade(Varyings i) : SV_Target
            {
                half3 baseColor = Albedo(i);
                // Up-biased growth normals keep both faces of a spray softly lit.
                half3 n = normalize(i.normalWS);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 sky = max(SampleSH(n), half3(0.105h,0.121h,0.15h));
                half3 V = GetWorldSpaceNormalizeViewDir(i.positionWS);
                half trans = pow(saturate(dot(-V,sun.direction)), 5.0h) * 0.21h;
                half light = (0.12h + 0.57h * saturate(dot(sun.direction,n)) + trans) * sun.shadowAttenuation;
                half3 color = baseColor * (sky + sun.color * light);
                return half4(MixFog(color, i.fog), 1);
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
            #pragma vertex Project
            #pragma fragment Depth
            ENDHLSL
        }
    }
}

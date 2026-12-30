Shader "Tavda3D/URP/SchoolVerge"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        ZWrite On
        Cull Off
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

        struct Blade
        {
            float3 p : POSITION;
            float3 growth : TEXCOORD0;
            half4 tint : COLOR;
        };

        // Each clump contracts about its own buried anchor, before the patch
        // leaves the last LOD. No blended quads, alpha tests or texture reads.
        float3 Grown(Blade v)
        {
            float3 anchor = TransformObjectToWorld(v.p - v.growth);
            float distanceToEye = length(_WorldSpaceCameraPos - anchor);
            float scale = 1 - smoothstep(15.0,28.0,distanceToEye);
            return anchor + TransformObjectToWorldDir(v.growth, false) * scale;
        }

        float3 Decode(float3 c)
        {
            #if defined(UNITY_COLORSPACE_GAMMA)
                return SRGBToLinear(c);
            #else
                return c;
            #endif
        }
        ENDHLSL
        Pass
        {
            Name "Summer"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Grow
            #pragma fragment Summer
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            struct Leaf
            {
                float4 pos : SV_POSITION;
                float3 ws : TEXCOORD0;
                half3 tint : TEXCOORD1;
                half3 ambient : TEXCOORD2;
                half fog : TEXCOORD3;
                half3 n : TEXCOORD4;
            };
            Leaf Grow(Blade v)
            {
                Leaf o;
                o.ws = Grown(v);
                o.pos = TransformWorldToHClip(o.ws);
                o.tint = SRGBToLinear(v.tint.rgb);
                o.n = normalize(float3(-3.7*v.growth.x, .84, -3.7*v.growth.z));
                o.ambient = Decode(max(0, SampleSH(o.n)));
                o.fog = ComputeFogFactor(o.pos.z);
                return o;
            }
            half4 Summer(Leaf i) : SV_Target
            {
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws), i.ws, half4(1,1,1,1));
                half3 light = Decode(sun.color * sun.distanceAttenuation) * sun.shadowAttenuation;
                half hit = saturate(dot(i.n, sun.direction));
                half3 lit = i.tint * (i.ambient + light * (.12 + .68 * hit));
                #if defined(UNITY_COLORSPACE_GAMMA)
                    lit = LinearToSRGB(lit);
                #endif
                return half4(MixFog(lit, i.fog),1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex GrassDepth
            #pragma fragment Depth
            float4 GrassDepth(Blade v) : SV_POSITION { return TransformWorldToHClip(Grown(v)); }
            half4 Depth() : SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormalsOnly"
            Tags { "LightMode"="DepthNormalsOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex GrassDepth
            #pragma fragment Normals
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            float4 GrassDepth(Blade v) : SV_POSITION { return TransformWorldToHClip(Grown(v)); }
            half4 Normals() : SV_Target
            {
                #if defined(_GBUFFER_NORMALS_OCT)
                    float2 oct = PackNormalOctQuadEncode(float3(0,1,0));
                    return half4(PackFloat2To888(saturate(oct * .5 + .5)),0);
                #else
                    return half4(0,1,0,0);
                #endif
            }
            ENDHLSL
        }
    }
    Fallback Off
}

Shader "Tavda/SchoolFringe"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vertex
            #pragma fragment Pixel
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            struct Input {float4 vertex:POSITION; half4 color:COLOR;};
            struct Screen {float4 clip:SV_POSITION; half3 tint:COLOR; float3 world:TEXCOORD0; half fog:TEXCOORD1;};
            Screen Vertex(Input v)
            {
                Screen o;
                o.world=TransformObjectToWorld(v.vertex.xyz);
                o.clip=TransformWorldToHClip(o.world);
                o.fog=ComputeFogFactor(o.clip.z);
                o.tint=v.color.rgb;
                return o;
            }
            half4 Pixel(Screen i):SV_Target
            {
                Light key=GetMainLight(TransformWorldToShadowCoord(i.world));
                half3 sky=SampleSH(half3(0,1,0));
                half3 grass=i.tint*(.88h*sky+.085h+key.color*(.48h*key.shadowAttenuation));
                return half4(MixFog(grass,i.fog),1);
            }
            ENDHLSL
        }
    }
}

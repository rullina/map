Shader "Tavda3D/URP/School41R05"
{
    Properties
    {
        [MainTexture] _BaseMap("Plate", 2D) = "white" {}
        [MainColor] _BaseColor("Tint", Color) = (1,1,1,1)
        [NoScaleOffset] _R05Grit("Existing gravel", 2D) = "gray" {}
        _Smoothness("Smoothness", Range(0,1)) = .14
        [HideInInspector] _Metallic("Metallic", Float) = 0
        [HideInInspector] _Surface("Surface", Float) = 0
        [HideInInspector] _Cull("Cull", Float) = 2
        [HideInInspector] _ZWrite("ZWrite", Float) = 1
        [HideInInspector] _Cutoff("Cutoff", Float) = .5
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" "UniversalMaterialType"="Lit" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex LitPassVertex
            #pragma fragment Plate
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ EVALUATE_SH_MIXED EVALUATE_SH_VERTEX
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/Shaders/LitInput.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/Shaders/LitForwardPass.hlsl"
            TEXTURE2D(_R05Grit);
            SAMPLER(sampler_R05Grit);

            // Along the last western segment. The rendered plate ends at s=0.
            void Weather(float2 p, inout SurfaceData surface)
            {
                float2 r = p - float2(-1098.68, -627.21);
                float2 axis = float2(.95977281, .28077778);
                float2 q = float2(dot(r,axis), dot(r,float2(-axis.y,axis.x)));
                float2 uv = p * float2(1,-1) / 2.10;
                float2 sweep = q * float2(.057, .132) + float2(.41, .63);
                float2 dx = ddx(uv), dy = ddy(uv);
                float2 sx = ddx(sweep), sy = ddy(sweep);
                UNITY_BRANCH if (q.x > -12.0 && q.x < .001 && abs(q.y) < 3.001)
                {
                    // Shared gravel phase at the lip, elongated low-frequency breakup behind it.
                    half g = SAMPLE_TEXTURE2D_GRAD(_R05Grit,sampler_R05Grit,uv,dx,dy).g;
                    half m = SAMPLE_TEXTURE2D_GRAD(_R05Grit,sampler_R05Grit,sweep,sx,sy).g;
                    float grain = clamp((g-.37)*4.6, -.65, .65);
                    float cloud = clamp((m-.37)*6.0, -.8, .8);
                    float edge = smoothstep(1.84,2.95,abs(q.y)+.42*grain+.24*cloud);
                    float dust = smoothstep(-3.6,-.32,q.x+.89*cloud+.37*grain+.65*edge);
                    float weight = smoothstep(-12.0,-6.4,q.x);
                    half3 film = lerp(half3(.83,.78,.71),half3(.58,.49,.40),dust);
                    film *= clamp(1+.37*grain+.21*cloud-.09*edge,.65,1.25);
                    surface.albedo *= lerp(half3(1,1,1),film,weight);
                    surface.smoothness *= 1-.36*weight*dust;
                }
            }

            half4 Plate(Varyings i) : SV_Target
            {
                SurfaceData s;
                InitializeStandardLitSurfaceData(i.uv, s);
                Weather(i.positionWS.xz, s);
                InputData light;
                InitializeInputData(i, s.normalTS, light);
                InitializeBakedGIData(i, light);
                half4 color = UniversalFragmentPBR(light, s);
                color.rgb = MixFog(color.rgb, light.fogCoord);
                color.a = OutputAlpha(color.a, IsSurfaceTypeTransparent(_Surface));
                return color;
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/SHADOWCASTER"
        UsePass "Universal Render Pipeline/Lit/DEPTHONLY"
        UsePass "Universal Render Pipeline/Lit/DEPTHNORMALS"
        UsePass "Universal Render Pipeline/Lit/MOTIONVECTORS"
    }
    FallBack Off
}

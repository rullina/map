Shader "Tavda3D/URP/SchoolLatchSteel"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "Gate iron"
            Tags { "LightMode"="UniversalForwardOnly" }
            Cull Back
            ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"

            struct InData { float3 p:POSITION; float3 n:NORMAL; half4 finish:COLOR; };
            struct Varyings
            {
                float4 p:SV_POSITION;
                float3 world:TEXCOORD0;
                float3 local:TEXCOORD1;
                half3 normal:TEXCOORD2;
                half4 finish:TEXCOORD3;
                half fog:TEXCOORD4;
            };

            Varyings Vert(InData v)
            {
                Varyings o;
                o.world = TransformObjectToWorld(v.p);
                o.p = TransformWorldToHClip(o.world);
                o.normal = TransformObjectToWorldNormal(v.n);
                o.local = v.p;
                o.finish = half4(SRGBToLinear(v.finish.rgb), v.finish.a);
                o.fog = ComputeFogFactor(o.p.z);
                return o;
            }

            // Continuous in the small post frame, including at the rolled seams.
            float4 Corners(float v)
            {
                float4 q = frac((v + float4(0,1,37,38)) * .1031);
                q *= q + 33.33;
                return frac(q * (q + q));
            }

            float Grain(float3 p)
            {
                float i = dot(floor(p),float3(1,37,157));
                float3 t = frac(p);
                t = t*t*(3-2*t);
                float4 g = lerp(Corners(i),Corners(i+157),t.z);
                float2 a = lerp(g.xz,g.yw,t.x);
                return lerp(a.x,a.y,t.y);
            }

            half4 Frag(Varyings i):SV_Target
            {
                float3 p = i.local;
                float footprint = max(length(ddx(p)),length(ddy(p)));
                float mid = 1 - smoothstep(.004,.015,footprint);
                float fine = 1 - smoothstep(.0008,.004,footprint);
                // Thin vertical runs in the enamel, chipped shoulders and warm pits.
                float wash = Grain(p * float3(31,11,29) + 4.2) - .5;
                float scab = (Grain(p * 109 + 2.5) - .5) * mid;
                float grit = (Grain(p * 432 + 7.0) - .5) * fine;
                float exposure = i.finish.a;
                float stain = .51*wash + .64*scab + .43*grit + .10*saturate((.58-p.y)*4);
                float fade = .04 + .13*(1-fine) + .17*(1-mid);
                half rust = smoothstep(.72-fade,.72+fade,exposure+stain) * saturate(exposure*2);
                half3 oxide = lerp(half3(.072,.028,.015), half3(.295,.113,.044),
                                    saturate(.42 + .85*wash + .7*grit));
                half3 paint = i.finish.rgb * (1 + .30*wash + .28*scab + .20*grit);
                half3 albedo = lerp(paint, oxide, rust);
                half3 n = normalize(i.normal);
                half3 v = GetWorldSpaceNormalizeViewDir(i.world);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.world));
                half lit = saturate(dot(n,sun.direction)) * sun.shadowAttenuation;
                half3 sky = max(SampleSH(n),half3(.105,.121,.15));
                half3 h = SafeNormalize(v + sun.direction);
                half shine = (1-rust*.86) * (.18 + .55*saturate((.65-exposure)*2));
                half spec = pow(saturate(dot(n,h)),lerp(20,82,shine)) * shine;
                half rim = pow(1-saturate(dot(n,v)),4) * shine;
                half3 col = albedo * (sky + sun.color*lit*.68) + sun.color*lit*spec*.16 + sky*rim*.047;
                return half4(MixFog(col, i.fog),1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
    FallBack Off
}

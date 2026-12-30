Shader "Tavda3D/URP/SchoolRail"
{
    Properties
    {
        _BaseColor("Old white enamel", Color) = (.872, .866, .826, 1)
        _Oxide("Iron oxide", Color) = (.325, .167, .106, 1)
        _Stain("Blister edges", Color) = (.645, .388, .205, 1)
        [HideInInspector] _Cull("Cull", Float) = 2
        [HideInInspector] _ZWrite("Depth", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" "RenderType"="Opaque" }
        Pass
        {
            Name "Weathered enamel"
            Tags { "LightMode"="UniversalForward" }
            Cull Back
            ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor, _Oxide, _Stain;
            CBUFFER_END

            struct InputVertex
            {
                float3 pointOS : POSITION;
                float3 normalOS : NORMAL;
                float4 wear : TEXCOORD0;
            };
            struct Interpolators
            {
                float4 positionCS : SV_POSITION;
                float3 pointWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                float3 metric : TEXCOORD2;
                float4 wear : TEXCOORD3;
                half fog : TEXCOORD4;
            };
            Interpolators Vert(InputVertex i)
            {
                Interpolators o;
                o.pointWS = TransformObjectToWorld(i.pointOS);
                o.positionCS = TransformWorldToHClip(o.pointWS);
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                // Oblique coordinates in metres keep flecks continuous over the chamfers.
                float along = dot(i.pointOS.xz, float2(.955, .296));
                float across = dot(i.pointOS.xz, float2(-.296, .955));
                o.metric = float3(along + .83 * across, i.pointOS.y + .69 * across, i.pointOS.y);
                o.wear = i.wear;
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            float Grain(float2 cell)
            {
                float3 p = frac(cell.xyx * float3(.1077, .1313, .0983));
                p += dot(p, p.zyx + 31.73);
                return frac((p.x + p.y) * p.z);
            }
            float Flecks(float2 uv, float footprint, float freq)
            {
                float2 p = uv * freq;
                float2 a = floor(p), f = frac(p);
                f = f * f * (3 - 2 * f);
                float v = lerp(lerp(Grain(a), Grain(a + float2(1,0)), f.x),
                               lerp(Grain(a + float2(0,1)), Grain(a + 1), f.x), f.y);
                return lerp(v, .5, smoothstep(.42, 1.35, footprint * freq));
            }

            half4 Frag(Interpolators i) : SV_Target
            {
                float2 uv = i.metric.xy;
                float y = i.metric.z;
                float pixel = max(.00035, length(fwidth(uv)));
                float cloud = Flecks(uv * float2(1, .54), pixel, 19);
                float flakes = Flecks(uv, pixel, 81);
                float pits = Flecks(uv, pixel, 315);
                float streak = Flecks(uv * float2(1, .14), pixel, 62);
                float variation = .48 * cloud + .34 * flakes + .18 * pits;
                float dist = min(i.wear.x, i.wear.y);
                float post = step(0, i.wear.z);
                float bore = step(i.wear.w, -.5);
                float lip = 1 - smoothstep(.0006, .005 + pixel, dist);
                float footLine = i.wear.z - y + .075 * (cloud-.5) + .032 * (flakes-.5)
                               + .014 * (pits-.5);
                float oxide = smoothstep(-pixel, pixel, footLine);
                float stain = smoothstep(-.027-pixel, -.003+pixel, footLine);
                // Short run-off below the upper joint, smaller pinholes on rails and rods.
                float below = i.wear.w - y;
                float drip = smoothstep(-.015,.005,below) * (1-smoothstep(.018,.128,below));
                float face = saturate(abs(dot(i.normalWS.xz, float2(.955,.296))));
                float weld = post * face * (1-smoothstep(.007,.046,abs(below)));
                float bleed = post * face * drip * smoothstep(.31,.79,streak);
                float stress = .26 * weld + .21 * bleed + .16 * lip
                             + .086 * (1-smoothstep(0,.19,y));
                float patch = variation + stress;
                float chips = smoothstep(.751,.797,patch);
                oxide = max(oxide, chips);
                stain = max(stain, smoothstep(.695,.785,patch));
                half3 white = _BaseColor.rgb * (.96 + .08 * cloud + .048 * (pits-.5));
                half3 metal = _Oxide.rgb * (.57 + .66 * flakes + .32 * pits);
                half3 albedo = lerp(lerp(white, _Stain.rgb, stain * .88), metal, oxide);
                albedo *= 1 - .19 * (1-smoothstep(.0,.14,y));
                albedo = lerp(albedo, _Oxide.rgb * (.18 + .41 * lip), bore);

                half3 n = normalize(i.normalWS);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.pointWS));
                half3 sky = max(SampleSH(n), half3(.105h,.121h,.15h));
                half direct = saturate(dot(n,sun.direction)) * sun.shadowAttenuation;
                half3 view = GetWorldSpaceNormalizeViewDir(i.pointWS);
                half3 h = SafeNormalize(view + sun.direction);
                half lobe = pow(saturate(dot(n,h)), 45.0h);
                half shine = lobe * (.105h - .095h * oxide) * (1-bore);
                half3 lit = albedo * (sky + sun.color * direct * .68h) + sun.color * direct * shine;
                return half4(MixFog(lit, i.fog), 1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
    FallBack Off
}

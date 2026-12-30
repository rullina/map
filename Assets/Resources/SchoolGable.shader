Shader "Tavda3D/URP/SchoolGable"
{
    Properties
    {
        _BaseMap("Mineral grain", 2D) = "white" {}
        _NormalMap("Micro relief", 2D) = "bump" {}
        _BaseColor("Wall", Color) = (1,1,1,1)
        _Panel("Panel", Color) = (.29,.28,.26,1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "Gym finish"
            Tags { "LightMode"="UniversalForward" }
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

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_NormalMap); SAMPLER(sampler_NormalMap);
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor, _Panel;
            CBUFFER_END

            struct Attributes { float4 p : POSITION; float3 n : NORMAL; float3 local : TEXCOORD0; };
            struct Varyings
            {
                float4 p : SV_POSITION;
                float3 world : TEXCOORD0;
                float3 local : TEXCOORD1;
                half3 n : TEXCOORD2;
                half fog : TEXCOORD3;
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.world = TransformObjectToWorld(v.p.xyz);
                o.p = TransformWorldToHClip(o.world);
                o.local = v.local;
                o.n = TransformObjectToWorldNormal(v.n);
                o.fog = ComputeFogFactor(o.p.z);
                return o;
            }

            // Non-periodic variation in facade metres. No reference image is sampled.
            float seedAt(float2 cell)
            {
                float3 h = frac(float3(cell.xyx) * float3(.1267,.1421,.1833));
                h += dot(h,h.yzx + 26.31);
                return frac((h.x + h.y) * h.z);
            }

            float wash(float2 p)
            {
                float2 k = floor(p), f = frac(p);
                f *= f * (3.0 - 2.0*f);
                return lerp(lerp(seedAt(k),seedAt(k+float2(1,0)),f.x),
                            lerp(seedAt(k+float2(0,1)),seedAt(k+1),f.x),f.y);
            }

            half3 Plaster(float2 p, half3 grain)
            {
                float edge = min(p.x,15.30074-p.x);
                float drop = 6.55-p.y;
                float cloud = wash(p*float2(1.48,1.02)+4.57);
                float flake = wash(p*float2(5.6,4.7)+.73);
                float streak = wash(p*float2(15.1,.74)+2.71);
                float rough = .54*cloud + .28*flake + .18*streak + .42*(grain.g-1);
                float margin = 1-smoothstep(.07,2.13,edge + .77*(cloud-.5));
                float foot = 1-smoothstep(.02,.66,p.y+.18*(flake-.5));
                float head = 1-smoothstep(.12,.61,drop);
                float tide = smoothstep(.45,.69,rough + .10*head + .05*foot);
                float pits = smoothstep(.67,.78,rough + .12*flake);
                float trails = smoothstep(.56,.84,streak) * (1-smoothstep(.24,2.5,drop));
                float aged = (.56*tide+.37*pits)*margin + .29*trails*(.3+.7*margin) + .19*foot;
                half3 color = _BaseColor.rgb * lerp(1.0h,grain,.69h);
                color *= .975 + .051*(cloud-.5) - .094*head - .112*foot;
                color *= 1 - saturate(aged)*half3(.31h,.34h,.36h);
                return color;
            }

            half3 Panelling(float3 p, half3 grain)
            {
                float fibre = wash(float2(38*p.x,2.41*p.y));
                float reveal = 1.513 - abs(p.x)*.20416 - p.y;
                float shade = .76 + .24*smoothstep(0,.24,reveal);
                float edge = 1-smoothstep(0,.11,p.y);
                return _Panel.rgb * p.z * shade * (1 + .127*(fibre-.5) - .085*edge)
                    * lerp(1.0h,grain,.44h);
            }

            half4 Frag(Varyings i) : SV_Target
            {
                bool board = i.local.z > 0;
                float2 uv = i.local.xy * (board ? float2(1.25,.28) : float2(.416667,.416667));
                half3 grain = clamp(SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,uv).rgb*1.94h,.50h,1.6h);
                half2 relief = SAMPLE_TEXTURE2D(_NormalMap,sampler_NormalMap,uv).xy*2-1;
                half3 paint = board ? Panelling(i.local,grain) : Plaster(i.local.xy,grain);
                half3 normal = normalize(i.n);
                half3 t = normalize(cross(half3(0,1,0),normal));
                normal = normalize(normal + .62h*(t*relief.x + half3(0,relief.y,0)));
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.world));
                half direct = saturate(dot(normal,sun.direction))*sun.shadowAttenuation;
                half3 sky = max(SampleSH(normal),half3(.105h,.121h,.15h));
                half3 lit = paint * (sky + sun.color*(direct*.68h));
                return half4(MixFog(lit,i.fog),1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
}

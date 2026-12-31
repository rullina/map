Shader "Tavda3D/URP/School41R18Steel"
{
    Properties
    {
        [HideInInspector] _Cull("Culling", Float) = 2
        [HideInInspector] _ZWrite("Depth write", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "Painted steel"
            Tags { "LightMode"="UniversalForwardOnly" }
            Cull Back
            ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex SteelVertex
            #pragma fragment SteelFragment
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"

            struct Attributes
            {
                float3 positionOS : POSITION;
                float3 normalOS : NORMAL;
                half4 coating : COLOR;
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                float3 metres : TEXCOORD2;
                half4 coating : TEXCOORD3;
                half fog : TEXCOORD4;
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    float4 screen : TEXCOORD5;
                #endif
            };

            Varyings SteelVertex(Attributes input)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(input.positionOS);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(input.normalOS);
                o.metres = input.positionOS;
                o.coating = half4(SRGBToLinear(input.coating.rgb), input.coating.a);
                o.fog = ComputeFogFactor(o.positionCS.z);
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    o.screen = ComputeScreenPos(o.positionCS);
                #endif
                return o;
            }

            // A continuous coating in part space. Derivative filtering keeps tiny
            // marks off distant edges and damps sharp reflections at grazing angles.
            float4 Samples(float seed)
            {
                float4 v = frac((seed + float4(0,1,57,58)) * .07291);
                return frac((v * 31.03 + 3.17) * v);
            }

            float Mottle(float3 p)
            {
                float3 t = frac(p);
                t = t*t*(3.0-2.0*t);
                float cell = dot(floor(p),float3(1,57,113));
                float4 s = lerp(Samples(cell), Samples(cell+113), t.z);
                float2 row = lerp(s.xz,s.yw,t.x);
                return lerp(row.x,row.y,t.y) - .5;
            }

            half4 SteelFragment(Varyings i) : SV_Target
            {
                float3 p = i.metres;
                float width = max(length(ddx(p)),length(ddy(p)));
                float coat = Mottle(p * float3(17,6,17)) * (1-smoothstep(.02,.065,width));
                float grain = Mottle(p * 128 + 3.1) * (1-smoothstep(.002,.008,width));
                float relief = .68*coat + .32*grain;
                float gloss = i.coating.a;
                // Warm staining gathers on the dull folded edges. Rubbed shoulders
                // show a cooler steel highlight through the painted surface.
                float oxide = smoothstep(.33,.49,relief + .19 - .28*gloss);
                float exposed = smoothstep(.53,.69,gloss + .26*grain) * (1-oxide);
                half3 base = lerp(i.coating.rgb,half3(.148,.055,.022),oxide*.70);
                base *= 1 + .34*coat + .20*grain;

                half3 n = normalize(i.normalWS);
                half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    Light sun = GetMainLight(i.screen);
                #else
                    Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                #endif
                half3 h = SafeNormalize(v + sun.direction);
                float nl = saturate(dot(n,sun.direction));
                float nv = saturate(dot(n,v));
                float nh = saturate(dot(n,h));
                float vh = saturate(dot(v,h));
                float rough = saturate(.84-.67*gloss+.14*oxide-.10*grain+.095*smoothstep(.004,.025,width));
                // GGX distribution with a visibility term for a rough dielectric
                // coating. Limit unresolved sun glints on narrow shoulders.
                float a2 = max(.026,rough*rough*rough*rough);
                float d = 1 + nh*nh*(a2-1);
                float k = .125*(1+rough)*(1+rough);
                float vis = rcp(4*lerp(nv,1.0,k)*lerp(nl,1.0,k));
                half3 f0 = lerp(half3(.038,.038,.038),half3(.25,.235,.216),exposed*.55);
                half3 fresnel = f0+(1-f0)*Pow4(1-vh)*(1-vh);
                half3 spec = min(.34,fresnel*(a2*vis/(PI*d*d)));
                half3 sky = max(SampleSH(n),half3(.105,.121,.15));
                half3 env = max(SampleSH(reflect(-v,n)),half3(.075,.087,.108));
                half3 rim = f0 + (.55-f0)*Pow4(1-nv);
                half3 ambient = base * sky + rim * env * (.40-.32*rough);
                half3 direct = (base*.68 + spec) * nl * sun.shadowAttenuation * sun.color;
                return half4(MixFog(ambient+direct,i.fog),1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
    FallBack Off
}

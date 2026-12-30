Shader "Tavda3D/SchoolPanels"
{
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        Cull Back
        ZWrite On
        Pass
        {
            Name "PanelDaylight"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex PanelVertex
            #pragma fragment PanelFragment
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Input
            {
                float3 pos : POSITION;
                float3 normal : NORMAL;
                half4 tint : COLOR;
                float4 uv : TEXCOORD0;
                float4 finish : TEXCOORD1;
            };
            struct Raster
            {
                float4 pos : SV_POSITION;
                float3 world : TEXCOORD0;
                half3 normal : TEXCOORD1;
                float4 uv : TEXCOORD2;       // Wall metres, then local quad coordinates
                float4 finish : TEXCOORD3;   // Finish, variation, height over grade, depth
                half3 tint : COLOR;
                float fog : TEXCOORD4;
            };
            Raster PanelVertex(Input v)
            {
                Raster o;
                VertexPositionInputs p = GetVertexPositionInputs(v.pos);
                o.pos = p.positionCS;
                o.world = p.positionWS;
                o.normal = TransformObjectToWorldNormal(v.normal);
                o.fog = ComputeFogFactor(p.positionCS.z);
                o.uv = v.uv;
                o.finish = v.finish;
                o.tint = v.tint.rgb;
                #ifndef UNITY_COLORSPACE_GAMMA
                    o.tint = SRGBToLinear(o.tint);
                #endif
                return o;
            }

            float Hash(float2 p)
            {
                float3 h = frac(p.xyx * float3(.1031,.1030,.0973));
                h += dot(h,h.yzx+33.33);
                return frac((h.x+h.y)*h.z);
            }
            float Grain(float2 p)
            {
                float2 b = floor(p);
                float2 f = frac(p);
                f = f*f*(3.0-2.0*f);
                return lerp(lerp(Hash(b),Hash(b+float2(1,0)),f.x),
                            lerp(Hash(b+float2(0,1)),Hash(b+1.0),f.x),f.y);
            }
            float Filtered(float2 p, float footprint)
            {
                return (Grain(p)-.5)*(1.0-smoothstep(.35,1.2,footprint));
            }

            // Opaque reflection study. The silhouettes and folds are procedural.
            half3 PaneLight(float3 n, float3 view, float2 st, float seed, float pixel, half3 tint)
            {
                float3 bounce = reflect(-view,n);
                float glancing = pow(1.0-saturate(dot(n,view)),4.0);
                float horizon = bounce.y+.12*(Grain(bounce.xz*14.0)-.5);
                float sky = smoothstep(-.045,.125,horizon);
                float2 reflectedUV = bounce.xz/(.45+abs(bounce.y));
                float cloud = Grain(reflectedUV*4.7)*.65+Grain(reflectedUV*10.0)*.35;
                half3 reflected = lerp(half3(.048,.068,.063),half3(.20,.30,.425),sky);
                reflected += sky*smoothstep(.47,.78,cloud)*half3(.15,.145,.12);
                float x = st.x+.038*view.x+.05*view.z;
                float edge = min(x,1.0-x);
                float cloth = smoothstep(.14,.62,frac(seed*19.67));
                float fold = .72+.28*cos(63*x+seed*11+st.y*.65)*(1-smoothstep(.016,.066,pixel));
                float sides = 1-smoothstep(.08,.125,edge-.23*cloth+.042*st.y);
                float blind = step(.76,frac(seed*4.31))*smoothstep(.58,.61,st.y-seed*.19);
                half3 shade = lerp(half3(.13,.119,.096),half3(.165,.182,.176),frac(seed*5.1));
                half3 glass = tint*(.19+.38*frac(seed*29.91))+shade*max(fold*sides,blind)*cloth;
                float4 border = float4(st,1-st);
                float contact = smoothstep(.017,.099,min(min(border.x,border.y),min(border.z,border.w)));
                return lerp(glass,reflected,.25+.27*sky+.34*glancing)*(.65+.35*contact);
            }

            half4 PanelFragment(Raster i) : SV_Target
            {
                float3 n = normalize(i.normal);
                float3 view = GetWorldSpaceNormalizeViewDir(i.world);
                float2 m = i.uv.xy;
                float2 st = i.uv.zw;
                float kind = i.finish.x;
                float seed = i.finish.y;
                float depth = i.finish.w;
                float2 pixel = fwidth(m);
                float fp = max(pixel.x,pixel.y);
                float panePixel = fwidth(st.x);
                float3 color = i.tint;
                float ao = 1.0;
                float gloss = .015;

                if (kind<2.5)
                {
                    // Aggregate, broad uneven limewash, rain runnels and a fine dry stipple.
                    float paint = Filtered(m*float2(.76,.49),fp*.76);
                    float speck = Filtered(m*8.3,fp*8.3);
                    float sand = Filtered(m*96.0,fp*96.0);
                    float vertical = Filtered(m*float2(15,.79),max(15*pixel.x,.79*pixel.y));
                    float rough = .12*paint+.105*speck+.205*sand+.055*vertical;
                    float stain = 1-smoothstep(.015,.54,i.finish.z+.15*speck+.19*paint);
                    float eroded = smoothstep(.29,.44,speck*.54+paint*.64+sand*.63);
                    color *= 1.0+rough+.048*(seed-.5);
                    color = lerp(color,half3(.19,.167,.13),.39*eroded);
                    color *= 1.0-stain*half3(.26,.238,.225);
                    if (kind>1.5)
                    {
                        // Coarser aggregate at the foot and darker repaired panel arrises.
                        float roughStone = Filtered(m*34,fp*34);
                        color *= 1.0+.20*roughStone+.14*speck;
                        color *= lerp(.76,1.0,smoothstep(.132,.155,depth));
                    }
                    else if (kind>.5)
                    {
                        float edge = min(st.x,1.0-st.x);
                        float run = exp2(-9.0*edge)*saturate(.52+vertical*1.7);
                        color *= 1.0-(.24*run+.04)*st.y*st.y;
                        ao *= 1.0-.19*smoothstep(.71,1.0,st.y);
                    }
                    float eave = smoothstep(14.01,14.53,m.y);
                    ao *= (1.0-.23*eave)*lerp(.67,1.0,smoothstep(.04,.154,depth));
                }
                else if (kind>3.5 && kind<6.5)
                {
                    float patina = Filtered(m*float2(8,5),fp*8);
                    float abrasion = Filtered(m*59,fp*59);
                    float oxide = smoothstep(.35,.55,.9*patina+abrasion*.48);
                    color *= 1.0+.116*patina+.12*abrasion;
                    color = lerp(color,float3(.17,.096,.051),oxide*.49);
                    gloss = kind<4.5 ? .047 : .102;
                    if (kind>5.5)
                    {
                        float width = m.x*12.2;
                        float ribs = sin(width*6.2831853);
                        color *= 1.0+.14*ribs*(1.0-smoothstep(.016,.059,pixel.x));
                        ao *= .82+.18*smoothstep(.0,.18,st.y);
                    }
                }
                else if (kind>6.5) ao = .62;

                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    float4 shadowCoords = ComputeScreenPos(TransformWorldToHClip(i.world));
                #else
                    float4 shadowCoords = TransformWorldToShadowCoord(i.world);
                #endif
                Light sun = GetMainLight(shadowCoords);
                half3 sky = max(SampleSH(n),half3(.125,.142,.168));
                float facing = saturate(dot(sun.direction,n));
                half3 direct = sun.color*(facing*sun.shadowAttenuation*sun.distanceAttenuation);
                float spec = pow(saturate(dot(reflect(-sun.direction,n),view)),42.0);
                half3 result = color*(sky*.89+direct)*ao+direct*spec*gloss;
                if (kind>2.5 && kind<3.5)
                {
                    half3 window = PaneLight(n,view,st,seed,panePixel,i.tint);
                    result = window*(.63+sky*.65+direct*.125)+direct*spec*spec*.28;
                }
                return half4(MixFog(result,i.fog),1.0);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Cast
            #pragma fragment NullColor
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            float3 _LightPosition;
            float4 Cast(float3 p : POSITION, float3 normal : NORMAL) : SV_POSITION
            {
                float3 world = TransformObjectToWorld(p);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 direction = normalize(_LightPosition-world);
                #else
                    float3 direction = _LightDirection;
                #endif
                float3 biased = ApplyShadowBias(world,TransformObjectToWorldNormal(normal),direction);
                return ApplyShadowClamping(TransformWorldToHClip(biased));
            }
            half4 NullColor() : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex DepthVertex
            #pragma fragment DepthPixel
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            float4 DepthVertex(float3 p : POSITION) : SV_POSITION { return TransformObjectToHClip(p); }
            half DepthPixel(float4 p : SV_POSITION) : SV_Target { return p.z; }
            ENDHLSL
        }
    }
    Fallback Off
}

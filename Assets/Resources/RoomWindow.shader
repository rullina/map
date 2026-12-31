Shader "Tavda3D/URP/RoomWindow"
{
    Properties
    {
        [HideInInspector] _Study ("Centre, radius, seed", Vector) = (0,0,6,.4)
        _DayGain ("Window daylight", Range(.7,1.15)) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque"
               "Queue"="Geometry" "DisableBatching"="True" }
        Cull Back
        ZWrite On
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _Study;
            float _DayGain;
        CBUFFER_END
        struct InVertex
        {
            float4 p : POSITION;
            float3 n : NORMAL;
        };
        float4 DepthPosition(InVertex v) : SV_POSITION { return TransformObjectToHClip(v.p.xyz); }
        half4 Depth() : SV_Target { return 0; }
        ENDHLSL

        Pass
        {
            Name "RoomDay"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex WindowVertex
            #pragma fragment WindowFragment

            struct Pane
            {
                float4 pos : SV_POSITION;
                float3 ws : TEXCOORD0;
                float2 local : TEXCOORD1;
                nointerpolation float2 extent : TEXCOORD2;
                nointerpolation float side : TEXCOORD3;
            };

            Pane WindowVertex(InVertex v)
            {
                Pane o;
                o.ws = TransformObjectToWorld(v.p.xyz);
                o.pos = TransformWorldToHClip(o.ws);
                float3 origin = TransformObjectToWorld(float3(0,0,0));
                o.side = origin.z < _Study.y ? -1 : 1;
                o.local = o.ws.xy - origin.xy;
                o.extent = .5 * float2(length(TransformObjectToWorldDir(float3(1,0,0), false)),
                                        length(TransformObjectToWorldDir(float3(0,1,0), false)));
                return o;
            }

            float Hash21(float2 key)
            {
                float3 p = frac(key.xyx * float3(.1031,.1030,.0973));
                p += dot(p, p.yzx + 33.33);
                return frac((p.x + p.y) * p.z);
            }

            float Noise(float2 p)
            {
                float2 a = floor(p);
                float2 f = frac(p);
                f = f * f * (3 - 2*f);
                return lerp(lerp(Hash21(a), Hash21(a + float2(1,0)), f.x),
                            lerp(Hash21(a + float2(0,1)), Hash21(a + 1), f.x), f.y);
            }

            // Intersection with a cylindrical belt of trees in plan. Both
            // depths are centred on this study, continuous across every sash.
            float2 Belt(float2 origin, float2 ray, float slope, float level, float side, float radius)
            {
                float along = dot(origin,ray);
                float t = sqrt(max(1, radius*radius - dot(origin,origin) + along*along)) - along;
                float2 q = origin + ray*t;
                return float2(radius*atan2(q.x,side*q.y), level + t*slope);
            }

            // Two adjacent crowns per cell. Vary the branching envelope,
            // foliage colour, bark and openings between branch tiers.
            float3 Tree(float3 scene, float2 p, float cell, float seed, float mottling,
                        float detail, float blur)
            {
                float base = Hash21(float2(cell, seed));
                float shape = Hash21(float2(cell + 19, seed));
                float center = (cell + .30 + .40 * base) * 4.7;
                float height = 3.35 + 3.14 * shape;
                float h = p.y / height;
                float x = p.x - center + (.22 - .43 * base) * h;
                float reach = .93 + .93 * base;
                float bark = (1 - smoothstep(.016, .12 + blur, abs(x))) * (1 - smoothstep(.43,.87,h));
                bark *= smoothstep(-.38,.14,p.y);
                scene = lerp(scene, float3(.195,.178,.137), .72*bark);
                float edge;
                if (base < .48)
                {
                    // Conifers taper to a narrow apex with irregular tiers.
                    float tier = .105 * cos(32*h + 1.6*mottling + 7*shape);
                    float width = reach * (1.09 * saturate(1-h) + tier);
                    edge = max(abs(x) - width, max(p.y - height, .14 * height - p.y));
                }
                else
                {
                    float2 crown = float2(x/reach, (h - .686) / .314);
                    edge = (length(crown) - 1) * reach;
                }
                edge += (mottling - .5) * .79 + (detail - .5) * .48;
                float mask = 1 - smoothstep(-blur,blur,edge);
                float light = saturate(.23*h + .27 + .24*x/reach + .73*(mottling-.5) + .43*(detail-.5));
                float3 shade = lerp(float3(.082,.145,.119), float3(.156,.214,.135),base);
                float3 leaves = lerp(shade, float3(.304,.385,.204), light * (.53 + .47*base));
                return lerp(scene, leaves, mask * .94);
            }

            half4 WindowFragment(Pane i) : SV_Target
            {
                // One 24 mm box spans two lights. Use the study floor as the
                // vertical datum and the two frame axes in actual metres.
                float3 eyeRay = -GetWorldSpaceNormalizeViewDir(i.ws);
                float2 origin = i.ws.xz - _Study.xy;
                float span = length(eyeRay.xz);
                float2 ray = span > .0001 ? eyeRay.xz / max(.0001,span) : float2(0,i.side);
                float slope = clamp(eyeRay.y / max(.16,span), -1.2,1.2);
                float seed = floor(_Study.w * 1024) + (i.side > 0 ? 3 : 1401);
                float level = 1.645 + i.local.y;
                float2 glass = float2(origin.x,level) + float2(.27,.39) * seed;
                float wave = Noise(glass * float2(5.3,2.31)) - .5;
                float streak = Noise(glass * float2(57,2.7)) - .5;
                float ripple = .0038 * wave + .0013 * streak;
                ray += float2(ray.y,-ray.x) * ripple;
                slope += ripple * .57;

                float2 farP = Belt(origin,ray,slope,level,i.side,_Study.z + 33);
                float2 nearP = Belt(origin,ray,slope,level,i.side,_Study.z + 12);
                float farAA = clamp(length(fwidth(farP)),.01,1);
                float nearAA = clamp(length(fwidth(nearP)),.01,.6);

                // Bright overcast sky seen through an old double window.
                float cloud = Noise(farP * float2(.084,.15) + seed*.17);
                float blue = smoothstep(-.04,.59,slope);
                float3 scene = lerp(float3(.638,.706,.725),float3(.384,.557,.711),blue);
                scene += (cloud-.5)*.112;
                float farHeight = 2.54 + 2.18*Noise(float2(farP.x*.097,seed)) +
                                  1.80*Noise(float2(farP.x*.39,seed+21));
                float farLeaf = Noise(farP * float2(1.45,1.12) + seed*.53);
                float farBlur = .43 + .55*farAA;
                float farEdge = farP.y - farHeight + .91*(farLeaf-.5);
                float3 haze = lerp(float3(.223,.308,.254),float3(.353,.421,.330),farLeaf);
                scene = lerp(scene, haze, 1 - smoothstep(-farBlur,farBlur,farEdge));

                float mottling = Noise(nearP * float2(1.24,1.66) + seed*.23);
                float detail = Noise(nearP * float2(3.9,4.75) + seed*.43);
                detail = lerp(detail,.5,smoothstep(.06,.24,nearAA));
                float3 ground = lerp(float3(.225,.274,.148),float3(.425,.421,.289),mottling);
                scene = lerp(ground,scene,smoothstep(-.82,.47,nearP.y + (mottling-.5)*.56));
                float cell = floor(nearP.x / 4.7 + .5);
                float blur = .183 + .6 * nearAA;
                scene = Tree(scene, nearP, cell-1, seed, mottling, detail, blur);
                scene = Tree(scene, nearP, cell, seed, mottling, detail, blur);

                // Low-contrast interior reflection and deposits on the pane.
                // Avoid coupling to the moving inspection lamp and city fog.
                float facing = saturate(abs(eyeRay.z));
                float fresnel = .054 + .46 * pow(1 - facing,4);
                float3 reflected = lerp(float3(.198,.157,.119),float3(.440,.426,.393),
                                         smoothstep(-.28,.41,slope + .18*wave));
                scene = lerp(scene,reflected,fresnel);
                float2 edge = i.extent - abs(i.local);
                float toFrame = min(min(edge.x,edge.y),abs(i.local.x)) - .025;
                float dust = 1 - smoothstep(-.008,.050 + .025*wave,toFrame);
                float sill = (1 - smoothstep(.02,.156,edge.y)) * (.42 - .48*streak);
                float veil = saturate(.096 + .048*wave + .026*streak + .081*dust + .090*sill);
                float3 through = lerp(scene * float3(.968,1,.985), float3(.48,.547,.548), veil);
                float3 lit = through * (1 - .184*dust - .103*sill) * _DayGain;
                lit = clamp(lit, .073, .84);
                #if defined(UNITY_COLORSPACE_GAMMA)
                    lit = LinearToSRGB(lit);
                #endif
                return half4(lit,1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0
            ZTest LEqual
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Shadow
            #pragma fragment Depth
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightDirection;
            float3 _LightPosition;
            float4 Shadow(InVertex v) : SV_POSITION
            {
                float3 ws = TransformObjectToWorld(v.p.xyz);
                float3 normal = TransformObjectToWorldNormal(v.n);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 dir = SafeNormalize(_LightPosition-ws);
                #else
                    float3 dir = _LightDirection;
                #endif
                return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(ws,normal,dir)));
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
            #pragma vertex DepthPosition
            #pragma fragment Depth
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormalsOnly"
            Tags { "LightMode"="DepthNormalsOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex DepthNormalVertex
            #pragma fragment DepthNormalFragment
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            struct Geometric
            {
                float4 positionCS : SV_POSITION;
                float3 normalWS : TEXCOORD0;
            };
            Geometric DepthNormalVertex(InVertex v)
            {
                Geometric o;
                o.positionCS = DepthPosition(v);
                o.normalWS = TransformObjectToWorldNormal(v.n);
                return o;
            }
            half4 DepthNormalFragment(Geometric i) : SV_Target
            {
                float3 normal = normalize(i.normalWS);
                #if defined(_GBUFFER_NORMALS_OCT)
                    float2 oct = PackNormalOctQuadEncode(normal);
                    return half4(PackFloat2To888(saturate(oct * .5 + .5)),0);
                #else
                    return half4(normal,0);
                #endif
            }
            ENDHLSL
        }
    }
    Fallback Off
}

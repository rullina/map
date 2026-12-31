// Q06 adaptation of the original School40/U34 SchoolTracks.shader.
// Preserve the district texture phase, grade, roughness and independent wheel wear.
Shader "Tavda3D/URP/SchoolSlope"
{
    Properties
    {
        _Dirt ("Stony dirt", 2D) = "white" {}
        _DirtN ("Dirt normal GL", 2D) = "bump" {}
        _DirtArm ("Dirt ARM", 2D) = "white" {}
        _Grit ("Sandy gravel", 2D) = "white" {}
        _GritN ("Gravel normal GL", 2D) = "bump" {}
        _GritArm ("Gravel ARM", 2D) = "white" {}
        _Grade ("District grade", 2D) = "black" {}
        _Coverage ("District verge", 2D) = "black" {}
        _GradeUV ("Grade transform", Vector) = (0,0,1,1)
        _CoverageUV ("Verge transform", Vector) = (0,0,1,1)
        _Line0 ("Q06 plane 0", Vector) = (0,0,0,0)
        _Line1 ("Q06 plane 1", Vector) = (0,0,0,0)
        _Line2 ("Q06 plane 2", Vector) = (0,0,0,0)
        _Line3 ("Q06 plane 3", Vector) = (0,0,0,0)
        _Line4 ("Q06 plane 4", Vector) = (0,0,0,0)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull Back
        ZWrite On
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _GradeUV, _CoverageUV, _Line0, _Line1, _Line2, _Line3, _Line4;
        CBUFFER_END

        struct InputDataRoad { float3 p : POSITION; float3 normal : NORMAL; };
        struct RoadVertex
        {
            float4 pos : SV_POSITION;
            float3 world : TEXCOORD0;
            float3 offsets : TEXCOORD1;
            float2 finalPair : TEXCOORD3;
            half fog : TEXCOORD2;
        };

        RoadVertex ProjectRoad(InputDataRoad v)
        {
            RoadVertex o;
            o.world = TransformObjectToWorld(v.p);
            o.pos = TransformWorldToHClip(o.world);
            float3 xz = float3(v.p.xz, 1);
            o.offsets = float3(dot(xz, _Line0.xyz), dot(xz, _Line1.xyz), dot(xz, _Line2.xyz));
            o.finalPair = float2(dot(xz, _Line3.xyz), dot(xz, _Line4.xyz));
            o.fog = ComputeFogFactor(o.pos.z);
            return o;
        }
        half4 DepthRoad(RoadVertex v) : SV_Target { return 0; }
        ENDHLSL

        Pass
        {
            Name "School slope"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex ProjectRoad
            #pragma fragment SurfaceRoad
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            TEXTURE2D(_Dirt); SAMPLER(sampler_Dirt);
            TEXTURE2D(_DirtN); SAMPLER(sampler_DirtN);
            TEXTURE2D(_DirtArm); SAMPLER(sampler_DirtArm);
            TEXTURE2D(_Grit); SAMPLER(sampler_Grit);
            TEXTURE2D(_GritN); SAMPLER(sampler_GritN);
            TEXTURE2D(_GritArm); SAMPLER(sampler_GritArm);
            TEXTURE2D(_Grade); SAMPLER(sampler_Grade);
            TEXTURE2D(_Coverage); SAMPLER(sampler_Coverage);

            // Match DistrictGround on the approach to each crossing, including its negative XZ phase.
            float Variation(float2 p)
            {
                float2 cell = floor(p);
                float2 f = frac(p);
                f = f*f*(3-2*f);
                float4 x = cell.x + float4(0,1,0,1);
                float4 y = cell.y + float4(0,0,1,1);
                float4 a = frac(x*.1031), b = frac(y*.11369), c = frac(x*.13787);
                float4 d = a*(b+19.19) + b*(c+19.19) + c*(a+19.19);
                float4 n = frac((a+b+2*d)*(c+d));
                float2 row = lerp(n.xz, n.yw, f.x);
                return lerp(row.x, row.y, f.y);
            }

            // All offsets are in metres. Both wheel paths follow the same bend with separate wear.
            float2 Wheel(float across, float north, float grit, float mottling)
            {
                float side = across < 0 ? -1 : 1;
                float s = north - 356;
                float wander = Variation(float2(s*.105, 23.6)) - .5;
                float drift = Variation(float2(s*.32, side*4.8)) - .5;
                float width = Variation(float2(s*.67, side*8.3));
                float polish = Variation(float2(s*.19, side*2.2));
                float track = abs(across - wander*.23 - drift*.11) - .92;
                float rake = Variation(float2(across*29.0, s*1.62)) - .5;
                rake *= 1-smoothstep(.018, .085, fwidth(across));
                float edge = abs(track) + rake*.063 + mottling*.094 + grit*.037;
                float radius = .092 + .090*width;
                float core = 1-smoothstep(radius*.40, radius+.115, edge);
                float loose = (1-smoothstep(.06, .22, abs(edge-radius-.052))) * (1-core);
                float use = (.25+.75*smoothstep(.13,.83,polish+.38*drift)) * (1+.26*rake);
                return saturate(float2(core*use, loose*(.45+.55*width)));
            }

            half4 SurfaceRoad(RoadVertex i) : SV_Target
            {
                float2 p = i.world.xz;
                float north = -p.y;
                // Local miter signs along the five original straight segments.
                float across = north < 556 ? max(i.offsets.x, i.offsets.y) :
                    (north < 605 ? min(i.offsets.y, min(i.offsets.z, i.finalPair.x)) :
                                   max(i.finalPair.x, i.finalPair.y));
                float range = distance(_WorldSpaceCameraPos, i.world);
                float patch = Variation(p*.069+13.7);
                float middle = Variation(p*.36-51.5);
                float fleck = Variation(p*1.53+7.23)-.5;
                float mixDirt = smoothstep(.26, .73, middle*.66+patch*.34);
                float2 uv = p*float2(1,-1)/2.17;
                float2 rot = float2(.6*uv.x-.8*uv.y, .8*uv.x+.6*uv.y)+float2(.327,.181);
                float2 sand = float2(.8*p.x-.6*p.y, -.6*p.x-.8*p.y)/2.10;
                half3 a = SAMPLE_TEXTURE2D(_Dirt,sampler_Dirt,uv).rgb;
                half3 b = SAMPLE_TEXTURE2D(_Dirt,sampler_Dirt,rot).rgb;
                half3 gravel = SAMPLE_TEXTURE2D(_Grit,sampler_Grit,sand).rgb;
                half3 earth = lerp(a,b,mixDirt)*half3(2.04,2.36,2.95);
                half pebble = clamp(5.6*(a.g-b.g),-1,1);
                half edge = 2*SAMPLE_TEXTURE2D(_Coverage,sampler_Coverage,p*_CoverageUV.zw+_CoverageUV.xy).r-1;
                half growth = saturate(saturate(-edge)*1.87+pebble*.30+fleck*.23);
                half3 original = earth*(1+.34*(patch-.5)+.18*fleck);
                original = lerp(original, half3(.115,.14,.054)*(1+.47*pebble), growth*.84);
                original *= 1-.36*saturate(edge);

                // The scanned stone field stays continuous across both patches of compacted fines.
                float2 wear = Wheel(across, north, pebble, fleck);
                // Return to DistrictGround before the cell edge and the two junctions.
                float influence = smoothstep(506.9,511.3,north)
                                * smoothstep(4.60,8.10,abs(north-525.45))
                                * (1-smoothstep(619.25,623.24,north));
                // Break only the west verge at the side street and the footpath.
                // Both wheel centres continue through, with softer staggered wear.
                float service = 1-smoothstep(3.22,5.35,abs(north-588.94));
                float walk = 1-smoothstep(1.78,3.68,abs(north-616.99));
                influence *= 1-max(service,walk)*smoothstep(.95,2.17,-across);
                influence *= 1-smoothstep(2.46,2.898,abs(across));
                wear *= .50+.50*smoothstep(.72,3.58,abs(north-588.94));
                wear *= .77+.23*smoothstep(.37,1.64,abs(north-616.99));
                float farFade = 1-smoothstep(18,70,range);
                wear *= farFade;
                float chop = Variation(p*4.64)-.5;
                float rim = abs(across) + .42*(middle-.5) + .41*fleck + .19*chop + .105*pebble;
                float spill = smoothstep(1.62,2.48,rim);
                float verge = smoothstep(2.20,2.94,rim-.10*edge);
                float fines = saturate(.15+.16*fleck+.12*(middle-.5)+.57*wear.x+.22*wear.y+.12*spill);
                half3 dust = gravel*half3(.358,.286,.225)*(1+.17*fleck+.12*chop);
                half3 stones = earth*(.63+.22*(patch-.5)+.13*fleck+.14*spill);
                half3 lane = lerp(stones,dust,fines);
                lane *= 1+.14*wear.x-.065*wear.y+.10*chop;
                // Only the inside of the original 65 cm shoulder can approach the grass hue.
                half3 seed = gravel*half3(.56,.75,.35)*(1+.19*fleck+.14*pebble);
                lane = lerp(lane,seed,verge*.91);
                half3 albedo = lerp(original,lane,influence);

                half2 na = SAMPLE_TEXTURE2D(_DirtN,sampler_DirtN,uv).xy*2-1;
                half2 nb = SAMPLE_TEXTURE2D(_DirtN,sampler_DirtN,rot).xy*2-1;
                nb = half2(.6*nb.x+.8*nb.y,-.8*nb.x+.6*nb.y);
                half2 ng = SAMPLE_TEXTURE2D(_GritN,sampler_GritN,sand).xy*2-1;
                ng = half2(.8*ng.x-.6*ng.y,.6*ng.x+.8*ng.y);
                half2 micro = lerp(lerp(na,nb,mixDirt)*.56,ng*.67,fines*influence);
                micro *= (1-.24*wear.x*influence)*(1-smoothstep(25,132,range));
                float2 g = SAMPLE_TEXTURE2D(_Grade,sampler_Grade,p*_GradeUV.zw+_GradeUV.xy).rg;
                half3 n = normalize(half3(g.x+micro.x,1,g.y-micro.y));
                half2 arm = lerp(SAMPLE_TEXTURE2D(_DirtArm,sampler_DirtArm,uv).rg,
                                 SAMPLE_TEXTURE2D(_DirtArm,sampler_DirtArm,rot).rg,mixDirt);
                arm = lerp(arm,SAMPLE_TEXTURE2D(_GritArm,sampler_GritArm,sand).rg,fines*influence);
                half ao = lerp(1.0h,arm.x,.71h);
                half rough = clamp(arm.y-.04*wear.x*influence,.55,.98);
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    Light sun = GetMainLight(ComputeScreenPos(TransformWorldToHClip(i.world)));
                #else
                    Light sun = GetMainLight(TransformWorldToShadowCoord(i.world));
                #endif
                half3 h = SafeNormalize(sun.direction+GetWorldSpaceNormalizeViewDir(i.world));
                half spec = .018h*pow(saturate(dot(n,h)),lerp(58.h,6.h,rough*rough))*(1.12h-rough);
                half3 indirect = max(SampleSH(n),half3(.05,.058,.069));
                half3 direct = sun.color*sun.shadowAttenuation*saturate(dot(n,sun.direction));
                half3 rgb = albedo*ao*indirect + direct*(albedo*lerp(1.h,ao,.37h)+spec);
                return half4(MixFog(rgb,i.fog),1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex CastRoad
            #pragma fragment DepthRoad
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightDirection;
            float3 _LightPosition;
            RoadVertex CastRoad(InputDataRoad v)
            {
                RoadVertex o = ProjectRoad(v);
                float3 lightDir = _LightDirection;
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    lightDir = normalize(_LightPosition-o.world);
                #endif
                float3 n = TransformObjectToWorldNormal(v.normal);
                o.pos = ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(o.world,n,lightDir)));
                return o;
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex ProjectRoad
            #pragma fragment DepthRoad
            ENDHLSL
        }
    }
}

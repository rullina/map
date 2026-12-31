Shader "Tavda3D/URP/SchoolTracks"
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
        _School ("First plane", Vector) = (0,0,0,0)
        _Turn ("Middle plane", Vector) = (0,0,0,0)
        _Slope ("Last plane", Vector) = (0,0,0,0)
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
            float4 _GradeUV, _CoverageUV, _School, _Turn, _Slope;
        CBUFFER_END

        struct InputDataRoad { float3 p : POSITION; float3 normal : NORMAL; };
        struct RoadVertex
        {
            float4 pos : SV_POSITION;
            float3 world : TEXCOORD0;
            float3 offsets : TEXCOORD1;
            half fog : TEXCOORD2;
        };

        RoadVertex ProjectRoad(InputDataRoad v)
        {
            RoadVertex o;
            o.world = TransformObjectToWorld(v.p);
            o.pos = TransformWorldToHClip(o.world);
            float3 xz = float3(v.p.xz, 1);
            o.offsets = float3(dot(xz, _School.xyz), dot(xz, _Turn.xyz), dot(xz, _Slope.xyz));
            o.fog = ComputeFogFactor(o.pos.z);
            return o;
        }
        half4 DepthRoad(RoadVertex v) : SV_Target { return 0; }
        ENDHLSL

        Pass
        {
            Name "School tracks"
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
            float2 Wheel(float across, float north, float grit, float mottling, float chip)
            {
                float side = across < 0 ? -1 : 1;
                float s = north - 356;
                float wander = Variation(float2(s*.105, 23.6)) - .5;
                float drift = Variation(float2(s*.32, side*4.8)) - .5;
                float width = Variation(float2(s*.67, side*8.3));
                float polish = Variation(float2(s*.59, side*2.2));
                float track = abs(across - wander*.26 - drift*.13) - .92;
                float rake = Variation(float2(across*29.0, s*1.62)) - .5;
                rake *= 1-smoothstep(.018,.065,fwidth(across)+.056*fwidth(north));
                float edge = abs(track) + rake*.071 + mottling*.115 + grit*.044 + chip*.048;
                float radius = .076 + .121*width;
                float core = 1-smoothstep(radius*.36, radius+.110, edge);
                float loose = (1-smoothstep(.025,.204,abs(edge-radius-.040))) * (1-core);
                // Loose fines die out with the compacted patch, exposing the same stones in both.
                float contact = .68*polish+.32*width+.21*drift+.47*mottling+.29*chip+.17*rake;
                float use = (.08+.89*smoothstep(.18,.78,contact))*(1+.23*rake);
                return saturate(float2(core,loose*(.42+.58*width))*use);
            }

            // Distances to the clipped Q01 faces in world metres. Return road wear and
            // the deposit from adjoining sand/gravel. The north-west half meets dirt.
            float2 Approach(float x, float north, float across, float fleck, float chip)
            {
                float south = north-290.53 + .29*(x+1190.72);
                float crossroad = abs(north-401.58 + .30*(x+1166.25))-3.04;
                float endRoad = 501.97-north - .297*(x+1136.46);
                float entry = min(south,crossroad);
                float fade = smoothstep(1.08,6.1,min(entry,endRoad));
                // The west shoulder stops at the existing footway near Z = -302.
                float path = (1-smoothstep(1.06,2.45,abs(north-302.15)))*smoothstep(1.48,2.23,-across);
                float scatter = .46*fleck+.24*chip;
                float dust = max(1-smoothstep(.18,2.35,entry+scatter),
                                 (1-smoothstep(.18,2.35,endRoad+scatter))*smoothstep(.01,.58,across));
                return float2(fade*(1-path),.82*dust*(1-smoothstep(1.81,2.25,abs(across))));
            }

            half4 SurfaceRoad(RoadVertex i) : SV_Target
            {
                float2 p = i.world.xz;
                float north = -p.y;
                float across = max(i.offsets.x, min(i.offsets.y, i.offsets.z));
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
                float detail = 1-smoothstep(.045,.21,fwidth(p.x)+fwidth(p.y));
                float chop = (Variation(p*4.64)-.5)*detail;
                float2 wear = Wheel(across,north,pebble,fleck,chop)*(1-smoothstep(18,70,range));
                float2 approach = Approach(p.x,north,across,fleck,chop);
                float influence = approach.x;
                float side = abs(across);
                float rim = side + .57*(middle-.5) + .56*fleck + .31*chop + .14*pebble;
                float spill = smoothstep(1.65,2.48,rim);
                float fines = saturate(.15+.16*fleck+.12*(middle-.5)+.49*wear.x+.15*wear.y+.12*spill);
                half3 dust = gravel*half3(.358,.286,.225)*(1+.17*fleck+.12*chop);
                half3 stones = earth*(.63+.22*(patch-.5)+.13*fleck+.14*spill);
                half3 lane = lerp(stones,dust,fines);
                lane *= 1+.10*wear.x-.055*wear.y+.10*chop;

                // Break up the 65 cm shoulder from within. Close the last gaps at the grass lip.
                float verge = smoothstep(2.31,2.79,rim-.14*edge)*smoothstep(2.25,2.40,side);
                verge = lerp(verge,1,smoothstep(2.69,2.90,side));
                half3 seed = gravel*half3(.373,.572,.239)*(1+.23*fleck+.30*chop+.21*pebble);
                lane = lerp(lane,seed,verge);
                half3 albedo = lerp(original,lane,influence);
                half3 crossing = gravel*half3(.62,.54,.44)*(1+.22*(patch-.5)+.105*fleck);
                albedo = lerp(albedo,crossing,approach.y);
                float gritMix = lerp(fines*influence,1,approach.y);

                half2 na = SAMPLE_TEXTURE2D(_DirtN,sampler_DirtN,uv).xy*2-1;
                half2 nb = SAMPLE_TEXTURE2D(_DirtN,sampler_DirtN,rot).xy*2-1;
                nb = half2(.6*nb.x+.8*nb.y,-.8*nb.x+.6*nb.y);
                half2 ng = SAMPLE_TEXTURE2D(_GritN,sampler_GritN,sand).xy*2-1;
                ng = half2(.8*ng.x-.6*ng.y,.6*ng.x+.8*ng.y);
                half2 micro = lerp(lerp(na,nb,mixDirt)*.56,ng*.67,gritMix);
                micro *= (1-.24*wear.x*influence)*(1-smoothstep(25,132,range));
                float2 g = SAMPLE_TEXTURE2D(_Grade,sampler_Grade,p*_GradeUV.zw+_GradeUV.xy).rg;
                half3 n = normalize(half3(g.x+micro.x,1,g.y-micro.y));
                half2 arm = lerp(SAMPLE_TEXTURE2D(_DirtArm,sampler_DirtArm,uv).rg,
                                 SAMPLE_TEXTURE2D(_DirtArm,sampler_DirtArm,rot).rg,mixDirt);
                arm = lerp(arm,SAMPLE_TEXTURE2D(_GritArm,sampler_GritArm,sand).rg,gritMix);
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

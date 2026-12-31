Shader "Tavda3D/URP/SchoolUtility"
{
    Properties
    {
        [HideInInspector] _Cull("Cull", Float) = 2
        [HideInInspector] _Write("Depth write", Float) = 1
        [HideInInspector] _Dst("Destination", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" "RenderType"="Opaque" }
        Pass
        {
            Name "U48 daylight"
            Tags { "LightMode"="UniversalForwardOnly" }
            Cull [_Cull]
            ZWrite [_Write]
            ZTest LEqual
            Blend One [_Dst]

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct InVertex
            {
                float3 p : POSITION;
                float3 n : NORMAL;
                float4 local : TEXCOORD0;
                half4 tint : COLOR;
            };

            struct Varyings
            {
                float4 clipPos : SV_POSITION;
                float3 world : TEXCOORD0;
                float3 normal : TEXCOORD1;
                float4 local : TEXCOORD2;
                half3 color : TEXCOORD3;
                half fog : TEXCOORD4;
            };

            Varyings Vert(InVertex i)
            {
                Varyings o;
                o.local = i.local;
                o.color = i.tint.rgb;
                o.normal = TransformObjectToWorldNormal(i.n);
                o.world = TransformObjectToWorld(i.p);
                if (i.local.z > 2.5)
                {
                    // A ribbon carries the signed physical diameter, not a fixed line weight.
                    float3 center = TransformObjectToWorld(i.p - float3(i.local.x, 0, i.local.y));
                    float3 view = GetWorldSpaceNormalizeViewDir(center);
                    float3 right = cross(view, o.normal);
                    right *= rsqrt(max(dot(right,right), 1e-10));
                    float w = abs(TransformWorldToHClip(center).w);
                    float metre = max(1e-6, 2*w / (_ScaledScreenParams.y * abs(UNITY_MATRIX_P._m11)));
                    float width = abs(i.local.w) / metre;
                    float side = sign(i.local.w) * .5 * (width + 1.05);
                    o.world = center + right * (side * metre);
                    o.local.xy = float2(side, width);
                }
                o.clipPos = TransformWorldToHClip(o.world);
                o.fog = ComputeFogFactor(o.clipPos.z);
                return o;
            }

            float U48Hash(float2 p)
            {
                float3 d = frac(p.xyx * float3(.1173, .1239, .1481));
                d += dot(d,d.yzx+21.17);
                return frac((d.x+d.z)*d.y);
            }

            // Periodic in azimuth. Longitudinal grain crosses the closing seam.
            float U48Grain(float2 p, float period)
            {
                float2 k = floor(p);
                float2 f = frac(p);
                f = f*f*(3-2*f);
                float2 x = k.xx + float2(0,1);
                x -= period * floor(x/period);
                float a = lerp(U48Hash(float2(x.x,k.y)),U48Hash(float2(x.y,k.y)),f.x);
                float b = lerp(U48Hash(float2(x.x,k.y+1)),U48Hash(float2(x.y,k.y+1)),f.x);
                return lerp(a,b,f.y);
            }

            void Weathered(float4 local, inout half3 albedo, inout float3 normal)
            {
                float x = local.x, y = local.y, seed = local.w;
                float scale = max(fwidth(x),.00001);
                float grainFade = 1-smoothstep(.004,.023,scale);
                float fineFade = 1-smoothstep(.0014,.008,scale);
                float damp = 1-smoothstep(.05,1.06,y);
                float2 uv = float2(x+seed, y+31*seed);
                float wash = U48Grain(uv*float2(11,.91),11);
                // A local knot deflects the fibres around a small dark heart.
                float row = floor((y+.43)*.69);
                float2 knot = float2(frac(x + .5 - frac(row*.381 + seed))-.5,
                                     frac((y+.43)*.69)-.5);
                float r = length(knot*float2(21,14));
                float curl = knot.x * exp2(-r*r*1.29);
                uv.x += .012*(wash-.5) - .87*curl;
                float fibre = U48Grain(uv*float2(57,2.4),57);
                float fine = U48Grain(uv*float2(168,9.8),168);
                float split = smoothstep(.762,.932,fibre+.118*(wash-.5));
                float knotMark = (1-smoothstep(.10,.45,r)) + .36*(1-smoothstep(.05,.19,abs(r-.77)));
                float sun = smoothstep(.34,.86,wash + .12*(fibre-.5));
                albedo = lerp(albedo*half3(.86,.81,.77), albedo*half3(1.20,1.25,1.31), sun);
                albedo *= 1 + grainFade*(.34*(fibre-.5) - .57*split) + fineFade*.51*(fine-.5);
                albedo *= (1 - .54*saturate(knotMark)*grainFade) * (1 - .45*damp);
                float3 grainDir = normalize(cross(normal,float3(0,1,0)));
                normal = normalize(normal + grainDir*(grainFade*(fibre-.5)*.235 + fineFade*(fine-.5)*.32));
            }

            void Mineral(float4 local, inout half3 albedo, inout float3 normal)
            {
                float2 uv = local.xy + 4.17*local.w;
                float scale = max(fwidth(uv.x), fwidth(uv.y));
                float fineFade = 1-smoothstep(.003,.019,scale);
                float chalk = U48Grain(uv*float2(15,4),64);
                float sand = U48Grain(uv*109,256);
                float pit = smoothstep(.72,.94,sand);
                float dirt = 1-smoothstep(.0,.53,local.y + .15*(chalk-.5));
                albedo *= 1+.31*(chalk-.5) + fineFade*(.34*(sand-.5)-.43*pit);
                albedo *= lerp(half3(1,1,1),half3(.52,.48,.39),dirt);
                normal = normalize(normal + float3(0,1,0)*fineFade*.24*(sand-.5));
            }

            half4 Frag(Varyings i) : SV_Target
            {
                if (i.local.z > 2.5)
                {
                    // Pixel box integrated across the strand. Keep subpixel mass as it recedes.
                    float width = i.local.y;
                    float coverage = saturate(min(width,.5*(1+width)-abs(i.local.x)));
                    half3 ink = i.color*(.80h + .11h*saturate(i.local.x));
                    return half4(MixFog(ink,i.fog)*coverage,coverage);
                }

                half3 albedo = i.color;
                float3 normal = normalize(i.normal);
                if (i.local.z > 1.5) Mineral(i.local,albedo,normal);
                else if (i.local.z > .5) Weathered(i.local,albedo,normal);

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.world));
                half incidence = saturate(dot(normal,sun.direction));
                half3 sky = max(SampleSH(normal),half3(.105,.121,.15));
                half3 lit = albedo * (sky + .68h*incidence*sun.color*sun.shadowAttenuation);
                float3 eye = GetWorldSpaceNormalizeViewDir(i.world);
                float3 h = SafeNormalize(eye + sun.direction);
                half shine = i.local.z < .5 ? .085h : .012h;
                lit += sun.color * (shine*pow(saturate(dot(normal,h)),26.0)*incidence*sun.shadowAttenuation);
                return half4(MixFog(lit,i.fog),1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
    FallBack Off
}

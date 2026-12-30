Shader "Tavda3D/URP/SchoolPollard"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" "RenderType"="Opaque" "DisableBatching"="True" }
        Cull Back
        ZWrite On

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

        struct Input
        {
            float4 vertex : POSITION;
            float3 normal : NORMAL;
            float3 grain : TEXCOORD0;
            float4 cut : TEXCOORD1;
        };
        struct Output
        {
            float4 clip : SV_POSITION;
            float3 ws : TEXCOORD0;
            half3 n : TEXCOORD1;
            float3 grain : TEXCOORD2;
            float4 cut : TEXCOORD3;
            half fog : TEXCOORD4;
            float3 local : TEXCOORD5;
        };
        Output Project(Input v)
        {
            Output o;
            o.local = v.vertex.xyz;
            o.ws = TransformObjectToWorld(o.local);
            o.clip = TransformWorldToHClip(o.ws);
            o.n = TransformObjectToWorldNormal(v.normal);
            o.grain = v.grain;
            o.cut = v.cut;
            o.fog = ComputeFogFactor(o.clip.z);
            return o;
        }
        half4 Depth(Output o) : SV_Target { return 0; }
        ENDHLSL

        Pass
        {
            Name "Weathered wood"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Project
            #pragma fragment Shade
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog

            float Hash(float2 q)
            {
                float3 p = frac(q.xyx * float3(.1031, .11369, .13787));
                p += dot(p, p.yzx + 19.27);
                return frac((p.x + p.z) * p.y);
            }

            // Wrap horizontally at an integer number of bark panels. The slow
            // object-space wash breaks the repetition and crosses the collars.
            float Grain(float2 p, float repeatX)
            {
                float2 a = floor(p);
                float2 b = a + 1;
                float2 t = frac(p);
                t = t * t * (3 - 2 * t);
                a.x -= floor(a.x / repeatX) * repeatX;
                b.x -= floor(b.x / repeatX) * repeatX;
                return lerp(lerp(Hash(a), Hash(float2(b.x,a.y)), t.x),
                            lerp(Hash(float2(a.x,b.y)), Hash(b), t.x), t.y);
            }

            // Convert the filtered relief in metres into a surface gradient.
            float3 Relief(float3 n, float3 p, float height)
            {
                float3 x = ddx(p), y = ddy(p);
                float3 u = cross(y,n), v = cross(n,x);
                float det = dot(x,u);
                float3 g = (ddx(height)*u + ddy(height)*v) * sign(det) / max(abs(det),1e-9);
                return normalize(n - g * min(1., rsqrt(max(dot(g,g),1e-7)) * .72));
            }

            half4 Shade(Output i) : SV_Target
            {
                float2 uv = i.grain.xy;
                float2 p = uv * float2(1./.29, 1.);
                float2 w = float2(i.local.x + .61*i.local.z, i.local.y - .41*i.local.z);
                float pixel = max(length(ddx(i.ws)), length(ddy(i.ws)));
                float patchiness = Grain(w*float2(7.,3.6)+11.1,256.);
                float drift = Grain(w*float2(15.,11.)+.21,256.) - .5;
                float split = Grain(p*float2(5.,3.7),5.) - .5;
                p.x += .145*split + .087*drift + .017*sin(11.*p.y+patchiness*7.);
                float teardrop = Grain(p*float2(11.,6.4)+float2(0,1.2),11.);
                float2 s = p + float2(.048*(teardrop-.5), drift*.022);
                float grain = Grain(s*float2(29.,12.4),29.);
                float fine = Grain(s*float2(65.,48.),65.)-.5;
                float coarseWeight = 1.-smoothstep(.013,.052,pixel);
                float fineWeight = 1.-smoothstep(.002,.014,pixel);
                float seam = abs(teardrop-.49);
                float span = clamp(.72*fwidth(seam),.016,.18);
                float fissure = (1.-smoothstep(.031-span,.031+span,seam))
                                * smoothstep(.24,.61,grain+split*.35)*coarseWeight;
                float checks = saturate((.26-grain)*4.) * smoothstep(.32,.63,teardrop) * coarseWeight;
                float veins = (grain-.5)*coarseWeight + fine*fineWeight*.66;
                float plate = smoothstep(.28,.81,patchiness+.25*split+.16*veins);
                // sRGB palette. Deep bark starts from Q01 bark_trunk #604d3d.
                float3 wood = lerp(float3(96,77,61),float3(146,128,109),plate)/255.;
                wood *= 1. + .21*split + .23*(teardrop-.5) + .34*veins - .39*fissure - .24*checks;
                float height = .0027*(teardrop-.5) + .0016*veins - .0037*fissure - .0016*checks;
                // Eccentric end grain in each oblique saw plane, a grey lip,
                // discontinuous radial checks and slight cross-saw scoring.
                float2 q = i.cut.xy;
                float age = i.cut.w;
                float radius = length((q-float2(.086,-.053))*float2(1.04,.95));
                float warped = radius + .021*sin(7.*q.x+3.*q.y) + .019*drift;
                float phase = warped * (13.8+age*5.) + .11*sin(23.*warped);
                float ringWidth = max(fwidth(phase),.005);
                float rings = (1.-smoothstep(.06,.27,abs(frac(phase)-.5)))
                              * (1.-smoothstep(.18,.85,ringWidth));
                float splitDistance = min(abs(q.x+.48*q.y+.012*sin(24.*q.y))+.6*max(0.,-q.y),
                                 abs(.38*q.x-q.y+.013*sin(13.*q.x))+.7*max(0.,q.x));
                float crack = (1.-smoothstep(.008,.015+fwidth(splitDistance),splitDistance))*
                              smoothstep(.14,.69,radius)*(1.-smoothstep(.04,.19,fwidth(splitDistance)));
                float score = dot(q,float2(22.,-49.));
                float saw = sin(score*6.2831853)*(1.-smoothstep(.14,.51,fwidth(score)));
                float3 heart = lerp(float3(201,160,113),float3(67,45,31),age*age);
                float3 sap = lerp(float3(243,214,168),float3(129,99,69),age);
                float3 end = lerp(heart,sap,smoothstep(.56,.87,warped))/255.;
                end *= 1. - .16*rings - .56*crack + .04*saw + .105*drift;
                float disk = smoothstep(.16,.76,i.cut.z);
                wood = lerp(wood,end,disk);
                height = lerp(height,.00012*saw-.00028*rings-.0007*crack,disk);
                float3 n = Relief(normalize(i.n),i.ws,height);
                half3 albedo = SRGBToLinear(saturate(wood));
                half3 sky = SampleSH(n);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws),i.ws,half4(1,1,1,1));
                half3 energy = sun.color;
                #if defined(UNITY_COLORSPACE_GAMMA)
                    sky = SRGBToLinear(sky);
                    energy = SRGBToLinear(energy);
                #endif
                half3 view = GetWorldSpaceNormalizeViewDir(i.ws);
                half3 h = SafeNormalize(view+sun.direction);
                half spec = (.012h + .013h*disk)*pow(saturate(dot(n,h)),17.);
                half3 direct = energy*(sun.distanceAttenuation*sun.shadowAttenuation*saturate(dot(n,sun.direction)));
                half3 color = albedo*sky*i.grain.z + (albedo+spec)*direct*lerp(.62,1.,i.grain.z);
                #if defined(UNITY_COLORSPACE_GAMMA)
                    color = LinearToSRGB(color);
                #endif
                return half4(MixFog(color,i.fog),1);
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
            #pragma fragment Depth
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightDirection;
            float3 _LightPosition;
            Output Cast(Input v)
            {
                Output o = Project(v);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 lightDir = SafeNormalize(_LightPosition - o.ws);
                #else
                    float3 lightDir = _LightDirection;
                #endif
                o.clip = ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(o.ws, o.n, lightDir)));
                return o;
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
            #pragma vertex Project
            #pragma fragment Depth
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Project
            #pragma fragment Normals
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            half4 Normals(Output o) : SV_Target
            {
                float3 n = normalize(o.n);
                #if defined(_GBUFFER_NORMALS_OCT)
                    return half4(PackFloat2To888(saturate(PackNormalOctQuadEncode(n)*.5+.5)),0);
                #else
                    return half4(n,0);
                #endif
            }
            ENDHLSL
        }
    }
    Fallback Off
}

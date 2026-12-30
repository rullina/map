Shader "Tavda3D/URP/SchoolL46"
{
    Properties
    {
        _Brick ("Masonry", 2D) = "white" {}
        _BrickNormal ("Masonry normal", 2D) = "bump" {}
        _Stone ("Concrete", 2D) = "white" {}
        _StoneNormal ("Concrete normal", 2D) = "bump" {}
        _Daylight ("TavdaDay", 2D) = "black" {}
        [HideInInspector] _HorizonColor ("Horizon", Color) = (.76,.86,.94,1)
        [HideInInspector] _GroundColor ("Ground", Color) = (.42,.45,.40,1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        ZWrite On
        Cull Back
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _Daylight_TexelSize;
            half4 _HorizonColor, _GroundColor;
        CBUFFER_END
        struct InVertex
        {
            float3 p : POSITION;
            float3 n : NORMAL;
            half4 tint : COLOR;
            float4 uv : TEXCOORD0;
        };
        struct Fragment
        {
            float4 pos : SV_POSITION;
            float3 ws : TEXCOORD0;
            half3 normal : TEXCOORD1;
            float4 uv : TEXCOORD2;
            half3 color : TEXCOORD3;
            half fog : TEXCOORD4;
        };
        Fragment Project(InVertex v)
        {
            Fragment o;
            o.ws = TransformObjectToWorld(v.p);
            o.pos = TransformWorldToHClip(o.ws);
            o.normal = TransformObjectToWorldNormal(v.n);
            o.uv = v.uv;
            o.color = SRGBToLinear(v.tint.rgb);
            o.fog = ComputeFogFactor(o.pos.z);
            return o;
        }
        half4 Depth(Fragment i) : SV_Target { return 0; }
        ENDHLSL
        Pass
        {
            Name "L46"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma editor_sync_compilation
            #pragma vertex Project
            #pragma fragment Shade
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            TEXTURE2D(_Brick); SAMPLER(sampler_Brick);
            TEXTURE2D(_BrickNormal); SAMPLER(sampler_BrickNormal);
            TEXTURE2D(_Stone); SAMPLER(sampler_Stone);
            TEXTURE2D(_StoneNormal); SAMPLER(sampler_StoneNormal);
            TEXTURE2D(_Daylight); SAMPLER(sampler_Daylight);
            static const float4 ReferenceSun = float4(.45,.72,.52,0);
            float4 CurrentSun()
            {
                return dot(_MainLightPosition.xyz, _MainLightPosition.xyz) > .5
                    ? _MainLightPosition : ReferenceSun;
            }
            #define _SunDir CurrentSun()
            #define _SolarPreview (dot(normalize(CurrentSun().xyz), normalize(ReferenceSun.xyz)) < .999999 ? 1.0 : 0.0)
            #include "../Shaders/TavdaDaylight.hlsl"
            #undef _SolarPreview
            #undef _SunDir

            // Approximate reflections of the existing modeled park row, using
            // tools/Park/crowns.json. Heights reference the current Q16 ground.
            static const float4 Park[14] = {
                float4(-635.83,26.968,-750.16,2.25), float4(-639.38,26.805,-751.19,1.92),
                float4(-642.41,26.968,-752.71,2.05), float4(-646.43,27.334,-753.31,2.12),
                float4(-649.17,26.178,-754.64,2.15), float4(-652.36,26.700,-755.29,2.42),
                float4(-656.54,26.173,-756.51,2.02), float4(-621.92,27.558,-746.60,2.73),
                float4(-612.47,27.204,-743.07,2.49), float4(-609.07,26.765,-742.32,2.25),
                float4(-606.23,27.196,-741.81,2.11), float4(-601.84,30.853,-739.49,2.34),
                float4(-598.52,30.029,-739.87,2.00), float4(-596.87,31.300,-738.47,2.36)
            };

            float3 Glaze(Fragment i, float3 V, float3 n, float3 t, float3 direct, float day)
            {
                float2 xy = i.uv.xy;
                float seed = i.uv.w;
                float3 id = frac((seed + float3(7,39,17)) * float3(.3149,.7391,.2137));
                float nv = saturate(dot(n,V));
                float2 slope = -float2(dot(t,V),V.y) / max(.24,nv);
                float2 behind = xy + slope*.105;
                float pixel = max(.0005,length(fwidth(behind)));
                float3 reflected = reflect(-V,normalize(n + t*.004*(id.x-.5)));
                float angular = length(fwidth(reflected));
                float3 sky = lerp(float3(.095,.117,.06),float3(.5,.67,.84),smoothstep(-.2,.08,reflected.y))*day;
                if (_Daylight_TexelSize.z > 8)
                    sky = TavdaSkyRadiance(reflected,clamp(log2(max(.01,angular*650)),.75,5.0));
                float coverage = 3;
                [loop] for (int j=0; j<14; ++j)
                {
                    float3 delta = Park[j].xyz-i.ws;
                    float3 toRay = delta-reflected*max(0,dot(reflected,delta));
                    toRay.y *= .81;
                    coverage = min(coverage,dot(toRay,toRay)/(Park[j].w*Park[j].w));
                }
                float leaf = .06*sin(163*reflected.x+13*reflected.y)*sin(112*reflected.y);
                sky = lerp(sky,float3(.052,.086,.025)*day, .83 * (1-smoothstep(.58,1.07,coverage+leaf)));
                float3 interior = i.color * (.18+.23*id.z) * day;
                if (i.uv.z < 3.5)
                {
                    // A common backing per opening, including all its sash lights.
                    float width = .16 + id.y*.29;
                    float edge = abs(behind.x-.53) - width + .04*sin(4*behind.y);
                    float fold = .74 + .21*cos(edge*79)*(1-smoothstep(.015,.045,pixel));
                    float3 cloth = lerp(float3(.79,.72,.61),float3(.46,.54,.52),id.y);
                    float mask = smoothstep(-pixel,pixel,edge);
                    if (id.x > .69)
                    {
                        mask = smoothstep(id.z-.01-pixel,id.z+.01+pixel,behind.y);
                        fold = .73 + .17*cos(behind.y*154)*(1-smoothstep(.008,.027,pixel));
                    }
                    interior = lerp(interior, cloth * fold * (.15*day + .18*direct), mask*.83);
                }
                else
                {
                    // Distant, unlettered shop interior behind the display case.
                    float2 back = xy + slope * float2(.43,.88);
                    float halfLight = smoothstep(.70,.76,back.y)*(1-smoothstep(.81,.87,back.y));
                    float shelf = .5 + .5*cos(22*back.y);
                    float stock = .43 + .57*abs(sin(back.x*20+id.z)*sin(back.x*11));
                    interior *= .46 + .52*stock + .17*shelf;
                    interior += float3(.12,.101,.073)*day*halfLight;
                    interior += float3(.051,.047,.037)*smoothstep(.42,.67,behind.y)*day;
                }
                float f = .044 + .956 * pow(1-nv,5);
                float3 result = lerp(interior,sky,2*f/(1+f));
                float rim = min(min(xy.x,1-xy.x),min(xy.y,1-xy.y));
                return result * (.68 + .32*smoothstep(.012,.073,rim));
            }

            half4 Shade(Fragment i) : SV_Target
            {
                float3 n = normalize(i.normal);
                float3 t = abs(n.y) > .7 ? float3(1,0,0) : normalize(cross(n,float3(0,1,0)));
                float3 b = cross(t,n);
                float3 local = i.ws - float3(-619,24,-656);
                float2 metres = float2(dot(local,t),dot(local,b));
                float3 V = GetWorldSpaceNormalizeViewDir(i.ws);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws),i.ws,half4(1,1,1,1));
                float3 energy = sun.color*sun.distanceAttenuation;
                float3 ambient = max(SampleSH(n),0);
                #if defined(UNITY_COLORSPACE_GAMMA)
                    energy = SRGBToLinear(energy);
                    ambient = SRGBToLinear(ambient);
                #endif
                float day = saturate(max(Luminance(ambient)/.16,Luminance(energy)));
                float3 direct = energy * sun.shadowAttenuation;
                float3 lit;
                if (i.uv.z > 2.5 && i.uv.z < 4.5)
                    lit = Glaze(i,V,n,t,direct*saturate(dot(sun.direction,n)),day);
                else
                {
                    float3 diffuse = i.color;
                    float sheen = .4;
                    if (i.uv.z > .5 && i.uv.z < 2.5)
                    {
                        bool brick = i.uv.z < 1.5;
                        float2 uv = metres / (brick ? 2.08 : 1.6);
                        float3 tile = brick ? SAMPLE_TEXTURE2D(_Brick,sampler_Brick,uv).rgb
                                            : SAMPLE_TEXTURE2D(_Stone,sampler_Stone,uv).rgb;
                        float3 bump = brick ? SAMPLE_TEXTURE2D(_BrickNormal,sampler_BrickNormal,uv).rgb
                                            : SAMPLE_TEXTURE2D(_StoneNormal,sampler_StoneNormal,uv).rgb;
                        float mottling = SAMPLE_TEXTURE2D(_Stone,sampler_Stone,metres*float2(.121,.075)).g;
                        #if defined(UNITY_COLORSPACE_GAMMA)
                            tile = SRGBToLinear(tile);
                            mottling = SRGBToLinear(mottling);
                        #endif
                        bump = bump*2-1;
                        n=normalize(n + (t*bump.x+b*bump.y)*.83);
                        diffuse *= clamp(tile*1.94,.38,1.6);
                        diffuse *= 1 + clamp((mottling-.515)*1.15,-.19,.13);
                        float grime = 1-smoothstep(21.9,23.1,i.ws.y);
                        diffuse *= 1 - .24*grime;
                        sheen = .035;
                    }
                    if (i.uv.z > 4.5)
                    {
                        float rib = metres.x/.102;
                        float fade = 1 - smoothstep(.19,.58,fwidth(rib));
                        diffuse *= .93 + .09*fade*cos(6.283185*rib);
                    }
                    float ndl = saturate(dot(n,sun.direction));
                    float spec = pow(saturate(dot(n, SafeNormalize(V+sun.direction))),38)*sheen;
                    float3 sky = ambient + float3(.038,.040,.042)*day*(1-abs(n.y));
                    lit = diffuse*(sky + direct*ndl*.78) + direct*ndl*spec*.19;
                }
                #if defined(UNITY_COLORSPACE_GAMMA)
                    lit = LinearToSRGB(lit);
                #endif
                return half4(MixFog(lit,i.fog),1);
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
            Fragment Shadow(InVertex v)
            {
                Fragment o = Project(v);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 dir = SafeNormalize(_LightPosition-o.ws);
                #else
                    float3 dir = _LightDirection;
                #endif
                o.pos = ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(o.ws,o.normal,dir)));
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
    }
    Fallback Off
}

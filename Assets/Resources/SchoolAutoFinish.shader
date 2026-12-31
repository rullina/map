Shader "Tavda3D/URP/SchoolAutoFinish"
{
    Properties
    {
        [NoScaleOffset] _Daylight ("TavdaDay linear panorama", 2D) = "black" {}
        [HideInInspector] _HorizonColor ("Horizon", Color) = (.76,.86,.94,1)
        [HideInInspector] _GroundColor ("Ground", Color) = (.42,.45,.40,1)
        [HideInInspector] _Shell ("Half width, roof, half length, id", Vector) = (.9,1.47,2.12,1)
        [HideInInspector] _Glass ("Glazing", Float) = 0
        [HideInInspector] _Roughness ("Roughness", Float) = .30
        [HideInInspector] _Metallic ("Paint metallic", Float) = .22
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" "DisableBatching"="True" }
        ZWrite On
        Cull Back
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _Shell;
            half4 _HorizonColor, _GroundColor;
            float _Glass, _Roughness, _Metallic;
        CBUFFER_END
        struct InVertex { float4 p : POSITION; float3 n : NORMAL; half4 tint : COLOR; };
        float4 DepthPosition(InVertex v) : SV_POSITION { return TransformObjectToHClip(v.p.xyz); }
        half4 Depth() : SV_Target { return 0; }
        ENDHLSL
        Pass
        {
            Name "Road finish"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma editor_sync_compilation
            #pragma vertex Project
            #pragma fragment Shade
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            TEXTURE2D(_Daylight); SAMPLER(sampler_Daylight);
            static const float4 ReferenceSun = float4(.45,.72,.52,0);
            float4 CurrentSun()
            {
                return dot(_MainLightPosition.xyz,_MainLightPosition.xyz) > .5 ? _MainLightPosition : ReferenceSun;
            }
            #define _SunDir CurrentSun()
            #define _SolarPreview (dot(normalize(CurrentSun().xyz),normalize(ReferenceSun.xyz)) < .999999 ? 1.0 : 0.0)
            #include "../Shaders/TavdaDaylight.hlsl"
            #undef _SolarPreview
            #undef _SunDir

            struct Body
            {
                float4 pos : SV_POSITION;
                float3 local : TEXCOORD0;
                float3 ws : TEXCOORD1;
                float3 n : TEXCOORD2;
                half3 tint : TEXCOORD3;
                half fog : TEXCOORD4;
            };
            Body Project(InVertex v)
            {
                Body o;
                o.local = v.p.xyz;
                o.ws = TransformObjectToWorld(o.local);
                o.pos = TransformWorldToHClip(o.ws);
                o.n = TransformObjectToWorldNormal(v.n);
                o.tint = SRGBToLinear(v.tint.rgb);
                o.fog = ComputeFogFactor(o.pos.z);
                return o;
            }

            float RandomCell(float2 p)
            {
                float3 q = frac(p.xyx * float3(.1031,.1030,.0973));
                q += dot(q, q.yzx + 33.33);
                return frac((q.x+q.y)*q.z);
            }
            float Noise(float2 p)
            {
                float2 a = floor(p), f = frac(p);
                f = f*f*(3-2*f);
                return lerp(lerp(RandomCell(a),RandomCell(a+float2(1,0)),f.x),
                            lerp(RandomCell(a+float2(0,1)),RandomCell(a+1),f.x),f.y);
            }

            // Local Grove/audit.json stems around the parking row. Heights and
            // radii approximate the canopy envelope, without a cubemap capture.
            static const float4 Crowns[12] = {
                float4(16.15,8.29,58.59,3.24), float4(8.63,4.31,39.79,1.79),
                float4(10.35,4.28,39.77,1.60), float4(11.83,5.61,40.15,2.83),
                float4(-31.01,8.17,28.82,3.21), float4(5.32,4.26,35.17,1.47),
                float4(11.72,5.98,35.78,2.48), float4(-35.35,6.13,26.82,2.43),
                float4(18.73,5.73,34.63,2.68), float4(5.46,5.94,29.71,2.28),
                float4(-40.11,6.39,26.31,3.14), float4(-21.07,7.42,67.86,3.13)
            };

            float3 Surround(float3 ws, float3 R, float rough, float footprint)
            {
                float3 sky = TavdaSkyRadiance(R, .37 + 8.2 * rough);
                float3 p = ws - float3(-1219,35,-356);
                float r2 = 1.6, stem = 0;
                float2 detail = 0;
                float blur = .045;
                // Tangent-plane distances keep parallax stable across doors.
                float3 tangent = SafeNormalize(float3(R.z,0,-R.x));
                float3 up = cross(R,tangent);
                [loop] for (int k=0; k<12; ++k)
                {
                    float4 tree = Crowns[k];
                    float3 d = tree.xyz - p;
                    float t = dot(d,R);
                    if (t <= 0) continue;
                    float2 uv = float2(dot(d,tangent),.90*dot(d,up))/tree.w;
                    float gap = dot(uv,uv);
                    float w = clamp((footprint + .10*rough*rough)*t/tree.w,.022,.5);
                    stem = max(stem, (1-smoothstep(.025-w,.05+w,abs(uv.x))) *
                               smoothstep(.23,.78,uv.y) * (1-smoothstep(1.77,2.08,uv.y)) * saturate(.052/w));
                    if (gap < r2) { r2=gap; detail=uv+tree.xz; blur=w; }
                }
                sky = lerp(sky,float3(.070,.057,.042),stem*.66);
                if (r2 < 1.6)
                {
                    float bunch = Noise(detail*3.6);
                    float leaf = lerp(Noise(detail*16), .5, smoothstep(.018,.092,blur));
                    float edge = r2 + .52*(bunch-.5) + .42*(leaf-.5);
                    float mask = (1-smoothstep(.74-blur,1.07+blur,edge)) * (.71 + .25*leaf);
                    sky = lerp(sky,lerp(float3(.026,.050,.021),float3(.136,.178,.064),bunch),mask);
                }
                // Local road and verge below the horizon.
                return lerp(sky,float3(.154,.135,.099) + .026 * saturate(R.y+1),
                            smoothstep(.01,.27,-R.y)*.68);
            }

            // Opaque backing only. Offset silhouettes into the cabin so a
            // headrest and the far pillar shift behind the existing seals.
            float3 Cabin(float3 p, float3 V, float3 tint, float day, bool side)
            {
                float span = max(.28, abs(side ? V.x : V.z));
                float3 back = p - V * ((side ? .38 : .55) / span);
                float2 q = float2(side ? back.z / _Shell.z : back.x / _Shell.x, back.y / _Shell.y);
                float x = abs(q.x) - (side ? .227 : .46);
                float head = 1-smoothstep(.68,1.16,length(float2(x/(side ? .080 : .20),(q.y-.75)/.080)));
                float shoulder = (1-smoothstep(.61,.69,q.y)) * (1-smoothstep(.11,.20,abs(x)));
                float3 farWall = p - V * ((side ? 1.37 : 1.75) / span);
                float y = farWall.y / _Shell.y;
                float farX = side ? farWall.z / _Shell.z : farWall.x / _Shell.x;
                float through = smoothstep(.57,.65,y) * (1-smoothstep(.87,.94,y));
                through *= 1-smoothstep(side ? .40 : .62,side ? .54 : .81,abs(farX));
                if (side) through *= smoothstep(.018,.065,abs(farX+.021));
                float3 cabin = tint * float3(.64,.45,.33) + float3(.069,.079,.075)*through;
                return cabin * (1 - .72*max(head,shoulder)) * day;
            }

            // Narrow clearcoat sun lobe with a finite minimum width.
            float Highlight(float3 N, float3 V, float3 L, float rough, float pixel)
            {
                float3 H = SafeNormalize(V+L);
                float NH = saturate(dot(N,H));
                float a2 = max(.0018,rough*rough*rough*rough + .065*pixel*pixel);
                float d = 1 + NH*NH*(a2-1);
                float F = .041 + .959*pow(1-saturate(dot(H,V)),5);
                float visibility = saturate(dot(N,L)) / max(.14,4*dot(V,N));
                float term = F*a2*visibility / max(.000001,3.14159*d*d);
                return term/(1 + term*.89);
            }

            half4 Shade(Body i) : SV_Target
            {
                float3 N = normalize(i.n);
                float3 V = GetWorldSpaceNormalizeViewDir(i.ws);
                float3 R = reflect(-V,N);
                float grazing = pow(1-saturate(dot(N,V)),5);
                float pixel = min(.21,max(length(ddx(R)),length(ddy(R))));
                float3 p = i.local;
                float2 body = float2(p.z + .67*p.x,p.y) + _Shell.w*.83;
                float detail = 1 - smoothstep(.003,.014,length(fwidth(body)));
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws),i.ws,half4(1,1,1,1));
                float3 energy = sun.color*sun.distanceAttenuation;
                float3 ambient = max(SampleSH(N),0);
                #if defined(UNITY_COLORSPACE_GAMMA)
                    energy = SRGBToLinear(energy);
                    ambient = SRGBToLinear(ambient);
                #endif
                float day = saturate(max(Luminance(ambient)/.16,Luminance(energy)));
                float3 direct = energy*sun.shadowAttenuation;
                float3 reflection = Surround(i.ws,R,_Roughness,pixel)*day;
                float3 lit;
                float shine = 1;
                if (_Glass > .5)
                {
                    // All six shells have |normalOS.x| above .90 at the sides
                    // and below .09 on both screens. Keep it viewer-independent.
                    bool side = abs(TransformWorldToObjectDir(N).x) > .5;
                    float3 interior = Cabin(p,TransformWorldToObjectDir(V),i.tint,day,side);
                    float f = .043 + .957*grazing;
                    float film = 1-smoothstep(.87,.957,p.y+.016*Noise(body*27));
                    lit = lerp(interior,reflection*float3(.94,1,.988),2*f/(1+f));
                    lit = lerp(lit,float3(.158,.136,.099)*day,.076*film);
                    shine = .82;
                }
                else
                {
                    // UV0 is empty on V01. Work in local metres. The wheel
                    // centres sit at +/- .594 of half length and 305 mm up.
                    float2 wheel = float2(abs(p.z)-.594*_Shell.z,p.y-.305);
                    float spray = 1-smoothstep(.32,.60,length(wheel));
                    float trail = Noise(body*float2(16,3.5));
                    float splash = Noise(body*float2(44,23));
                    float belt = 1-smoothstep(.19,.57,p.y + .093*(trail-.5));
                    float dirt = saturate(.61*belt + .43*spray) * (.33 + .38*trail + .29*splash);
                    float fleck = (Noise(body*146)-.5) * detail;
                    float3 pigment = lerp(i.tint,float3(.184,.141,.097),dirt*(.34+.19*fleck));
                    float under = .63 + .37*smoothstep(.15,.52,p.y);
                    float3 diffuse = pigment*(ambient + .81*direct*saturate(dot(N,sun.direction))) * under;
                    float3 f0 = .039 + .24*_Metallic*i.tint;
                    float3 coat = lerp(f0,1,grazing);
                    shine = 1 - .78*dirt;
                    lit = lerp(diffuse,reflection,coat*shine);
                    lit += reflection * (.014 + .027*fleck) * _Metallic * shine;
                }
                lit += direct * (Highlight(N,V,sun.direction,_Roughness,pixel) * shine);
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

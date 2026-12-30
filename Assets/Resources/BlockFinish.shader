Shader "Tavda3D/URP/BlockFinish"
{
    Properties
    {
        _Stucco ("Stucco", 2D) = "white" {}
        _StuccoNormal ("Stucco GL normal", 2D) = "bump" {}
        [HideInInspector] _StuccoGain ("Stucco gain", Vector) = (1,1,1,0)
        _Siding ("Siding", 2D) = "white" {}
        _SidingNormal ("Siding GL normal", 2D) = "bump" {}
        [HideInInspector] _SidingGain ("Siding gain", Vector) = (1,1,1,0)
        _Concrete ("Concrete", 2D) = "white" {}
        _ConcreteNormal ("Concrete GL normal", 2D) = "bump" {}
        [HideInInspector] _ConcreteGain ("Concrete gain", Vector) = (1,1,1,0)
        _Brick ("Brick", 2D) = "white" {}
        _BrickNormal ("Brick GL normal", 2D) = "bump" {}
        [HideInInspector] _BrickGain ("Brick gain", Vector) = (1,1,1,0)
        _Zinc ("Zinc", 2D) = "white" {}
        _ZincNormal ("Zinc GL normal", 2D) = "bump" {}
        [HideInInspector] _ZincGain ("Zinc gain", Vector) = (1,1,1,0)
        _Enamel ("Enamel", 2D) = "white" {}
        _EnamelNormal ("Enamel GL normal", 2D) = "bump" {}
        [HideInInspector] _EnamelGain ("Enamel gain", Vector) = (1,1,1,0)
        _Tar ("Tar", 2D) = "white" {}
        _TarNormal ("Tar GL normal", 2D) = "bump" {}
        [HideInInspector] _TarGain ("Tar gain", Vector) = (1,1,1,0)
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
            float4 _StuccoGain, _SidingGain, _ConcreteGain, _BrickGain, _ZincGain, _EnamelGain, _TarGain;
            float4 _Daylight_TexelSize;
            half4 _HorizonColor, _GroundColor;
        CBUFFER_END
        struct InVertex
        {
            float4 p : POSITION;
            float3 n : NORMAL;
            float4 tint : COLOR;
            float2 uv : TEXCOORD0;
            float2 data : TEXCOORD1;
        };
        struct Fragment
        {
            float4 pos : SV_POSITION;
            float3 ws : TEXCOORD0;
            float3 normal : TEXCOORD1;
            float2 uv : TEXCOORD2;
            half3 color : TEXCOORD3;
            half fog : TEXCOORD4;
            nointerpolation float3 meta : TEXCOORD5; // surface ID, owner seed, storey height
        };

        Fragment Project(InVertex v)
        {
            Fragment o;
            o.ws = TransformObjectToWorld(v.p.xyz);
            o.pos = TransformWorldToHClip(o.ws);
            o.normal = TransformObjectToWorldNormal(v.n);
            o.meta = float3(round(saturate(v.tint.a) * 255.0), v.data);
            o.color = SRGBToLinear(v.tint.rgb);
            o.fog = ComputeFogFactor(o.pos.z);
            o.uv = v.uv;
            // Roof triangles have distinct local origins. Use one ridge axis on
            // both pitches, metric U across the sheets and V up the slope.
            if (o.meta.x == 4 || o.meta.x == 12)
            {
                float3 N = o.normal;
                o.uv = o.ws.xz;
                if (o.meta.x == 4 && abs(N.y) < .99999)
                {
                    float3 U = normalize(float3(N.z,0,-N.x));
                    U *= (U.x + .3 * U.z < 0) ? -1 : 1;
                    float3 V = normalize(float3(0,1,0) - N * N.y);
                    o.uv = float2(dot(o.ws,U), dot(o.ws,V));
                }
            }
            return o;
        }
        float4 DepthPosition(InVertex v) : SV_POSITION { return TransformObjectToHClip(v.p.xyz); }
        half4 Depth() : SV_Target { return 0; }
        ENDHLSL
        Pass
        {
            Name "BlockFinish"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma editor_sync_compilation
            #pragma vertex Project
            #pragma fragment Shade
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            // All tiles share repeat, trilinear and anisotropic filtering.
            SAMPLER(sampler_Stucco);
            TEXTURE2D(_Stucco); TEXTURE2D(_StuccoNormal);
            TEXTURE2D(_Siding); TEXTURE2D(_SidingNormal);
            TEXTURE2D(_Concrete); TEXTURE2D(_ConcreteNormal);
            TEXTURE2D(_Brick); TEXTURE2D(_BrickNormal);
            TEXTURE2D(_Zinc); TEXTURE2D(_ZincNormal);
            TEXTURE2D(_Enamel); TEXTURE2D(_EnamelNormal);
            TEXTURE2D(_Tar); TEXTURE2D(_TarNormal);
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

            struct Metric
            {
                float2 uv, dx, dy;
            };

            float3 Decode(float3 rgb)
            {
                #if defined(UNITY_COLORSPACE_GAMMA)
                    return SRGBToLinear(rgb);
                #else
                    return rgb;
                #endif
            }

            // Calculate gradients before diverging on primitive ID. Only fetch
            // the active pair. Normals are raw OpenGL RGB in linear textures.
            float3 Detail(TEXTURE2D(a), TEXTURE2D(n), float4 gain, Metric m,
                          float2 offset, float metres, out float2 slope)
            {
                float2 uv = m.uv / metres + offset;
                float2 du = m.dx / metres, dv = m.dy / metres;
                float3 color = SAMPLE_TEXTURE2D_GRAD(a, sampler_Stucco, uv, du, dv).rgb;
                float3 bump = SAMPLE_TEXTURE2D_GRAD(n, sampler_Stucco, uv, du, dv).rgb * 2 - 1;
                slope = bump.xy * (gain.w / max(.65,bump.z));
                return clamp(Decode(color) * gain.rgb, .30, 1.78);
            }

            float Stain(Metric m, float2 offset, float2 scale)
            {
                float3 s = SAMPLE_TEXTURE2D_GRAD(_Concrete, sampler_Stucco, m.uv * scale + offset,
                                                  m.dx * scale, m.dy * scale).rgb;
                return clamp(Decode(s).g * _ConcreteGain.y - 1, -.38, .31);
            }

            float Joint(float metres, float repeatMetres, float radius, float pixel)
            {
                float dist = abs(frac(metres / repeatMetres + .5) - .5) * repeatMetres;
                float blur = max(.0002, .62 * pixel);
                return (1 - smoothstep(radius - blur, radius + blur, dist)) * saturate(radius / blur);
            }

            float3 Glaze(Fragment i, float3 N, float3 V, float3 T, float3 direct, float day, float pixel)
            {
                bool shop = i.meta.x == 13;
                float3 id = frac(i.meta.y * float3(53.41, 127.7, 289.3));
                float facing = saturate(dot(V,N));
                float3 R = reflect(-V, N);
                float3 sky;
                if (_Daylight_TexelSize.z > 8)
                    sky = TavdaSkyRadiance(R, 1.5 + 1.8 * id.y);
                else
                    sky = lerp(float3(.15,.16,.13), float3(.51,.66,.81), smoothstep(-.16,.24,R.y));
                sky *= day;

                // A distant irregular treeline stays continuous across adjacent
                // panes. The depth and species mix are illustrative.
                float3 q = i.ws + R * (19 / max(.50, facing));
                float p = dot(q.xz, float2(.76, .61));
                float crown = .13 + .061 * sin(p * .74) + .033 * sin(p * 1.63) + .015 * sin(p * 4.1);
                float trees = (1 - smoothstep(crown - .045, crown + .04, R.y)) * smoothstep(-.42,-.045,R.y);
                sky = lerp(sky, float3(.046,.081,.043) * day, .77 * trees);
                sky *= float3(.91,1,.97);

                // The backing moves a little behind the glass as the eye moves.
                float2 slope = float2(dot(V,T), V.y) / max(.36,facing);
                float2 back = i.uv - slope * float2(.25,.108);
                float3 room = i.color * ((.16 + .25 * id.z) * day);
                float aa = max(.006,pixel);
                if (shop)
                {
                    float2 store = float2(dot(i.ws,T) - .8 * slope.x, i.uv.y - .39 * slope.y);
                    float mullion = Joint(store.x + id.x, 1.61, .055, aa);
                    float transom = smoothstep(.68 - aa,.74 + aa,store.y);
                    room *= .71 + .45 * transom - .40 * mullion;
                    room += float3(.10,.092,.074) * (day * transom * (1 - mullion));
                }
                else
                {
                    float edge = abs(back.x - .51) - (.12 + .40 * id.y) + .034 * sin(4 * back.y + id.z);
                    float fold = .72 + .18 * cos(58 * edge) * (1 - smoothstep(.019,.065,aa));
                    float coverage = smoothstep(-aa, aa, edge);
                    if (id.x > .65)
                    {
                        float drop = .18 + .7 * id.z;
                        coverage = smoothstep(drop - aa, drop + aa, back.y);
                        fold = .72 + .13 * cos(127 * back.y) * (1 - smoothstep(.009,.032,aa));
                    }
                    float3 cloth = lerp(float3(.72,.62,.47), float3(.44,.56,.53), id.y);
                    float3 transmitted = cloth * fold * (.14 * day + .16 * direct);
                    room = lerp(room, transmitted, coverage * (id.x < .20 ? .07 : .86));
                }

                float f = .044 + .956 * pow(1 - facing, 5);
                float3 glass = lerp(room, sky, (2 * f) / (1 + f));
                float2 edgeUV = min(i.uv, 1 - i.uv);
                float rim = smoothstep(.005 - aa, .052 + aa, min(edgeUV.x,edgeUV.y));
                return glass * (.71 + .29 * rim);
            }

            half4 Shade(Fragment i) : SV_Target
            {
                float k = i.meta.x;
                float seed = i.meta.y;
                float2 phase = frac(float2(23.77, 31.17) * seed);
                float3 N = normalize(i.normal);
                float3 V = GetWorldSpaceNormalizeViewDir(i.ws);
                Metric m;
                m.uv = i.uv;
                m.dx = ddx(i.uv);
                m.dy = ddy(i.uv);
                float2 pixel = abs(m.dx) + abs(m.dy);
                float3 dPdx = ddx(i.ws), dPdy = ddy(i.ws);
                float orient = sign(m.dx.x * m.dy.y - m.dx.y * m.dy.x);
                float3 T = SafeNormalize((dPdx * m.dy.y - dPdy * m.dx.y) * orient);
                float3 B = SafeNormalize((dPdy * m.dx.x - dPdx * m.dy.x) * orient);

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws), i.ws, half4(1,1,1,1));
                float3 energy = Decode(sun.color * sun.distanceAttenuation);
                float3 ambient = Decode(max(SampleSH(N), 0));
                float day = saturate(max(Luminance(ambient) / .16, Luminance(energy)));
                float3 direct = energy * sun.shadowAttenuation;
                float3 lit;
                UNITY_BRANCH if (k == 7 || k == 13)
                {
                    lit = Glaze(i, N, V, T, direct * saturate(dot(N,sun.direction)), day, max(pixel.x,pixel.y));
                }
                else
                {
                    float3 baseColor = i.color;
                    float3 tile = 1;
                    float2 relief = 0;
                    float sheen = .017;
                    float broad = 0;
                    float drip = 0;
                    UNITY_BRANCH if (k <= 3 || k == 9 || k == 10)
                    {
                        // V starts at each wall, plinth or door. Damp patches
                        // and narrow wash marks have different spatial scales.
                        broad = Stain(m, phase.yx, float2(.119,.142));
                        drip = Stain(m, phase, float2(.84,.051));
                        float height = (k == 3 ? .64 : .27) * clamp(1 + 2 * broad - drip, .48, 1.75);
                        float damp = 1 - smoothstep(.015, height + .08, m.uv.y);
                        float dirt = saturate(.25 + .29 * seed - 1.7 * drip - .5 * broad);
                        float amount = damp * (.41 + .54 * dirt);
                        float3 wash = (k == 10) ? float3(.84,.45,.26) : float3(.62,.58,.49);
                        baseColor *= lerp(1, wash, amount);
                        baseColor *= 1 + clamp(.69 * broad + .33 * drip, -.21, .15);
                    }

                    UNITY_BRANCH if (k == 0)
                    {
                        tile = Detail(_Stucco, _StuccoNormal, _StuccoGain, m, phase, 1.58, relief);
                        // Rain streaks below the head of each floor.
                        float floorM = clamp(i.meta.z, 2.2, 4.8);
                        float fall = frac(m.uv.y / floorM);
                        float run = saturate((.92 - fall) * 5) * smoothstep(.27,.70,fall);
                        tile = max(.36, 1 + 1.77 * (tile - 1));
                        tile *= 1 + run * clamp(.57 * drip, -.16,.05);
                    }
                    else if (k == 1 || k == 9)
                    {
                        Metric grain = m;
                        if (k == 9)
                        {
                            grain.uv = m.uv.yx;
                            grain.dx = m.dx.yx;
                            grain.dy = m.dy.yx;
                        }
                        tile = Detail(_Siding, _SidingNormal, _SidingGain, grain, phase, k == 9 ? 1.93 : 2.82, relief);
                        if (k == 9) relief = relief.yx;
                        tile = lerp(1, lerp(tile, Luminance(tile).xxx, .26), .79);
                        sheen = .037;
                    }
                    else if (k == 2)
                    {
                        tile = Detail(_Brick, _BrickNormal, _BrickGain, m, phase, 2.08, relief);
                        float mortar = smoothstep(1.14,1.40,tile.r);
                        baseColor = lerp(baseColor, Luminance(baseColor).xxx, .54 * mortar);
                    }
                    else if (k == 3 || k == 11)
                    {
                        tile = Detail(_Concrete, _ConcreteNormal, _ConcreteGain, m, phase, 2.12, relief);
                        if (k == 3)
                        {
                            float seam = Joint(m.uv.x + .48 * seed, 2.38, .009, pixel.x);
                            tile *= 1 - .34 * seam;
                        }
                    }
                    else if (k == 4)
                    {
                        tile = Detail(_Zinc, _ZincNormal, _ZincGain, m, phase, 2.20, relief);
                        float u = m.uv.x + seed;
                        float fold = Joint(u, .59, .011, pixel.x);
                        float lip = Joint(u - .012, .59, .007, pixel.x);
                        tile *= 1 - .36 * fold + .17 * lip;
                        relief.x += .48 * (lip - fold);
                        sheen = .20;
                    }
                    else if (k == 5 || k == 6 || k == 10)
                    {
                        tile = Detail(_Enamel, _EnamelNormal, _EnamelGain, m, phase, .75, relief);
                        sheen = k == 6 ? .098 : .137;
                        if (k == 10)
                        {
                            float fade = 1 - smoothstep(.022,.068,pixel.x);
                            float angle = 6.2831853 * m.uv.x / .113;
                            tile *= 1 - .092 * fade * cos(angle);
                            relief.x += .21 * fade * sin(angle);
                            tile *= 1 - .29 * Joint(m.uv.y - .19, 1.94, .013, pixel.y);
                        }
                    }
                    else if (k == 12)
                    {
                        tile = Detail(_Tar, _TarNormal, _TarGain, m, phase, 3.15, relief);
                        tile = lerp(1, tile, .54);
                        tile *= 1 - .18 * Joint(m.uv.x + seed, .94, .018, pixel.x);
                    }
                    else // 8, inset perimeter directly behind frames and doors
                    {
                        baseColor *= .51;
                        sheen = 0;
                    }

                    float3 bumpN = normalize(N + relief.x * T + relief.y * B);
                    float NL = saturate(dot(bumpN, sun.direction));
                    float spec = pow(saturate(dot(bumpN, SafeNormalize(V + sun.direction))), 42);
                    float3 sky = ambient + float3(.038,.040,.042) * day * (1 - abs(N.y));
                    lit = saturate(baseColor * tile) * (sky + direct * NL * .78);
                    lit += direct * (NL * spec * sheen);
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

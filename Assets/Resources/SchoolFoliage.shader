Shader "Tavda3D/URP/SchoolFoliage"
{
    Properties
    {
        _BaseMap ("Surface", 2D) = "white" {}
        _Tint ("Linear tint", Vector) = (1,1,1,1)
        _Cutoff ("Leaf alpha threshold", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "TransparentCutout" "Queue" = "AlphaTest" }
        Cull Off
        ZWrite On

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        TEXTURE2D(_BaseMap);
        SAMPLER(sampler_BaseMap);
        CBUFFER_START(UnityPerMaterial)
            float4 _Tint;
            float _Cutoff;
        CBUFFER_END

        struct Vertex
        {
            float3 positionOS : POSITION;
            float3 normalOS : NORMAL;
            half4 color : COLOR;
            float2 uv : TEXCOORD0;
        };
        struct Varyings
        {
            float4 positionCS : SV_POSITION;
            float3 positionWS : TEXCOORD0;
            half3 normalWS : TEXCOORD1;
            float2 uv : TEXCOORD2;
            half4 color : TEXCOORD3;
            half fog : TEXCOORD4;
            nointerpolation float4 spray : TEXCOORD5; // Tile centre, near and far cutoff offsets.
        };

        Varyings Project(Vertex v)
        {
            Varyings o;
            o.positionWS = TransformObjectToWorld(v.positionOS);
            o.positionCS = TransformWorldToHClip(o.positionWS);
            o.normalWS = TransformObjectToWorldNormal(v.normalOS);
            o.fog = ComputeFogFactor(o.positionCS.z);
            o.color = v.color;
            o.uv = v.uv;
            // SchoolGrove.YardRanges pins this origin for the static, adaptive and far
            // draws. CorridorGreen and SchoolAvenue reuse the atlas at other anchors.
            o.spray = 0;
            float3 anchor = GetAbsolutePositionWS(TransformObjectToWorld(float3(0,0,0)));
            if (abs(_Cutoff - .395) < .006 && all(abs(anchor - float3(-1219,35,-356)) < .001)
                && any(abs(v.uv - float2(.875, .75)) > .0001))
            {
                // Every V16 triangle occupies one tile. Five dense sprays, two
                // sparse sprays, then one blade. The constant UV above is wood.
                float2 cell = floor(v.uv * float2(4,2));
                float tile = cell.x + 4 * cell.y;
                o.spray.xy = (cell + .5) * float2(.25,.5);
                o.spray.zw = tile < 5 ? float2(.18,.065) :
                             tile < 7 ? float2(.10,.015) : float2(.07,.07);
            }
            return o;
        }

        struct LeafSurface
        {
            half4 tex;
            half4 group;
            half coarse;
        };

        LeafSurface Surface(Varyings i, bool daylight)
        {
            LeafSurface s;
            s.tex = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv);
            s.group = 0;
            s.coarse = 0;
            half coverage = s.tex.a;
            float cutoff = _Cutoff;
            UNITY_BRANCH
            if (i.spray.z > 0)
            {
                // RMS footprint in grove1.png texels. Blend to a local group before
                // implicit mips start averaging neighbouring sprays together.
                float2 dx = ddx(i.uv), dy = ddy(i.uv);
                float span = 512 * sqrt(.5 * (dot(dx, dx) + dot(dy, dy)));
                s.coarse = smoothstep(8.0, 32.0, span);
                cutoff += lerp(i.spray.z, i.spray.w, s.coarse);
                if (daylight || s.coarse > 0)
                {
                    // A 4 x 8 tile at mip 5. Clamp to its texel centres and fade
                    // the missing outer taps to empty space instead of other tiles.
                    float2 delta = (i.uv - i.spray.xy) * 16;
                    float2 bound = float2(1.5, 3.5);
                    float2 groupUV = i.spray.xy + clamp(delta, -bound, bound) / 16;
                    s.group = SAMPLE_TEXTURE2D_LOD(_BaseMap, sampler_BaseMap, groupUV, 5);
                    half2 border = saturate(bound + 1 - abs(delta));
                    half fill = s.group.a * border.x * border.y;
                    coverage = lerp(coverage, fill, s.coarse);
                }
            }
            clip(coverage * i.color.a - cutoff);
            return s;
        }

        half4 Depth(Varyings i) : SV_Target
        {
            Surface(i, false);
            return 0;
        }
        ENDHLSL

        Pass
        {
            Name "SchoolDaylight"
            Tags { "LightMode" = "UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma editor_sync_compilation
            #pragma vertex Project
            #pragma fragment Daylight
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            half4 Daylight(Varyings i, FRONT_FACE_TYPE face : FRONT_FACE_SEMANTIC) : SV_Target
            {
                LeafSurface surface = Surface(i, true);
                #if defined(UNITY_COLORSPACE_GAMMA)
                    surface.tex.rgb = SRGBToLinear(surface.tex.rgb);
                    surface.group.rgb = SRGBToLinear(surface.group.rgb);
                #endif
                half3 n = SafeNormalize(i.normalWS) * IS_FRONT_VFACE(face, 1, -1);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS), i.positionWS, half4(1,1,1,1));
                half3 sky = SampleSH(n);
                half3 energy = sun.color;
                #if defined(UNITY_COLORSPACE_GAMMA)
                    sky = SRGBToLinear(sky);
                    energy = SRGBToLinear(energy);
                #endif
                half3 direct = energy * (sun.distanceAttenuation * sun.shadowAttenuation);
                half ndl = dot(n, sun.direction);
                half3 response = saturate(ndl);
                half3 reflectance = surface.tex.rgb;
                UNITY_BRANCH
                if (i.spray.z > 0)
                {
                    // Remove neutral sRGB 227 padding from the straight-alpha colour.
                    // Green separates the painted wood from blades. Red minus blue
                    // follows dry edges, and local alpha measures cover within a spray.
                    half4 leaf = lerp(surface.tex, surface.group, surface.coarse);
                    reflectance = saturate(.768h + (leaf.rgb - .768h) / max(leaf.a, .4h));
                    half blade = smoothstep(.45h, .61h, reflectance.g);
                    half dry = saturate((reflectance.r - reflectance.b) * 1.8h);
                    half open = saturate(1.18h - 1.24h * surface.group.a
                                         + 1.5h * (reflectance.g - surface.group.g));
                    half3 view = GetWorldSpaceNormalizeViewDir(i.positionWS);
                    half phase = saturate(dot(view, -sun.direction));
                    phase *= phase;
                    half3 filterColor = lerp(half3(.96h,1.02h,.66h), half3(1.12h,.91h,.48h), dry);

                    // Thin blades admit diffuse sky from the opposite hemisphere.
                    half3 reverseSky = SampleSH(-n);
                    #if defined(UNITY_COLORSPACE_GAMMA)
                        reverseSky = SRGBToLinear(reverseSky);
                    #endif
                    sky = lerp(sky, reverseSky * filterColor, blade * (.12h + .16h * open));
                    sky *= .86h + .36h * open;

                    // Keep both reflected and transmitted sunlight under the same shadow.
                    half diffuse = saturate(.78h * ndl + .22h) * (.85h + .34h * open);
                    half through = saturate(.15h - .85h * ndl) * blade
                                 * (.28h + .34h * open + .32h * phase * phase);
                    response = diffuse + filterColor * through;
                }
                else if (_Cutoff > 0 && any(abs(i.uv - float2(.875, .75)) > .0001))
                {
                    half3 view = GetWorldSpaceNormalizeViewDir(i.positionWS);
                    half through = saturate(-ndl) * (.24h + .38h * pow(saturate(dot(view, -sun.direction)), 4));
                    response = saturate(ndl * .72h + .28h) + half3(1.08h,.94h,.48h) * through;
                }
                half3 albedo = reflectance * i.color.rgb * _Tint.rgb;
                half3 lit = albedo * (sky + direct * response);
                #if defined(UNITY_COLORSPACE_GAMMA)
                    lit = LinearToSRGB(lit);
                #endif
                return half4(MixFog(lit, i.fog), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ColorMask 0
            ZTest LEqual
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Shadow
            #pragma fragment Depth
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightDirection;
            float3 _LightPosition;

            Varyings Shadow(Vertex v)
            {
                Varyings o = Project(v);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 dir = SafeNormalize(_LightPosition - o.positionWS);
                #else
                    float3 dir = _LightDirection;
                #endif
                float3 n = dot(dir, o.normalWS) < 0 ? -o.normalWS : o.normalWS;
                o.positionCS = ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(o.positionWS, n, dir)));
                return o;
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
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
            Tags { "LightMode" = "DepthNormals" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Project
            #pragma fragment Normals
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            half4 Normals(Varyings i, FRONT_FACE_TYPE face : FRONT_FACE_SEMANTIC) : SV_Target
            {
                Surface(i, false);
                float3 n = SafeNormalize(i.normalWS) * IS_FRONT_VFACE(face, 1, -1);
                #if defined(_GBUFFER_NORMALS_OCT)
                    float2 oct = saturate(PackNormalOctQuadEncode(n) * .5 + .5);
                    return half4(PackFloat2To888(oct), 0);
                #else
                    return half4(n, 0);
                #endif
            }
            ENDHLSL
        }
    }
    Fallback Off
}

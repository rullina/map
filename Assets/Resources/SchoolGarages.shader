Shader "Tavda3D/URP/SchoolGarages"
{
    Properties
    {
        [NoScaleOffset] _Grain("Linear scalar fields", 2D) = "gray" {}
        [HideInInspector] _Cull("Cull", Float) = 2
        [HideInInspector] _ZWrite("Depth", Float) = 1
        [HideInInspector] _BaseMap("Pass UV", 2D) = "white" {}
        [HideInInspector] _BaseColor("Pass tint", Color) = (1,1,1,1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "Painted steel"
            Tags { "LightMode"="UniversalForwardOnly" }
            Cull Back
            ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_Grain);
            SAMPLER(sampler_Grain);

            struct Input
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float4 uv : TEXCOORD0;
                float4 tint : COLOR;
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 world : TEXCOORD0;
                float4 uv : TEXCOORD1;
                half3 normal : TEXCOORD2;
                half3 albedo : TEXCOORD3;
                float2 style : TEXCOORD4;
                half fog : TEXCOORD5;
            };

            Varyings Vert(Input i)
            {
                Varyings o;
                o.world = TransformObjectToWorld(i.vertex.xyz);
                o.positionCS = TransformWorldToHClip(o.world);
                o.normal = TransformObjectToWorldNormal(i.normal);
                o.uv = i.uv;
                o.albedo = i.tint.rgb;
                #if !defined(UNITY_COLORSPACE_GAMMA)
                    o.albedo = SRGBToLinear(o.albedo);
                #endif
                float packed = round(i.tint.a * 255.0);
                float seed = floor(packed * 0.125);
                o.style = float2(packed - 8.0 * seed, seed);
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            float3 Grain(float2 p)
            {
                return SAMPLE_TEXTURE2D(_Grain, sampler_Grain, p / 128.0).rgb - 0.5;
            }

            // A filtered, offset mortar course in metres. Let small joints fade at distance.
            float Mortar(float2 p, float2 aa, float seed)
            {
                float2 period = float2(.405, .193);
                float row = floor(p.y / period.y);
                p.x += floor(seed * 3.0) * .067 + frac(row * .5) * period.x;
                float2 d = abs(frac(p / period + .5) - .5) * period;
                float2 joint = 1.0 - smoothstep(.003 - aa, .008 + aa, d);
                return max(joint.x, joint.y) * saturate(1.0 - max(aa.x, aa.y) * 15.0);
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 p = i.uv.xy;
                float hw = i.uv.z, h = i.uv.w;
                float2 aa = max(.0001, .62 * fwidth(p));
                float kind = round(i.style.x);
                float seed = round(i.style.y);
                float2 phase = seed * float2(13.4, 7.07);
                float2 q = p + phase;
                float3 mottling = Grain(q * 2.15);
                float3 bloom = Grain(float2(p.x + p.y * .36, p.y - p.x * .36) * 9.8 + phase);
                float3 drip = Grain(p * float2(29.1, 1.43) + phase);
                float3 grit = Grain(q * 97.0);
                float3 fine = Grain(p * 393.1 + phase);
                float y = p.y, x = abs(p.x);
                float side = abs(hw - x);
                float low = 1.0 - smoothstep(.015, .49, y - bloom.g * .106 - mottling.r * .18);
                float edge = min(min(side, x), min(abs(y - .052), abs(y - h)));
                float age = frac(seed * .377 + .27);
                float sheen = .04;
                float rough = .023;
                float occlusion = 1.0;
                float3 color = i.albedo;
                if (kind < 1.5)
                {
                    float joint = kind < .5 ? Mortar(p, aa, seed) : 0;
                    float damp = saturate(.42 + drip.x + .35 * mottling.z);
                    float wash = (1.0 - smoothstep(.06,.32,abs(y - h - .08))) * damp;
                    color *= 1.00 + .19*mottling.z + .19*bloom.x + .36*grit.y + .28*fine.r;
                    color *= 1.0 - .29 * joint - .23 * low - .20 * wash;
                    color = lerp(color, float3(.18,.142,.096), .23*low*damp);
                    float jamb = min(side, abs(y-h-.10));
                    occlusion = 1.0 - .26*(1.0-smoothstep(.068,.159,jamb)) * step(y, h+.12);
                    rough = .21;
                }
                else if (kind == 5.0)
                {
                    color *= .61 + .20 * bloom.b;
                    occlusion = .70;
                }
                else
                {
                    // Weather follows the thresholds, welds and hinge positions.
                    float pin = min(abs(y-.368),abs(y-h+.319));
                    float runs = max(saturate(1.0-(.368-y)*2.3)*step(y,.368),
                                     saturate(1.0-(h-.319-y)*1.8)*step(y,h-.319));
                    float nearPin = 1.0 - smoothstep(.019,.113,side + drip.z*.052);
                    float weld = 1.0 - smoothstep(.012,.073,edge + grit.g*.024);
                    float bleed = nearPin * (runs + .65*(1.0-smoothstep(.07,.145,pin)));
                    float flake = .62*bloom.r + .54*grit.x + .23*fine.z + .40*mottling.y + .37*drip.y;
                    float damage = flake + .58*low + .39*weld + .43*bleed + .33*age;
                    float rust = smoothstep(.93,1.105,damage);
                    float bright = smoothstep(.82,.94,damage) * (1.0 - rust);
                    float3 oxide = lerp(float3(.095,.036,.017),float3(.30,.098,.032),saturate(.45+bloom.y+grit.z));
                    float fade = saturate(.56 + drip.r + .33*mottling.x) * smoothstep(.45,2.6,y);
                    color *= 1.0 + .17*drip.b + .15*mottling.g + .14*bloom.z + .19*grit.g + .17*fine.b;
                    color += float3(.046,.047,.043) * fade;
                    color *= 1.0 - .19*low - .21*bleed;
                    color = lerp(color, float3(.22,.20,.162), bright * .40);
                    color = lerp(color, oxide, rust * .91);
                    float polished = kind == 4.0 ? 1.0 : .0;
                    sheen = (.34 + .28*polished) * (1.0 - .91*rust);
                    rough = .036 + .142*rust;
                    if (kind == 2.0)
                    {
                        float haspY = 1.02 + fmod(seed,6.0)*.027;
                        float2 boxD = max(abs(p - float2(-.015,haspY-.032))-float2(.17,.056),0.0);
                        occlusion -= .43*(1.0-smoothstep(0,.058,length(boxD)));
                        occlusion *= 1.0 - .41*(1.0-smoothstep(.009,.089,edge));
                        occlusion *= 1.0 - .38*nearPin*(1.0-smoothstep(.085,.16,pin));
                        // Shallow, uneven bulging between welds in cold rolled sheet.
                        color *= 1.0 + .085*mottling.b - .06*age;
                    }
                }

                half3 geom = normalize(i.normal);
                half3 n = normalize(geom + rough*(grit.xyz + .46*fine.yzx) + .035*mottling);
                half3 view = GetWorldSpaceNormalizeViewDir(i.world);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.world));
                half diffuse = saturate(dot(n,sun.direction))*sun.shadowAttenuation*sun.distanceAttenuation;
                half3 ambient = max(SampleSH(n), half3(.107,.122,.149));
                half3 specDir = SafeNormalize(sun.direction+view);
                float gloss = pow(saturate(dot(n,specDir)), lerp(15.0,75.0,sheen));
                half fresnel = Pow4(1.0h - saturate(dot(n,view)));
                half3 sky = half3(.47,.61,.72) * (.36 + .64*saturate(reflect(-view,n).y+.16));
                half3 col = color * (ambient + .72*diffuse*sun.color);
                col += sheen * (.24*gloss*diffuse*sun.color + (.026+.21*fresnel)*sky);
                return half4(MixFog(col*occlusion,i.fog),1.0h);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
}

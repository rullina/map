Shader "Tavda3D/URP/School41R09Finish"
{
    Properties
    {
        [HideInInspector] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" "RenderType"="Opaque" "DisableBatching"="True" }
        Cull Back
        ZWrite On
        Pass
        {
            Name "Entrance finish"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Project
            #pragma fragment Finish
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"

            struct InputVertex
            {
                float3 pos : POSITION;
                float3 n : NORMAL;
                half4 tint : COLOR;
            };
            struct Surface
            {
                float4 pos : SV_POSITION;
                float3 local : TEXCOORD0;
                float3 world : TEXCOORD1;
                half3 n : TEXCOORD2;
                half4 coat : TEXCOORD3;
                half fog : TEXCOORD4;
            };

            Surface Project(InputVertex v)
            {
                Surface o;
                o.local = v.pos;
                o.world = TransformObjectToWorld(v.pos);
                o.pos = TransformWorldToHClip(o.world);
                o.n = TransformObjectToWorldNormal(v.n);
                o.coat = half4(SRGBToLinear(v.tint.rgb), v.tint.a);
                o.fog = ComputeFogFactor(o.pos.z);
                return o;
            }

            // Four gradient-free lattice samples. The small local frame stays stable at
            // the district offset, even in the 2-3 mm channels across the sill.
            float Grain(float2 p)
            {
                float2 cell = floor(p);
                float2 b = frac(p);
                b = b*b*(3-2*b);
                float4 u = frac(dot(cell, float2(.07139,.08317)) + float4(0,.07139,.08317,.15456));
                u = frac((u + 19.19)*u*53.11);
                float2 c = lerp(u.xz, u.yw, b.x);
                return lerp(c.x,c.y,b.y) - .5;
            }

            half4 Finish(Surface i) : SV_Target
            {
                float3 p = i.local;
                float span = max(length(ddx(p)), length(ddy(p)));
                half fine = 1 - smoothstep(.00065,.0029,span);
                half mid = 1 - smoothstep(.003,.016,span);
                half3 n = normalize(i.n);
                half3 eye = GetWorldSpaceNormalizeViewDir(i.world);
                half3 albedo = i.coat.rgb;
                half shine = .018h;
                half gloss = .19h;
                float type = i.coat.a;
                float x = abs(p.x);
                float2 uv = float2(p.x, p.y + .41*p.z);
                half fleck = Grain(uv*312 + 3.7)*fine;
                half streak = Grain(uv*float2(46,9) + 11.2)*mid;

                if (type > .7)
                {
                    // Dry dust in the returns, worn high ribs and a patchy rolled nose.
                    float2 plane = float2(p.x, p.z + .36*p.y);
                    half scale = Grain(plane*float2(19,48));
                    half grit = Grain(plane*165)*mid;
                    half scratch = Grain(float2(plane.x + .29*plane.y, plane.y)*float2(427,42))*fine;
                    half lane = max(1-smoothstep(.06,.47,abs(p.x-.455+.06*scale)),
                                    .83*(1-smoothstep(.08,.41,abs(p.x+.565-.04*grit))));
                    half high = smoothstep(.031,.034,p.y);
                    half nose = smoothstep(.283,.302,p.z);
                    half traffic = lane * max(high, nose) * smoothstep(.219,.238,p.z);
                    half worn = saturate(traffic*(.74 + .63*scale + .59*grit + .37*scratch));
                    half oxide = smoothstep(.23,.52,.45*scale+.5*grit+.25*scratch+.27*(1-lane));
                    albedo *= 1 + .30*scale + .29*grit + .22*scratch;
                    albedo = lerp(albedo,half3(.123h,.064h,.034h),oxide*.64h);
                    albedo = lerp(albedo,half3(.51h,.48h,.41h),worn*.76h);
                    albedo *= .75 + .25*smoothstep(.198,.24,p.z);
                    shine = .042 + .25*worn;
                    gloss = .24 + .45*worn;
                }
                else if (type > .5)
                {
                    half polish = smoothstep(.865,.95,p.y)*(1-smoothstep(1.065,1.128,p.y));
                    half grain = Grain(uv*float2(451,24))*fine;
                    albedo *= 1 + .16*grain + .12*polish + .08*streak;
                    shine = .43 + .24*polish;
                    gloss = .59 + .18*polish;
                }
                else if (type > .1)
                {
                    half low = 1-smoothstep(.047,.37,p.y + .04*streak);
                    albedo *= 1 + .073*streak + .082*fleck;
                    if (type < .3)
                    {
                        // Only the outer edges and the pressed field pick up joint shade.
                        float dx = abs(x-.56);
                        float inner = min(.381-dx, min(p.y-.182,.625-p.y));
                        float frame = min(1.122-x,2.586-p.y);
                        half shade = .73+.27*smoothstep(.002,.069,frame);
                        if (inner >= 0) shade *= .82+.18*smoothstep(0,.038,inner);
                        half band = (1-smoothstep(0,.043,abs(p.y-.833)))*(1-smoothstep(.40,.44,dx));
                        albedo *= shade * (1-.16*band);
                        shine = .052;
                        gloss = .39;
                    }
                    else
                    {
                        albedo *= .84+.16*smoothstep(.235,.301,p.z);
                        shine = .034;
                        gloss = .33;
                    }
                    half dust = saturate(low*(.18 + .22*streak + .25*fleck));
                    albedo = lerp(albedo,half3(.155h,.112h,.075h),dust);
                    shine *= 1 - .5*low;
                }

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.world));
                half direct = saturate(dot(n,sun.direction))*sun.shadowAttenuation*sun.distanceAttenuation;
                half3 ambient = max(SampleSH(n),half3(.105h,.121h,.150h));
                half3 reflected = reflect(-eye,n);
                half3 environment = max(SampleSH(reflected),half3(.09h,.101h,.118h));
                half window = smoothstep(-.1,.13,reflected.y) * (1-smoothstep(.48,.77,reflected.y));
                // A broad break in the reflected light makes the brushed tube read in porch shade.
                half glint = smoothstep(.63,.91,abs(reflected.x))*(1-smoothstep(.85,1.,abs(reflected.y)));
                half edge = pow(1-saturate(dot(n,eye)), 4);
                half lobe = pow(saturate(dot(n,SafeNormalize(eye + sun.direction))), lerp(16,128,gloss));
                half3 lit = albedo*(ambient + .68*sun.color*direct);
                lit += shine*(sun.color*direct*lobe*.55 + environment*(.14 + .43*edge + .26*window + .56*glint*gloss));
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

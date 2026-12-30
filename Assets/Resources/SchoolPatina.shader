Shader "Tavda3D/URP/SchoolPatina"
{
    Properties
    {
        _BaseMap("Mineral grain", 2D) = "white" {}
        _NormalMap("Micro relief", 2D) = "bump" {}
        _BaseColor("Wall", Color) = (1,1,1,1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "Gym plaster"
            Tags { "LightMode"="UniversalForward" }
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

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_NormalMap); SAMPLER(sampler_NormalMap);
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
            CBUFFER_END

            struct Attributes { float4 p : POSITION; float3 n : NORMAL; float3 local : TEXCOORD0; };
            struct Varyings
            {
                float4 p : SV_POSITION;
                float3 world : TEXCOORD0;
                float3 local : TEXCOORD1;
                half3 n : TEXCOORD2;
                half fog : TEXCOORD3;
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.world = TransformObjectToWorld(v.p.xyz);
                o.p = TransformWorldToHClip(o.world);
                o.local = v.local;
                o.n = TransformObjectToWorldNormal(v.n);
                o.fog = ComputeFogFactor(o.p.z);
                return o;
            }

            // Match U32 SchoolGable.shader on intact render.
            // Non-periodic variation in facade metres. No reference image is sampled.
            float seedAt(float2 cell)
            {
                float3 h = frac(float3(cell.xyx) * float3(.1267,.1421,.1833));
                h += dot(h,h.yzx + 26.31);
                return frac((h.x + h.y) * h.z);
            }

            float wash(float2 p)
            {
                float2 k = floor(p), f = frac(p);
                f *= f * (3.0 - 2.0*f);
                return lerp(lerp(seedAt(k),seedAt(k+float2(1,0)),f.x),
                            lerp(seedAt(k+float2(0,1)),seedAt(k+1),f.x),f.y);
            }

            float3 baseWashes(float2 p)
            {
                return float3(wash(p*float2(1.48,1.02)+4.57),wash(p*float2(5.6,4.7)+.73),
                              wash(p*float2(15.1,.74)+2.71));
            }

            half3 Plaster(float2 p, half3 grain, float3 washes)
            {
                float edge = min(p.x,15.30074-p.x);
                float drop = 6.55-p.y;
                float cloud = washes.x, flake = washes.y, streak = washes.z;
                float rough = .54*cloud + .28*flake + .18*streak + .42*(grain.g-1);
                float margin = 1-smoothstep(.07,2.13,edge + .77*(cloud-.5));
                float foot = 1-smoothstep(.02,.66,p.y+.18*(flake-.5));
                float head = 1-smoothstep(.12,.61,drop);
                float tide = smoothstep(.45,.69,rough + .10*head + .05*foot);
                float pits = smoothstep(.67,.78,rough + .12*flake);
                float trails = smoothstep(.56,.84,streak) * (1-smoothstep(.24,2.5,drop));
                float aged = (.56*tide+.37*pits)*margin + .29*trails*(.3+.7*margin) + .19*foot;
                half3 color = _BaseColor.rgb * lerp(1.0h,grain,.69h);
                color *= .975 + .051*(cloud-.5) - .094*head - .112*foot;
                color *= 1 - saturate(aged)*half3(.31h,.34h,.36h);
                return color;
            }

            // Rounded extents, positive inside. The upper shoulders meet different
            // repair edges. Small islands below them keep the falloff discontinuous.
            float patchDepth(float2 delta, float2 span, float radius)
            {
                float2 q = abs(delta) - span + radius;
                return radius - length(max(q,0)) - min(0,max(q.x,q.y));
            }

            float plasterLoss(float2 p)
            {
                float2 a = p - float2(2.14,5.03);
                a.y -= .105*a.x;
                float worn = patchDepth(a,float2(1.71,1.00),.43);
                worn = max(worn,patchDepth(p-float2(1.37,3.99),float2(.80,.69),.41));
                worn = max(worn,patchDepth(p-float2(3.67,3.48),float2(.28,1.29),.26));
                worn = max(worn,patchDepth(p-float2(1.93,2.05),float2(.87,.52),.41));
                worn = max(worn,patchDepth(p-float2(3.58,1.37),float2(.50,.43),.29));
                worn = min(worn,3.975 - p.x + .015*(3.5-p.y));

                float2 b = p - float2(13.08,5.06);
                b.y += .09*b.x;
                float east = patchDepth(b,float2(1.37,.69),.42);
                east = max(east,patchDepth(p-float2(14.17,4.32),float2(.44,1.20),.38));
                east = max(east,patchDepth(p-float2(12.03,4.57),float2(.36,.90),.30));
                east = max(east,patchDepth(p-float2(13.78,2.19),float2(.46,.44),.33));
                return max(worn,min(east,p.x-11.63));
            }

            // The presumed brick course is visible only through deeper breaks.
            // Blend the bed joints away before they become a screen-door pattern.
            float clay(float2 p, float pixel, float rough, out float tone)
            {
                float row = (p.y + .0031*rough + .021)/.077;
                float course = floor(row);
                float unit = (p.x + .006*rough)/.262 + frac(.5*course)
                           + .058*(seedAt(float2(course,23))-.5);
                float2 gap = (.5-abs(frac(float2(unit,row))-.5))*float2(.262,.077);
                float aa = max(.001,.64*pixel);
                float joint = 1-smoothstep(.0044-aa,.0044+aa,min(gap.x,gap.y));
                float resolved = 1-smoothstep(.009,.039,pixel);
                tone = (seedAt(float2(floor(unit),course))-.5)*resolved;
                return joint*resolved;
            }

            // x increases from the low link towards the outside corner, y from
            // the top of the plinth. The inferred breaks are pigment and slope only.
            float4 Weather(float2 p, float pixel, half3 grain, float3 washes)
            {
                float edge = min(p.x,15.30074-p.x);
                float drop = 6.55-p.y;
                float guard = smoothstep(.07,.23,edge)*smoothstep(.38,.95,p.y)*smoothstep(.12,.30,drop);
                float side = step(7.65,p.x);
                float cloud = washes.x-.5, meso = washes.y-.5, trail = washes.z;
                float2 skew = float2(.8*p.x+.6*p.y,.8*p.y-.6*p.x);
                float skin = wash(skew*float2(2.86,3.31)+1.23)-.5;
                float grain1 = (wash(skew*12.6+7.68)-.5)*(1-smoothstep(.042,.098,pixel));
                float grain2 = (wash(p*31.7+4.65)-.5)*(1-smoothstep(.015,.043,pixel));
                float sand = (wash(skew*83.4+13.4)-.5)*(1-smoothstep(.005,.018,pixel));
                float fine = grain1*.57 + grain2*.44 + sand*.31 + (grain.g-1)*.50;
                float broken = cloud*.51 + skin*.59 + meso*.51 + fine + .16*(trail-.5);
                float lineX = lerp(3.99+.015*(3.5-p.y),11.61+.008*(p.y-3),side);
                float dist = p.x-lineX + .044*meso + .011*grain1 + .005*grain2;
                float seam = abs(dist);
                float aa = max(.0015,pixel*.65);
                float vein = (1-smoothstep(.009-aa,.009+aa,seam))*min(1,.012/aa);
                float fill = (1-smoothstep(.036,.12,seam+.047*fine))*saturate(.76-.6*skin);
                float stitch = (1-smoothstep(.03,.36,seam))*saturate(.38+.49*cloud+.43*trail);

                float field = min(plasterLoss(p),.31) + broken - .062 - .126*side;
                // Preserve a narrow, irregular white border along the central repair.
                float endBand = lerp(-dist,dist,side);
                field = min(field,endBand+.105*broken-.028);
                field = min(field,drop-.51+.22*skin+.085*fine);
                float blur = .021+min(.14,pixel*2.2);
                float lift = smoothstep(-.126-blur,-.083+blur,field);
                float flake = smoothstep(-blur,blur,field);
                float deep = flake*smoothstep(.122-blur,.216+blur,field+.24*meso+.15*grain1);
                float lip = max(0,lift-flake);
                float bite = max(0,flake-smoothstep(.065-blur,.085+blur,field));

                // Small runs at the two top corners and along the old fill edges.
                float drip = max(stitch,1-smoothstep(.18,2.65,edge));
                float lengthwise = 1-smoothstep(.12,.51+1.84*trail+.72*cloud,drop);
                float hair = wash(float2(34.2*p.x+.085*skin,1.27*p.y)+8.78)-.5;
                hair *= 1-smoothstep(.014,.04,pixel);
                float runs = drip * lengthwise * smoothstep(.38,.84,trail+.41*hair+.16*grain1);
                float chalk = smoothstep(-.46,-.08,field+.19*hair+.11*trail)*(1-flake);
                float scoured = saturate(.86*trail+.72*hair-.15);
                float dust = chalk*(.35+scoured)*(.57+.56*skin+.38*meso);
                float stain = (1-smoothstep(.17,.88,drop)) * drip;
                float shade = saturate(.67+.46*skin+.36*meso);
                float jointTone;
                float mortar = clay(p,pixel,skin+meso+grain1+grain2*1.27,jointTone);
                mortar *= saturate(.68+.77*grain1+.58*skin+.70*meso+.54*grain2);
                half3 render = half3(.98h,.749h,.759h) * (1+.106*skin+.097*fine+.044*hair);
                half3 brick = half3(.85h,.496h,.482h) * (1+.21*jointTone+.17*fine+.109*meso+.081*cloud);
                brick = lerp(brick,half3(.97h,.823h,.75h),mortar*.82);
                half3 exposed = lerp(render,brick,deep*(.88-.31*side));
                half3 pigment = lerp(half3(1,1,1),exposed,flake*(.94-.26*side));
                pigment *= 1 - half3(.043h,.104h,.11h)*dust;
                pigment *= 1 + .058*lip - .137*bite + fill*.056 - vein*shade*.215;
                pigment *= 1 - half3(.099h,.119h,.124h)*(runs+.26*stain+.31*stitch);
                float depth = guard*(.0031*flake+.0026*deep+.0014*deep*mortar+.0018*vein*shade-.0005*lip);
                return float4(lerp(half3(1,1,1),pigment,guard),depth);
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 p = i.local.xy;
                float2 uv = p*.416667;
                half3 grain = clamp(SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,uv).rgb*1.94h,.50h,1.6h);
                half2 relief = SAMPLE_TEXTURE2D(_NormalMap,sampler_NormalMap,uv).xy*2-1;
                float2 dx = ddx(p), dy = ddy(p);
                float pixel = max(length(dx),length(dy));
                float3 washes = baseWashes(p);
                float4 coat = float4(1,1,1,0);
                [branch] if (p.x<=4.68 || p.x>=10.91) coat = Weather(p,pixel,grain,washes);
                float depth = coat.a;
                half3 paint = Plaster(p,grain,washes)*coat.rgb;

                // Surface gradient in facade metres. Limit glancing-angle slopes.
                float det = dx.x*dy.y-dy.x*dx.y;
                float2 slope = ddx(depth)*float2(dy.y,-dy.x)+ddy(depth)*float2(-dx.y,dx.x);
                slope *= sign(det)/max(abs(det),1e-8);
                half2 reliefXY = .62h*relief + clamp(slope,-.27,.27)*(1-smoothstep(.017,.062,pixel));
                half3 normal = normalize(i.n);
                half3 t = normalize(cross(half3(0,1,0),normal));
                normal = normalize(normal + (t*reliefXY.x + half3(0,reliefXY.y,0)));
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.world));
                half direct = saturate(dot(normal,sun.direction))*sun.shadowAttenuation;
                half3 sky = max(SampleSH(normal),half3(.105h,.121h,.15h));
                half3 lit = paint * (sky + sun.color*(direct*.68h));
                return half4(MixFog(lit,i.fog),1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
}

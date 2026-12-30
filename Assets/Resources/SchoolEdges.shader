Shader "Tavda3D/URP/SchoolEdges"
{
    Properties
    {
        _Gravel ("Gravel", 2D) = "white" {}
        _GravelN ("Gravel normal", 2D) = "bump" {}
        _GravelA ("Gravel ARM", 2D) = "white" {}
        _GravelGain ("Gravel tint", Vector) = (1,1,1,1)
        _GravelMetres ("Gravel period", Float) = 1
        _Soil ("Shoulder", 2D) = "white" {}
        _SoilN ("Shoulder normal", 2D) = "bump" {}
        _SoilA ("Shoulder ARM", 2D) = "white" {}
        _SoilGain ("Shoulder tint", Vector) = (1,1,1,1)
        _SoilMetres ("Shoulder period", Float) = 1
        _Turf ("Grass", 2D) = "white" {}
        _TurfN ("Grass normal", 2D) = "bump" {}
        _TurfA ("Grass ARM", 2D) = "white" {}
        _TurfGain ("Grass tint", Vector) = (1,1,1,1)
        _TurfMetres ("Grass period", Float) = 1
        _Walk ("Sidewalk", 2D) = "white" {}
        _WalkN ("Sidewalk normal", 2D) = "bump" {}
        _WalkA ("Sidewalk ARM", 2D) = "white" {}
        _WalkGain ("Sidewalk tint", Vector) = (1,1,1,1)
        _WalkMetres ("Sidewalk period", Float) = 1
        _Grade ("District slope", 2D) = "black" {}
        _GradeUV ("District transform", Vector) = (0,0,1,1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-100" "RenderType"="Transparent" "DisableBatching"="True" }
        Pass
        {
            Name "ExposedEdges"
            Tags { "LightMode"="UniversalForwardOnly" }
            Cull Back
            ZWrite Off
            ZTest Equal
            Blend SrcAlpha OneMinusSrcAlpha
            ColorMask RGB
            HLSLPROGRAM
            #pragma target 4.0
            #pragma vertex Project
            #pragma fragment Edge
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _GradeUV, _GravelGain, _SoilGain, _TurfGain, _WalkGain;
                float _GravelMetres, _SoilMetres, _TurfMetres, _WalkMetres;
            CBUFFER_END

            // The ground loader sets every scan to repeat, trilinear, anisotropy 8.
            TEXTURE2D(_Gravel); TEXTURE2D(_GravelN); TEXTURE2D(_GravelA);
            TEXTURE2D(_Soil); TEXTURE2D(_SoilN); TEXTURE2D(_SoilA); SAMPLER(sampler_Soil);
            TEXTURE2D(_Turf); TEXTURE2D(_TurfN); TEXTURE2D(_TurfA);
            TEXTURE2D(_Walk); TEXTURE2D(_WalkN); TEXTURE2D(_WalkA);
            TEXTURE2D(_Grade); SAMPLER(sampler_Grade);
            #define U44_SCAN(tex,uv) SAMPLE_TEXTURE2D(tex,sampler_Soil,uv)

            struct Attr
            {
                float3 p : POSITION;
                float4 counts : COLOR;
                float4 a : TEXCOORD0; float4 b : TEXCOORD1;
                float4 c : TEXCOORD2; float4 d : TEXCOORD3;
                float4 e : TEXCOORD4; float4 f : TEXCOORD5;
                float4 g : TEXCOORD6; float4 h : TEXCOORD7;
            };
            struct Vary
            {
                float4 pos : SV_POSITION;
                float3 world : TEXCOORD0;
                half fog : TEXCOORD1;
                nointerpolation float4 a : TEXCOORD2;
                nointerpolation float4 b : TEXCOORD3;
                nointerpolation float4 c : TEXCOORD4;
                nointerpolation float4 d : TEXCOORD5;
                nointerpolation float4 e : TEXCOORD6;
                nointerpolation float4 f : TEXCOORD7;
                nointerpolation float4 g : TEXCOORD8;
                nointerpolation float4 h : TEXCOORD9;
                nointerpolation float3 counts : TEXCOORD10;
            };

            Vary Project(Attr v)
            {
                Vary o;
                // Match DistrictGround's depth path exactly, also under MSAA.
                o.world=TransformObjectToWorld(v.p);
                o.pos=TransformWorldToHClip(o.world);
                o.fog=ComputeFogFactor(o.pos.z);
                o.a=v.a; o.b=v.b; o.c=v.c; o.d=v.d;
                o.e=v.e; o.f=v.f; o.g=v.g; o.h=v.h;
                o.counts=round(v.counts.rgb*255.0);
                return o;
            }

            // Distance to a finite segment. One nearest contact per side of the
            // current material, even on subdivided borders and at concave turns.
            void TestBorder(inout float2 best, float2 p, float4 segment, float2 counts, float slot)
            {
                if (slot >= counts.y) return;
                float2 x=p-segment.xy;
                float2 v=segment.zw;
                x-=v*saturate(dot(x,v)/max(dot(v,v),1e-12));
                float ds=dot(x,x);
                if (slot<counts.x) best.x=min(best.x,ds);
                else best.y=min(best.y,ds);
            }

            float HashCell(float2 q)
            {
                float3 v=frac(q.xyx*float3(.1097,.1139,.1291));
                v+=dot(v.yzx,v.zxy+31.71);
                return frac((v.x+v.z)*v.y);
            }
            float Field(float2 p)
            {
                float2 q=floor(p);
                float2 f=frac(p);
                f=f*f*(3.0-2.0*f);
                float a=lerp(HashCell(q),HashCell(q+float2(1,0)),f.x);
                float b=lerp(HashCell(q+float2(0,1)),HashCell(q+1),f.x);
                return lerp(a,b,f.y)-.5;
            }

            half4 Edge(Vary i) : SV_Target
            {
                float2 p=i.world.xz;
                float range=distance(_WorldSpaceCameraPos,i.world);
                float visibility=(1-smoothstep(28,59,range))*smoothstep(-1068.9,-1062,p.x)
                                *(1-smoothstep(-638,-631.5,p.x));
                float footprint=max(length(ddx(p)),length(ddy(p)));
                clip(visibility-.0001);

                float2 d2=float2(4,4);
                TestBorder(d2,p,i.a,i.counts.xy,0);
                TestBorder(d2,p,i.b,i.counts.xy,1);
                TestBorder(d2,p,i.c,i.counts.xy,2);
                TestBorder(d2,p,i.d,i.counts.xy,3);
                TestBorder(d2,p,i.e,i.counts.xy,4);
                TestBorder(d2,p,i.f,i.counts.xy,5);
                TestBorder(d2,p,i.g,i.counts.xy,6);
                TestBorder(d2,p,i.h,i.counts.xy,7);
                float2 dist=sqrt(d2);
                float k=i.counts.z;
                // Positive signed distances point into the softer surface.
                float dr=k<.5 ? -dist.y : k<1.5 ? dist.x : 2;
                float dv=k<.5 ? 2 : k<1.5 ? -dist.y : k<2.5 ? dist.x : 2;
                float dw=k<1.5 ? 2 : k<2.5 ? dist.y : -dist.x;
                float3 d=abs(float3(dr,dv,dw));
                clip(max(max(.53-d.x,.45-d.y),.37-d.z));

                // Metric, fixed to the world across both tiles. Broad wash, clumps,
                // coarse aggregate and small crumbs dissolve separately with distance.
                float2 q=p+float2(816.5,632.7);
                float bank=Field(q*.43);
                float clump=Field(float2(q.x+.43*q.y,q.y-.43*q.x)*3.1+17.6);
                float fleck=Field(q*16.9-32.1)*(1-smoothstep(.018,.080,footprint));
                float crumb=Field(q*56.3+51.9)*(1-smoothstep(.006,.030,footprint));
                float skirt=saturate(.50+bank+.46*clump);
                float3 outer=float3(dr<0 ? lerp(.30,.52,skirt) : .305,
                                    dv<0 ? .30 : lerp(.22,.445,1-skirt),
                                    dw<0 ? lerp(.115,.225,skirt) : lerp(.21,.36,skirt));
                float3 w=1-smoothstep(float3(.048,.035,.021),outer,d);
                float opacity=max(w.x,max(w.y,w.z));
                clip(opacity-.0001);
                // One blend on the original face. Near a junction the closest border
                // dominates without darkening from stacked translucent polygons.
                w/=d+.006;
                w/=max(.00001,w.x+w.y+w.z);

                float2 uv=p*float2(1,-1);
                float2 uvR=uv/_GravelMetres, uvS=uv/_SoilMetres;
                float2 uvG=uv/_TurfMetres, uvP=uv/_WalkMetres;
                float2 second=float2(.6*uvS.x-.8*uvS.y,.8*uvS.x+.6*uvS.y)+float2(.327,.181);
                float swapSoil=smoothstep(-.24,.24,bank+.25*clump);
                half3 gravel=U44_SCAN(_Gravel,uvR).rgb*_GravelGain.rgb;
                half3 dirt=lerp(U44_SCAN(_Soil,uvS).rgb,U44_SCAN(_Soil,second).rgb,swapSoil)*_SoilGain.rgb;
                half3 turf=U44_SCAN(_Turf,uvG).rgb*_TurfGain.rgb;
                half3 walk=U44_SCAN(_Walk,uvP).rgb*_WalkGain.rgb;

                float stone=smoothstep(.12,.33,dirt.g);
                float blade=clamp((turf.g-.144)*8,-.5,.5);
                float jitter=.27*bank+.154*clump+.09*fleck+.064*crumb;
                float aa=min(.064,.46*footprint);
                float sand=smoothstep(-.185-aa,.166+aa,dr+jitter+.127*(stone-.22));
                float growth=smoothstep(-.143-aa,.174+aa,dv-.90*jitter+.133*blade-.075*stone);
                // Concrete keeps a legible lip. A shallow organic fringe and a few
                // exposed grains intrude much less here than on loose gravel.
                float dust=smoothstep(-.064-aa,.034+aa,dw+.34*jitter+.048*(stone-.25)+.043*crumb);
                float lawn=smoothstep(.004-aa,.188+aa,dw+.55*jitter+.082*blade+.051*fleck);
                float4 weight=float4(w.x*(1-sand),w.x*sand+w.y*(1-growth)+w.z*dust*(1-lawn),
                                     w.y*growth+w.z*lawn,w.z*(1-dust)*(1-lawn));

                // Preserve the existing palette. Soil under the pavement lip is finer
                // and more muted than the bright stones in the road shoulder.
                gravel*=1+.20*bank+.12*clump+.14*fleck;
                turf*=lerp(half3(1.12,.87,.81),half3(.79,1.12,.98),skirt);
                walk*=1+.17*bank+.085*fleck;
                half3 fines=lerp(half3(.154,.105,.070),half3(.11,.084,.048),w.z);
                dirt=lerp(dirt,fines,.14+.28*w.z);
                dirt*=1+.16*bank+.16*clump+.14*crumb;
                half3 albedo=gravel*weight.x+dirt*weight.y+turf*weight.z+walk*weight.w;

                half2 soilN=U44_SCAN(_SoilN,uvS).xy*2-1;
                half2 otherN=U44_SCAN(_SoilN,second).xy*2-1;
                otherN=half2(.6*otherN.x+.8*otherN.y,-.8*otherN.x+.6*otherN.y);
                half2 micro=lerp(soilN,otherN,swapSoil)*(weight.y*_SoilGain.w);
                micro+=(U44_SCAN(_GravelN,uvR).xy*2-1)*(weight.x*_GravelGain.w);
                micro+=(U44_SCAN(_TurfN,uvG).xy*2-1)*(weight.z*_TurfGain.w);
                micro+=(U44_SCAN(_WalkN,uvP).xy*2-1)*(weight.w*_WalkGain.w);
                half2 slope=SAMPLE_TEXTURE2D(_Grade,sampler_Grade,p*_GradeUV.zw+_GradeUV.xy).rg;
                half3 n=normalize(half3(slope.x+micro.x,1,slope.y-micro.y));
                half2 arm=lerp(U44_SCAN(_SoilA,uvS).rg,U44_SCAN(_SoilA,second).rg,swapSoil)*weight.y;
                arm+=U44_SCAN(_GravelA,uvR).rg*weight.x+U44_SCAN(_TurfA,uvG).rg*weight.z+U44_SCAN(_WalkA,uvP).rg*weight.w;
                half ao=lerp(1.h,arm.x,.71h);
                half rough=clamp(arm.y,.35h,.98h);
                Light sun=GetMainLight(TransformWorldToShadowCoord(i.world));
                half3 h=SafeNormalize(sun.direction+GetWorldSpaceNormalizeViewDir(i.world));
                half spec=.018h*pow(saturate(dot(n,h)),lerp(58.h,6.h,rough*rough))*(1.12h-rough);
                half3 indirect=max(SampleSH(n),half3(.05,.058,.069));
                half3 direct=sun.color*sun.shadowAttenuation*saturate(dot(n,sun.direction));
                half3 lit=albedo*ao*indirect+direct*(albedo*lerp(1.h,ao,.37h)+spec);
                return half4(MixFog(lit,i.fog),opacity*visibility);
            }
            ENDHLSL
        }
    }
    Fallback Off
}

Shader "Tavda3D/URP/SchoolMidway"
{
    Properties
    {
        [HideInInspector] _BaseMap("Base",2D)="white"{}
        [HideInInspector] _BaseColor("Base color",Color)=(1,1,1,1)
        [HideInInspector] _Cull("Cull",Float)=2
        [HideInInspector] _ZWrite("Write depth",Float)=1
    }
    SubShader
    {
        Tags {"RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry"}
        Pass
        {
            Name "Q05 masonry and windows"
            Tags {"LightMode"="UniversalForward"}
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex VS
            #pragma fragment PS
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Attr
            {
                float4 pos:POSITION;
                float3 normal:NORMAL;
                half4 tint:COLOR;
                float2 uv:TEXCOORD0;
                float2 style:TEXCOORD1;
            };
            struct V
            {
                float4 clip:SV_POSITION;
                float3 ws:TEXCOORD0;
                half3 n:TEXCOORD1;
                half3 albedo:TEXCOORD2;
                float4 uvStyle:TEXCOORD3;
                half fog:TEXCOORD4;
            };
            V VS(Attr a)
            {
                V o;
                o.ws=TransformObjectToWorld(a.pos.xyz);
                o.clip=TransformWorldToHClip(o.ws);
                o.fog=ComputeFogFactor(o.clip.z);
                o.n=TransformObjectToWorldNormal(a.normal);
                o.albedo=a.tint.rgb;
                #ifndef UNITY_COLORSPACE_GAMMA
                    o.albedo=SRGBToLinear(o.albedo);
                #endif
                o.uvStyle=float4(a.uv,a.style);
                return o;
            }
            float hashCell(float2 p)
            {
                float3 a=frac(p.xyx*float3(.1031,.1030,.0973));
                a+=dot(a,a.yzx+33.33);
                return frac((a.x+a.y)*a.z);
            }
            float cloud(float2 p)
            {
                float2 a=floor(p), f=frac(p);
                f=f*f*(3.0-2.0*f);
                float b=lerp(hashCell(a),hashCell(a+float2(1,0)),f.x);
                float c=lerp(hashCell(a+float2(0,1)),hashCell(a+float2(1,1)),f.x);
                return lerp(b,c,f.y)-.5;
            }
            half3 glazing(float2 uv, float seed, half3 v, half3 n, float2 fw, half daylight)
            {
                // Opaque reflections and textile layers in the same depth pass as the frame.
                float a=frac(seed*17.467+.071), b=frac(seed*29.753+.47);
                float2 edge=min(uv,1-uv);
                float2 aa=clamp(fw,.008,.18);
                half3 r=reflect(-v,n);
                half sky=smoothstep(-.08h,.48h,r.y+.05h);
                half fresnel=1-saturate(dot(n,v));
                half3 env=lerp(half3(.047,.063,.059),half3(.29,.395,.49),sky);
                env*=.52+.43*a+fresnel*fresnel*.68;
                float fold=sin(uv.x*69+seed*18)*saturate(1-fw.x*14);
                float spread=.036+.31*b;
                float open=abs(uv.x-(.5+.13*(a-.5)));
                float fabric=smoothstep(.5-spread-aa.x,.5-spread+aa.x,open);
                half3 interior=lerp(half3(.016,.026,.033),half3(.052,.078,.091),b);
                half3 linen=lerp(half3(.164,.156,.129),half3(.182,.211,.224),a);
                linen*=.87+.13*fold;
                if(a>.24)interior=lerp(interior,linen,fabric);
                if(b>.71)
                {
                    float stop=.50+.45*a;
                    float blind=smoothstep(stop-aa.y,stop+aa.y,uv.y);
                    half slat=1+.042*sin(uv.y*140)*saturate(1-fw.y*30);
                    interior=lerp(interior,linen*slat,blind);
                }
                half rim=smoothstep(.031,.128,min(edge.x,edge.y));
                return (interior*.66+env*.53)*(.68+.32*rim)*(.87+.13*daylight);
            }
            half4 PS(V i):SV_Target
            {
                half3 n=normalize(i.n);
                half3 v=GetWorldSpaceNormalizeViewDir(i.ws);
                Light sun=GetMainLight(TransformWorldToShadowCoord(i.ws));
                half direct=saturate(dot(n,sun.direction))*sun.shadowAttenuation;
                half3 sky=max(SampleSH(n),half3(.245,.268,.30));
                float2 uv=i.uvStyle.xy;
                float kind=i.uvStyle.z, seed=i.uvStyle.w;
                float2 fw=fwidth(uv);
                float3 delta=i.ws-float3(-919,28,-656);
                float2 pos=float2(abs(n.x)>abs(n.z)?delta.z:delta.x,delta.y);
                float pixel=max(length(ddx(pos)),length(ddy(pos)));
                half3 color;
                if(kind>2.5 && kind<3.5)
                {
                    color=glazing(uv,seed,v,n,fw,direct);
                }
                else
                {
                    half3 base=i.albedo;
                    if(kind<1.5)
                    {
                        float m=cloud(pos*.68);
                        float veil=cloud(pos*float2(5.8,.48));
                        float grit=cloud(pos*32.0)*saturate(1.0-32.0*pixel);
                        float variation=m*.143+veil*.08+grit*.20;
                        if(kind>.5)variation+=m*.13+veil*.13;
                        base*=1+variation;
                    }
                    half3 h=SafeNormalize(sun.direction+v);
                    half spec=(kind>1.5 && kind<2.5)?.16h:.017h;
                    color=base*(sky+sun.color*direct*.69h);
                    color+=sun.color*direct*pow(saturate(dot(n,h)),32)*spec;
                }
                return half4(MixFog(color,i.fog),1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
}

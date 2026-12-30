Shader "Tavda3D/URP/SchoolCornerView"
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
            Name "Q06 retained frontage"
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

            struct Attr { float4 pos:POSITION; float3 normal:NORMAL; };
            struct V
            {
                float4 clip:SV_POSITION;
                float3 ws:TEXCOORD0;
                half3 n:TEXCOORD1;
                float3 wall:TEXCOORD2;
                half fog:TEXCOORD3;
            };

            V VS(Attr a)
            {
                V o;
                o.ws=TransformObjectToWorld(a.pos.xyz);
                o.clip=TransformWorldToHClip(o.ws);
                o.fog=ComputeFogFactor(o.clip.z);
                o.n=TransformObjectToWorldNormal(a.normal);
                // Local metric coordinates keep the three existing detail depths distinct.
                float3 d=a.pos.xyz-float3(154.52,-.30141214,7.60);
                o.wall=float3(dot(d.xz,float2(-.95574818,-.29418603)), d.y,
                    dot(d.xz,float2(-.29418603,.95574818)));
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
            float strip(float d,float r,float aa)
            {
                return 1-smoothstep(r-aa,r+aa,abs(d));
            }
            half3 paint(half3 c)
            {
                #ifndef UNITY_COLORSPACE_GAMMA
                    c=SRGBToLinear(c);
                #endif
                return c;
            }

            // Estimate in paint only. Same outer dimensions, sill heights, number
            // of bays and centre bars as the two storeys in the retained cache.
            half3 renderWall(float2 p,float2 local,float pixel,float seed)
            {
                float2 e=abs(local)-float2(.790,.745);
                float edge=max(e.x,e.y);
                float aa=clamp(.60*pixel,.003,.095);
                float under=-local.y-.745;
                float broad=cloud(p*float2(.34,.56));
                float grain=cloud(p*21)*saturate(1-16*pixel);
                float runoff=cloud(p*float2(9,.66));
                float coarse=cloud(p*float2(2.7,.26));
                float apron=smoothstep(0,.10,under)*(1-smoothstep(.15,1.34,under));
                float rain=strip(abs(local.x)-.76,.076,aa+.029)*apron;
                float wet=saturate(.46+runoff*.94+coarse*.60);
                float d=7.42-p.y;
                float drip=(1-smoothstep(.07,.91,d))*wet;
                float wear=1+broad*.141+grain*.13+runoff*.036+coarse*.043
                    -.092*drip-.20*rain*wet;
                half3 tint=paint(half3(.834,.746,.584));
                half3 plaster=tint*wear;
                // Local shade and a narrow limewash return around each retained frame.
                float surround=1-smoothstep(.101-aa,.101+aa,edge);
                float bevel=1-smoothstep(.004,.122+aa,edge);
                half3 lime=paint(half3(.856,.806,.703))*wear;
                plaster=lerp(plaster,lime,surround*.80);
                plaster*=1-bevel*lerp(.25,.53,saturate(local.y+.47));
                float width=strip(local.x,.907,aa);
                float sill=strip(under-.053,.053,aa)*width;
                float ledge=1-smoothstep(.055,.20+aa,abs(under-.114));
                plaster*=1-.30*ledge*width*smoothstep(.047,.127,under);
                plaster=lerp(plaster,paint(half3(.70,.68,.61))*(1.14-.27*saturate(under*9)),sill);
                // A recessed plinth and drip line, with staining rising from grade.
                float low=1-smoothstep(1.794-aa,1.794+aa,p.y);
                half3 base=paint(half3(.494,.461,.401));
                base*=.94+.16*broad+.20*grain+.09*coarse-.17*(1-smoothstep(.34,1.71,p.y));
                plaster=lerp(plaster,base,low);
                plaster*=1-.23*strip(p.y-1.744,.038,aa)+.08*strip(p.y-1.823,.033,aa);
                // Existing 230 mm strip. Folded metal top and shaded underside.
                float cornice=smoothstep(7.416-aa,7.416+aa,p.y);
                float face=strip(p.y-7.493,.072,aa);
                plaster*=1-.29*(1-smoothstep(.018,.263+aa,abs(d+.007)));
                half3 lip=lerp(paint(half3(.54,.538,.499)),paint(half3(.81,.77,.681)),face);
                return lerp(plaster,lip*(1+coarse*.041),cornice);
            }

            half3 glazing(float2 local,float seed,half3 view,half3 n,float pixel)
            {
                float2 uv=local/float2(1.40,1.34)+.5;
                half3 ray=reflect(-view,n);
                float pane=step(.5,uv.x);
                float bias=frac(seed*37.19+pane*5.43);
                float aa=clamp(pixel*.53,.004,.12);
                half sky=smoothstep(-.058,.275,ray.y+.04+.080*(bias-.5));
                half3 reflected=lerp(half3(.043,.066,.062),half3(.218,.303,.371),sky);
                reflected*=.74+.34*bias;
                float band=abs(uv.x-.5-.06*(seed-.5));
                float fold=sin(uv.x*91+seed*37)*saturate(1-20*pixel);
                float curtain=smoothstep(.358-aa,.358+aa,band)*step(.44,seed);
                half3 interior=lerp(half3(.017,.024,.028),half3(.052,.073,.087),seed);
                interior=lerp(interior,half3(.19,.184,.152)*(.87+.12*fold),curtain);
                float fres=1-saturate(dot(n,view));
                half3 glass=interior*.73+reflected*(.48+.42*fres*fres);
                float side=min(.70-abs(local.x),abs(local.x)-.035);
                float margin=min(side,.67-abs(local.y));
                glass*=.57+.43*smoothstep(.00,.095+aa,margin);
                glass*=1-.30*smoothstep(.44,.66,local.y);
                return glass;
            }

            half4 PS(V i):SV_Target
            {
                const float pitch=42.082216/13;
                float2 p=i.wall.xy;
                float col=clamp(floor(p.x/pitch),0,12);
                float level=step(4.57618,p.y);
                float2 local=p-float2((col+.5)*pitch,3.106183+2.94*level);
                float seed=hashCell(float2(col+8,level+3));
                float pixel=max(.0001,max(length(ddx(p)),length(ddy(p))));
                half3 n=normalize(i.n);
                half3 v=GetWorldSpaceNormalizeViewDir(i.ws);
                Light sun=GetMainLight(TransformWorldToShadowCoord(i.ws));
                half direct=saturate(dot(n,sun.direction))*sun.shadowAttenuation;
                half3 ambient=max(SampleSH(n),half3(.245,.268,.30));
                half3 color;
                if(i.wall.z>.032 && i.wall.z<.048)
                {
                    color=glazing(local,seed,v,n,pixel)*(.85+.15*direct);
                }
                else
                {
                    half3 base;
                    if(i.wall.z<.012) base=renderWall(p,local,pixel,seed);
                    else
                    {
                        float aa=clamp(.52*pixel,.002,.071);
                        float2 edge=float2(.79,.745)-abs(local);
                        float depth=min(edge.x,edge.y);
                        float nearGlass=smoothstep(.024-aa,.095+aa,depth);
                        float middle=step(.049,i.wall.z);
                        float relief=lerp(.64+.34*nearGlass,.76+.20*strip(local.x,.022,aa),middle);
                        base=paint(lerp(half3(.879,.85,.76),half3(.933,.917,.869),seed))*relief;
                    }
                    color=base*(ambient+sun.color*direct*.71);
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

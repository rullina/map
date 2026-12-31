Shader "Tavda3D/School/Corner44"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull Back
        ZWrite On
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

        struct Input44 {
            float3 p:POSITION;
            float3 n:NORMAL;
            half4 tint:COLOR;
            float2 uv:TEXCOORD0;
            float2 style:TEXCOORD1;
        };
        struct Vertex44 {
            float4 cs:SV_POSITION;
            float3 ws:TEXCOORD0;
            half3 n:TEXCOORD1;
            float2 uv:TEXCOORD2;
            float2 style:TEXCOORD3;
            half4 pigment:TEXCOORD4;
        };
        Vertex44 Project44(Input44 a)
        {
            Vertex44 o;
            o.ws=TransformObjectToWorld(a.p);
            o.cs=TransformWorldToHClip(o.ws);
            o.n=TransformObjectToWorldNormal(a.n);
            o.style=a.style;
            o.uv=a.uv;
            o.pigment=half4(SRGBToLinear(a.tint.rgb),ComputeFogFactor(o.cs.z));
            return o;
        }
        half4 Depth44(Vertex44 i):SV_Target { return 0; }
        ENDHLSL

        Pass
        {
            Name "Street paint"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Project44
            #pragma fragment Street44
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog

            // Continuous, metre-based original paint. Fade frequencies below a screen sample.
            float Salt44(float2 x)
            {
                float3 p=frac(x.xyx*float3(.1031,.1197,.0973));
                p+=dot(p,p.yzx+31.7);
                return frac((p.x+p.y)*p.z);
            }
            float Wash44(float2 x)
            {
                float2 g=floor(x), w=frac(x);
                w=w*w*(3-2*w);
                return lerp(lerp(Salt44(g),Salt44(g+float2(1,0)),w.x),
                            lerp(Salt44(g+float2(0,1)),Salt44(g+1),w.x),w.y);
            }
            float Seam44(float x, float period, float radius, float pixel)
            {
                float d=abs(frac(x/period+.5)-.5)*period;
                return (1-smoothstep(radius,radius+pixel,d))*radius/(radius+.5*pixel);
            }

            // Opaque glazing over the existing mass. A sky gradient follows the view;
            // muted variations behind the glass do not depict a room.
            half3 Pane44(float2 uv, float id, half3 ink, half3 n, half3 v, half3 ambient, half3 sun,
                         half3 lightDir, float footprint)
            {
                float roll=Salt44(float2(id,17));
                float split=Salt44(float2(id+13,3));
                float wave=sin((uv.x+split)*72)*saturate(1-18*footprint);
                float veil=1-smoothstep(.12,.21,.5-abs(uv.x-.5)+roll*.14);
                float shade=smoothstep(1.15-.62*split,1.174-.62*split,uv.y);
                half3 tone=lerp(ink*.62h,ink*1.47h,roll);
                tone=lerp(tone,half3(.30,.265,.207)*(1+.12*wave),saturate(veil*.39+shade*.54)*step(.31,split));
                float3 r=reflect(-(float3)v,(float3)n);
                float crest=.026+.048*Wash44(r.xz*17)+.025*Wash44(r.zx*48);
                half3 sky=lerp(half3(.76,.84,.89),half3(.18,.35,.61),saturate(r.y*1.47));
                sky=lerp(half3(.118,.137,.112),sky,smoothstep(crest-.024,crest+.035,r.y));
                half grazing=pow(1-saturate(dot(v,n)),5);
                half fresnel=.082h+.57h*grazing;
                half3 reflected=sky*clamp(ambient*1.8h+sun*.32h,.08h,1.08h);
                half3 col=lerp(tone*(ambient+sun*.21h),reflected,fresnel);
                col+=sun*pow(saturate(dot(r,lightDir)),120)*.24h;
                float edge=min(min(uv.x,1-uv.x),min(uv.y,1-uv.y));
                return col*(.62h+.38h*smoothstep(.027,.115,edge));
            }

            half4 Street44(Vertex44 i):SV_Target
            {
                float kind=i.style.x, id=i.style.y;
                float2 q=i.uv;
                float3 dx=ddx(i.ws), dy=ddy(i.ws);
                float px=clamp(max(length(dx),length(dy)),.0008,.35);
                half3 n=normalize(i.n);
                half3 eye=GetWorldSpaceNormalizeViewDir(i.ws);
                Light main=GetMainLight(TransformWorldToShadowCoord(i.ws));
                half3 ambient=max(SampleSH(n),half3(.085h,.098h,.12h));
                half3 sun=main.color*main.shadowAttenuation;
                half3 albedo=i.pigment.rgb;
                half3 result;
                if (kind>3.5 && kind<4.5)
                {
                    result=Pane44(q,round(id),albedo,n,eye,ambient,sun,main.direction,px);
                }
                else
                {
                    // On the sill panel use the quad coordinates for the two rain trails.
                    float2 p=q;
                    if (kind>5.5) p=float2(round(id)*1.81+q.x*1.7,q.y*.79);
                    float broad=Wash44(p*float2(.53,.77))-.5;
                    float run=Wash44(p*float2(6.7,.86)+4.8)-.5;
                    float grain=(Wash44(p*37.2)-.5)*saturate(1-27*px);
                    float wear=.13*broad+.065*run+.18*grain;
                    float relief=.012;
                    float shine=.006;
                    if (kind<.5)
                    {
                        float course=Seam44(p.y,2.92,.009,px);
                        float drip=1-smoothstep(0,.62,14.6-p.y);
                        wear-=.28*course+drip*(.22+.17*run);
                    }
                    else if (kind<1.5)
                    {
                        float course=floor(p.y/.49);
                        float u=p.x+.59*course;
                        float gap=max(Seam44(p.y,.49,.012,px),Seam44(u,1.57,.009,px));
                        float splash=1-smoothstep(.05,.52,p.y+id+run*.142+broad*.31);
                        float blocks=Salt44(float2(floor(u/1.57),course))-.5;
                        wear+=.136*blocks+.20*grain+.15*broad-.36*gap;
                        if (id>.1) albedo*=lerp(half3(1,1,1),half3(.58,.61,.55),splash);
                        relief=.035;
                    }
                    else if (kind<3.5)
                    {
                        wear*=.73;
                        shine=kind>2.5 ? .17 : .066;
                        float fleck=smoothstep(.26,.44,grain+.3*run-.18*broad);
                        albedo=lerp(albedo,half3(.18,.134,.089),fleck*.26);
                    }
                    else if (kind<5.5)
                    {
                        float flute=Seam44(p.x,.113,.017,px);
                        wear-=flute*.265;
                        shine=.042;
                    }
                    else
                    {
                        float rib=abs(abs(q.x-.5)-.436);
                        float streak=1-smoothstep(.011,.068+px*.16,rib);
                        wear-=(.15+run*.135)*streak*smoothstep(.08,.96,q.y);
                        wear-=.355*pow(saturate(q.y),8);
                    }
                    albedo*=clamp(1+wear,.35,1.31);
                    half3 tangent=SafeNormalize(cross(n,abs(n.y)>.97h?half3(1,0,0):half3(0,1,0)));
                    n=normalize(n+(tangent*(grain+run*.29)+cross(tangent,n)*grain)*relief);
                    half direct=saturate(dot(n,main.direction));
                    half spec=pow(saturate(dot(SafeNormalize(main.direction+eye),n)),42);
                    result=albedo*(ambient+sun*direct*.71h)+sun*direct*spec*shine;
                }
                return half4(MixFog(result,i.pigment.a),1);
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
            #pragma vertex Cast44
            #pragma fragment Depth44
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightPosition;
            float3 _LightDirection;
            Vertex44 Cast44(Input44 a)
            {
                Vertex44 o=Project44(a);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 dir=normalize(_LightPosition-o.ws);
                #else
                    float3 dir=_LightDirection;
                #endif
                o.cs=ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(o.ws,o.n,dir)));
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
            #pragma vertex Project44
            #pragma fragment Depth44
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
    Fallback Off
}

Shader "Tavda3D/URP/DistrictGround"
{
    Properties
    {
        _BaseMap ("Surface color", 2D) = "white" {}
        _DetailNormal ("OpenGL tangent normal", 2D) = "bump" {}
        _Arm ("Occlusion roughness metallic", 2D) = "white" {}
        _NearField ("Ground skylight",2D) = "black" {}
        _Grade ("Lighting gradient", 2D) = "black" {}
        _Coverage ("Road and grass edges", 2D) = "black" {}
        _GradeUV ("Ground transform", Vector) = (0,0,1,1)
        _CoverageUV ("Verge transform", Vector) = (0,0,1,1)
        _Gain ("Linear tint and normal scale", Vector) = (1,1,1,1)
        _Kind ("Material", Float) = 0
        _Metres ("Measured period", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _GradeUV, _CoverageUV, _Gain;
            float _Kind, _Metres;
        CBUFFER_END
        struct Attr { float3 p : POSITION; float3 n : NORMAL; };
        struct Vary { float4 pos : SV_POSITION; float3 world : TEXCOORD0; half fog : TEXCOORD1; };
        Vary Project(Attr v)
        {
            Vary o;
            o.world=TransformObjectToWorld(v.p);
            o.pos=TransformWorldToHClip(o.world);
            o.fog=ComputeFogFactor(o.pos.z);
            return o;
        }
        half4 Empty(Vary v) : SV_Target { return 0; }
        ENDHLSL

        Pass
        {
            Name "Ground"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma vertex Project
            #pragma fragment Ground
            #pragma target 3.5
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_DetailNormal); SAMPLER(sampler_DetailNormal);
            TEXTURE2D(_Arm); SAMPLER(sampler_Arm);
            TEXTURE2D(_NearField); SAMPLER(sampler_NearField);
            TEXTURE2D(_Grade); SAMPLER(sampler_Grade);
            TEXTURE2D(_Coverage); SAMPLER(sampler_Coverage);

            #include "School41Path.hlsl"
            // The field is continuous in district coordinates, including negative X and Z.
            float Noise(float2 p)
            {
                float2 id=floor(p);
                float2 f=frac(p);
                f=f*f*(3-2*f);
                float4 gx=id.x+float4(0,1,0,1);
                float4 gy=id.y+float4(0,0,1,1);
                float4 a=frac(gx*.1031);
                float4 b=frac(gy*.11369);
                float4 c=frac(gx*.13787);
                float4 d=a*(b+19.19)+b*(c+19.19)+c*(a+19.19);
                float4 n=frac((a+b+2*d)*(c+d));
                float2 row=lerp(n.xz,n.yw,f.x);
                return lerp(row.x,row.y,f.y);
            }

            // Private preview. The date switch must remove all six car footprints together.
            float _SchoolCourt;
            float _School41SingleSky;
            float CourtShadow(float2 p, float2 centre, float2 axis)
            {
                float2 d=p-centre;
                float2 q=abs(float2(dot(d,axis),dot(d,float2(-axis.y,axis.x))));
                float shell=length(max(q-float2(.58,1.61),0));
                float floorAO=1-smoothstep(.07,.53,shell);
                float tyre=length((q-float2(.752,1.31))*float2(1,.70));
                return max(floorAO*.72,1-smoothstep(.045,.295,tyre));
            }
            // Light paired ruts in loose sand. No corresponding depth measurement is available.
            float Trace(float lateral,float grain,float speck,float nearAmount)
            {
                float tread=abs(abs(lateral)-.756);
                float rim=1-smoothstep(.078,.126,tread);
                float land=1-smoothstep(.065,.16,abs(tread-.136)*2.3);
                float ribs=.5+.5*cos(tread*182.7);
                return ((rim*(.13+.22*ribs*nearAmount)-.075*land)*(.42+grain+speck*.20));
            }
            float AlongStreet(float s)
            {
                return -627.20741
                    +49.64849*saturate((s-(-1098.67624))/160.93077)
                    +4.75334*saturate((s-(-937.74548))/28.24567)
                    +4.69768*saturate((s-(-909.49981))/14.97126)
                    +3.50656*saturate((s-(-894.52855))/11.28884)
                    +18.50130*saturate((s-(-883.23971))/59.38424)
                    +9.59574*saturate((s-(-823.85547))/30.69079);
            }
            float TowardAvenue(float s)
            {
                return -793.16467
                    +7.02312*saturate((s-(536.50429))/6.74596)
                    +4.40713*saturate((s-(543.25025))/8.41575)
                    +1.93843*saturate((s-(551.66600))/12.51231)
                    +14.93002*saturate((s-(564.17831))/52.32016)
                    +7.47679*saturate((s-(616.49847))/28.07478)
                    +28.19264*saturate((s-(644.57325))/98.17266);
            }
            half4 Ground(Vary i) : SV_Target
            {
                float2 p=i.world.xz;
                float2 uv=p*float2(1,-1)/_Metres;
                float2 b=float2(.6*uv.x-.8*uv.y,.8*uv.x+.6*uv.y)+float2(.327,.181);
                float range=distance(_WorldSpaceCameraPos,i.world);
                float macro=Noise(p*.069+13.7);
                float middle=Noise(p*.36-51.5);
                float spots=Noise(p*1.53+7.23);
                float blend=smoothstep(.26,.73,middle*.66+macro*.34);
                half3 baseA=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,uv).rgb;
                half3 baseB=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,b).rgb;
                half3 albedo=lerp(baseA,baseB,blend)*_Gain.rgb;
                float2 g=SAMPLE_TEXTURE2D(_Grade,sampler_Grade,p*_GradeUV.zw+_GradeUV.xy).rg;
                half edge=2.h*SAMPLE_TEXTURE2D(_Coverage,sampler_Coverage,p*_CoverageUV.zw+_CoverageUV.xy).r-1.h;
                half2 cover=saturate(half2(edge,-edge));
                half2 texA=SAMPLE_TEXTURE2D(_DetailNormal,sampler_DetailNormal,uv).xy*2-1;
                half2 texB=SAMPLE_TEXTURE2D(_DetailNormal,sampler_DetailNormal,b).xy*2-1;
                // Unrotate the second frame before combining its tangent vectors.
                texB=half2(.6h*texB.x+.8h*texB.y,-.8h*texB.x+.6h*texB.y);
                half2 micro=lerp(texA,texB,blend)*_Gain.w*(1-smoothstep(25,132,range));
                half3 n=normalize(half3(g.x+micro.x,1,g.y-micro.y));
                half2 surface=lerp(SAMPLE_TEXTURE2D(_Arm,sampler_Arm,uv).rg,SAMPLE_TEXTURE2D(_Arm,sampler_Arm,b).rg,blend);
                half ao=lerp(1.h,surface.x,.71h);
                half rough=clamp(surface.y,.35h,.98h);
                half wide=macro-.5h;
                half fine=spots-.5h;
                half grain=clamp(5.6h*(baseA.g-baseB.g),-1.h,1.h);
                if (_Kind<1.5)
                {
                    half vigor=smoothstep(.16h,.79h,.46h*macro+.31h*middle+.23h*spots+.15h*grain);
                    half wear=saturate((.76h-cover.g)*2.15h+.24h*grain+.20h*fine);
                    albedo*=lerp(half3(1.18h,.86h,.79h),half3(.72h,1.16h,.97h),vigor);
                    albedo*=1+.22h*wide+.17h*fine;
                    albedo=lerp(albedo,albedo.r*half3(1.21h,.87h,.55h),wear);
                }
                else if (_Kind<2.5)
                {
                    half dust=saturate((.86h-cover.r)*1.43h+.24h*grain+.18h*fine);
                    albedo*=1+.17h*wide+.068h*fine;
                    albedo=lerp(albedo,half3(.19h,.151h,.111h)*(1+.25h*grain),dust*.69h);
                }
                else if (_Kind<3.5)
                {
                    half growth=saturate(cover.g*1.87h+grain*.3h+fine*.23h);
                    albedo*=1+.34h*wide+.18h*fine;
                    albedo=lerp(albedo,half3(.115h,.14h,.054h)*(1+.47h*grain),growth*.84h);
                    albedo*=1-.36h*cover.r;
                }
                else albedo*=1+.22h*wide+.105h*fine;

                // R is horizon loss near solids. Only G brings late-summer variations into the selected sector.
                half2 localField=SAMPLE_TEXTURE2D(_NearField,sampler_NearField,(p+float2(1984,1120))/float2(1792,1248)).rg;
                half variation=localField.g;
                if(_Kind<1.5){
                    float2 swath=mul(float2x2(.82,.57,-.57,.82),p);
                    half breaks=Noise(swath*float2(.17,.65)+macro*1.34);
                    half dry=smoothstep(.36h,.84h,macro*.29h+spots*.22h+middle*.21h+breaks*.28h+grain*.093h);
                    half3 herb=lerp(half3(.56,.74,.66),half3(1.09,.86,.63),dry);
                    half fleck=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,b*.241).g*_Gain.g;
                    herb*=clamp(.88h+fleck*.85h,.79h,1.23h);
                    albedo*=lerp(1.h,herb,variation*(.92h-.37h*cover.r));
                } else if(_Kind>4.5){
                    half streak=Noise(p*.72+13.12)-.5h;
                    half pocket=smoothstep(.58h,.90h,spots*.48h+middle*.33h+macro*.19h+grain*.19h);
                    albedo*=1.h+variation*(streak*.18h+fine*.105h-pocket*.19h);
                }
                // Baked horizon and parked vehicles reduce skylight once. Keep material AO independent.
                half legacy = 1.h - _School41SingleSky;
                half skyLoss = .89h*localField.r;
                ao*=1.h-skyLoss*legacy;
                albedo*=1.h-.43h*localField.r*legacy;
                // Isolate the parking apron by distance along and across the existing twin rail.
                float2 rel=p-float2(-1230.87,-312.61);
                if (_Kind>2.5 && _Kind<4.5 && variation>.002h && abs(rel.x)<34 && abs(rel.y)<24)
                {
                    float2 axis = dot(rel,float2(.956,.296)) < 0 ?
                        float2(.95333121,.30192648) : float2(.95732771,.28900459);
                    float s=dot(rel,axis);
                    float d=dot(rel,float2(-axis.y,axis.x));
                    float apron=smoothstep(.38,.96,d)*(1-smoothstep(9.1,13.6,d))*
                        smoothstep(-29,-20,s)*(1-smoothstep(25,31,s));
                    float2 lane=float2(s,d);
                    float small=Noise(p*10.8+14.71);
                    float mote=Noise(p*30.4-2.32);
                    float growthNoise=Noise(lane*float2(.59,1.24)+spots*.54);
                    float chalk=Noise(lane*float2(.367,4.21)+float2(8,growthNoise*.46+middle*.34));
                    float nearAmount=1-smoothstep(3.9,10.9,range);
                    float granular=(small-.5)*.42+(mote-.5)*(.19+.34*nearAmount);
                    float grit=smoothstep(.735,.905,mote*.74+small*.26);
                    float tracks=Trace(length(lane-float2(-2.29,7.57))-5.19,growthNoise,mote,nearAmount)*
                        smoothstep(-8.3,-5.46,s)*(1-smoothstep(-1.06,.53,s));
                    tracks+=Trace(d-(4.84+.123*s+.014*s*s),spots,small,nearAmount)*.66*
                        smoothstep(-4.54,-2.9,s)*(1-smoothstep(2.38,6.53,s));
                    tracks+=Trace(d-(6.61+.26*middle+.17*macro),middle,small,nearAmount)*.48;
                    float dirt=(spots-.5)*.16+(middle-.5)*.2+(growthNoise-.5)*.29+
                        (chalk-.5)*.27+granular-grit*.50-tracks;
                    half3 sand=albedo*half3(1.008h,1.136h,1.307h);
                    sand*=clamp(1+dirt,.34,1.69);
                    float segment=max(smoothstep(-21.2,-20.38,s)*(1-smoothstep(-5.91,-5.31,s)),
                        max(smoothstep(-4.31,-3.66,s)*(1-smoothstep(-2.66,-2.06,s)),
                        smoothstep(1.91,2.84,s)*(1-smoothstep(21.31,22.4,s))));
                    float roots=1-smoothstep(.035,.47+growthNoise*.34,abs(d-1.20)+.23*(small-.57));
                    float clump=segment*smoothstep(.265,.82,roots*.73+growthNoise*.58+granular*.83-.16);
                    half3 weeds=lerp(half3(.065,.078,.024),half3(.196,.156,.066),spots*.63+small*.37);
                    sand=lerp(sand,weeds*(.48+mote*.87),clump*.95);
                    albedo=lerp(albedo,sand,apron);
                    S41PathWear(lane,range,grain,.76h,clump,albedo);
                    if (_SchoolCourt>.5 && d>.8 && d<7.1)
                    {
                        float shade=0;
                        shade=max(shade,CourtShadow(p,float2(-1244.1001,-312.4785),float2(0.9859787,0.1668710)));
                        shade=max(shade,CourtShadow(p,float2(-1239.8496,-311.5621),float2(0.9851547,0.1716691)));
                        shade=max(shade,CourtShadow(p,float2(-1224.8387,-306.4588),float2(0.9756466,0.2193482)));
                        shade=max(shade,CourtShadow(p,float2(-1217.3807,-304.4206),float2(0.9918588,0.1273429)));
                        shade=max(shade,CourtShadow(p,float2(-1212.5456,-302.9828),float2(0.9877611,0.1559741)));
                        shade=max(shade,CourtShadow(p,float2(-1209.4960,-301.6873),float2(0.9865752,0.1633075)));
                        skyLoss=max(skyLoss,.76h*shade);
                        ao*=1.h-.76h*shade*legacy;
                        albedo*=1.h-.51h*shade*legacy;
                    }
                }
                // The two bends follow the retained local road centrelines, IDs 231316186 and 46033695.
                // Marks only. No inferred depth is added to the mesh, walking support or wheel casts.
                if (variation>.002h && _Kind>3.5 && _Kind<4.5 &&
                    p.x>-1115 && p.x<-715 && p.y<-520 && p.y>-760)
                {
                    float east=AlongStreet(p.x);
                    float north=TowardAvenue(-p.y);
                    float dy=(p.y-east)*.956;
                    float dx=(p.x-north)*.962;
                    float e=smoothstep(-1108,-1097,p.x)*(1-smoothstep(-801,-791,p.x))*
                        (1-smoothstep(2.12,2.79,abs(dy)));
                    float w=smoothstep(-745,-732,p.y)*(1-smoothstep(-545,-536,p.y))*
                        (1-smoothstep(2.5,3.18,abs(dx)));
                    float limit=saturate(e+w)*variation;
                    if(limit>.001)
                    {
                        float bend=smoothstep(-800,-792,p.x)+smoothstep(5.0,9.0,abs(dy));
                        float join=saturate(bend);
                        float2 tc=lerp(float2(p.x,dy),float2(-p.y,dx),join);
                        float verge=abs(tc.y)/lerp(2.5,3,join);
                        float turn=Noise(float2(tc.x*.118,12.81))-.5;
                        float lateral=tc.y+.57*turn+.16*(middle-.5);
                        float worn=abs(abs(lateral)-.749);
                        float rad=Noise(tc*float2(.23,1.31));
                        float roll=smoothstep(.076,.46,worn+.085*spots);
                        float ridge=1-smoothstep(.02,.235,abs(worn-.317));
                        float close=1-smoothstep(3.6,18,range);
                        float streak=Noise(float2(tc.x*.43,lateral*5.2+spots*.38))-.5;
                        float dust=Noise(p*11.8);
                        float flint=Noise(p*26.15+8.31);
                        float farFade=1-smoothstep(12,59,range);
                        float grainy=(dust-.5)*.37*farFade+(flint-.5)*.51*close;
                        float tyre=Trace(lateral,spots,dust,close)*close*smoothstep(.32,.78,middle);
                        float chips=smoothstep(.715,.864,flint*.87+dust*.13)*close;
                        float loose=lerp(.62,1,smoothstep(.11,.61,rad));
                        float rim=smoothstep(.77,1,verge);
                        float wornTint=clamp(1.0+grainy+streak*.29+(rad-.5)*.30+(middle-.5)*.23+
                            (spots-.5)*.29+ridge*.068-(1-roll)*.21*loose-rim*.25-tyre*.76-chips*.45,.35,1.58);
                        half3 powder=albedo*half3(.961,1.079,1.185)*wornTint;
                        albedo=lerp(albedo,powder,limit);
                        // Granular glints break up at walking distance and fade to the parent normal.
                        half2 gritAxis=half2(dust-.5,flint-.5);
                        n=normalize(n+half3(gritAxis.x,0,gritAxis.y)*limit*(.11*farFade+.12*close));
                    }
                }
                if (variation>.002h && _Kind<1.5 && range<86)
                {
                    float heat=Noise(float2(p.x*.51+p.y*.18,p.y*.42)+2.7*macro+.72*middle);
                    float sprig=Noise(p*5.61+2.45*spots);
                    float pale=smoothstep(.48,.86,heat*.46+spots*.25+sprig*.29+grain*.073);
                    float tone=(sprig-.5)*.47+(heat-.5)*.35;
                    half3 lawn=lerp(half3(.857,.93,.85),half3(1.36,1.06,.866),pale);
                    albedo*=lerp(1.0h,lawn*(1+tone),variation*(1-smoothstep(16,86,range)));
                }
                Light sun=GetMainLight(TransformWorldToShadowCoord(i.world));
                half3 view=GetWorldSpaceNormalizeViewDir(i.world);
                half3 h=SafeNormalize(sun.direction+view);
                half noL=saturate(dot(n,sun.direction));
                half noH=saturate(dot(n,h));
                half broad=pow(noH,lerp(58.h,6.h,rough*rough));
                half spec=.018h*broad*(1.12h-rough);
                half3 indirect=max(SampleSH(n),half3(.05,.058,.069))*(1.h-skyLoss*_School41SingleSky);
                half3 direct=sun.color*sun.shadowAttenuation*noL;
                half3 result=albedo*ao*indirect+direct*(albedo*lerp(1.h,ao,.37h)+spec);
                return half4(MixFog(result,i.fog),1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZTest LEqual
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex Shadow
            #pragma fragment Empty
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightDirection;
            float3 _LightPosition;
            Vary Shadow(Attr v)
            {
                Vary o=Project(v);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 dir=normalize(_LightPosition-o.world);
                #else
                    float3 dir=_LightDirection;
                #endif
                o.pos=TransformWorldToHClip(ApplyShadowBias(o.world,TransformObjectToWorldNormal(v.n),dir));
                o.pos=ApplyShadowClamping(o.pos);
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
            #pragma vertex Project
            #pragma fragment Empty
            ENDHLSL
        }
    }
}

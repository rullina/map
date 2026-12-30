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
                ao*=1.h-.89h*localField.r;
                albedo*=1.h-.43h*localField.r;
                Light sun=GetMainLight(TransformWorldToShadowCoord(i.world));
                half3 view=GetWorldSpaceNormalizeViewDir(i.world);
                half3 h=SafeNormalize(sun.direction+view);
                half noL=saturate(dot(n,sun.direction));
                half noH=saturate(dot(n,h));
                half broad=pow(noH,lerp(58.h,6.h,rough*rough));
                half spec=.018h*broad*(1.12h-rough);
                half3 indirect=max(SampleSH(n),half3(.05,.058,.069));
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

Shader "Tavda3D/URP/FieldSurface"
{
    Properties
    {
        _BaseMap ("Colour", 2D) = "white" {}
        _Normal ("Tangent normal", 2D) = "bump" {}
        [HideInInspector] _Daylight ("Pane environment", 2D) = "black" {}
        [HideInInspector] _HorizonColor ("Horizon", Color) = (0,0,0,1)
        [HideInInspector] _GroundColor ("Ground", Color) = (0,0,0,1)
        [HideInInspector] _SunDir ("Sun direction", Vector) = (0,1,0,0)
        [HideInInspector] _SolarPreview ("Solar preview", Float) = 0
        _Cutoff ("Leaf mask threshold", Range(0,1)) = 0
        _Leaf ("Laminar surface", Float) = 0
        _Relief ("Bark normal weight", Float) = 0
        _Roughness ("Roughness", Range(0,1)) = .75
        _Metallic ("Metallic", Range(0,1)) = 0
        _Cull ("Cull", Float) = 2
        _Vertical ("Local height and inverse span", Vector) = (0,1,0,0)
        [HideInInspector] _GrassEdge ("Street edge UV and taper", Vector) = (0,0,0,0)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull [_Cull]
        ZWrite On
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
        TEXTURE2D(_Normal); SAMPLER(sampler_Normal);
        CBUFFER_START(UnityPerMaterial)
            float4 _Vertical, _GrassEdge;
            half4 _HorizonColor, _GroundColor;
            float4 _SunDir;
            float _SolarPreview;
            half _Cutoff, _Leaf, _Relief, _Roughness, _Metallic, _Cull;
        CBUFFER_END
        struct Vertex {
            float3 p : POSITION;
            float3 n : NORMAL;
            half4 tint : COLOR;
            float2 uv : TEXCOORD0;
        };
        struct Vary {
            float4 clipPos : SV_POSITION;
            float3 world : TEXCOORD0;
            half3 normal : TEXCOORD1;
            float2 uv : TEXCOORD2;
            half4 tint : TEXCOORD3;
            half haze : TEXCOORD4;
        };
        Vary Project(Vertex v)
        {
            Vary o;
            o.world = TransformObjectToWorld(v.p);
            o.normal = TransformObjectToWorldNormal(v.n);
            o.clipPos = TransformWorldToHClip(o.world);
            o.haze = ComputeFogFactor(o.clipPos.z);
            o.uv = v.uv;
            // Byte colours store sRGB. Vertex attributes do not get sampler conversion.
            o.tint = half4(SRGBToLinear(v.tint.rgb), saturate((v.p.y-_Vertical.x)*_Vertical.y));
            return o;
        }
        void Cut(Vary i)
        {
            if (_Cutoff > .001h)
                clip(SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv).a-_Cutoff);
        }
        half4 Depth(Vary i) : SV_Target { Cut(i); return 0; }
        ENDHLSL
        Pass
        {
            Name "Daylight"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Project
            #pragma fragment Daylight
            // The first scene draw can request this variant before the review camera renders.
            // Prevent cold Editor frames from showing the ordinary finish on window panes.
            #pragma editor_sync_compilation
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            // Selected at runtime. Keep both variants in the Windows Player.
            #pragma multi_compile_local_fragment _ _TAVDA_PANE
            #if defined(_TAVDA_PANE)
                TEXTURE2D(_Daylight); SAMPLER(sampler_Daylight);
                #include "../Shaders/TavdaDaylight.hlsl"
            #endif

            half4 Daylight(Vary i, FRONT_FACE_TYPE facing : FRONT_FACE_SEMANTIC) : SV_Target
            {
                half4 tex = SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv);
                clip(tex.a-_Cutoff);
                half3 n = normalize(i.normal) * IS_FRONT_VFACE(facing,1,-1);
                if (_Relief>.001h)
                {
                    float3 dx=ddx(i.world), dy=ddy(i.world);
                    float2 du=ddx(i.uv), dv=ddy(i.uv);
                    float3 a=cross(dy,n), b=cross(n,dx);
                    float3 t=a*du.x+b*dv.x, v=a*du.y+b*dv.y;
                    float d=rsqrt(max(1e-16,max(dot(t,t),dot(v,v))));
                    float3 bump=SAMPLE_TEXTURE2D(_Normal,sampler_Normal,i.uv).rgb*2-1;
                    n=normalize(n*max(.12,bump.z)+(t*bump.x+v*bump.y)*d*_Relief);
                }
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.world));
                half3 indirect=max(SampleSH(n),half3(.05,.055,.07));
                half3 energy=sun.color;
                #if defined(UNITY_COLORSPACE_GAMMA)
                    tex.rgb=SRGBToLinear(tex.rgb);
                    indirect=SRGBToLinear(indirect);
                    energy=SRGBToLinear(energy);
                #endif
                half3 albedo=i.tint.rgb*tex.rgb;
                if (_GrassEdge.x > 0)
                {
                    float metres = abs(i.uv.y * _GrassEdge.x - _GrassEdge.y);
                    half blend = smoothstep(_GrassEdge.z, _GrassEdge.w, metres);
                    albedo *= lerp(half3(.47h, .70h, .55h), half3(1, 1, 1), blend);
                }
                half3 view=GetWorldSpaceNormalizeViewDir(i.world);
                half ndl=dot(n,sun.direction);
                half3 direct=energy*sun.shadowAttenuation;
                half3 lit;
                if (_Leaf>.5h)
                {
                    half wrap=saturate(.72h*ndl+.28h);
                    half forward=pow(saturate(dot(view,-sun.direction)),4);
                    half transmission=saturate(-ndl)*(.24h+.38h*forward);
                    half occlusion=lerp(.61h,1.04h,smoothstep(.02h,.94h,i.tint.a));
                    half3 sky=max(indirect,half3(.12h,.145h,.154h));
                    half3 lamina=wrap+half3(1.08h,.94h,.48h)*transmission;
                    lit=albedo*occlusion*(sky+direct*lamina);
                    lit+=direct*.009h*pow(saturate(dot(n,SafeNormalize(view+sun.direction))),21)*saturate(ndl);
                }
                else
                {
                    #if defined(_TAVDA_PANE)
                    // A rough dielectric front over the existing opaque, tinted backing.
                    half grazing = pow(1 - saturate(dot(n,view)), 5);
                    half reflectance = lerp(.04h, 1.h, grazing);
                    float3 reflected = normalize(reflect(-(float3)view, (float3)n));
                    half3 environment = TavdaSkyRadiance(reflected, 1 + 8 * _Roughness);
                    half3 backing = albedo * (indirect + direct * saturate(ndl));
                    lit = lerp(backing, environment, reflectance);
                    #else
                    half smooth=1-_Roughness;
                    half gloss=pow(saturate(dot(n,SafeNormalize(view+sun.direction))),lerp(8.h,160.h,smooth*smooth));
                    half fresnel=pow(1-saturate(dot(n,view)),5);
                    half3 f0=lerp(.038h,albedo,_Metallic);
                    half3 sky=half3(.21h,.31h,.43h)*saturate(reflect(-view,n).y*.65h+.35h);
                    half3 reflection=lerp(f0,1,fresnel)*sky*smooth;
                    lit=albedo*(indirect+direct*saturate(ndl))*(1-.63h*_Metallic)
                        +reflection+direct*gloss*saturate(ndl)*f0*(.1h+smooth*3.1h);
                    #endif
                }
                #if defined(UNITY_COLORSPACE_GAMMA)
                    lit=LinearToSRGB(lit);
                #endif
                return half4(MixFog(lit,i.haze),1);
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
            #pragma target 3.5
            #pragma vertex Shadow
            #pragma fragment Depth
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightDirection;
            float3 _LightPosition;
            Vary Shadow(Vertex v)
            {
                Vary o=Project(v);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 dir=normalize(_LightPosition-o.world);
                #else
                    float3 dir=_LightDirection;
                #endif
                float3 n=o.normal;
                if (_Cull==0 && dot(dir,n)<0) n=-n;
                o.clipPos=TransformWorldToHClip(ApplyShadowBias(o.world,n,dir));
                o.clipPos=ApplyShadowClamping(o.clipPos);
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
            #pragma vertex Project
            #pragma fragment Depth
            ENDHLSL
        }
    }
}

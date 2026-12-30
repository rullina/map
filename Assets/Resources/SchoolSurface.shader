Shader "Tavda3D/URP/School40"
{
 Properties {
  _BaseMap("Albedo",2D)="white"{}
  _NormalMap("Microrelief",2D)="bump"{}
  _Scan("Surface photo",2D)="white"{}
  _ScanNormal("Scanned relief",2D)="bump"{}
  _Tone("White point and size",Vector)=(1,1,1,1)
  _Blend("Scan weight",Vector)=(0,0,0,0)
  _NearField("Ground skylight",2D)="black"{}
  _Stucco("Exterior plaster",Float)=0
  _Plant("Unmown ground",Float)=0
  _BaseColor("Tint",Color)=(1,1,1,1)
  _Density("Scale",Float)=1
  _Weight("Strength",Float)=1
  _Sheen("Reflection",Range(0,1))=.1
  _Weather("Age",Range(0,1))=0
  _InvMean("Inverse linear mean",Float)=1.94
 }
 SubShader {
  Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
  Pass {
   Name "School finish"
   Tags { "LightMode"="UniversalForward" }
   HLSLPROGRAM
   #pragma target 3.5
   #pragma vertex VS
   #pragma fragment PS
   #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
   #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
   #pragma multi_compile_fog
   #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
   #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
   TEXTURE2D(_NearField); SAMPLER(sampler_NearField);
   TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
   TEXTURE2D(_NormalMap); SAMPLER(sampler_NormalMap);
   TEXTURE2D(_Scan); SAMPLER(sampler_Scan);
   TEXTURE2D(_ScanNormal); SAMPLER(sampler_ScanNormal);
   CBUFFER_START(UnityPerMaterial)
    half4 _BaseColor;
    float4 _Tone,_Blend;
    float _Plant,_Stucco;
    float _Density, _Weight, _Sheen, _Weather, _InvMean;
   CBUFFER_END
   struct Attr { float4 pos:POSITION; float3 normal:NORMAL; };
   struct V { float4 pos:SV_POSITION; float3 p:TEXCOORD0; half3 n:TEXCOORD1; float2 uv:TEXCOORD2; half fog:TEXCOORD3; half3 axis:TEXCOORD4; };
   V VS(Attr a) {
    V o;
    o.p=TransformObjectToWorld(a.pos.xyz);
    o.pos=TransformWorldToHClip(o.p);
    o.n=TransformObjectToWorldNormal(a.normal);
    o.fog=ComputeFogFactor(o.pos.z);
    float3 p=o.p-float3(-1219,35,-356);
    if (abs(o.n.y)>.72){
      o.axis=float3(1,0,0);o.uv=float2(p.x,p.z);
    }else{
      float3 t=normalize(cross(o.n,half3(0,1,0)));
      o.axis=t;
      o.uv=float2(dot(p,t),p.y);
    }
    o.uv*=_Density;
    return o;
   }
   half4 PS(V i):SV_Target {
    half3 geom=normalize(i.n);
    half3 t=normalize(i.axis);
    half3 b=normalize(cross(t,geom));
    if(abs(geom.y)>.72h)b=half3(0,0,1);
    half3 tex=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv).rgb;
    half3 dn=SAMPLE_TEXTURE2D(_NormalMap,sampler_NormalMap,i.uv).xyz*2-1;
    float2 coord=i.uv*(_Tone.w/_Density)+float2(.371,.271);
    half3 scan=SAMPLE_TEXTURE2D(_Scan,sampler_Scan,coord).rgb*_Tone.xyz;
    half3 scanN=SAMPLE_TEXTURE2D(_ScanNormal,sampler_ScanNormal,coord).rgb*2-1;
    float2 second=mul(float2x2(.692,-.722,.722,.692),coord)*.229;
    half3 blanket=SAMPLE_TEXTURE2D(_Scan,sampler_Scan,second).rgb*_Tone.xyz;
    half3 n=normalize(geom+t*(dn.x*_Weight+scanN.x*_Blend.y)+b*(dn.y*_Weight+scanN.y*_Blend.y));
    half3 albedo=_BaseColor.rgb*clamp(tex*_InvMean,.12h,2.1h);
    half3 repro=lerp(saturate(scan.g*.36)*2.7778,clamp(scan,.12,2.3),.43h);
    albedo*=lerp(1.0h,clamp(repro,.19h,1.83h),_Blend.x);
    albedo*=1+clamp((blanket.g-1)*.44,-.18,.14)*_Blend.x;
    if(_Plant>.5h) {
      float2 bank=mul(float2x2(-.88,.475,.475,.88),second*.68)+float2(.183,.988);
      half cast=SAMPLE_TEXTURE2D(_Scan,sampler_Scan,bank).r*_Tone.x;
      half dry=saturate((1.18-blanket.g)*1.4+(cast-1)*1.08);
      albedo*=lerp(half3(.63,.78,.75),half3(1.09,.76,.63),dry);
    }
    // Break up uniform lower edges without moving doors, wall edges or the ground.
    half wet=(1-saturate((i.p.y-36.45)*1.8h))*(1-abs(geom.y));
    float2 extent=(i.p.xz+float2(1219,356))*.084;
    half macro=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,extent+float2(.12,.46)).g*_InvMean;
    albedo*=1+_Weather*clamp((macro-1)*.50,-.14,.11)-wet*.16*_Weather;
    if(_Stucco>.5h && abs(geom.y)<.4h){
      float2 run=coord*float2(1.24,.18);
      half streak=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,run).g*_InvMean;
      half stain=SAMPLE_TEXTURE2D(_Scan,sampler_Scan,coord*float2(.46,.075)).g*_Tone.y;
      half lower=1-smoothstep(36.55h,37.44h,i.p.y+(streak-1)*.65);
      half drain=clamp((1-streak)*1.07h+(1-stain)*1.68h,-.045h,.26h);
      half nearSill=1-saturate(min(abs(i.p.y-37.24h),abs(i.p.y-41.06h))*1.62h);
      albedo*=1-clamp(drain*(.47+lower*.67+nearSill*.32),-.045h,.21h);
      albedo*=lerp(half3(1,1,1),half3(.87,.84,.79),lower);
      albedo*=clamp(.73+.24*blanket.g,.87,1.07);
    }
    if(geom.y>.68h){
      half close=SAMPLE_TEXTURE2D(_NearField,sampler_NearField,(i.p.xz+float2(1984,1120))/float2(1792,1248)).r;
      albedo*=1-.95h*close;
    }
    Light sun=GetMainLight(TransformWorldToShadowCoord(i.p));
    half direct=saturate(dot(n,sun.direction))*sun.shadowAttenuation;
    half3 sky=max(SampleSH(n),half3(.105,.121,.15));
    half3 v=GetWorldSpaceNormalizeViewDir(i.p);
    half3 h=SafeNormalize(sun.direction+v);
    half spec=pow(max(0,dot(h,n)),lerp(16,55,_Sheen))*_Sheen;
    half3 col=albedo*(sky+sun.color*direct*.68)+sun.color*direct*spec*.15;
    return half4(MixFog(col,i.fog),1);
   }
   ENDHLSL
  }
  UsePass "Universal Render Pipeline/Lit/ShadowCaster"
  UsePass "Universal Render Pipeline/Lit/DepthOnly"
  UsePass "Universal Render Pipeline/Lit/DepthNormals"
 }
}

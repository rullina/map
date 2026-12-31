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
   float _School41SingleSky;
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

   // R13. G1 main block only, metres from the west end of the street wall.
   // Local x runs east along the frontage, y into the yard. Keep positions in float.
   float2 R13Frame(float2 xz) {
    return mul(float2x2(.96267927,.27064481, .27064481,-.96267927),xz);
   }

   float R13Material() {
    float kind=0;
    if (_Stucco>.5 && _Blend.x>.99 && abs(_Tone.w-.632911)<.00001 && abs(_Density-1.0/2.4)<.0001) kind=1;
    // SchoolLook shares the concrete scan with planters. Match #807d75 in either
    // material color space as well as the scan and U02 scale, then test the plane.
    [branch] if (_Stucco<.5 && abs(_Density-.625)<.0001 && abs(_Tone.w-.471698)<.00001) {
     float3 c=_BaseColor.rgb;
     if (all(abs(c-float3(.21586,.20508,.17789))<.0015) ||
         all(abs(c-float3(128,125,117)/255.0)<.0015)) kind=2;
    }
    return kind;
   }

   // x = distance to a window axis (-1 off, 3 blank), y = height above grade,
   // z = face of a plastered reveal. Exclude the gym, low link and connector closures.
   float3 R13Profile(float2 q, float2 f, float h, bool plinth) {
    const float3 off=float3(-1,0,0);
    if (max(abs(f.x),abs(f.y))<.998 || any(q<-.18) || any(q>float2(50.30,24.95))) return off;
    if (plinth ? (h< -2.801 || h>.001) : (h<-.001 || h>7.181)) return off;

    bool side=abs(f.x)>.998;
    float s=side?q.y:q.x;
    // Along-wall limits, perpendicular coordinates at both ends, number of pitches.
    float4 span;
    float count=1, drop=1.55;
    bool blank=false;
    if (f.y<-.998) {
     if (s<43.11924) { span=float4(0,43.11924,0,0); count=14; }
     else { span=float4(43.11924,50.11230,0,-.00765); count=2; }
     // Two unused gate pitches and the W4 infill from SchoolWest on level one.
     blank=(s>40.0393 && s<46.6158) || (h<3.46 && s>9.2398 && s<12.3198);
     drop=.55+.50*saturate((23.4-s)/8.3)+.20*saturate((15.1-s)/15.1);
    } else if (f.y>.998) {
     if (s<5.17353) span=float4(.00741,5.17353,24.76630,24.75400);
     else if (q.y>23) span=float4(5.17353,9.74221,24.75400,24.76077);
     else if (s<34.3102) {
      span=float4(9.73997,34.30983,11.91058,11.89989); count=8;
      drop=.55+saturate((30.0-s)*.061);
     } else {
      span=float4(34.31059,40.68966,19.21303,19.20935); count=2;
      drop=.71-.0133*(s-34.31);
     }
    } else if (f.x<-.998) {
     if (q.x<10) {
      span=float4(0,24.76630,0,.00741); count=8;
      drop=min(1.55,1.25+.048*s);
     } else if (q.x<37) {
      span=float4(11.89989,19.21303,34.30983,34.31059); count=2;
      drop=max(.55,.71+.048*(s-19.213));
     } else {
      if (s>=24.7048) return off;
      span=float4(19.20935,24.70519,40.68966,40.69232);
      drop=.625+.047*(s-19.209);
     }
    } else {
     if (q.x<30) { span=float4(11.91058,24.76077,9.73997,9.74221); count=4; }
     else {
      if (s>=24.6951) return off;
      span=float4(-.00765,24.69548,50.11230,50.11673); count=8;
      drop=max(.55,.75+.048*(s-24.695));
     }
    }

    if (s<span.x-.0003 || s>span.y+.0003) return off;
    float along=(s-span.x)/(span.y-span.x);
    float depth=((side?q.x:q.y)-lerp(span.z,span.w,along))*sign(side?f.x:f.y);
    float dist=abs(frac(along*count)-.5)*(span.y-span.x)/count;
    // Wall, 14-21 mm render and 163 mm reveal noses only. Reject decorative solids.
    bool nose=abs(depth-.163)<.001;
    bool skin=depth>.013 && depth<.022;
    if (abs(depth)>.001 && (plinth || (!skin && !nose))) return off;
    if (nose) {
     float lip=h<3.46?.79:4.30;
     float head=h<3.46?2.85:6.34;
     bool jamb=dist>.802 && dist<.838 && h>lip-.043 && h<head+.042;
     bool cap=dist<.851 && h>head+.040 && h<head+.080;
     if (blank || !(jamb || cap)) return off;
    }
    return float3(blank?3.0:dist,h+drop,nose?1.0:0.0);
   }

   // Dry mineral finish. Reuse the project's linear normals and sRGB albedos.
   // Gradients are taken before any per-fragment wall or opening decisions.
   void R13Finish(float3 p, half3 geom, half3 t, half3 b, half3 dn,
                  half3 dryBase, bool plinth, inout half3 albedo, inout half3 n) {
    float2 q=R13Frame(p.xz+float2(1266.89,342.36));
    float2 f=R13Frame(geom.xz);
    float h=p.y-36.54924;
    // Match cross(normal,up) without inheriting the small per-strip normal jitter.
    float2 m=float2(abs(f.x)>.998 ? -sign(f.x)*q.y : sign(f.y)*q.x,h);
    float2 dx=ddx(m), dy=ddy(m);
    float3 wall=R13Profile(q,f,h,plinth);
    [branch] if (wall.x<0 || abs(geom.y)>.01) return;

    // Low mip of the same dry aggregate gives soft, metre-scale patch boundaries.
    float2 flow=float2(.286,.036);
    float field=SAMPLE_TEXTURE2D_LOD(_BaseMap,sampler_BaseMap,m*.037+float2(.31,.71),4.35).g;
    float grain=SAMPLE_TEXTURE2D_GRAD(_BaseMap,sampler_BaseMap,m*flow+float2(.54,.19),dx*flow,dy*flow).g;
    float mean=plinth?.522:.515;
    float patch=saturate(.5+(field-mean)*(plinth?24:43));
    float trace=saturate(.46+(mean-grain)*(plinth?7:13));
    float aa=1-smoothstep(.038,.115,max(length(dx),length(dy)));

    // The splash and sill traces share the same irregular edge.
    float edge=abs(wall.x-.855+(patch-.5)*.052+(trace-.5)*.016);
    float flank=1-smoothstep(.018,.150+.040*patch,edge);
    [branch] if (plinth) {
     // At the cap, thin mineral leaching. At grade, a warmer broken splash zone.
     float top=1-smoothstep(.008,.053+.064*trace,-h);
     float foot=1-smoothstep(.025,.16+.19*patch,wall.y+.091*(trace-.5));
     float wash=(1-smoothstep(.03,.33+.26*patch,-h))*flank*aa;
     albedo=dryBase*(1+(patch-.5)*.19-top*.090+wash*(.029+.076*trace));
     albedo*=1-half3(.136,.153,.169)*foot*(.64+.63*trace);
     n=normalize(n+(t*dn.x+b*dn.y)*.15h);
     return;
    }

    // A softer skirt under the lip fades before the next projecting band.
    float fall=(h>3.54?4.16:.65)-h;
    float skirt=1-smoothstep(.78,.92,wall.x);
    float trail=smoothstep(0,.027,fall)*(1-smoothstep(.055,.30+.30*patch+.10*trace,fall));
    float runoff=trail*(flank*(.052+.145*trace+.054*patch)*aa+
                        skirt*(.016+.049*trace)*(1-smoothstep(.06,.27,fall)));

    // Aspect is fixed to geographic south. Shadows and current sun still light n below.
    float exposure=saturate(.29+.71*geom.z-.10*geom.x);
    float splash=1-smoothstep(.005,.115+.22*patch,h+.072*(trace-.5));
    float grime=runoff+splash*(.026+.093*trace)+wall.z*(.032+.053*trace);
    float side=1-smoothstep(.020,.128,abs(wall.x-.85));
    float lip=h<3.46?.79:4.30;
    float jamb=side*smoothstep(-.12,.035,h-lip)*(1-smoothstep(2.03,2.16,h-lip));
    grime+=jamb*(.025+.055*trace)*aa;
    float chalk=exposure*patch*(1-splash)*(1-.65*wall.z);
    half3 tint=1+half3(.054,.064,.087)*chalk-half3(.98,1.02,1.06)*min(grime,.29);
    tint*=.966+.098*(patch-.5)+.029*(.5-trace);
    albedo=dryBase*tint;

    // A second, rotated relief scale survives street mips. Inverse-rotate its slopes.
    const float2x2 spin=float2x2(.8,-.6,.6,.8);
    float2 uv=mul(spin,m)*.213+float2(.73,.37);
    half2 pores=SAMPLE_TEXTURE2D_GRAD(_NormalMap,sampler_NormalMap,uv,mul(spin,dx)*.213,mul(spin,dy)*.213).xy*2-1;
    half2 slope=mul(pores,spin)*(.54+.22*patch)+dn.xy*.23h;
    n=normalize(n+t*slope.x+b*slope.y);
   }

   #include "School41Path.hlsl"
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
    S41PathSurface(i.p,geom.y,_Plant,_Tone.w,_Density,tex.g*_InvMean,scan.g,albedo);
    half3 r13Dry=albedo;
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
    // Leave the School40 result in place for every other material and plane.
    float r13Material=R13Material();
    [branch] if (r13Material>0)
      R13Finish(i.p,geom,t,b,dn,r13Dry,r13Material>1,albedo,n);
    half skyLoss = 0;
    if(geom.y>.68h){
      half close=SAMPLE_TEXTURE2D(_NearField,sampler_NearField,(i.p.xz+float2(1984,1120))/float2(1792,1248)).r;
      half loss = .95h*close;
      skyLoss = loss * _School41SingleSky;
      albedo*=1-(loss-skyLoss);
    }
    Light sun=GetMainLight(TransformWorldToShadowCoord(i.p));
    half direct=saturate(dot(n,sun.direction))*sun.shadowAttenuation;
    half3 sky=max(SampleSH(n),half3(.105,.121,.15))*(1-skyLoss);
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

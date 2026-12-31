Shader "Tavda3D/URP/SchoolL46"
{
    Properties
    {
        _Brick ("Masonry", 2D) = "white" {}
        _BrickNormal ("Masonry normal", 2D) = "bump" {}
        _Stone ("Concrete", 2D) = "white" {}
        _StoneNormal ("Concrete normal", 2D) = "bump" {}
        _Daylight ("TavdaDay", 2D) = "black" {}
        [HideInInspector] _HorizonColor ("Horizon", Color) = (.76,.86,.94,1)
        [HideInInspector] _GroundColor ("Ground", Color) = (.42,.45,.40,1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        ZWrite On
        Cull Back
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _Daylight_TexelSize;
            half4 _HorizonColor, _GroundColor;
        CBUFFER_END
        struct InVertex
        {
            float3 p : POSITION;
            float3 n : NORMAL;
            half4 tint : COLOR;
            float4 uv : TEXCOORD0;
        };
        struct Fragment
        {
            float4 pos : SV_POSITION;
            float3 ws : TEXCOORD0;
            half3 normal : TEXCOORD1;
            float4 uv : TEXCOORD2;
            half3 color : TEXCOORD3;
            half fog : TEXCOORD4;
        };
        Fragment Project(InVertex v)
        {
            Fragment o;
            o.ws = TransformObjectToWorld(v.p);
            o.pos = TransformWorldToHClip(o.ws);
            o.normal = TransformObjectToWorldNormal(v.n);
            o.uv = v.uv;
            o.color = SRGBToLinear(v.tint.rgb);
            o.fog = ComputeFogFactor(o.pos.z);
            return o;
        }
        half4 Depth(Fragment i) : SV_Target { return 0; }
        ENDHLSL
        Pass
        {
            Name "L46"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma editor_sync_compilation
            #pragma vertex Project
            #pragma fragment Shade
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            TEXTURE2D(_Brick); SAMPLER(sampler_Brick);
            TEXTURE2D(_BrickNormal); SAMPLER(sampler_BrickNormal);
            TEXTURE2D(_Stone); SAMPLER(sampler_Stone);
            TEXTURE2D(_StoneNormal); SAMPLER(sampler_StoneNormal);
            TEXTURE2D(_Daylight); SAMPLER(sampler_Daylight);
            static const float4 ReferenceSun = float4(.45,.72,.52,0);
            float4 CurrentSun()
            {
                return dot(_MainLightPosition.xyz, _MainLightPosition.xyz) > .5
                    ? _MainLightPosition : ReferenceSun;
            }
            #define _SunDir CurrentSun()
            #define _SolarPreview (dot(normalize(CurrentSun().xyz), normalize(ReferenceSun.xyz)) < .999999 ? 1.0 : 0.0)
            #include "../Shaders/TavdaDaylight.hlsl"
            #undef _SolarPreview
            #undef _SunDir

            // Approximate reflections of the existing modeled park row, using
            // tools/Park/crowns.json. Heights reference the current Q16 ground.
            static const float4 Park[14] = {
                float4(-635.83,26.968,-750.16,2.25), float4(-639.38,26.805,-751.19,1.92),
                float4(-642.41,26.968,-752.71,2.05), float4(-646.43,27.334,-753.31,2.12),
                float4(-649.17,26.178,-754.64,2.15), float4(-652.36,26.700,-755.29,2.42),
                float4(-656.54,26.173,-756.51,2.02), float4(-621.92,27.558,-746.60,2.73),
                float4(-612.47,27.204,-743.07,2.49), float4(-609.07,26.765,-742.32,2.25),
                float4(-606.23,27.196,-741.81,2.11), float4(-601.84,30.853,-739.49,2.34),
                float4(-598.52,30.029,-739.87,2.00), float4(-596.87,31.300,-738.47,2.36)
            };

            // SchoolL46.Skin.Display positions in metres on the 64.890 m run.
            // Entries 4 and 12 are also used on entrance transoms. Resolve by
            // station before touching an opening. The corner return is 14.
            static const float2 ShopSpan[15] = {
                float2(0,0), float2(.62,4.80), float2(5.24,9.16), float2(0,0),
                float2(12.38,18.53), float2(0,0), float2(26.24,30.13), float2(0,0),
                float2(37.18,43.32), float2(43.81,48.46), float2(49.13,52.77), float2(0,0),
                float2(56,60.25), float2(60.77,64.27), float2(1.45,4.715)
            };

            float DisplayWidth(float3 ws, int key)
            {
                if (key < 1 || key > 14) return 0;
                float2 span = ShopSpan[key];
                float2 base = key == 14 ? float2(-698.48219,-723.91065) : float2(-697.01511,-728.80871);
                float2 axis = key == 14 ? float2(.28693,-.95795) : float2(.95783,.28735);
                float station = dot(ws.xz - base,axis);
                return station >= span.x-.012 && station <= span.y+.012 ? span.y-span.x : 0;
            }

            float Speck(float2 p)
            {
                float3 q = frac(p.xyx * float3(.1031,.1030,.0973));
                q += dot(q,q.yzx + 33.33);
                return frac((q.x+q.y)*q.z);
            }
            float Mottle(float2 p)
            {
                float2 k = floor(p), t = frac(p);
                t = t*t*(3-2*t);
                return lerp(lerp(Speck(k),Speck(k+float2(1,0)),t.x),
                            lerp(Speck(k+float2(0,1)),Speck(k+1),t.x),t.y);
            }
            float Edge(float d, float aa) { return 1 - smoothstep(-aa,aa,d); }
            float BoxMask(float2 p, float2 extent, float aa)
            {
                float2 d = abs(p)-extent;
                return Edge(max(d.x,d.y),aa);
            }

            // An unmarked case against the back wall. The objects share a
            // support plane, with muted colours grouped by shelf and column.
            float3 Casework(float3 base, float2 p, float halfSpan, float seed, float aa, float3 lamp)
            {
                float2 bay = float2(p.x + seed*.77,p.y+.37);
                float2 cell = floor(bay/float2(1.12,.435));
                float2 at = frac(bay/float2(1.12,.435));
                float bank = Speck(cell + seed);
                float board = Edge(at.y*.435-.034,aa);
                float post = Edge(min(at.x,1-at.x)*1.12-.023,aa);
                float3 cabinet = lerp(float3(.029,.022,.016),float3(.147,.111,.065),at.y*.69);
                cabinet *= .72 + .42*bank;
                float units = 5 + floor(3*bank);
                float slot = floor(at.x*units);
                float t = frac(at.x*units);
                float variation = Speck(cell + float2(slot*.761,seed*2.7));
                float height = .16 + .138*bank + .068*variation;
                float2 itemPos = float2((t-.5)*(1.12/units), at.y*.435-.034-.5*height);
                float2 extent = float2((.35+.095*variation)*(1.12/units),height*.5);
                float goods = BoxMask(itemPos,extent,aa);
                goods *= smoothstep(.045,.15,variation) * (1-smoothstep(.035,.11,aa));
                float3 pigment = bank < .37 ? float3(.11,.21,.19) :
                                bank < .65 ? float3(.29,.102,.052) : float3(.32,.28,.195);
                pigment = lerp(pigment,float3(.44,.39,.31),.60*variation);
                pigment *= (.63 + .24*t) * (.93 + .07*at.y);
                cabinet = lerp(cabinet,pigment,goods);
                cabinet = lerp(cabinet,float3(.218,.164,.094),max(board,post)*.91);
                cabinet *= .77 + .23*smoothstep(-.1,1.37,p.y);
                float caseMask = BoxMask(p-float2(0,.50),float2(halfSpan-.28,.87),aa);
                return lerp(base,cabinet*lamp,caseMask);
            }

            // Small unlettered ceramic forms and low blocks on a nearer plane.
            // The silhouette changes with eye position behind the real mullions.
            float3 Foreground(float3 base, float2 p, float halfSpan, float seed, float aa, float3 lamp)
            {
                float unit = .70 + .20*frac(.351*seed);
                float cell = floor(p.x/unit + .5);
                float x = p.x-cell*unit;
                float r = Speck(float2(seed,cell+4));
                float top = .15 + .31*r;
                float plinth = BoxMask(float2(x,p.y+.18),float2(unit*.442,top+.18),aa);
                float cap = Edge(abs(p.y-top+.019)-.019,aa);
                float3 wood = lerp(float3(.095,.068,.041),float3(.231,.178,.106),r);
                float visible = Edge(abs(cell*unit)-halfSpan+.33,.04);
                base = lerp(base,lamp*wood*(.84+.58*cap),plinth*visible);
                bool bowl = frac(5.31*r)>.58;
                float h = bowl ? .19 + .08*r : .32 + .35*frac(7.45*r);
                float y = (p.y-top)/h;
                float radius = .103 + .067*r;
                float shape = .57 + .43*sin(3.141593*saturate(y*1.35));
                shape *= 1 - .46*smoothstep(.54,.91,y);
                if (bowl) shape = .67 + .79*sqrt(saturate(y));
                shape += .088 * smoothstep(.92,.99,y);
                float delta = abs(x) - radius*shape;
                float obj = Edge(max(delta,max(-y,y-1)*h),aa);
                float3 glaze = r < .38 ? float3(.20,.27,.25) :
                               r < .67 ? float3(.45,.26,.15) : float3(.43,.39,.29);
                float nx = x/max(.03,radius*shape);
                glaze *= .55 + .41*saturate(1 - abs(nx+.27)) + .11*smoothstep(.8,.94,y);
                glaze += .11*exp2(-85*(nx+.35)*(nx+.35)) * (1-smoothstep(.018,.075,aa));
                glaze *= 1 - .23*smoothstep(.88,.96,y);
                return lerp(base,glaze*lamp,obj*visible);
            }

            float3 DisplayInside(float2 xy, float2 slope, float width, int key, float aa,
                                 float3 direct, float day)
            {
                // Plane intersections only. The original opaque glass still
                // writes depth and is the sole surface in the street scene.
                float halfSpan = width*.5;
                float2 p = float2((xy.x-.5)*width,xy.y*2.34);
                float seed = (float)key;
                float mixLight = frac(seed*.673);
                bool amber = key==1 || key==2 || key==10 || key==12 || key==14;
                bool showCase = key==2 || key==4 || key==8 || key==9 || key==12;
                bool showFront = key==1 || key==4 || key==10 || key==13 || key==14;
                float3 lamp = amber ? float3(1,.79,.553) : float3(.87,.937,1);
                float depth = 2.57 + mixLight*1.11;
                float hitSide = (halfSpan + .33 - sign(slope.x)*p.x)/max(.002,abs(slope.x));
                float hitTop = (2.58-p.y)/max(.002,slope.y);
                float hitFloor = (p.y+.74)/max(.002,-slope.y);
                float hit = min(min(hitTop,hitFloor),min(depth,hitSide));
                float2 wall = p+slope*hit;
                float along = hit==hitSide ? hit : wall.x;
                float lampPitch = 1.62+.31*mixLight;
                float zone = (frac((along+seed*.21)/lampPitch)-.5)*lampPitch;
                float cone = exp2(-3*zone*zone - 1.7*(wall.y-1.81)*(wall.y-1.81));
                float wallLight = .036+.021*mixLight+.068*cone;
                float3 room = lamp*wallLight;
                if (hit==hitSide)
                {
                    // Recess, warm reveal and a shaded rectangular wall panel.
                    float panel = BoxMask(float2(hit-1.21,wall.y-.83),float2(.43,.69),aa);
                    room *= (.32 + .57*smoothstep(.0,.85,hit))*(1-.24*panel);
                    room += lamp*.042*exp2(-16*(wall.y-1.97)*(wall.y-1.97));
                }
                if (hit==hitFloor) room *= .49;
                if (hit==hitTop)
                {
                    float2 strip = float2(zone,(frac((hit-.28)/1.47)-.5)*1.47);
                    float light = BoxMask(strip,float2(.54,.061),aa);
                    room = lamp*(.081+.38*light + .075*exp2(-13*dot(strip,strip)));
                }

                // Fixtures set a little below the ceiling. Broad light spill
                // survives distance while slim profiles fade with pixel size.
                float2 rear = p+slope*1.84;
                if (hit > 1.84 && showCase)
                    room = Casework(room,rear,halfSpan,seed,aa*1.18,lamp);
                float2 mid = p+slope*(.92+.22*mixLight);
                float slot = (frac((mid.x+.16*seed)/1.78)-.5)*1.78;
                float height = 2.07+.14*mixLight;
                float2 shadeP = float2(slot,mid.y-height);
                float housing = BoxMask(shadeP,float2(.47,.057),aa);
                float light = BoxMask(shadeP+float2(0,.026),float2(.425,.023),aa);
                float inBay = Edge(abs(mid.x)-halfSpan+.05,aa)*smoothstep(.81,1.18,hit);
                room = lerp(room,lamp*.075,housing*inBay);
                room += lamp*inBay*(.37*light + .068*exp2(-10*slot*slot-42*shadeP.y*shadeP.y));

                if (hit>.54 && showFront)
                    room = Foreground(room,p+slope*.54,halfSpan,seed,aa,lamp);
                if (key==6 || key==9)
                {
                    // Partly lowered shade across the calmer sections.
                    float2 blind = p+slope*.23;
                    float cloth = smoothstep(1.11+mixLight,1.15+mixLight,blind.y);
                    float rib = cos(blind.y*78)*(1-smoothstep(.014,.046,aa));
                    room = lerp(room,lamp*(.114+.018*rib),.86*cloth);
                }
                float occlusion = smoothstep(0,.25,p.y)*smoothstep(0,.32,halfSpan-abs(p.x));
                float dimmer = key==6 ? .61 : .88 + .23*mixLight;
                float3 bounce = float3(.013,.019,.021) + .017*direct;
                return (room * (.73+.27*occlusion) * dimmer + bounce) * day;
            }

            float3 Glaze(Fragment i, float3 V, float3 n, float3 t, float3 direct, float day)
            {
                float2 xy = i.uv.xy;
                float seed = i.uv.w;
                float3 id = frac((seed + float3(7,39,17)) * float3(.3149,.7391,.2137));
                float nv = saturate(dot(n,V));
                float2 slope = -float2(dot(t,V),V.y) / max(.24,nv);
                float2 behind = xy + slope*.105;
                float pixel = max(.0005,length(fwidth(behind)));
                float3 reflected = reflect(-V,normalize(n + t*.004*(id.x-.5)));
                float angular = length(fwidth(reflected));
                float3 sky = lerp(float3(.095,.117,.06),float3(.5,.67,.84),smoothstep(-.2,.08,reflected.y))*day;
                if (_Daylight_TexelSize.z > 8)
                    sky = TavdaSkyRadiance(reflected,clamp(log2(max(.01,angular*650)),.75,5.0));
                int key = (int)round(seed);
                float display = i.uv.z > 3.5 ? DisplayWidth(i.ws,key) : 0;
                float coverage = 3, trunk = 0, blur = .08;
                float2 branches = 0;
                float3 lateral = SafeNormalize(float3(reflected.z,0,-reflected.x));
                [loop] for (int j=0; j<14; ++j)
                {
                    float3 delta = Park[j].xyz-i.ws;
                    float depth = max(0,dot(reflected,delta));
                    float3 toRay = delta-reflected*depth;
                    toRay.y *= .81;
                    float dist = dot(toRay,toRay)/(Park[j].w*Park[j].w);
                    if (display>0)
                    {
                        float2 q = float2(dot(toRay,lateral),toRay.y)/Park[j].w;
                        float w = clamp(angular*depth/Park[j].w,.014,.25);
                        trunk = max(trunk,Edge(abs(q.x)-.041,w)*smoothstep(.32,.91,q.y)*
                                    (1-smoothstep(1.84,2.11,q.y))*saturate(.061/w));
                        if (dist < coverage)
                        {
                            branches = q+Park[j].xz*.39;
                            blur = w;
                        }
                    }
                    coverage = min(coverage,dist);
                }
                if (display > 0)
                {
                    sky = lerp(sky,float3(.086,.071,.043)*day,.66*trunk);
                    if (coverage < 1.7)
                    {
                        float clump = Mottle(branches*4.7);
                        float leaf = lerp(Mottle(branches*17.3),.5,smoothstep(.014,.085,blur));
                        float edge = coverage + .67*(clump-.5) + .55*(leaf-.5);
                        float gaps = (.42 + .51*smoothstep(.06,.62,leaf)) *
                                     (1-smoothstep(.63-blur,1.01+blur,edge));
                        float3 foliage = lerp(float3(.026,.050,.018),float3(.177,.209,.064),clump);
                        sky = lerp(sky,foliage*day,gaps);
                    }
                }
                else
                {
                    float leaf = .06*sin(163*reflected.x+13*reflected.y)*sin(112*reflected.y);
                    sky = lerp(sky,float3(.052,.086,.025)*day, .83 * (1-smoothstep(.58,1.07,coverage+leaf)));
                }
                float3 interior = i.color * (.18+.23*id.z) * day;
                if (i.uv.z < 3.5)
                {
                    // A common backing per opening, including all its sash lights.
                    float width = .16 + id.y*.29;
                    float edge = abs(behind.x-.53) - width + .04*sin(4*behind.y);
                    float fold = .74 + .21*cos(edge*79)*(1-smoothstep(.015,.045,pixel));
                    float3 cloth = lerp(float3(.79,.72,.61),float3(.46,.54,.52),id.y);
                    float mask = smoothstep(-pixel,pixel,edge);
                    if (id.x > .69)
                    {
                        mask = smoothstep(id.z-.01-pixel,id.z+.01+pixel,behind.y);
                        fold = .73 + .17*cos(behind.y*154)*(1-smoothstep(.008,.027,pixel));
                    }
                    interior = lerp(interior, cloth * fold * (.15*day + .18*direct), mask*.83);
                }
                else if (display > 0)
                {
                    float2 raySlope = -float2(dot(t,V),V.y) / max(.115,nv);
                    float footprint = clamp(pixel*max(display,2.34)*.83,.004,.145);
                    interior = DisplayInside(xy,raySlope,display,key,footprint,direct,day);
                }
                else
                {
                    // Distant, unlettered shop interior behind the display case.
                    float2 back = xy + slope * float2(.43,.88);
                    float halfLight = smoothstep(.70,.76,back.y)*(1-smoothstep(.81,.87,back.y));
                    float shelf = .5 + .5*cos(22*back.y);
                    float stock = .43 + .57*abs(sin(back.x*20+id.z)*sin(back.x*11));
                    interior *= .46 + .52*stock + .17*shelf;
                    interior += float3(.12,.101,.073)*day*halfLight;
                    interior += float3(.051,.047,.037)*smoothstep(.42,.67,behind.y)*day;
                }
                float f = .044 + .956 * pow(1-nv,5);
                float3 result = lerp(interior,sky,2*f/(1+f));
                float rim = min(min(xy.x,1-xy.x),min(xy.y,1-xy.y));
                return result * (.68 + .32*smoothstep(.012,.073,rim));
            }

            half4 Shade(Fragment i) : SV_Target
            {
                float3 n = normalize(i.normal);
                float3 t = abs(n.y) > .7 ? float3(1,0,0) : normalize(cross(n,float3(0,1,0)));
                float3 b = cross(t,n);
                float3 local = i.ws - float3(-619,24,-656);
                float2 metres = float2(dot(local,t),dot(local,b));
                float3 V = GetWorldSpaceNormalizeViewDir(i.ws);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws),i.ws,half4(1,1,1,1));
                float3 energy = sun.color*sun.distanceAttenuation;
                float3 ambient = max(SampleSH(n),0);
                #if defined(UNITY_COLORSPACE_GAMMA)
                    energy = SRGBToLinear(energy);
                    ambient = SRGBToLinear(ambient);
                #endif
                float day = saturate(max(Luminance(ambient)/.16,Luminance(energy)));
                float3 direct = energy * sun.shadowAttenuation;
                float3 lit;
                if (i.uv.z > 2.5 && i.uv.z < 4.5)
                    lit = Glaze(i,V,n,t,direct*saturate(dot(sun.direction,n)),day);
                else
                {
                    float3 diffuse = i.color;
                    float sheen = .4;
                    if (i.uv.z > .5 && i.uv.z < 2.5)
                    {
                        bool brick = i.uv.z < 1.5;
                        float2 uv = metres / (brick ? 2.08 : 1.6);
                        float3 tile = brick ? SAMPLE_TEXTURE2D(_Brick,sampler_Brick,uv).rgb
                                            : SAMPLE_TEXTURE2D(_Stone,sampler_Stone,uv).rgb;
                        float3 bump = brick ? SAMPLE_TEXTURE2D(_BrickNormal,sampler_BrickNormal,uv).rgb
                                            : SAMPLE_TEXTURE2D(_StoneNormal,sampler_StoneNormal,uv).rgb;
                        float mottling = SAMPLE_TEXTURE2D(_Stone,sampler_Stone,metres*float2(.121,.075)).g;
                        #if defined(UNITY_COLORSPACE_GAMMA)
                            tile = SRGBToLinear(tile);
                            mottling = SRGBToLinear(mottling);
                        #endif
                        bump = bump*2-1;
                        n=normalize(n + (t*bump.x+b*bump.y)*.83);
                        diffuse *= clamp(tile*1.94,.38,1.6);
                        diffuse *= 1 + clamp((mottling-.515)*1.15,-.19,.13);
                        float grime = 1-smoothstep(21.9,23.1,i.ws.y);
                        diffuse *= 1 - .24*grime;
                        sheen = .035;
                    }
                    if (i.uv.z > 4.5)
                    {
                        float rib = metres.x/.102;
                        float fade = 1 - smoothstep(.19,.58,fwidth(rib));
                        diffuse *= .93 + .09*fade*cos(6.283185*rib);
                    }
                    float ndl = saturate(dot(n,sun.direction));
                    float spec = pow(saturate(dot(n, SafeNormalize(V+sun.direction))),38)*sheen;
                    float3 sky = ambient + float3(.038,.040,.042)*day*(1-abs(n.y));
                    lit = diffuse*(sky + direct*ndl*.78) + direct*ndl*spec*.19;
                }
                #if defined(UNITY_COLORSPACE_GAMMA)
                    lit = LinearToSRGB(lit);
                #endif
                return half4(MixFog(lit,i.fog),1);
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
            #pragma vertex Shadow
            #pragma fragment Depth
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            float3 _LightDirection;
            float3 _LightPosition;
            Fragment Shadow(InVertex v)
            {
                Fragment o = Project(v);
                #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
                    float3 dir = SafeNormalize(_LightPosition-o.ws);
                #else
                    float3 dir = _LightDirection;
                #endif
                o.pos = ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(o.ws,o.normal,dir)));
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
    Fallback Off
}

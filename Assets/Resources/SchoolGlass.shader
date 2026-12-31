Shader "Tavda3D/URP/SchoolGlass"
{
    Properties
    {
        [MainColor] _BaseColor ("Glass tint", Color) = (0.22352941, 0.32941176, 0.40392157, 1)
        [NoScaleOffset] _Daylight ("TavdaDay linear panorama", 2D) = "black" {}
        [HideInInspector] _HorizonColor ("Horizon", Color) = (0.76, 0.86, 0.94, 1)
        [HideInInspector] _GroundColor ("Ground", Color) = (0.42, 0.45, 0.40, 1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "SchoolGlass"
            Tags { "LightMode"="UniversalForwardOnly" }
            Cull Off
            ZWrite On
            ZTest LEqual

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex PaneVertex
            #pragma fragment PaneFragment
            #pragma editor_sync_compilation
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_Daylight);
            SAMPLER(sampler_Daylight);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseColor;
                float4 _Daylight_TexelSize;
                half4 _HorizonColor, _GroundColor;
            CBUFFER_END

            // The default sky is fixed. The optional clock moves the directional
            // light, which also drives the solar mode of the shared sky function.
            static const float4 DefaultSun = float4(.45, .72, .52, 0);
            float4 SceneSun()
            {
                return dot(_MainLightPosition.xyz, _MainLightPosition.xyz) > .5
                    ? _MainLightPosition : DefaultSun;
            }
            #define _SunDir SceneSun()
            #define _SolarPreview (dot(normalize(SceneSun().xyz), normalize(DefaultSun.xyz)) < .999999 ? 1.0 : 0.0)
            #include "../Shaders/TavdaDaylight.hlsl"
            #undef _SolarPreview
            #undef _SunDir

            // q01_g1_school1 local XZ, half-width. The two floors share centres.
            // Select once at each vertex, including the four material boundaries.
            static const float3 Bays[84] = {
                float3(-1.4015,27.5968,0.760), float3(-10.8964,24.9214,0.760), float3(-13.8614,24.0878,0.760),
                float3(-16.8264,23.2543,0.760), float3(-19.7914,22.4207,0.760), float3(-22.7564,21.5871,0.760),
                float3(-25.7214,20.7535,0.760), float3(-28.6864,19.9200,0.760), float3(-31.6514,19.0864,0.760),
                float3(-34.6164,18.2528,0.760), float3(-37.5814,17.4193,0.760), float3(-40.5464,16.5857,0.760),
                float3(-43.5114,15.7521,0.760), float3(-46.4764,14.9186,0.760), float3(-47.5624,12.9711,0.760),
                float3(-46.7236,9.9911,0.760), float3(-45.8849,7.0111,0.760), float3(-45.0461,4.0311,0.760),
                float3(-44.2074,1.0511,0.760), float3(-43.3686,-1.9289,0.760), float3(-42.5299,-4.9089,0.760),
                float3(-41.6911,-7.8889,0.760), float3(-38.7460,-8.6967,0.760), float3(-34.0611,-7.3768,0.760),
                float3(-32.2732,-5.1748,0.760), float3(-33.1432,-2.0823,0.760), float3(-34.0132,1.0102,0.760),
                float3(-34.8832,4.1027,0.760), float3(-33.8629,6.0245,0.760), float3(-30.9067,6.8570,0.760),
                float3(-27.9504,7.6895,0.760), float3(-24.9942,8.5220,0.760), float3(-22.0379,9.3545,0.760),
                float3(-19.0817,10.1870,0.760), float3(-16.1254,11.0195,0.760), float3(-13.1692,11.8520,0.760),
                float3(-11.2368,10.5311,0.760), float3(-10.2468,7.0111,0.760), float3(-8.1760,5.6607,0.760),
                float3(-5.1061,6.5257,0.760), float3(-2.8668,4.3361,0.760), float3(-1.5918,-0.2089,0.760),
                float3(0.4232,-7.3889,0.760), float3(1.4132,-10.9089,0.760), float3(2.4032,-14.4289,0.760),
                float3(4.5561,-15.7568,0.760), float3(7.7904,-14.8468,0.760), float3(11.0247,-13.9368,0.760),
                float3(14.2589,-13.0268,0.760), float3(17.4932,-12.1168,0.760), float3(20.7275,-11.2068,0.760),
                float3(23.9618,-10.2968,0.760), float3(26.0507,-11.6414,0.965), float3(28.1182,-18.9939,0.965),
                float3(30.5239,-20.3868,0.965), float3(34.1939,-19.3568,0.965), float3(37.8639,-18.3268,0.965),
                float3(41.5339,-17.2968,0.965), float3(42.8826,-14.9311,0.965), float3(41.8643,-11.3111,0.965),
                float3(40.8459,-7.6911,0.965), float3(39.8276,-4.0711,0.965), float3(38.8093,-0.4511,0.965),
                float3(37.7909,3.1689,0.965), float3(35.3998,4.4843,0.965), float3(31.7173,3.4493,0.965),
                float3(28.0348,2.4143,0.965), float3(24.3523,1.3793,0.965), float3(21.0423,-0.4032,0.760),
                float3(17.6648,-1.3532,0.760), float3(14.2873,-2.3032,0.760), float3(10.9098,-3.2532,0.760),
                float3(8.6993,-1.7461,0.760), float3(7.5743,2.2639,0.760), float3(6.5936,5.7552,0.760),
                float3(5.7574,8.7277,0.760), float3(4.9211,11.7002,0.760), float3(4.0849,14.6727,0.760),
                float3(3.2486,17.6452,0.760), float3(2.4124,20.6177,0.760), float3(1.5761,23.5902,0.760),
                float3(0.7399,26.5627,0.760), float3(-7.0386,26.2002,0.420), float3(-5.9604,26.5034,0.420)
            };

            // Approximate crown centres and radii in the same object space, from
            // TimberIndex roots and heights. Only the modeled groups facing the
            // school enter this local reflection approximation.
            static const float4 Trees[24] = {
                float4(-71.799,5.607,17.570,3.073), float4(-67.433,6.454,19.479,2.827), float4(-62.519,7.216,19.442,3.406),
                float4(-58.277,4.870,21.791,2.440), float4(-53.234,6.090,21.295,2.560), float4(-49.149,7.095,24.204,3.550),
                float4(-44.543,5.368,25.258,2.588), float4(-40.169,6.062,27.140,3.012), float4(-35.410,5.783,27.652,2.322),
                float4(-31.069,7.919,29.652,3.061), float4(-58.754,5.465,5.168,3.164), float4(-62.732,9.093,15.488,3.956),
                float4(11.660,5.634,36.610,2.221), float4(8.568,3.882,40.617,1.708), float4(18.672,5.370,35.463,2.223),
                float4(11.768,5.240,40.976,2.449), float4(5.260,3.826,35.996,1.409), float4(14.980,5.151,31.395,2.127),
                float4(8.668,4.942,36.703,1.884), float4(5.401,5.590,30.543,2.173), float4(-53.435,7.744,55.593,3.168),
                float4(-52.685,6.528,36.519,2.583), float4(16.086,8.045,59.423,3.099), float4(-21.130,7.155,68.692,2.979)
            };

            struct Attributes
            {
                float3 positionOS : POSITION;
                float3 normalOS : NORMAL;
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionOS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float4 pane : TEXCOORD2;
                nointerpolation float4 decor : TEXCOORD3;
                float haze : TEXCOORD4;
                nointerpolation float splitPair : TEXCOORD5;
            };

            Varyings PaneVertex(Attributes v)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(v.positionOS);
                o.positionOS = v.positionOS;
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.haze = ComputeFogFactor(o.positionCS.z);
                float best = 1e6;
                int bay = 0;
                [loop] for (int j = 0; j < 84; ++j)
                {
                    float2 delta = v.positionOS.xz - Bays[j].xy;
                    float distance2 = dot(delta, delta);
                    if (distance2 < best) { best = distance2; bay = j; }
                }
                float3 opening = Bays[bay];
                float2 along = float2(-v.normalOS.z, v.normalOS.x);
                float x = dot(v.positionOS.xz - opening.xy, along);
                bool upper = v.positionOS.y > 4.6 && opening.z < .9;
                float2 dims = upper ? float2(5.26424, 2.04) : float2(1.75424, 2.06);
                if (opening.z > .9) dims = float2(4.23424, 2.46);
                if (opening.z < .5) dims = float2(1.80424, 1.46);
                o.pane = float4(x, v.positionOS.y - dims.x, opening.z, dims.y);
                // Lower W5 and W6 have a single central bar in the transom (SchoolWest).
                o.splitPair = !upper && (bay == 8 || bay == 9) ? 1 : 0;
                // Entirely fictional furnishing choices, one stable set per bay.
                float4 key = (float)bay + (upper ? 91.0 : 0.0) + float4(61, 14, 37, 5);
                o.decor = (fmod(key * key * float4(7, 13, 29, 17) + 7, 251.0) + .5) / 251.0;
                return o;
            }

            // Evaluate four corners together. A cell shares its edge samples
            // with its neighbours, including across the local coordinate axes.
            float Noise(float2 p)
            {
                float2 ij = floor(p);
                float2 f = frac(p);
                f = f * f * (3 - 2 * f);
                float4 col = ij.x + float4(0,1,0,1);
                float4 x = frac(col*.1031);
                float4 y = frac((ij.y + float4(0,0,1,1))*.11369);
                float4 z = frac(col*.13787);
                float4 h = x*(y+19.19) + y*(z+19.19) + z*(x+19.19);
                float4 v = frac((x+y+2*h)*(z+h));
                float2 row = lerp(v.xz,v.yw,f.x);
                return lerp(row.x,row.y,f.y);
            }

            // Bend the reflection within the existing lights. No simulated bars.
            // The five mesh strips use the same coordinates and continuous room ray.
            float2 GlassTilt(float4 pane, float4 seed, float pair)
            {
                float2 uv = pane.xy / pane.zw;
                float2 cell = uv - float2(0, .5);
                if (pane.z > .5)
                {
                    float x = .5 + .5 * uv.x;
                    float rail = pane.w - .48;
                    bool top = pane.y > rail;
                    float column = (x < .36) ? (x - .18) / .36 : (x < .68 ? (x - .52) : (x - .84)) / .32;
                    cell.x = top && pair > .5 ? (x - (x < .5 ? .25 : .75)) * 2 : column;
                    cell.y = (top ? (pane.y - rail) / .48 : pane.y / rail) - .5;
                    // At a glancing angle the front rail can project clear of its
                    // centreline. Ease the bow to zero at the join.
                    cell *= saturate((.5-abs(cell))*9);
                    cell.x *= saturate(abs(pane.y-rail)*18);
                }
                float2 bow = cell * (.005 + .004 * seed.w);
                float warp = sin(4.5 * pane.y + 2.7 * pane.x + 6.28 * seed.x);
                return (seed.yz - .5) * .005 + bow + float2(.0014, .0008) * warp;
            }

            float3 ReflectTrees(float3 sky, float3 p, float3 ray, float3 shift,
                                float angularPixel, float footprint, float day)
            {
                // Below the horizon, sample a soft lawn colour on a common local
                // ground plane. Lose contrast near the horizon before it can alias.
                [branch] if (ray.y < -.019)
                {
                    float down = max(.025, -ray.y);
                    float yardDepth = (p.y - .96) / down;
                    float grass = Noise((p.xz + ray.xz * yardDepth) * .43);
                    float detail = 1 - smoothstep(.25, 1.5, (footprint + angularPixel * yardDepth) / down);
                    float3 yard = lerp(float3(.095,.117,.060), float3(.30,.315,.15), .5 + (grass-.5)*detail);
                    sky = lerp(sky, yard * day, .8 * smoothstep(.019,.16,-ray.y));
                }

                // Project the reflected ray onto the vertical plane through each
                // stem. This keeps the canopy parallax consistent across windows.
                float invXZ = rsqrt(max(.0001, dot(ray.xz, ray.xz)));
                float2 forward = ray.xz * invXZ;
                float2 lateral = float2(-forward.y, forward.x);
                float closest = 1.52;
                float2 pattern = 0;
                float pixel = .02, stem = 0, radius = 1;
                [loop] for (int j = 0; j < 24; ++j)
                {
                    float4 tree = Trees[j];
                    float2 offset = tree.xz - p.xz;
                    float depth = dot(offset, forward) * invXZ;
                    float side = dot(offset, lateral);
                    float span = footprint + angularPixel * depth;
                    // 1.24 exceeds sqrt(1.52). Include the entire filtered stem too.
                    if (depth <= .5 || abs(side) > max(1.24*tree.w, .055*tree.w + span)) continue;
                    float2 q = float2(side, p.y + depth * ray.y - tree.y) / tree.w;
                    float w = max(.001, span / tree.w);
                    float trunk = (1 - smoothstep(.032 - w, .055 + w, abs(q.x))) * saturate(.07 / w);
                    stem = max(stem, trunk * smoothstep(-2.13,-1.92,q.y) * (1 - smoothstep(-.6,-.2,q.y)));
                    q.y *= .88;
                    q.x *= 1 + .18 * max(0, q.y);
                    float r2 = dot(q, q);
                    if (r2 < closest)
                    {
                        closest = r2;
                        pattern = q + tree.xz * .31;
                        pixel = w;
                        radius = tree.w;
                    }
                }
                float3 reflection = lerp(sky, float3(.038,.032,.022) * day, .83 * stem);
                if (closest < 1.52)
                {
                    float masses = Noise(pattern * 3.6);
                    float boughs = lerp(Noise(pattern * 11.0), .5, smoothstep(.027,.105,pixel));
                    // Reproject the second sheet onto this crown plane. Only leaf
                    // gaps need the second sample; sky and large forms share a ray.
                    float leaves = .5;
                    [branch] if (pixel < .028)
                    {
                        float2 offset = float2(-dot(shift.xz,lateral),
                            .88*(shift.y - dot(shift.xz,forward)*invXZ*ray.y)) / radius;
                        float front = Noise(pattern * 43.0);
                        float rear = Noise((pattern + offset) * 43.0);
                        leaves = lerp(lerp(front,rear,.39), .5, smoothstep(.006,.028,pixel));
                    }
                    float d = closest + (masses-.5)*.47 + (boughs-.5)*.33 + (leaves-.5)*.28;
                    float silhouette = 1 - smoothstep(.77 - pixel,1.04 + pixel,d);
                    float gaps = smoothstep(.19,.47,.38*boughs + .62*leaves);
                    float flecks = saturate((masses*.51 + boughs*.31 + leaves*.18 - .32)*2.45);
                    float3 crown = lerp(float3(.013,.032,.025),float3(.23,.271,.085),flecks*flecks);
                    reflection = lerp(reflection, crown*day, silhouette * (.23 + .74*gaps));
                }
                return reflection;
            }

            // Fade narrow features to their average energy as samples get sparse.
            float Stripe(float d, float radius, float pixel)
            {
                float feather = max(.0005, .65 * pixel);
                return (1 - smoothstep(radius-feather, radius+feather, abs(d))) * saturate(2*radius / pixel);
            }

            float BoxCover(float2 p, float2 halfSize, float feather)
            {
                float2 edge = abs(p) - halfSize;
                return 1 - smoothstep(-feather,feather,max(edge.x,edge.y));
            }

            // A notional painted room in metres. Trace to the first surface so
            // oblique rays see a side wall and the upper storey shows a ceiling.
            float3 RoomShell(float2 xy, float2 slope, float4 seed, float pixel,
                             float3 tint, float3 incoming, float day)
            {
                float2 entry = xy + float2(.8*(seed.z-.5), -.97);
                float2 size = float2(2.45 + 1.4 * seed.y, 1.80);
                float2 walls = (size - sign(slope)*entry) / max(abs(slope), .0001);
                float depth = min(4.4 + 1.6*seed.z, min(walls.x, walls.y));
                float2 hit = entry + depth*slope;
                float feather = .012 + pixel*2;
                float3 paint = lerp(float3(.047,.089,.104) + .11*tint, float3(.145,.109,.073), seed.w);
                float3 surface;
                if (depth == walls.y)
                {
                    // Daylight on a matte ceiling and a flush diffuser. No emission.
                    float2 tile = float2(hit.x + .8*seed.y, depth - .9 - seed.z);
                    float lamp = BoxCover(tile,float2(.63,.154),feather);
                    surface = slope.y > 0 ? paint * (1.04 + .72*lamp)
                                          : float3(.047,.025,.017);
                }
                else
                {
                    bool side = depth == walls.x;
                    float u = side ? depth - 2.12 : hit.x;
                    float dado = 1 - smoothstep(-.39-feather,-.39+feather,hit.y);
                    surface = lerp(paint, float3(.030,.056,.057), .86*dado);
                    float board = BoxCover(float2(u + seed.z - .45, hit.y - .17),
                                           float2(.74+.47*seed.x, .53), feather);
                    float3 panel = lerp(float3(.010,.026,.025),float3(.18,.163,.124),step(.69,seed.y));
                    surface = lerp(surface, panel, board * .90);
                    // Light falls off into the corner, then across the back wall.
                    float wash = saturate(1 - .21*depth) * (side ? 1.0 : .25);
                    float seam = min(size.y - abs(hit.y), side ? 4.4 + 1.6*seed.z - depth : size.x - abs(hit.x));
                    surface *= (.63 + .74*wash) * (.70 + .30*smoothstep(0,.27,seam));
                }
                float3 body = surface * (day*(.36+.32*seed.y) + incoming*.56);

                // One nearer low bookcase, visible in only part of the openings.
                // The back, face and curtain intersect the eye ray at different depths.
                float nearZ = 1.05 + .72*seed.z;
                if (nearZ < depth && seed.y > .32)
                {
                    float2 q = entry + nearZ*slope;
                    q.x -= (seed.z - .5) * 3.4;
                    float top = -.62 + .34*seed.w;
                    float aa = .006 + pixel*1.45;
                    float width = .66+.37*seed.y;
                    float mask = 1-smoothstep(-aa,aa,max(abs(q.x)-width,q.y-top));
                    float shelf = Stripe(q.y-top+.026,.026,aa) + .55*Stripe(q.y-top+.40,.018,aa);
                    float uprights = Stripe(abs(q.x)-width+.025,.025,aa);
                    float books = BoxCover(q - float2(-.18,top-.25),float2(.35,.12),aa);
                    float spines = 1 - smoothstep(.016,.071,pixel);
                    float3 wood = lerp(float3(.016,.019,.017),float3(.188,.122,.062),saturate(shelf + .68*uprights));
                    wood += books * float3(.068,.048,.034) * (1 + .60*spines*sin(88*q.x));
                    body = lerp(body, wood * (.76*day + .94*incoming), mask);
                }
                return body;
            }

            float3 BehindPane(float4 pane, float4 random, float2 slope, float pixel,
                              float3 ambient, float3 sun, float3 tint, float day)
            {
                float halfWidth = pane.z;
                float height = pane.w;
                bool classroom = halfWidth > .5 && halfWidth < .9;
                float2 xy = pane.xy;
                float3 incoming = ambient + sun * .33;
                float3 body;
                // Door lights and high gym windows get a quiet, empty backing.
                if (classroom)
                {
                    body = RoomShell(xy, slope, random, pixel, tint, incoming, day);
                }
                else
                {
                    float wash = saturate(.32 + .55*xy.y/height + .14*slope.y);
                    body = (day*.45 + incoming*.6) * lerp(.18*tint, float3(.125,.146,.146), wash);
                }

                if (classroom && random.x >= .27 && random.x < .62)
                {
                    // Venetian slats on a single plane behind the original mullions.
                    float2 pos = xy + slope * (.13 + .055*random.w);
                    float edge = height * (.09 + .62*random.z);
                    float cover = smoothstep(edge-pixel, edge+pixel, pos.y);
                    float spacing = .044 + .014 * random.y;
                    float cycle = (pos.y - edge) / spacing;
                    float fade = 1 - smoothstep(.18,.60,pixel/spacing);
                    float angle = cycle * 6.283185;
                    float slat = (.66 + .30*cos(angle) + .10*sin(2*angle));
                    float ribbon = Stripe(abs(pos.x)-.51, .008, pixel);
                    float3 slats = lerp(float3(.51,.62,.64),float3(.79,.70,.48),random.w);
                    slats *= (.20*day + incoming*.93) * (lerp(.66,slat,fade) + .22*ribbon);
                    slats = lerp(slats, (.12*day + incoming*.41)*.52, Stripe(pos.y-edge,.014,pixel));
                    float closed = saturate(.62 + .25*random.y + .15*abs(slope.y));
                    body = lerp(body, slats, cover * closed);
                }
                else if (classroom && random.x >= .62)
                {
                    // Pleated cloth hangs deeper than the glass, drifting towards
                    // the sides near sill height. The centre gap is shared by all lights.
                    float2 pos = xy + slope * (.24 + .085*random.w);
                    float h = saturate(pos.y / height);
                    float mid = .26 * (random.y-.5) + .047 * sin(3.7*h + 4*random.w);
                    float opening = .075 + .30*random.z + (.12 + .11*random.w)*(1-h*h);
                    float edge = abs(pos.x - mid) - opening;
                    float cover = smoothstep(-pixel, pixel, edge);
                    float period = .105 + .052 * random.y;
                    float folds = (edge + .022*sin(5*h + pos.x*6)) / period;
                    float angle = 6.283185 * folds;
                    float fade = 1 - smoothstep(.18,.57,pixel/period);
                    float drape = .72 + fade*(.26*sin(angle) + .083*cos(2*angle + .5));
                    drape *= .75 + .25*h + .19*Stripe(edge-.017,.010,pixel);
                    float3 fabric = lerp(float3(.46,.61,.65),float3(.90,.70,.48),random.w);
                    fabric *= (.18*day + incoming*.94) * drape;
                    body = lerp(body, fabric, cover * (.71 + .20*random.z));
                }

                // Inner reveal and contact shadow. Exterior rails, beads and
                // their real shadows come exclusively from the original model.
                // Inside the recess the upward-facing sill catches more daylight
                // than the sides and the underside of the head.
                float2 recess = xy + slope * .165;
                float side = halfWidth - abs(recess.x);
                float boundary = min(side, min(recess.y, height-recess.y));
                float sill = 1 - smoothstep(-pixel,pixel,recess.y - side);
                float bounce = lerp(.11,.37,sill) * (.66+.34*saturate(-boundary*18));
                float3 jamb = (day + incoming*1.7) * float3(.54,.49,.39) * bounce;
                body = lerp(jamb, body, smoothstep(-pixel,.012+pixel,boundary));
                float edge = min(halfWidth - abs(xy.x), min(xy.y, height-xy.y));
                return body * (.60 + .40*smoothstep(.023,.143,edge));
            }

            half4 PaneFragment(Varyings i) : SV_Target
            {
                float3 ws = TransformObjectToWorld(i.positionOS);
                float3 V = GetWorldSpaceNormalizeViewDir(ws);
                float3 outward = normalize(i.normalWS);
                float3 tangent = float3(-outward.z, 0, outward.x);
                float3 N = dot(outward,V) < 0 ? -outward : outward;
                float cosine = saturate(dot(N,V));
                float2 slope = -float2(dot(V,tangent),V.y) / max(.18, cosine);
                float pixel = max(.0005, length(fwidth(i.pane.xy + slope*.2)));
                float2 tilt = GlassTilt(i.pane, i.decor, i.splitPair);
                float3 surface = normalize(N + tangent * tilt.x + float3(0,tilt.y,0));
                float3 ray = reflect(-V,surface);
                // Use the continuous eye ray to filter the reflection across bars.
                float angularPixel = max(.00002, length(fwidth(V)));

                Light light = GetMainLight(TransformWorldToShadowCoord(ws),ws,half4(1,1,1,1));
                float3 tint = _BaseColor.rgb;
                float3 ambient = max(0, SampleSH(N));
                float3 energy = light.color * light.distanceAttenuation;
                #if defined(UNITY_COLORSPACE_GAMMA)
                    tint = SRGBToLinear(tint);
                    ambient = SRGBToLinear(ambient);
                    energy = SRGBToLinear(energy);
                #endif
                float day = saturate(max(Luminance(ambient) / .16, Luminance(energy)));
                float3 direct = energy * light.shadowAttenuation * saturate(dot(N, light.direction));
                float3 interior = BehindPane(i.pane, i.decor, slope, pixel, ambient, direct, tint, day);

                float3 sky;
                if (_Daylight_TexelSize.z > 8)
                {
                    float mip = clamp(log2(angularPixel * _Daylight_TexelSize.z * .16), .75, 5.0);
                    sky = TavdaSkyRadiance(ray, mip);
                }
                else
                {
                    float3 upper = lerp(float3(.52,.67,.78),float3(.16,.32,.56),saturate(ray.y));
                    sky = lerp(float3(.12,.15,.09), upper, smoothstep(-.24,.03,ray.y)) * day;
                }
                // Approximate two sheets with four interfaces. A notional 12 mm
                // gap gives the second reflection a 24 mm round trip at normal incidence.
                float3 shift = TransformWorldToObjectDir(tangent*slope.x + float3(0,slope.y,0), false) * .024;
                float3 environment = ReflectTrees(sky, i.positionOS, TransformWorldToObjectDir(ray),
                                                  shift, angularPixel, pixel, day);
                float f = .041 + .959 * pow(1-saturate(dot(surface,V)), 5);
                float reflection = (4*f)/(1+3*f);
                float3 glazing = lerp(float3(.91,.94,.96), tint, .085);
                float3 lit = lerp(interior * glazing, environment, reflection);
                float glint = saturate(dot(ray,light.direction));
                lit += direct * (.095 * pow(glint, 720.0));
                #if defined(UNITY_COLORSPACE_GAMMA)
                    lit = LinearToSRGB(lit);
                #endif
                return half4(MixFog(lit,i.haze),1);
            }
            ENDHLSL
        }
    }
    Fallback Off
}

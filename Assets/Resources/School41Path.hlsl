#ifndef TAVDA_SCHOOL41_PATH_INCLUDED
#define TAVDA_SCHOOL41_PATH_INCLUDED

// Q01, way 130553494. One continuous mineral mix across three existing material joins.
// The hash is local to each bank. Its low-frequency outline is shared by both shaders.
float3 S41PathHash(uint3 p)
{
    p = p * 747796405u + 2891336453u;
    p = (p ^ (p >> 16u)) * 2246822519u;
    return float3(p >> 16u) * (1.0 / 65535.0);
}

void S41PathWear(float2 lane, float range, half grain, half gain, half roots, inout half3 albedo)
{
    float s = lane.x;
    bool yard = lane.y < 0;
    // The apron cuts into the 2 m path east of station 1.78328, up to its curved tip at 26.288.
    float edge = abs(lane.y) - 1 + (yard ? 0 : .0191265 * max(0, s - 1.78328));
    [branch] if (abs(s) >= 25.5 || edge <= -.29 || edge >= .68 || range >= 51) return;

    float3 t = (s + (yard ? 33.7 : 103.4)) * float3(.57, 2.81, 12.07)
             + edge * float3(.91, -2.63, 9.4);
    uint3 key = uint3(floor(t));
    float3 f = frac(t);
    float3 patch = lerp(S41PathHash(key), S41PathHash(key + 1u), f*f*(3-2*f));
    float close = 1 - smoothstep(5, 17, range);
    float grit = clamp(grain, -1, 1) * close;
    float lump = patch.y - .5;
    float speck = (patch.z - .5) * close;
    float drift = .096*lump + .059*speck + .035*grit;
    float worn = edge + drift;
    float inside = smoothstep(-.134, -.023, worn + .063*(patch.x-.5));
    float breadth = yard ? .042 + .268*patch.x : .262 + .264*patch.x;
    float outer = 1 - smoothstep(breadth*.32, breadth, worn);
    float fade = (1 - smoothstep(21.8, 25.5, abs(s))) * (1 - smoothstep(22, 51, range));
    if (yard) fade *= smoothstep(1.41, 1.69, abs(s)); // Leave the 163764145 gate throat clear.

    // Bleached sand in the short western opening. Retain the grassy feet under occupied bays.
    float gap = yard ? 0 : 1 - smoothstep(.58, 1.05, abs(s + 4.72));
    float dry = saturate(.25 + .68*patch.x + .44*lump + .36*gap - .27*roots);
    half3 soil = lerp(half3(.169h,.133h,.076h), half3(.403h,.322h,.226h), dry);
    float chips = smoothstep(.56, .90, abs(grit) + .27*speck);
    soil *= gain * (1 + .27*lump + .31*speck + .25*grit - .24*chips);
    float mixAmount = (.89 + .16*lump + .075*gap) * (1 - .53*roots);
    albedo = lerp(albedo, soil, saturate(inside*outer*fade*mixAmount));
}

// Only horizontal U04 (pavement) and U06 (ground) fragments on the Q01 gate plane.
void S41PathSurface(float3 p, float up, float plant, float period, float density,
                    half baseDetail, half scanDetail, inout half3 albedo)
{
    float2 r = p.xz - float2(-1230.87,-312.61);
    bool walk = abs(period-.431034) < .00001 && abs(density-.41666667) < .0001;
    [branch] if (up > .98 && abs(p.y-35.99924) < .012 && abs(r.x) < 26 && abs(r.y) < 11
                 && (walk || plant > .5)) {
        float2 axis = dot(r,float2(.956,.296)) < 0 ?
                      float2(.95333121,.30192648) : float2(.95732771,.28900459);
        float2 lane = float2(dot(r,axis), dot(r,float2(-axis.y,axis.x)));
        half grain = (baseDetail-1)*1.84h + (scanDetail-1)*1.09h;
        S41PathWear(lane, distance(_WorldSpaceCameraPos,p), grain, 1, 0, albedo);
    }
}
#endif

using UnityEngine;

namespace Tavda3D
{
    // This removable test lane has no surveyed location. The city and all its
    // walk colliders remain in the default scene. Both visible and contact
    // surfaces here use the same vertices and triangles, including the lips.
    internal sealed class TavdaDriveSurface
    {
        internal const float Track = -1.28f;
        const int Across = 144, Along = 560;
        const float Pitch = .05f;
        readonly Mesh surface;
        readonly Texture2D paint;
        internal MeshCollider Floor { get; }

        internal TavdaDriveSurface(GameObject lane, Shader shader)
        {
            surface = new Mesh { name = "Drive profile", indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            var uv = new Vector2[(Across + 1) * (Along + 1)];
            var triangles = new int[6 * Across * Along];
            int n = 0;
            for (int j = 0; j <= Along; ++j)
            for (int i = 0; i <= Across; ++i)
            {
                int k = j * (Across + 1) + i;
                uv[k] = new Vector2(i / (float)Across, j / (float)Along);
                if (i == Across || j == Along) continue;
                int next = k + Across + 1;
                triangles[n++] = k;
                triangles[n++] = next;
                triangles[n++] = k + 1;
                triangles[n++] = next;
                triangles[n++] = next + 1;
                triangles[n++] = k + 1;
            }
            surface.vertices = Vertices(0);
            surface.uv = uv;
            surface.triangles = triangles;
            lane.AddComponent<MeshFilter>().sharedMesh = surface;
            paint = new Texture2D(512, 2048, TextureFormat.RGBA32, true)
                { name = "Drive aggregate", wrapMode = TextureWrapMode.Clamp, anisoLevel = 8 };
            var material = new Material(shader) { name = "Drive lane" };
            material.SetTexture("_BaseMap", paint);
            material.SetFloat("_Smoothness", .16f);
            lane.AddComponent<MeshRenderer>().sharedMaterial = material;
            Floor = lane.AddComponent<MeshCollider>();
        }

        static float Blend(float x) => Mathf.SmoothStep(0, 1, x);

        static float Depth(int profile, float x, float z)
        {
            if (profile == 0) return 0;
            float u = x - Track;
            if (profile == 1)
            {
                float r = Mathf.Sqrt(Mathf.Pow((u - .735f) / .4f, 2) + Mathf.Pow(z / .6f, 2));
                return .05f * Blend(1 - r * r);
            }
            // A broken drainage edge across one lane. The other lane stays open.
            float end = Blend((1.93f - u) / .58f) * Blend((u + 2.25f) / .62f);
            float edge = Mathf.Abs(z + .025f * Mathf.Sin(4 * u));
            return .425f * end * Blend((.86f - edge) / .4f);
        }

        static Vector3[] Vertices(int profile)
        {
            var p = new Vector3[(Across + 1) * (Along + 1)];
            for (int j = 0; j <= Along; ++j)
            for (int i = 0; i <= Across; ++i)
            {
                float x = (i - Across / 2) * Pitch, z = (j - Along / 2) * Pitch;
                // Taper the test bed back to the street outside the driving area.
                float taper = Mathf.Max(Blend((Mathf.Abs(x)-3.05f)/.55f),
                    Blend((Mathf.Abs(z)-11)/3));
                float y = taper * (-.61f + .014417f * z - .047157f * x);
                p[j * (Across + 1) + i] = new Vector3(x, y - Depth(profile,x,z), z);
            }
            return p;
        }

        int current = -1;
        internal void Set(int profile)
        {
            if (current == profile) return;
            current = profile;
            Floor.sharedMesh = null;
            surface.vertices = Vertices(profile);
            surface.RecalculateNormals();
            surface.RecalculateBounds();
            Floor.sharedMesh = surface;

            var colors = new Color32[paint.width * paint.height];
            var random = new System.Random(163);
            for (int j = 0; j < paint.height; ++j)
            for (int i = 0; i < paint.width; ++i)
            {
                float x = ((i + .5f) / paint.width - .5f) * Across * Pitch;
                float z = ((j + .5f) / paint.height - .5f) * Along * Pitch;
                float d = Depth(profile, x, z);
                float gravel = Mathf.PerlinNoise(x * 7 + 43, z * 7 + 121);
                float dust = Mathf.PerlinNoise(x * 1.8f + 16, z * 1.1f + 29);
                float shade = .83f + .16f * dust + .17f * gravel + (random.Next(-36,37) / 128f);
                var baseColor = new Color(.381f,.38f,.367f);
                float rut = Mathf.Abs(Mathf.Abs(x - Track) - .735f);
                shade *= 1 - .11f * Blend(1 - rut * 4);
                float shoulder = Mathf.Abs(x) - .07f * gravel;
                if (shoulder > 3.02f || d > .002f * gravel)
                {
                    baseColor = Color.Lerp(new Color(.49f,.406f,.296f),
                        new Color(.216f,.169f,.137f), Mathf.Clamp01(d * 2 + .32f * dust));

                    // Pick out worn chips in the existing grain, fading before either painted line.
                    if (d > 0f && d < .2f && Mathf.Abs(x) < 2.79f)
                    {
                        float t = Mathf.Clamp01(d / (profile == 1 ? .025f : .2f));
                        float rim = 4f * t * (1f - t);
                        float verge = Blend((2.79f - Mathf.Abs(x)) * 10f);
                        float divider = Blend((Mathf.Abs(x - .295f) - .06f) * 10f);
                        float grain = gravel + .2f * (shade - 1f);
                        float chips = Blend((grain - .54f) * 10f);
                        float pits = Blend((.44f - grain) * 10f);
                        shade *= 1f + rim * verge * divider * (.085f * chips - .06f * pits);
                    }
                }
                else if (Mathf.Abs(shoulder - 2.862f) < .042f ||
                    (Mathf.Abs(x - .295f) < .041f && Mathf.Repeat(z + 1, 3) > 1 && d == 0))
                    baseColor = Color.Lerp(baseColor, new Color(.92f,.73f,.34f), .48f + gravel * .5f);
                baseColor *= shade;
                baseColor.a = 1;
                colors[j * paint.width + i] = baseColor;
            }
            paint.SetPixels32(colors);
            paint.Apply();
        }
    }
}

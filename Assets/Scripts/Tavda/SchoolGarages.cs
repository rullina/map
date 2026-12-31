using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Optional exterior study on the Q05 cache. Only the child meshes are new.
    internal sealed class SchoolGarages : MonoBehaviour
    {
        const string Label = "U39 garage fronts";
        Material finish;
        Texture2D grain;

        sealed class Run
        {
            internal readonly int id, tri;
            internal readonly Vector3 a, b;
            internal readonly float cutoff, begin, margin;
            internal readonly string paint;
            internal readonly int[] levels;

            internal Run(int id, int tri, float ax, float az, float bx, float bz, float top,
                         float cutoff, float begin, float margin, string paint, params int[] levels)
            {
                this.id = id;
                this.tri = tri;
                a = new Vector3(ax, top, az);
                b = new Vector3(bx, top, bz);
                this.cutoff = cutoff;
                this.begin = begin;
                this.margin = margin;
                this.paint = paint;
                this.levels = levels;
            }
        }

        // Zero-based triangle in q05_garage. Guard the actual two wall triangles.
        // Survey XZ and cache eaves are fixed. Seat each inferred bay on the high
        // point of its 20 cm strip, in world millimetres. See check.py.
        static readonly Run[] Runs =
        {
            new Run(134742251, 6, -1008.578f, -764.386f, -906.236f, -734.497f, 27.159f, 22.854f, 0.260f, 0.260f,
                "sBBpggoRRbGgsssPpbboGgroBbss", 23550, 23605, 23605, 23435, 23255, 23075, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23185, 23360, 23540, 23720, 23900, 24080),
            new Run(134742251, 10, -909.806f, -721.183f, -1012.396f, -750.961f, 27.159f, 22.854f, 0.300f, 0.360f,
                "oRBbggSSpbGBRoosPPbbgGSrrbps", 24010, 24010, 24010, 23820, 23590, 23360, 23125, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23010, 23080, 23260, 23440, 23620, 23800, 23980, 24160),
            new Run(134742252, 20, -1011.488f, -713.692f, -910.118f, -684.782f, 28.685f, 23.441f, 0.320f, 0.320f,
                "pgSsOBbRrsggPbooBsGGRpsSPbo", 25100, 24970, 24835, 24705, 24575, 24440, 24310, 24180, 24045, 23915, 23785, 23650, 23685, 23735, 23790, 23840, 23925, 24010, 24010, 24050, 24105, 24155, 24210, 24260, 24315, 24365, 24420),
            new Run(134742253, 36, -912.611f, -699.175f, -975.318f, -717.042f, 27.010f, 22.854f, 0.240f, 0.280f,
                "soBGrroPgsBBpsgRs", 24010, 24010, 24010, 24010, 24010, 24010, 24010, 23845, 23610, 23380, 23205, 23170, 23120, 23065, 23030, 23150, 23330),
            new Run(134742255, 64, -1014.487f, -743.770f, -978.706f, -733.673f, 28.824f, 22.854f, 8.220f, 0.260f,
                "bbSoRPg", 23885, 23690, 23495, 23300, 23105, 23010, 23010),
            new Run(134742255, 68, -983.537f, -717.911f, -1049.491f, -737.391f, 28.824f, 22.854f, 0.260f, 44.270f,
                "ggsBpo", 23785, 23815, 23950, 24085, 24220, 24355),
            new Run(134742256, 88, -1019.772f, -704.185f, -1103.254f, -728.653f, 29.736f, 25.264f, 0.240f, 0.240f,
                "SBpggoRsbsPpGgbOOssBrg", 26140, 26270, 26335, 26305, 26255, 26200, 26145, 26090, 26195, 26325, 26455, 26590, 26720, 26750, 26705, 26650, 26600, 26545, 26490, 26435, 26380, 26325),
            new Run(134742257, 100, -1107.155f, -723.510f, -1019.884f, -695.691f, 30.540f, 26.255f, 0.280f, 0.280f,
                "gRsBbgsPOpsooBggrRpsSbsg", 26570, 26630, 26685, 26745, 26800, 26855, 26915, 26970, 27010, 27045, 27095, 27000, 26880, 26760, 26635, 26515, 26480, 26540, 26595, 26650, 26710, 26735, 26665, 26545),
            new Run(134742261, 120, -818.682f, -672.370f, -873.654f, -689.713f, 29.009f, 24.855f, 0.220f, 0.260f,
                "BpgGrssObBgsoSp", 26010, 26010, 25955, 25715, 25480, 25245, 25010, 25010, 25010, 25010, 25010, 25010, 25010, 25010, 25010),
            new Run(134742443, 128, -891.088f, -680.618f, -821.192f, -659.379f, 29.009f, 24.855f, 0.220f, 0.270f,
                "ssBggoRrPsbBsGGopbs", 25010, 25010, 25010, 25010, 25010, 25010, 25015, 25070, 25125, 25180, 25235, 25290, 25520, 25755, 25990, 26010, 26010, 26010, 26010),
        };

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q05_context" || part.transform.Find(Label)) return;
            var filter = part.GetComponent<MeshFilter>();
            var src = filter ? filter.sharedMesh : null;
            int slot = keys == null ? -1 : Array.IndexOf(keys, "q05_garage");
            if (!src || !src.isReadable || slot < 0 || slot >= src.subMeshCount || owned == null) return;
            var v = src.vertices;
            var t = src.GetTriangles(slot);
            var offset = part.transform.position;
            if ((offset - new Vector3(-919, 28, -656)).sqrMagnitude > .000001f ||
                Quaternion.Angle(part.transform.rotation, Quaternion.identity) > .001f ||
                (part.transform.lossyScale - Vector3.one).sqrMagnitude > .000001f) return;

            // SchoolMidway changes other submeshes. Never depend on their index ranges.
            foreach (var run in Runs)
            {
                int i = run.tri * 3;
                if (i + 5 >= t.Length || Array.IndexOf(keys, "roof_" + run.id) < 0 ||
                    run.levels.Length != run.paint.Length) return;
                Vector3 a = run.a - offset, b = run.b - offset, down = Vector3.down * 2.92f;
                if (!Near(v[t[i]], b + down) || !Near(v[t[i + 1]], a + down) ||
                    !Near(v[t[i + 2]], a) || !Near(v[t[i + 3]], b + down) ||
                    !Near(v[t[i + 4]], a) || !Near(v[t[i + 5]], b)) return;
            }

            var shader = Resources.Load<Shader>("SchoolGarages");
            if (!shader || !shader.isSupported)
            {
                Debug.LogWarning("U39 skipped. Check Resources/SchoolGarages.shader.");
                return;
            }
            var root = new GameObject(Label) { isStatic = true, layer = part.layer };
            root.transform.SetParent(part.transform, false);
            var owner = root.AddComponent<SchoolGarages>();
            owner.finish = new Material(shader) { name = Label };
            owner.grain = MakeGrain();
            owner.finish.SetTexture("_Grain", owner.grain);
            var batch = new Batch();
            foreach (var run in Runs)
            {
                int i = run.tri * 3;
                batch.Build(run, v[t[i + 2]], v[t[i + 5]], offset.y);
                string label = "U39 " + run.id + " wall " + run.tri;
                var mesh = new Mesh { name = label };
                owned.Add(mesh);
                batch.Upload(mesh);
                var child = new GameObject(label) { isStatic = true, layer = part.layer };
                child.transform.SetParent(root.transform, false);
                child.AddComponent<MeshFilter>().sharedMesh = mesh;
                child.AddComponent<MeshRenderer>().sharedMaterial = owner.finish;
            }
        }

        static bool Near(Vector3 x, Vector3 y) => (x - y).sqrMagnitude < .000004f;

        // Three independent scalar fields, trilinear down to the last mip.
        static Texture2D MakeGrain()
        {
            uint state = 3915251;
            byte Next()
            {
                state ^= state << 13;
                state ^= state >> 17;
                state ^= state << 5;
                return (byte)(state >> 24);
            }
            var tile = new Texture2D(128, 128, TextureFormat.RGBA32, true, true)
            {
                name = Label + " grain", wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear
            };
            var data = new Color32[128 * 128];
            for (int i = 0; i < data.Length; i++) data[i] = new Color32(Next(), Next(), Next(), 255);
            tile.SetPixels32(data);
            tile.Apply(true, true);
            return tile;
        }

        void OnDestroy()
        {
            if (finish)
            {
                if (Application.isPlaying) Destroy(finish);
                else DestroyImmediate(finish);
            }
            if (grain)
            {
                if (Application.isPlaying) Destroy(grain);
                else DestroyImmediate(grain);
            }
        }

        sealed class Batch
        {
            const int Masonry = 0, Cast = 1, Plate = 2, Enamel = 3, Steel = 4, Gap = 5, Strap = 6;
            const int Dark = 0x302C29, Angle = 0x484C4B, Zinc = 0x919992, Rubbed = 0xAFB2A9;
            readonly List<Vector3> points = new List<Vector3>(23000);
            readonly List<Vector3> normals = new List<Vector3>(23000);
            readonly List<Vector4> uv = new List<Vector4>(23000);
            readonly List<Color32> colors = new List<Color32>(23000);
            readonly List<int> indices = new List<int>(36000);
            Vector3 center, along, outward;
            int seed;
            float half, height;

            internal void Upload(Mesh mesh)
            {
                mesh.SetVertices(points);
                mesh.SetNormals(normals);
                mesh.SetColors(colors);
                mesh.SetUVs(0, uv);
                mesh.SetTriangles(indices, 0, true);
            }

            // Coordinates in the facade plane, in metres. X follows the survey,
            // Y rises from the sill, Z is relief towards the lane.
            Vector3 Map(Vector3 p) => center + along * p.x + Vector3.up * p.y + outward * p.z;

            void Vertex(Vector3 p, Vector3 n, Color32 color)
            {
                points.Add(Map(p));
                normals.Add(n);
                colors.Add(color);
                uv.Add(new Vector4(p.x, p.y, half, height));
            }

            void Face(int kind, int rgb, Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                // The basis maps local +Z to up cross along. Reverse the winding once.
                Vector3 n = Vector3.Cross(Map(d) - Map(a), Map(b) - Map(a)).normalized;
                var color = new Color32((byte)(rgb >> 16), (byte)(rgb >> 8), (byte)rgb, (byte)(seed * 8 + kind));
                int i = points.Count;
                Vertex(a, n, color); Vertex(b, n, color); Vertex(c, n, color); Vertex(d, n, color);
                indices.Add(i); indices.Add(i + 3); indices.Add(i + 2);
                indices.Add(i); indices.Add(i + 2); indices.Add(i + 1);
            }

            static Vector3 P(float x, float y, float z) => new Vector3(x, y, z);

            void Front(int kind, int rgb, float l, float r, float b, float t, float z)
            {
                Face(kind, rgb, P(l,b,z), P(r,b,z), P(r,t,z), P(l,t,z));
            }

            // Back sits inside an existing opaque support. Bevel folds real edges
            // inwards on pressed panels, straps, caps and the face of the lock.
            void Block(int kind, int rgb, float l, float r, float b, float t, float back, float z, float bevel = 0)
            {
                var a = P(l,b,back); var d = P(l,t,back);
                var e = P(r,b,back); var f = P(r,t,back);
                var al = P(l + bevel,b + bevel,z); var dl = P(l + bevel,t - bevel,z);
                var er = P(r - bevel,b + bevel,z); var fr = P(r - bevel,t - bevel,z);
                Face(kind, rgb, al, er, fr, dl);
                Face(kind, rgb, a, al, dl, d);
                Face(kind, rgb, er, e, f, fr);
                Face(kind, rgb, dl, fr, f, d);
                Face(kind, rgb, a, e, er, al);
            }

            // Clipped cylinder with two bright edges and a cap, welded over the jamb.
            void Hinge(int sign, float y, int paint, bool longStrap)
            {
                float x = sign * (half + .014f);
                float end = x - sign * (longStrap ? .322f : .140f);
                float l = sign < 0 ? x : end;
                float r = sign < 0 ? end : x;
                Block(Strap, paint, l, r, y - .048f, y + .048f, .061f, .103f, .008f);
                Block(Enamel, paint, x - .029f, x + .029f, y - .108f, y + .108f, .060f, .102f);
                float b = y - .108f, t = y + .108f;
                const float depth = .102f;
                var a = P(x - .029f,b,depth);
                var u = P(x - .018f,b,depth + .025f);
                var v = P(x + .018f,b,depth + .025f);
                var d = P(x + .029f,b,depth);
                var rise = Vector3.up * (t - b);
                Face(Steel, Angle, a, u, u + rise, a + rise);
                Face(Enamel, paint, u, v, v + rise, u + rise);
                Face(Steel, Angle, v, d, d + rise, v + rise);
                Face(Steel, Zinc, a + rise, u + rise, v + rise, d + rise);
                Face(Steel, Dark, d, v, u, a);
                Front(Gap, Dark, x - .017f, x + .017f, y - .005f, y + .005f, .130f);
            }

            void Hardware(int variant)
            {
                float y = 1.02f + (seed % 6) * .027f;
                // The hasp spans both leaves. Two bent feet hold a grip proud of the paint.
                Block(Steel, Angle, -.186f, .152f, y - .049f, y + .049f, .064f, .113f, .009f);
                Block(Steel, Zinc, -.153f, .079f, y - .024f, y + .024f, .111f, .127f, .004f);
                float x = variant == 0 ? .225f : -.243f;
                Block(Steel, Angle, x - .020f, x + .020f, y - .118f, y - .092f, .063f, .145f);
                Block(Steel, Angle, x - .020f, x + .020f, y + .092f, y + .118f, .063f, .145f);
                Block(Steel, Zinc, x - .013f, x + .013f, y - .100f, y + .100f, .132f, .158f, .003f);
                // Close the reverse face of the free grip.
                Face(Steel, Angle, P(x + .013f,y - .100f,.132f), P(x - .013f,y - .100f,.132f),
                    P(x - .013f,y + .100f,.132f), P(x + .013f,y + .100f,.132f));
                if (seed % 4 == 1)
                {
                    Block(Steel, Dark, .019f, .066f, y - .022f, y + .022f, .126f, .151f, .007f);
                    return;
                }
                Block(Steel, Angle, .019f, .058f, y - .032f, y + .028f, .120f, .150f);
                Block(Steel, Rubbed, .006f, .018f, y - .076f, y + .012f, .133f, .148f);
                Block(Steel, Rubbed, .059f, .071f, y - .076f, y + .012f, .133f, .148f);
                Block(Steel, Rubbed, .006f, .071f, y + .012f, y + .024f, .133f, .148f);
                int body = seed % 3 == 1 ? 0xAB8957 : 0x778182;
                Block(Steel, body, -.011f, .088f, y - .151f, y - .062f, .114f, .172f, .009f);
                Face(Steel, Angle, P(.088f,y - .151f,.114f), P(-.011f,y - .151f,.114f),
                    P(-.011f,y - .062f,.114f), P(.088f,y - .062f,.114f));
                Front(Gap, Angle, .027f, .050f, y - .124f, y - .108f, .174f);
            }

            static int Finish(char code) => char.ToLowerInvariant(code) switch
            {
                'b' => 0x60828A, // faded blue
                'g' => 0x637B6B, // sage
                'r' => 0x975348, // oxide
                'p' => 0xA19B88, // putty
                'o' => 0x796456, // old primer
                _ => 0x676F72    // weathered slate
            };

            void Leaf(int sign, int paint, int pattern)
            {
                float l = sign < 0 ? -half : .015f;
                float r = sign < 0 ? -.015f : half;
                Block(Plate, paint, l, r, .049f, height, .034f, .064f, .009f);
                l += .063f;
                r -= .063f;
                if (pattern <= 1)
                {
                    int count = pattern == 0 ? 3 : 2;
                    float h = (height - .181f) / count;
                    for (int k = 0; k < count; k++)
                    {
                        float y = .117f + k * h;
                        Block(Plate, paint, l, r, y, y + h - .038f, .063f, .084f, .040f);
                    }
                }
                else if (pattern == 2)
                {
                    // Two folded hat channels. Keep the handle side clear.
                    for (int j = 1; j <= 2; j++)
                    {
                        float x = l + (r - l) * (j / 3f);
                        Block(Enamel, paint, x - .055f, x + .055f, .104f, height - .059f, .063f, .091f, .022f);
                    }
                }
                else
                {
                    float y = pattern == 3 ? height * .71f : .46f;
                    Block(Enamel, paint, l, r, y - .022f, y + .022f, .062f, .081f, .006f);
                    if (pattern == 4)
                        Block(Enamel, paint, l, r, height - .484f, height - .440f, .062f, .081f, .006f);
                }
                Hinge(sign, .368f, paint, pattern == 3);
                Hinge(sign, height - .319f, paint, pattern == 3);
            }

            void Bay(float pitch, float eave, float foot, char code)
            {
                bool pressed = char.IsUpper(code);
                int pattern = pressed ? seed % 2 : 2 + seed % 3;
                int paint = Finish(code);
                int trim = seed % 5 == 2 ? paint : Angle;
                int pier = seed % 4 == 1 ? 0xAD9F87 : seed % 4 == 0 ? 0x948875 : 0xA89880;
                float h = pitch * .5f;
                half = pitch * .386f + (seed % 3 - 1) * .034f;
                height = 2.30f + (seed % 4) * .073f + (pitch > 4 ? .18f : 0);
                // Reveal the joint between adjacent precast sections. The substrate
                // bridges the grade-dependent seam between stone and envelope.
                Front(Gap, Dark, -h, h, foot, eave - .016f, .007f);
                Block(Masonry, pier, -h + .014f, h - .014f, foot, eave - .017f, .003f, .021f);
                Block(Cast, 0x796E5F, -h + .016f, h - .016f, foot, .216f, .020f, .031f);
                Block(Cast, 0x9B9383, -half - .205f, half + .205f, height + .094f, height + .29f, .019f, .074f, .012f);
                // Folded eaves, lower drip and a few high unglazed louvres.
                Block(Steel, Zinc, -h + .012f, h - .012f, eave - .111f, eave - .014f, .016f, .083f, .006f);
                if (eave - height > .96f && seed % 4 != 0)
                {
                    float x = half - .35f, y = height + .52f;
                    Block(Gap, Dark, x - .244f, x + .244f, y, y + .209f, .020f, .042f);
                    for (int k = 0; k < 4; k++)
                    {
                        float b = y + .025f + k * .050f;
                        Face(Steel, Zinc, P(x - .225f,b,.073f), P(x + .225f,b,.073f),
                             P(x + .225f,b + .026f,.042f), P(x - .225f,b + .026f,.042f));
                    }
                }
                Block(Cast, 0x918778, -half - .124f, half + .124f, foot + .006f, .020f, .023f, .136f, .009f);
                Front(Gap, 0x252625, -half - .053f, half + .053f, .018f, height + .060f, .038f);
                Block(Enamel, trim, -half - .110f, -half - .009f, .015f, height + .021f, .018f, .102f, .009f);
                Block(Enamel, trim, half + .009f, half + .110f, .015f, height + .021f, .018f, .102f, .009f);
                Block(Enamel, trim, -half - .110f, half + .110f, height + .020f, height + .103f, .017f, .106f, .008f);
                Block(Steel, seed % 2 == 0 ? Zinc : trim, -half - .153f, half + .153f,
                      height + .102f, height + .134f, .068f, .167f, .004f);

                Leaf(-1, paint, pattern);
                Leaf(1, paint, pattern);
                Block(Enamel, paint, -.053f, -.004f, .051f, height - .012f, .061f, .091f, .005f);
                Hardware(pattern % 2);
            }

            internal void Build(Run run, Vector3 a, Vector3 b, float offsetY)
            {
                points.Clear(); normals.Clear(); colors.Clear(); uv.Clear(); indices.Clear();
                along = (b - a).normalized;
                outward = Vector3.Cross(Vector3.up, along);
                float pitch = ((b - a).magnitude - run.begin - run.margin) / run.paint.Length;
                for (int i = 0; i < run.paint.Length; i++)
                {
                    center = a + along * (run.begin + pitch * (i + .5f));
                    center.y = run.levels[i] * .001f - offsetY;
                    seed = (run.tri * 7 + i * 11 + (i / 3) * 5 + (i / 7) * 3) & 31;
                    float foot = Math.Max(-.27f, run.cutoff - offsetY - center.y);
                    Bay(pitch, a.y - center.y, foot, run.paint[i]);
                }
            }
        }
    }
}

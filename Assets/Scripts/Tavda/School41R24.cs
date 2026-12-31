using System;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;

namespace Tavda3D
{
    public sealed partial class TavdaStudies
    {
        // Q16-128848227 is a TVD1 parcel, not a quarter mesh. Its review expects
        // one renderer and one solid. Expand only the local visual upload.
        static class School41R24
        {
            internal const string FileKey = "Q16-128848227.bytes";
            internal const string Pane = "48 R24 entrance glazing";
            const string Source = "072c4d67193d8e462f2aa5bc0678c8d7a6a9afa25df2236c011902dad32f2129";
            const string Profiles = "4e4d3e80fa8d0ced45711fabdfee202ad670c14b2a0b6ba817bd9931c5e46b64";
            const string Upload = "89770c39d6817d9e255eaba3827a957afa22e58c9d85e7e6ed793932efedd31d";
            const int Header = 24, Stride = 36;
            const int Chalk = 10, Steel = 12, Shadow = 13, Cherry = 27;

            static bool Matches(byte[] buffer, int count, string expected)
            {
                using var sha = SHA256.Create();
                string hex = BitConverter.ToString(sha.ComputeHash(buffer, 0, count)).Replace("-", "");
                return string.Equals(hex, expected, StringComparison.OrdinalIgnoreCase);
            }

            static Surface Finish(Surface basis, int count, string name = null) => new Surface {
                name = name ?? basis.name, indices = count, albedo = basis.albedo, normal = basis.normal,
                rough = basis.rough, metallic = basis.metallic, both = basis.both, leaf = basis.leaf,
                cutoff = basis.cutoff
            };

            internal static byte[] Read(string file, ref Shape s)
            {
                var old = s.materials;
                if (s.file != FileKey || s.sha256 != Source || s.vertices != 263457 ||
                    s.triangles != 134855 || old.Length != 43 ||
                    old[Chalk].name != "48 chalk" || old[Steel].name != "48 steel" ||
                    old[Cherry].name != "48 cherry" || old[Shadow].name != "48 shadow")
                    return Original(file);

                var asset = Resources.Load<TextAsset>("School41R24");
                if (!asset) return Original(file);
                byte[] extra = asset.bytes;
                if (!Matches(extra, extra.Length, Profiles)) return Original(file);
                int count = BitConverter.ToInt32(extra, 4);
                int next = old.Length;
                var groups = new Surface[next + 1];
                Array.Copy(old, groups, next);
                void Extend(int i, int offset) =>
                    groups[i] = Finish(old[i], old[i].indices + BitConverter.ToInt32(extra, offset));
                Extend(Chalk, 8);
                Extend(Steel, 12);
                Extend(Cherry, 16);
                groups[next] = Finish(old[Shadow], BitConverter.ToInt32(extra, 20), Pane);

                // Read straight into the final buffer. Preserve source order and
                // avoid another 11 MB allocation when opening this property.
                int n = s.vertices + count, original = 16 + Stride * s.vertices + 12 * s.triangles;
                byte[] output = new byte[original + extra.Length - Header];
                using (var stream = File.OpenRead(file))
                {
                    if (stream.Length != original) return Original(file);
                    for (int at = 0; at < original;)
                    {
                        int read = stream.Read(output, at, original - at);
                        if (read == 0) throw new EndOfStreamException(file);
                        at += read;
                    }
                }
                if (!Matches(output, original, Source)) return Original(file);

                // Walk backwards so the new ranges never overwrite unread indices.
                // The four appended runs already use absolute TVD1 vertex IDs.
                int src = original, dst = output.Length, end = extra.Length;
                for (int i = next; i >= 0; --i)
                {
                    int keep = i < next ? 4 * old[i].indices : 0;
                    int add = 4 * groups[i].indices - keep;
                    src -= keep;
                    dst -= keep + add;
                    end -= add;
                    if (keep > 0) Buffer.BlockCopy(output, src, output, dst, keep);
                    if (add > 0) Buffer.BlockCopy(extra, end, output, dst + keep, add);
                }
                if (src != 16 + Stride * s.vertices || dst != 16 + Stride * n ||
                    end != Header + Stride * count) return Original(file);
                Buffer.BlockCopy(extra, Header, output, src, count * Stride);
                int indices = (output.Length - dst) / 4;
                Buffer.BlockCopy(new[] { n, indices, groups.Length }, 0, output, 4, 12);
                // Attach receives Shape by value. Do not mutate the parcel manifest.
                s = new Shape { file = s.file, sha256 = Upload, low = s.low, high = s.high, lower = s.lower,
                    vertices = n, triangles = indices / 3, materials = groups };
                return output;
            }

            static byte[] Original(string file)
            {
                Debug.LogWarning("[School41 R24] Check shop-48 source and profiles. Keeping the original entrance.");
                return File.ReadAllBytes(file);
            }
        }
    }
}

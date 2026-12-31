using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // School40, 03-grove. Sculpt only six existing rings of three permanent trunks.
    internal static class School41R15
    {
        const int Sides = 32, Row = Sides + 1, Top = 6, Block = (Top + 1) * Row;
        const string Source = "DACF8FD92AD5BEF3DCB1C8ED169A757D7E9039084502514F28743E4B6539D0DB";

        // SchoolGrove.ReadMesh swizzles file UV,RGBA into Unity COLOR,TEXCOORD0.
        [StructLayout(LayoutKind.Sequential)]
        struct Vertex
        {
            public Vector3 p, n;
            public Color color;
            public Vector2 uv;
        }

        readonly struct Stem
        {
            public readonly int first;
            public readonly Vector3 foot;
            public readonly float grade, phase;
            public readonly int[] cuts;

            public Stem(int first, float x, float y, float z, float grade, float phase, params int[] cuts)
            {
                this.first = first;
                foot = new Vector3(x, y, z);
                this.grade = grade;
                this.phase = phase;
                this.cuts = cuts;
            }

            public bool Cut(int j) => Array.IndexOf(cuts, j & 31) >= 0;
        }

        // CSV lines 30, 31, 32. Y and dY/dZ from the local terrain_grass triangles.
        // Cut columns are art direction between the existing buttresses.
        static readonly Stem[] Stems =
        {
            new Stem(   0, -40.109f, .923191f, 26.310f, .0493115f,  .4f,  3, 6, 10, 17, 19, 23, 26, 30),
            new Stem(1996, -35.350f, .948439f, 26.822f, .0493115f, 2.1f,  2, 4,  9, 14, 17, 22, 27, 30),
            new Stem(4196, -31.009f, .999240f, 28.822f, 0,         4.7f,  2, 7, 11, 15, 21, 23, 26, 29)
        };

        // The final support ring stays byte-identical to the upper trunk.
        static readonly float[] Height = { -.04f, .016f, .093f, .244f, .51f, .79f };
        static readonly float[] Collar = { 1.46f, 1.34f, 1.21f, 1.12f, 1.045f, 1.005f };
        static readonly float[] Rib = { 1.57f, 1.45f, 1.02f, .65f, .32f, .09f };
        static readonly float[] Shade = { .24f, .42f, .83f, .98f, 1f, 1f };

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q01_vegetation" || !part.transform.parent ||
                part.transform.parent.name != "Q01" || keys == null || keys.Length != 6 ||
                keys[0] != "bark_trunk" || keys[5] != "foliage_olive" ||
                (part.transform.position - new Vector3(-1219, 35, -356)).sqrMagnitude > .000001f) return;

            var timber = part.transform.Find("School grove/Timber");
            if (!timber) return; // Original or failed grove installation.
            var mesh = timber.GetComponent<MeshFilter>()?.sharedMesh;
            if (!mesh || !mesh.isReadable || mesh.name != "Timber" || mesh.vertexCount != 28199 ||
                mesh.subMeshCount != 1 || mesh.GetIndexCount(0) != 145872 ||
                mesh.vertexBufferCount != 1 || mesh.GetVertexBufferStride(0) != 48 ||
                mesh.GetVertexAttributeOffset(VertexAttribute.Color) != 24 ||
                mesh.GetVertexAttributeOffset(VertexAttribute.TexCoord0) != 40) return;

            // Validate all three source patches together before the first write.
            // Re-entry, a changed layout or alternate vegetation leaves the mesh alone.
            var v = new Vertex[Stems.Length * Block];
            using (var snapshot = Mesh.AcquireReadOnlyMeshData(mesh))
            {
                var src = snapshot[0].GetVertexData<Vertex>(0);
                for (int k = 0; k < Stems.Length; k++)
                    for (int i = 0; i < Block; i++) v[k * Block + i] = src[Stems[k].first + i];
            }
            using (var hash = SHA256.Create())
            {
                byte[] bytes = MemoryMarshal.AsBytes(v.AsSpan()).ToArray();
                if (BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-", "") != Source) return;
            }
            for (int k = 0; k < Stems.Length; k++) Sculpt(Stems[k], v, k * Block);

            // SchoolGroveOwner retains the one shared mesh. Never touch the mutable date indices.
            for (int k = 0; k < Stems.Length; k++)
                mesh.SetVertexBufferData(v, k * Block, Stems[k].first, Top * Row, 0,
                                         MeshUpdateFlags.DontRecalculateBounds);
        }

        static void Sculpt(Stem stem, Vertex[] v, int start)
        {
            // Read all shoulders before deforming any column, including across U=0.
            float Radius(int j, int ring)
            {
                var d = v[start + j + Row * ring].p - stem.foot;
                return Mathf.Sqrt(d.x * d.x + d.z * d.z);
            }
            var ribs = new float[Sides];
            for (int j = 0; j < Sides; j++)
                ribs[j] = Mathf.Max(0, Radius(j, 1) - 1.26f * Radius(j, 5));

            for (int j = 0; j < Sides; j++)
            {
                int col = start + j;
                float shaft = Radius(j, 5);
                float lobe = ribs[j];
                float prev = ribs[(j + 31) & 31], next = ribs[(j + 1) & 31];
                float a = j * (2 * Mathf.PI / Sides);
                float grain = Mathf.Sin(7 * a + stem.phase);
                float bend = Mathf.Sin(3 * a - stem.phase);
                float relief = Mathf.Clamp01(lobe / shaft);
                float groove = stem.Cut(j) ? .82f + .18f * grain : 0;
                int lip = (stem.Cut(j + 1) ? 1 : 0) - (stem.Cut(j - 1) ? 1 : 0);
                float shoulder = prev + next - 2 * lobe;

                for (int i = 0; i < Top; i++)
                {
                    ref Vertex b = ref v[col + i * Row];
                    float t = Mathf.Clamp01(1 - Height[i] / .98f);
                    float fold = groove * Mathf.Clamp01(1.7f * t + .05f * bend);
                    // Broaden the tip where the root enters the soil. Keep the upper ridge narrow.
                    float reach = (lobe + (.12f + .13f * t * t * t) * shoulder) * (1.10f + .18f * bend);
                    float angle = a + t * (.055f * bend + .034f * lip)
                                    + .021f * Mathf.Sin(i * 1.5f + stem.phase + 4 * a)
                                    + t * t * .025f * (next - prev) / shaft;
                    float r = shaft * Collar[i] + reach * Rib[i] - .024f * fold
                              + t * (.006f * grain + .006f * Mathf.Abs(lip));
                    float x = r * Mathf.Cos(angle), z = -r * Mathf.Sin(angle);
                    float h = Height[i] * (1 + .065f * grain + .09f * bend * t);
                    h += stem.grade * z * t + t * (.006f * grain + .008f * relief);
                    b.p = stem.foot + new Vector3(x, h, z);

                    // Keep the U08 repeat seam. Shorten the grain down the sloping root
                    // and taper bark occlusion into the low, soil-stained furrows.
                    b.uv.y -= t * t * (.245f + .082f * relief) + .012f * grain * t;
                    float stain = Mathf.Clamp01(1 - h / .18f);
                    float light = Shade[i] * (1 - .73f * fold) *
                        (1 + t * (.16f * relief + .075f * grain + .075f * lip));
                    b.color.r *= light * (1 - .12f * stain);
                    b.color.g *= light * (1 - .045f * stain);
                    b.color.b *= light * (1 - .18f * stain);
                }
            }

            // Tangent follows +U toward -Z, then +Y. Exclude the buried cap from the lit normals.
            for (int i = 0; i < Top; i++)
            {
                int row = start + i * Row;
                for (int j = 0; j < Sides; j++)
                {
                    int m = row + j;
                    var p = v[m].p;
                    var tangent = (p - v[row + ((j + 31) & 31)].p).normalized +
                                  (v[row + ((j + 1) & 31)].p - p).normalized;
                    var up = (v[m + Row].p - p).normalized;
                    if (i > 0) up += (p - v[m - Row].p).normalized;
                    v[m].n = Vector3.Cross(tangent, up).normalized;
                }
                v[row + Sides] = v[row];
                v[row + Sides].uv.x = 1;
            }
        }
    }
}

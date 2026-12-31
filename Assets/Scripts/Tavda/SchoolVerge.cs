using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Private study, selected from the existing terrain_grass faces.
    // No source mesh, collider, ground renderer or material is changed.
    internal sealed class SchoolVerge : MonoBehaviour
    {
        const string Child = "School40 summer verge";
        Material instance;
        MeshRenderer[] batches;

        internal static void Install(GameObject part, string[] names, List<Mesh> owned)
        {
            if (!part || names == null || owned == null || part.transform.Find(Child)) return;
            bool west = part.name == "q05_ground";
            if (!west && part.name != "q16_ground") return;
            var center = west ? new Vector3(-919,28,-656) : new Vector3(-619,24,-656);
            if (part.transform.position != center || part.transform.rotation != Quaternion.identity ||
                part.transform.lossyScale != Vector3.one) return;
            var src = part.GetComponent<MeshFilter>()?.sharedMesh;
            int surface = Array.IndexOf(names, "terrain_grass");
            if (!src || !src.isReadable || surface < 0 || src.subMeshCount != names.Length) return;
            var ids = src.GetTriangles(surface);
            var v = src.vertices;
            uint fingerprint = 2166136261u;
            foreach (int index in ids)
            {
                Vector3 a = v[index];
                fingerprint = Mix(Mix(Mix(fingerprint, a.x), a.y), a.z);
            }
            if (fingerprint != (west ? Hash05 : Hash16))
            {
                Debug.LogWarning("School40 verge skipped after terrain change on " + part.name);
                return;
            }

            // Each baked record stores a source face, two 16-bit barycentric
            // weights and local vigour. Reconstruct on the real triangle.
            byte[] data = Convert.FromBase64String(west ? Roots05 : Roots16);
            var r08 = west ? null : School41R08.Install(part, names, owned, data);
            int[] stoops = !west && School41R07.SameApproaches() ? new int[] { 806,809,813,814,818,819,820,821,822,823,824,827,835,837,934,935,936,937,938,939,943,1854,1858,1866,1870,1879,1882,1886,1991,1995,1998,2000 } : null;
            var groups = new Dictionary<int,List<int>>();
            var anchors = new Vector3[data.Length / 7];
            for (int n = 0; n < anchors.Length; ++n)
            {
                int addr = n * 7;
                int face = (data[addr] | data[addr+1] << 8) * 3;
                int u = data[addr+2] | data[addr+3] << 8;
                int w = data[addr+4] | data[addr+5] << 8;
                if (face + 2 >= ids.Length || u + w > 65535) return;
                Vector3 a = v[ids[face]];
                Vector3 p = a + (v[ids[face+1]] - a) * (u / 65535f)
                              + (v[ids[face+2]] - a) * (w / 65535f);
                anchors[n] = p;
                if (r08 != null && r08[n]) continue;
                if (stoops!=null && System.Array.BinarySearch(stoops,n)>=0) continue;
                int cell = (int)((p.x + 150) / 14) + 32 * (int)((p.z + 150) / 14);
                if (!groups.TryGetValue(cell, out var list)) groups[cell] = list = new List<int>();
                list.Add(n);
            }

            var container = new GameObject(Child) { layer = part.layer };
            container.SetActive(false);
            container.transform.SetParent(part.transform, false);
            var host = container.AddComponent<SchoolVerge>();
            host.batches = new MeshRenderer[groups.Count];
            int batch = 0;
            var writer = new Blades();
            foreach (var group in groups)
            {
                foreach (int index in group.Value)
                    writer.Tuft(anchors[index], data[index * 7 + 6] / 255f, (uint)(index + (west ? 13 : 20003)));
                Mesh mesh = writer.Finish(owned);
                var patch = new GameObject("Grass " + group.Key) { layer = part.layer };
                patch.transform.SetParent(container.transform, false);
                patch.AddComponent<MeshFilter>().sharedMesh = mesh;
                var renderer = patch.AddComponent<MeshRenderer>();
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = true;
                renderer.lightProbeUsage = LightProbeUsage.Off;
                renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
                renderer.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                renderer.enabled = false;
                host.batches[batch++] = renderer;
                var lod = patch.AddComponent<LODGroup>();
                lod.SetLODs(new[] { new LOD(.018f, new Renderer[] { renderer }) });
                lod.localReferencePoint = mesh.bounds.center;
                lod.size = 1.2f;
            }
            container.SetActive(true);
        }

        static uint Mix(uint h, float x) => unchecked((h ^ (uint)BitConverter.SingleToInt32Bits(x)) * 16777619u);

        void Awake()
        {
            // District groups may be built inactive and discarded before use.
            var shader = Resources.Load<Shader>("SchoolVerge");
            if (!shader || !shader.isSupported || batches == null) return;
            instance = new Material(shader) { name = Child };
            foreach (var renderer in batches)
            {
                renderer.sharedMaterial = instance;
                renderer.enabled = true;
            }
        }

        void OnDestroy()
        {
            if (instance) Destroy(instance);
        }

        sealed class Blades
        {
            readonly List<Vector3> positions = new List<Vector3>(14000);
            readonly List<Vector3> offsets = new List<Vector3>(14000);
            readonly List<Color32> tints = new List<Color32>(14000);
            readonly List<int> indices = new List<int>(26000);
            Vector3 root;
            uint state;

            float Next()
            {
                state ^= state << 13;
                state ^= state >> 17;
                state ^= state << 5;
                return (state >> 8) * (1f / 16777216f);
            }

            void Vertex(Vector3 delta, Color32 color)
            {
                positions.Add(root + delta);
                offsets.Add(delta);
                tints.Add(color);
            }

            // Bent, tapering ribbons. The silhouette is geometry, not a cutout.
            void Leaf(Vector3 start, Vector3 dir, float rise, float spread, float width,
                      Color32 tint, bool broad)
            {
                int k = positions.Count;
                var side = new Vector3(-dir.z,0,dir.x) * width;
                Vector3 mid = start + dir * (.32f * spread) + Vector3.up * (.64f * rise);
                Vector3 tip = start + dir * spread + Vector3.up * rise;
                var bottom = side * (broad ? .16f : .82f);
                var shade = Color32.Lerp(tint, new Color32(40,54,22,255), .64f);
                var lit = Color32.Lerp(tint, new Color32(207,195,109,255), broad ? .12f : .22f);
                Vertex(start - bottom, shade);
                Vertex(start + bottom, shade);
                Vertex(mid - side, tint);
                Vertex(mid + side, tint);
                Vertex(tip, lit);
                indices.Add(k); indices.Add(k+1); indices.Add(k+2);
                indices.Add(k+2); indices.Add(k+1); indices.Add(k+3);
                indices.Add(k+2); indices.Add(k+3); indices.Add(k+4);
            }

            internal void Tuft(Vector3 anchor, float vigour, uint id)
            {
                root = anchor - Vector3.up * .008f;
                state = unchecked(id * 2654435761u);
                bool herb = Next() < .115f;
                float angle = Next() * 6.283185f;
                float length = (.079f + .108f * vigour) * (.68f + .52f * Next());
                var tint = Color32.Lerp(new Color32(68,95,36,255), new Color32(140,151,64,255), Next());
                if (herb) tint = new Color32(86,123,49,255);
                else if (Next() < .072f) tint = new Color32(155,144,79,255);
                int leaves = 5 + (int)(Next() * 4);
                for (int i = 0; i < leaves; ++i)
                {
                    angle += 2.21f + Next() * .37f;
                    var dir = new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle));
                    var start = dir * (.030f * Next());
                    float spread = .025f + Next() * .081f;
                    float rise = length * (.68f + .43f * Next());
                    float width = .0044f + Next() * .0048f;
                    bool oval = herb && i < 5;
                    if (oval) { rise *= .54f; width *= 2.36f; }
                    Leaf(start,dir,rise,spread,width,tint,oval);
                }
                if (vigour > .48f && Next() < .14f)
                {
                    // A few oat-coloured seed heads among green shoots.
                    var dir = new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle));
                    float h = length * 1.14f;
                    Leaf(Vector3.zero,dir,h,.028f,.0028f,tint,false);
                    var knot = Vector3.up * (h - .009f) + dir * .025f;
                    Leaf(knot,dir,.041f,.018f,.0061f,new Color32(184,168,101,255),true);
                }
            }

            internal Mesh Finish(List<Mesh> owned)
            {
                var mesh = new Mesh { name = Child };
                owned.Add(mesh);
                if (positions.Count > 65534) mesh.indexFormat = IndexFormat.UInt32;
                mesh.SetVertices(positions);
                mesh.SetColors(tints);
                mesh.SetUVs(0,offsets);
                mesh.SetTriangles(indices,0,true);
                mesh.UploadMeshData(true);
                positions.Clear();
                tints.Clear();
                offsets.Clear();
                indices.Clear();
                return mesh;
            }
        }

        // BEGIN BAKED ROOTS
        const uint Hash05 = 0x48cae999u;
        const string Roots05 =
            "egKEirlbVnoCuUvUl1p6Ai2HQltcegI2X/d9enoC0zrqn4Z6Aipu5muCeQKJFXMNVXoCDT4Qla/XAhsYjcO41wIeB43UldcCwwkr06TXAooPsNDO1wIqE+7O" +
            "0tcCCBcf0bvXAoYZIdOl1wLpDNDim9cCSw4X6pXXAnYeltqB1wKRGJPgrNgCifioBoHYAqXnAxez2AKt7WsLdNgCeOZEEpjYAh/gnhKV2AJ36EwHgdgCV+HK" +
            "CYfYAj7ciQ6F2AIxwdEmntgC786zFLHYAhvOSRGq2AK8uLwlt9gC+cHQGunYAr27xSDk2AJAv24a69gCy77xFtfYAvG92RXV2AIDx1YL0NgCkbRvHfzYAgfI" +
            "pAnE2AIOpswqqtgC1LkAFODYAomreCH42AJDwRkK0NgCw7xEDu7YApK6hg7y2AIDroca6NgCw8J0BaLYAnqk2iLt2AI3tGYQ+tgCSrkjB7TYAr2rog/22AK+" +
            "kNcpldgC1qWUFPHYAsuxOAi42ALloaUX3dgCWK0MDNd6Am7DyAxVeQIhIIwOcHkC7RWQFmR5AuEmjwp9eQLyMosCfXoCQElsfrh6AnG9qAeAegLWRrB9snkC" +
            "5jieBI56AuRdX2KKegJJtLULhHoCN0Wxep95ApkpYBF1eQLIP9QBinkCnzllCHt5AgwtDhNyeQIATBQBa3oCuzn5d2d6AnmnZglpegJCah1GWXkCDTEPGH56" +
            "AtNR51haegKaQnhfe3oCzJvpA1t6Aq9tAS2XegLWcUAnmXkCPUTlGW55Ap5m1QJoeQKoWqwLZnoCW2bBLbV6Al9HdUjdegK7aMImvHoCXEhWReB6AnRzJxmx" +
            "eQLNY+QLoHoCGErWP996AsSG4QKhegJ8Zg4gu3kC+FfJGaR6Aq1i7x6xegLEN75J2HkCJXd1Ba56AgpqPhWmeQKye6YDqXkCVG0LEbB5AuJ/sgSmegLOUikm" +
            "mHkCTGlIFaB5ArB7LQiuegKZY5QTjnkCAF3kH755Ap6L9wGNeQJUeKkRd3kCMpgoAIV5AruGyQ5ZeQJVlrUEhHkCP58yA5d5ApuAoxl5eQLzY2YvjHkCQ568" +
            "Do95AkJvZTPTeQJld54vz3kCRZkyGL15AqqdURe7eQJkgfcrzHkCg46oIq15AieQKyaveQIXoHgdi3kCWY6IK8p5AkSWRCejeQJKedY9zXkCY5P7K7p5AnWc" +
            "4yWIeQL/mxcokHkCUZj/KqR5Aqye5C1+2AKvsEYHsdgCXaGSFO3YAn+MRyid2AKupPQMx9gCP6E9EODYAqmlSgqv2AK2lv0T1dgCWZpTDq/YAq+H4yCJ2AJf" +
            "n7sImtgCjppAC5XYAvafsAWi2AIoiCwcm9gCvIgWFbHYAmiGjA5y2AIKcUAhfdgC2HrWEHPYAgldAh/J2AJPbLgPj9gClGluEZDYAlB0XgZv2AIIYqoVn9gC" +
            "MmwTCYvYAnhhZg+x2ALfY8wJmNgCD2bhBnrYAoNa6BG62AIzXN4Nu9gC8lytCZjYAoZQwhTA2AJCVxMLpdgCWUTTGa/YAsxC4he12AIdREEUxtgCKkt5CozY" +
            "ArQ5wBmh2AJeQfkRvdgCpDXaFKnYAgI8Pwln2AItKcUZidgCmx0JIVTYArYldBRy2AJyIMwXf9gC1xJxHXrYAqMLexmD2QIT2c8gpNgC2AXqC3bYAusCug6E" +
            "2QI/2Y0cytkCXe2ZEYt6Aog3lCuJ2QLv5U4SodkC7NtjF8DZAgn4KgZb2QIR1asY0NkCTNaGFsXZAlfZbxS4egITSzoNudkCJO5/CJrZAt7VehOyegKvRVkO" +
            "ytkCns0tF716Aq443xjW2QJM3nwMwNkCds/UE6l6Ar40IRrc2QJU7JoCe9kCctaODafZAqDZhAq22gL5CzoHgnoClDU3FNp5AqaukAWn2QLrzSkOiNoC8wvX" +
            "DILZAh3Upgmm2QKu4sgBd9oCEiEdAWTaAmgWcQxi2gIpImUEXdkCB9EEAY3aAsAOCR9jeQKYszAQitoCvTCBAJDaArEWnh1p2QIdxocBw9oCRRvHG3DaArwU" +
            "aiJr2QK+weUA2toCmA2AL1baAgwiFB2O2gKfFLYredoCDDi7CMraAhZDCADy2QIGt28C69oCEC+4FrPaAkMh2CSu2QL2rVgGwdkC4LHBA9raAj0+4wrveQLb" +
            "s34eM3kCh8mtD0vaAuAdYC682gI2Qm4K/doCkw2KP3LaAkwTfzyO2gKrDqhBftoC6UyBBP7aAnYw2iPgeQIuznURSNoCOBpSO7jZAkWmyQG42gLKIqs24XkC" +
            "VrpoIl55AhfiZwaQ2gKWDx5MnHkC47NlKG/aAjtH7hXk2gI1G/tCuXkCG7dWJ3PaAqJBRyHIeQJdrssvadoCtyvcN+p5AgjnnAeeeQJ/x08ebnkCD+nWCJl5" +
            "Ajy1Py51eQIwzGUegXkC9NeiFmp5AlXgLRFreQLwpps6pHkCX85/Hoh5AnXGjCSN2gIpNRw6zNoCjyYySqp5AgjwygiOeQLr1YQbhXkCu816IZHaAqUNBGWr" +
            "2gI8C5xrpXkC/dIUII95AsjAeS2DeQL1zPskidoC/RBJaJd5Ap3oJBNl2gIFQzc5oNoC1U/FLIZ5AmTiNhh3eQIa8HMOXdoCWBGFa495AoXVtiGE2gKJGSZk" +
            "fNoC+DC8Tp15AszL/Cl22gKUHtdhcXkC+cuILHPaAq0OMHZ82gIdIFBrd9oChVFQOp14Ai0aWw1BeQKa1eEpU9oCTBiNd3/aAjQP2YBmeAJDB+guZ9oCRwsR" +
            "i1faAi0cvH+aeALyNlYTTNoCCRnChZHaAhwlln28eAIWKi0qTtoCDw9NlXLaAoA952bO2gLtHAOJqHgCRUtCEl7aAkMY7JGT2gJBKcmBztoCngy8oY3aAiAo" +
            "uIbO2gJbH9qPr9oC/Brol5faAuAojorK2gIiLi6Iy9oC9BO8o4zaAqIZO56L2gI+JWGUrHgCj2nIE3Z4AoJxRw+ReALXZYMcf3gColjKKpPaAnEqX5Sp2gKh" +
            "MHmPsNoC8hlHpnp4AhJ+3wyh2gIuPBmGl9oC+ijPmZB4AtOF3wmx2gKqGmypcHgCnH9kEot4AmeJnQqp2gJSHXWrX3gCdX1uH7N4AhmNcxCPeAKfkukLmHgC" +
            "6nj4Jq3aAk86tpKJeALOheEcsXgCc4MYI7F4AjB9dSqleALOi7UfsHgCmop0JKbaAq4mCK4+eAK5lXEZp9oCEC0IrEV4Ar2gtxieeAJemSkhmXgCUafzFJLa" +
            "AkI28qVqeAKYtGcMdXgCsK50Eod4Ar2dAyWHeAJzvd4McngCkJlQOs54ArzHKwxx2gJmMt23YNoCkUZxqLvaAoE3yLd92gKPMSnCe9oCU1Kior54AmbjfQmF" +
            "eAIP5X4Jh3gCdq1XQpzaAhs+n7mi2gLTKQvPj3gCELWFP5R4Ai3PrCV02gJoLBrRntoC1Ea2uL14Aq7TeiuZdwLDD1jvjNsCH6jTUMd3AnhD8LikdwIxGC/j" +
            "a3cCVEiesLHbAl2t3kKk2wJZwA4sq9sCt86kHXLbAtzKSCGC2wIo2qMLgncCOBUU3oN3AtIfS9OY2wIJsSIyrncCZRhj1JV3Ag9IU6PBdwKaLQC9s9sCLrk2" +
            "Fmx3Arwsmbi72wJXmYwrfHcC6UPEnuB3AiIMStWo2wJrc6dMdNsCErFIDoF3AiQtmrO/dwLaIZu+z3cCSRS/y6XbAtVuNklydwKkE1bJpdsCcZ+GFmV3ApAW" +
            "hcGzdwLkN7Of9HcCbk6jhsB3ArIM18WK2wLjYiI9iXcCXz0ylP93AsZFuInndwJRTZ+Bz3cCVzlek//bApJKkUaUdwKUFim0otsCg2Q2Jj/bAuVsIxxOdwIw" +
            "D4G3fdsCvSTCVp13ApAs9pGydwKYL/WKwdsCURZQWLJ3Ak4oypGLdwKpOw55u3cCgznfdqzbAmMcdTurdwLwMhd7qdsCIAnxR+p3AtgoFIKAdwJ2UF1avXcC" +
            "2x7Zi0XbAuksWSCL3AJLmBVMydsCaxn4K7bbAhIHkjzB2wIrEcoxu3cCqUFWY5bcAgKebUHtdwJUFQGNQtsCWzF8C3vbAosX8R+Z2wKeEDYkr3cCei1LcIfc" +
            "AlqOSjfCdwKqKdNyhtwCXsvsLdbcAn6aSDDw3AK02HkmvNsCpQqSF4/cAtqxSSbM2wLuD/MRm9wCZKNEJt93Ar0cpXZsdwLPFYF9VtwC5djXG6ncAmibgx7X" +
            "dwJoQWJOo9wC6sCHGdh3Ajon1WaV2wKDASwRr3cCTx8GbY7cAlfSFw+gdwJ2J8VhmdwCjs0EDKV3AnYsf1uQdwLVEHR1a3cCOhnSa4h3AksPAnVsdwIlGHFk" +
            "kXcCYgktc27dAlMSrC2u3QLgFVw5p90C4WTfJZ53AncmvFGY3QIET/A2rt0CijiSQ3B3Ao0PdGJo3QLaE8Zpjd0CfT9qY293Ap0TQ1t4dwJQMw06yN0C2UGM" +
            "dm/dAkQy1Htp3QJXSN18gt0CCD8ylWfdAlAhX6F7dwJGGghHWXcC+C/EIo13Au0gMSY9dgLWupoCd3cCbisFE2t3Ah0gZxdmdwIeK9wIcncCrSzpAnN2AsLS" +
            "egB3dwKKIOQKkXcCph25DYx3ApUj6QKadwLtHOMHn3cCnA/hFHR3Av4VYQ6IdwK5CjQVeXcC2BoqBKd2Ahnc/wKedgKY49wArXYC1tHcCs53AgsNGAh+dgJC" +
            "1wsR2XYC2OPwDZ92Arngcg+7dgKF8wUJbHYCVOqtDnR1AvzigRVr3gIdvtQ2b94Cz8G/O53cAjl1WDCL3AKrXj4sh9wC3AHaM53cApgmeCmx3ALIEHwppdwC" +
            "ujO8JYLeAjXWaCSu3ALNecodh94CYdZrKKXeAt3WwRqF3gJ43JkWf9wC1UuDGnbeAg7nXRes3AIrRyYPfdwCzBkWEsbcAkoSJhLU3AK+BZsSytwCg2o0CGvc" +
            "AvZpJQRx3AI9WZ4CXNwCwzpZBIrdAqGLxwWd3AIOGCgFw90CKHuPGqLdAjCrYxNi3QIlscYTbt0Cq5q+JHndApmJ4Tin3QI9g8hJpt0CDnBXUZV1AnbUZiBW" +
            "dgKI3uQYl3YCSefvFp91AhS92zVRdQLy19sVeHYC8NsLHYh1Apeb5VpbdQJrbSqLb3UCdUgiq4F1AsGNFVSfdQI9Ntm2w3QC/wN3BZl1AhIM0+a0dQIMMxWy" +
            "w3QC2QPjDdB0AvMAJRPRdQIHSEWW13UChgUB5Md0AkYOkwi6dAKADowL1nQCpQtnDt11AjkkB7jPdAIaDKET0nQCHhsjCMl0AnYD+x/6dAJjCAoe/3QCmRUJ" +
            "E9J0Asgitgq+dAKMDCUh5HQCIRbUF/90Al8fuhHKdAIIKf8Jq3QC+hVeHux0AvIouQuldAKiKCMPr3QCbDJ/Bpd0AkMkeBXvdALMDTstynQCczMRCod0AsMm" +
            "UxjndAIiJCgb2XQC3DBZD650As41LQ+tdAKFMSkYvHQCtTeMFL90AnIrkiLCdALgRD0Mk3QCzkmoCG90AiI5HRqbdAK1QegRrnQCtkmVC5J0Ahox7ySmdAJo" +
            "OuYeq3QCUEluEpl0AipPLg2jdAL9WDIGeHQCwlPADp50AilIYBuidAJnXugGlHQCP1OwFJB0AsRbEQ6edAK6SR4hfXQCx1owFJ90AiVk7gqsdALgZSoPo3QC" +
            "p166Frt0AtlcHBqydALWbtYItnQC0GCSGL50Aq9z9Ae5dAIZdEwNu3QC0HgsC7h0AkV0GRLhdAKlf/gGtHQCE3lwDtN0AoyB6Qm7dAJshYgItXQCxX18EOl0" +
            "AvR34xbEdAL1eusT3nQCioz4BaZ0AgKDpA/pdAJlh50N4nQCX4HrFMZ0AryN2grQdALhg7cUwnQCXZEjDNZ0AoWXHwi2dAIQkIcRunQCupXnDr10AgeYRBOT" +
            "dAIoh8ckf3QCRq1OBY10AvmnaAuLdALIpdATf3QCwa3WFHZ0AoDC7gxqdAKuwxkQc3QCDtGLCHl0Ap7hOAaodAKK2GwQbHQC1uIiCrB0AkfuYAbKdAJFx4st" +
            "e3QCsOEmF3x0AmXcyBxjcwIXDzTvinMCngZs9rxzAsIPKOKYcwLuC+zkkHMC6RUp2o1zAokrWcSecwIZCHLlk3MCYh05z2hzAtYG0uOTcwI0D3jamnMCqSbQ" +
            "vatzAl0GbtuFcwIaC6jWjXMCJROAxW9zAt4Fr9B4cwI0Cn3LhnMC4gbjxnlzAukKhcF/cwLyHliqiXMCvgkHvXtzAsgJErd0cwJEBhu1fXMCxRLKpDNzArsW" +
            "+JVRcwJDCuybT3MCnhj+ilNzAuEH6I9qcwJyEK18dnMCMQnGg3NzAncJFn2EcwJ6BeN6mnMCMQq7cKZzAkoX11x/cwL9Bl9stHMCFh43Va5zApMXdFOccwIo" +
            "DHRdtHMCAglSXcRzArgLhFq2cwJbKsg7pxYDnUMKC8EWA78wUQnCFgNkNtoLyxYDtDgADsgWA7c/CBG4FgNLLosPpxYDvUShG8MWA7g1xhbkFgO+Mm4XzRYD" +
            "Xj1FHOIWAzYcdhBqFgNmKcsaoBYDk0HtJN0WA58d4BZzFgNzA4sMchYDKg2OEI8WA3EmZxulFgN7NXoh1xYDhBMgFHMXA+jxGQ1yFgMrQLMn7xYDWkSILNgW" +
            "A0kiCiGSFgPOCMIbkBYDDjDRK70WAxA/6zPwFwNh480aoxcDniIjDXoWAz4NGianFgMqIWsuiBYDtzRDN78WA0MRwy23FwMkxeAkjxYDsA4dLrIWAygGyirJ" +
            "FgMeLqY8thYDuR0NOboWAywBkS7GFgNACUgz2hYDcw6eNcIXA1tCKSNeFgPSERY5vBYD6guQONwXA2shyCN7FwPKFKMibRYDuRdFRLYXA0EytyyLFwMle+U1" +
            "dhcDzndGO3cXAzg2qD+uFwOOK0VErBcDwxUaRaMXA4xheE2TFwOhQvpLvRcDmk4mU7oYAzUNpq7aFwNXJuFVsxcDbAuxWNQXA6sU9VvIFwPpPfBjrhgDNiHa" +
            "oeAXA+gbPWG/FwNqAfte5xgD8ifXmdcXA40gS2y1GANdEr+S3BcDAA1Eb9gXA8shcnqpGANvOMqHrxcDuhWMfb8YAz0JZ4PCFwMpG9B/tBcDOQuNiLcYAzwz" +
            "T3WSGAPfDR5qkBcDES+9nJMXA+YGbJqdFwMsLqOinhgD0GvWWZoYA5c1r1WbGAN5H2tOpRcDbUBSurcXA70bi77MGAPiTJQ+zxcDRSdex94WAxkDmsrWGAPa" +
            "R3U34BgDQyFAN+YXA78pANDjFgN6ARfU5hgDCFHkL+UXAyEMntHdGANvHKEs/BgDcUBtK/gYA6mdzSqgFwM2D2XY4RYDvwm83tEYA7Mfdif/GAOWaZ8l0hgD" +
            "nUddI/cYA5YnFSD/FwNWDyvj5BgDzk7vHO4YAz470Bf7GAOXZCEX1hUDOO+UDpYYA84KXBX/GAPct78R0BgD6ocREccYA8FciRDVFQPq8ZMKnhgDhCz6DPIY" +
            "AyYZqAr0GANBqYsJ0RgDNYLWCMUZA/Qdt87BGQOedVprwxkD+oygQrx6AewNoARgGQN0NvRtthkD3hZ5jK58AZ0BEg6rGgMyPDeolBoDDGcmgn4aA9EkPbWT" +
            "fAFND3winxoDwSFJsY98AeQDsTSmGgO2BGvDmhoD+JRHOnJ8AQ8EFEWrGgNxHtWYchoDLnsDSX18AXERP0DHfAE+BD5LoRoDRBrLlX8aA3Rmm0yLfAFpC3Fa" +
            "qhoDDlboT4l8AVoIoF+YfAGgBEJjmxoDxGs6OX0aA3cChY2gGgNuD5F8iRoDPjS7WXYaA1skzWRyfAFiBlB+fBoDOxUGZ2J5ASInqyLCeQERHjcjrHMClAie" +
            "VsJzAt8GYU++cwKtExY5wHMCbR+0LM9zAkIWLSXEcwK6CAgxcHMCLBqsGbRzAvoIYidncwK8ErMapXMCahS0GKRzAu4S5wqCcgL45GYEvXMC5Ad6AoByAgPo" +
            "agWwcgLA7uAGjnIC8uvYC8JyAijoMQ2xcgKj82EKmnEC/PNwBIxyAjLdPBOmcgLC55sRrXECP/GcAchyAhDdORedcgK/6R4TuXICGuMIFsZyAv/fIxe5cQLh" +
            "7EUC13ICX+UaGNlxAprnsQ7QcQIA6AEK5XECvebhEbZxAu3mtwDhcQLI4xAO4XECU+LKFrtxApHjMQjbcQIc4j8D5nEC599KENVxAhrgxArtcQJw3roY1XEC" +
            "qdzYHqFxAlndEAz7cQLa3CwQ5XEC8dsUFc9xAprYth/DcQLo1/wiqnECU9ooArVxArLYTAvEcQIn1ygQ6HECd9ZNF+hxArXW3BP6cQLe1Wgcv3ECxdPKHrhx" +
            "AqfUVg62cQJp03YY9HECf9I3F+txAonQpxbIcQIp0LMa53ECB86TKpFxAuvNth/hcQILy0kwgHECw8oNKKdxAlTKuiqMcQInyh4k03EC2sh9G6dxAuHG5Sm8" +
            "cQKGxPIgmnECSMBdM5hxAju91TaUcQIovYovgXECrLlOP15xAn+3VTyTcQJhsOFIf3ECz7CAQX9xArys+Tx4cQLbqjlNm3ECPakUT59xAgulCU+IcQJMn6NT" +
            "lHECsp7cWKRxAvqc4lGocQKpm51cqHECB5zKV59xAmOZKWK4cQIWmO9YuXECL5eYYahxApOR+mLAcQKhkMRltXECi5DIWXlxAlGOo2bEcQJBi7RnyHECtIiz" +
            "cpRxAg+GGW/CcQJ8hah0nHECR4LcbpJxArCBQWaQcQIUf396oXECaXw9eJNxAuV4iXF9cQIEcw+IinECO3CsboVxAvlnT3hqcQK5W3+cdnECBVtnlU9xAv9V" +
            "F6KVcQJvVACfe3EChFEwqKxxAohS8pJScQLSUO2hcnECTFARpZpxAqhLk63GcQIgSk6uxXECdEd7o35xAkVDqrS9cQKcQRexiHEC9T7mu9lxAtE8YLqlcQJi" +
            "O/iwm3ECSDcKualxAms0xcWncQJANUO3knECyDL4vaZxAgMxMcCkcQJFL0PKkXECpC8tuZFxAssqy8qZcQKHKq/DeXEC7CnGxoVxAsUmcsyIcQJFJkbRjnEC" +
            "xiXe04VxAm0iOtiCcQJcIrXVinEC0R3E3YJxAkAce92HfAGkDQV+enwBqwmngmx6AfyUszTKGgPgFJxfY3oBQ5YCOfEaAxM1yUCDfAH4CAyLRXoBiIAwTbN6" +
            "AQGAllzQegFKcRFusHoBNkuci7N8Aa8SZZU7egFdaiZ0uHoBwTI9od98AeoljIhkegFuTZOOn3oBMyMHs9l6AeFh1IKxfAH2G7KWbXwBHBJeoCR6Ae07aaax" +
            "egHyTEeZpHoBulxpj5t6AW89daqNfAFcA+W0O3oBZEgIpZ16ASBPgKOWegH1SHyonHoBvAS93/98Ae4orJuiegFxKYfEq3wBYwQduzZ8AVTdpAjMegEgBALn" +
            "7XwBxeQTBfx6AV8Us9zDegFGBj/o03wBEihyqLx8ASXnowrzegHnABD4pnwB2+qsDPB8AT7ykQbVfAGc9kYDs3wBW+AwFrp8AfTcFBu8fAE84b0as3wBFN1n" +
            "Hr18AZgOp8pbfAGT9E8LxnwBMuZzF7x8AYAllbiSfAEMIn+8gHwB3RzDxpB7Ab0k+sm5ewGjHt/Mp3wBHQcU3JN7AcobVMudewEkFN3KrHsBlQ6tvrJ7Aewk" +
            "QaqdewESE5mwlHsBDAtYsaZ8AfQNeOKVfAGVMFnGnHsB/w37qaN7ASQj6ZOMfAEpBbfwr3wBhCFf2Y57AXwfM5CNewEtGrSJfXwBRBHJ66B7AX7kAhtlfAHb" +
            "Bs33qnsBhggjeJ97AffQkhB4ewHWGlhsgHgBTQAc8Kp7Af0X72B/ewHQB/llpXsBjgxGW5F4AdAJIu+dewGDFm5LiXgB6gnI5JF7Abgbjz6KewEoEk49jngB" +
            "BxHS6KR7AZAYiC2dewEpD7Ewl3sBkhr2JJh7AWwjYB5PewElC90po3sBfBXuGbB7AfkiEgxYewH0DOAWp3gB8hmSxEh7AfYSAgTAeAEYAYUal3gBbwBNEsN4" +
            "AeAAzgmueAG9Hy3PXXgBXwUVBrZ4ATcGcQa9eAHxBhILz3gBkgmrD6J4Af0nich4dgFlBjz2o3gBfwxYCMB4AWsphsBbeAHnKLa7ZngBnw7dDoJ4ASIsM82R" +
            "dgFfCxDyvXgBsy0nxZh4Af4tP75yeAEcE+0Fj3gBWS1trYt4AfQxvsWUdgFoE1jqqnYB3wlp66x4AaM11r2odgGrBZ/riHYB5QuE6rl4AeQzuKyEeAFHOV6/" +
            "i3gB7TaGrH94AQk5L7queAGyOTS0tXgBTh7YAJJ4ATE+y7O7dgFQDwbhmXgBbDy7nbB2AQcJdOGVeAFTQXu3l3gBS0D2rsp4AZo/FaaoeAGnRMCypXgBeEQ3" +
            "sax4AQ5Ep6vPdgGFFZnaY3YBCAeP3IB4AWZFWJWoeAHBSc+g53YBfxg01WJ4AcdKNabNeAEhTwmmy3gBcE4BnuV4ATtOZJnseAFXUaGW7ngBaVR5ouJ4AWZS" +
            "aI3DeAGhVGeY33YBWBDLzE54ARJUPZDmeAFBVzGQ6XgBulf7i+R2AQQWR8dWeAE3WraS2ngBmVtlmfR4AblZ54XKeAEvXnyQ3XgBumCjlP54Af5heJb6eAEG" +
            "ZA2U+XYB3BVxv2Z4AfljRpH+eAEoZCCM63YBeRCRvmp4AfdjjIHEeAHLZWRzkXgB0Wq4iPZ4AW9qsYDJeAFPbIp+xngBjm+Wh9h4AU5wXn/leAFFcp194ngB" +
            "l3KAec94AVtzZGyKdgFGFDytpHgBfnrwd794Acd5MXPNeAEjerJtsHgBqHzqcsN4ASR5zVt+eAG5gGZ0l3gBbIGcdpJ4AeCDxnCQeAHdgl9ovHgBlIT1aat2" +
            "AQgnF555eAHsgxtisHgB/obWcIx2AcMosJl1eAGUiYFiq3gBPYsnW7t4AeGMMGOOeAEqk8hZmXYB9SZrkIJ4AYqYxFOfdgEkGzyMlHgBcJv0Q9h4AV2hC1Oz" +
            "dgHbIomEeXgBWp6vNaB4AWKhkTvieAHdollDw3gBTaYfUKl4AcWqHjHleAGTrjpEyHgBwq+4PuN4AYCv3CrdeAF3t/Y323gBNrzsPJ54AYi7TTe1eAF7u5kl" +
            "yHgB8bjzE3h4Afm8vijkeAEjvzgp6XgB3b/fH714AQnCGy29eAGIyTQmn3gB281yFb14ASrTTCCWeAEY0uwUnXgBStHCDah4AUbVqyKfeAGE2XsdkHgB6djn" +
            "FHV4AbbdHReBeAEl5AYGXXgBqOivCGF3AZYY94tfdwGEEk2kX3YBMebeFm93Aa4NpGI0egEwvloWznkBQxkgC4F5AbEgLgOOeQE6EpkJj3kB7w9mC395AfwS" +
            "wwBxegHXkhBG93oBR4otTul5AQgJ6gRlegFw0WEbcXoBheAjEWN6AVKtADmMegEo6AUMdnoBoJ4+RZh6AUTWrBtsegGuinRW5HoBn5skToJ6AaaOgViregEZ" +
            "0XElbnoBZYPBYdt6AQue4E93egEec4h2u3oBJIXmaZJ6AYGH82pwegEMcLx9tXoBuHlLdrZ6AQRpKoqkegFAWS+ahXYBSQk5y3l2AcgHEMKMdgGTC/e+dXYB" +
            "4gftupd2AYoGzbqidgFQBj+xsnYB1wdOrrF2AewOoajKdgGyEeumxHYBmgWHpbl2AaUPn6HVdgHZEY+exXYBnw1tndp2AeQJ4Z3QdgHNBnmZvHYBmA+ll8l2" +
            "Aa8TmI6PdgENCEGGsXYBUAvIhKJ2AYUGyIOudgHiCMJ9o3YBIBH6d3R2AbASKHN+dgGoBRZ1uXYBgxbibYV2AdoHbWy0dgFKIcNkSnYBxhjoZXp2ASAGSmfL" +
            "dgGoD9lfznYBCwmYX9B2AdgjBlmCdgEiCB1b3XYBpRdjWJx2AYEGulrfdgEGEbFY4XYBCAsHWOt2AV0HO1jjdgFuG69TjXYB7RB9UOt2AfYc102kdgETCflQ" +
            "9XYB+gtYTf92AXIPOUntdgHuI7JFu3YBAhQwRsB2AfYFpkfidgHzC4tG93YB+SF9QcR2AdwkqUC3dgGwElhDwnYBaQosQu12ATUfoD7IdgH3CEpC63YBYA0L" +
            "QNt2AZUZQj25dgERIL47w3YBRg5POLB2AVcb+jW3dgEABnA5ynYBlxZjNqR2AaMuRzDqdgElFBcyknYBowxPM6N2AUIGXDS/dgGIHroskXECpxDg6YtxAjAN" +
            "2u2RcQJ3DAfsbXEC7wZZ8GtxAkkBWdyQcAJcGRcWonAC4z2GBq9wAvU2HQ+ScAKlQJYKqHACoDvuGcBwAklbUBPRcALKaVgGtnAC42OZDaZwAvFu7AeqcAIv" +
            "gmALsXACsHzWFNFwAvakHgzhcAKQp50P6XAC97i2EdBwAomvlRyzcAJQ07IL9HAC3dxmBuNwAgHSZRHMbgKA6ssD4m4Czu3eA9tuAuvbLQV6bgJn8jwF7m4C" +
            "+92xCJFuAvjlbAnubgLp58cK724CaOuZDONuAjLcPhLCbgJc450S+24CzNzcFN1uAnPV/hShbgJC0pQVrG4CPddDF6xuAoHbshnqbgKSxSEam24CO9wMHPpu" +
            "AmPZ3CDzbgKn1BIixm4CvclDI8duAqPHLCnIbgLFy6optm4CoM4JK7JuAmbACy+5bgIXxzkxuG4C3bimNa9uAu2+mzi6bgLeqtBE624CS7VaRY5uAo+cM0f1" +
            "bgJJrEBIxW4C/5zOTORuAjGUUE/1bgKCpElR024CJ6XeUsZuAn6bKlPUbgIlhaVUvW4CmKTJVbhuArCTilb5bgIhjmRa5G4CjJk5XLhuAgeJw2HIbgI2ezFi" +
            "wm4CJoBoY7duApCCZGSqbgJ0k6JksG4CKoxtZt9uArSKLmnabgJQgalqoW4CEHZLdaluAi9+6HWTbgIDfrl5mG4CC3TffJduAsVkyY9ibgICZKaTZaUD/RUP" +
            "ymelA0AmdsB/pQM0JEy+hqUDHzXitXClA49JgKatpQPUKi6xhKUD+VXvnrSlAwxGPaC5pQOJUDWaxXYBNuv6B4B2Ad3h1AeldgHY43wDtXYB4+oLAIl1AVke" +
            "VBHAdQEsBjY0fnUBzAbQOoF1AWIZZiuvdQGrCyZVhnUBIiORQK11AacQaFV2dQFAFzlPj3UBWBuUUq91AR0t/UyBdQG3D/VxfXUB4h1Toox1AX4MPbV8dQHd" +
            "CnbAc3UBiRMXuWV1AWggv7KPdQFkD8nEc3UBgxGC2WZ1AToXA9dTdQGOINXPgnQBtiOuAIt0AQQV0gNNdAFnEwYEUXQBpxZJCVZ0AdYITQlPdAGhE5Ahv3QB" +
            "iAeIInx0AYUKxCOXdAFnABYnhHQBSAGzKYx0AVQPaS7OcwE9CXzTmXQByAOPMsdzAVMOvc+fcwGeEjTQfXMBXyLS02R0AQsAczrYcwF7FUPJqHMBiQ3mxM5z" +
            "AVQePsOacwHeFdC+4nMBSC+zxZRzAb8VW7vjcwG+Gxu65XMBwiaCvZFzATsitLu2cwFEGka15XMBug82sMpzAck0yb2ncwG4IoKw5XMBNTVttqlzATAhV67j" +
            "cwFDMYKzmnMBZi/TsZxzARIkSanacwFwR0upoHMBbjgsoZNzAUYwgZvDcwG+TwOjhnMBk07XoYpzARRBxZaBcwH3XbGZcXMBDF8VkFdzAVNeXIpqcwGhaL+I" +
            "UHMBsUiWd+JzAURhVXa3cwHIZ6h4nnMBMFRscOpzAe569XuFcwFXUkhq93MBVn0weYxzASJlRm3RcwEWaWNu03MBAm/Qb7VzAc1sUm3RcwGSdmtwgXMB+GXi" +
            "aNdzATh9HWqOcwGCcZ5k6nMBNomLa69zAQ577GWtcwEYfg9isnMBNoyrYLdzAZ2RDVvApQPXDnTRVXMB7Jq7VMNzAXGNH0yocwGfnxNSunMBf5g3T7BzAR1B" +
            "HCV+cwEwm4hHlHMBSKcMTKRzAXCMskC4cwHRm5VBe6UDIxs1sphzAYVDfxx9cwF5ZhkpeHMBC2CQJIVzASNwdihEcwG4rpU/fqUDuiB7qItzAUdswiCQcwGy" +
            "csAiW3MBeVY0FsVzAU+nWjVlpQPWFKWnjnMBSWVlGZ+lA2sYIKOFcwGth4QkdHMBrG8FF7BzAZhhjxG7cwHXcScXrXMBSXfCGIVzAbiUJh9vcwH+YCoKunMB" +
            "43YMErBzASqTzxh/cwFMiw0VgXMBsmV8BrJzAUJ6Xg6wcwHud8oLunMBHXPPCaylA3QdVJBRcwFkb5gHn3MBuLnLIXFzAa/Syh5OcwGEzZocPHMBwcXVFoRz" +
            "AT+sKAy7pQNEEfaCSHMBHbppD59zASK5nwq6cwHStXwGzXMBvcq/DKelAwkdbnNLpQNfGFBuVXMBgOrzC4ulAzscsVenpQPLG+JNwKUDURWDOr6lA8kZyyWE" +
            "dgHHBlIwtXYBnxr2LJx2AagGqCqpdgE/IBMlaXYBlwUmJ6p2AUUSqB+CdgEKCpwghnYBRR7bG092AT8KcBSadgEgCQUToHYBXhk3DWF2ASINrQ6wdgEYEmIN" +
            "pXYBchKvCad2AfENOAq+dgHmHA0GZ3YBjxe3BnZ2AUkMOgjFdgF1Bu4Iu3YBMwYXB712AdEOQAPJdgEmB6cBx3UBC+7OCK52ARcGOgDEdAF99CwC1XQBmd/Y" +
            "Co50AabkEgyWdAEa678TwHQBktdvFJp0AZrhGhWcbgHnbI9XX3QBCdvGGoByAYoCNhq0bgEai2onhXIBOAxRGahuAX+LHCJ4bgHzWNlJlnQBm9YYKHJuAYJP" +
            "9E2TbgF9I5d4lm4BGy33boxuAfB8Sh54bgEcacsvpW4BXTuOXH9uAQNR3D69bgEVagQfh24BUnbsEYJyAeYcQCBvcgEcAUw1TW4Bygl9c49vAbiEV3qXdAFf" +
            "wN85X24BeULGMLRuAewijkPRcgFoF4c2SG4BLiNKN8FvAeWCGmV5bgEQPXQYuG8B/GunZ4JyAVUuoTBKbgF8EGMztm4BBwkTK7VuAW0abxjKcgElKrQ7Vm4B" +
            "NgBtJMByAX5cxyx9bwHp4pIQv28BfNy2EsJyAcxSBD1vcgGqjJ4amnQBBIAAelZyAWOxoBW5cgGopxYhwHIBPpFMMJ9yAfVba1J0cgGTp7snsnIB+6zCJ61y" +
            "Af5mMlSEcgFM1j0TvXIBxRfvhoNyASWc1Dh4cgGdCtKSqHIBfB5siJFyAfLX6xi1cgFQs8wvgXIB2MSeKoFyAZKxTDdscgE0eEJegnQBilYyqblyAU+5aTpl" +
            "cgGYqB5JdXEBfikiJGhyAUtBJ46zcgHiKV2cu3IBdiAQpqpyARNolH6EcgETFzqwoXIBV21CgopyAWlPU5iTcQH9jZMsXnIBEVdRmoJyAXxcvZ11cgEnTJyt" +
            "iHEBIkSXgnJxAbkcG59scgGnPUS7mHEBqSn/mGdxAa8SOK+McgGLBhXjUXIBeR6K2U6lA2IOKCSAQQEIMZgts0EBTxuuR7RBAU4rmy2EQQHFCNYwmqMDo9I0" +
            "ILBAAc0AV8qZowM92S4hqkABnAbEw5RAAcUEdM+gQAEgHP6EyEABKAjIx4tAAX4CMNucQAEUDUDBh0ABBBPerX6iA4KofjaiQAHbDPTIqUAB0wmS1X6jA4jM" +
            "jC6sQAHkGwaeX0AB4h4dnW2iA+Jfr4CbQAGEH3Kkm0ABuBS+yIFAAWIhnqmLQAFDEBnoc0ABQiphlJpAAZMjZraZQAGBFw/gaUABaSUsuHahA4AJryNmQAGU" +
            "POSIsaID6CTIo05AAXBCvZqZQAFJQaKimEABnD86qIVAAVRHpY7SQAGbPqG4gEAB2Eg6nZxAAaJKwayVQAGoUnacdEAB+U7uqJ5AAaNhwHTdQAHSVUqdlEAB" +
            "/mGJhK5AASJcfJ2sQAEeXyWXtUABCmTSkbxAAR53e1viQAEBcOp2rEAB9G5LhMdAAVpx04XGQAF4eopn0UABV3aQfs5AATJ1woPBQAFWfYZvtUABdH4pcsxA" +
            "AS6AIXfGQAH5jGhesEABJIxuacBAASCMemq+QAHQk0VUmUABc5mJSoxAAVucbFqpoQPmpxs1hKEDw8qRIIFAAVm0ZUB6QAGItUFDnUABD7tONWihA9rVoh92" +
            "QAFovUE4dkABhsW1MHegAxcAqCldQAEbydswnEAB29KYInBAAYfXaBtaQAER39MEfaAD0knzKDhAAeHmDQVTQAF64zoVkkIBsgivAJxCAQIFxg1s8gJC8c0L" +
            "qfICPdx2E47yAqHlfAmq8gLQ5/IFofICicy9IKnyApjdZA6t8gLD23AGpPIC6LqOIaHyAmrHdwyu8gIgrfkkqZ8DtVQqEpryAry9MgaonwPXZkoasvIC8qew" +
            "F3zyAiCZKyFx8gL5prYOm/ICUKbFCpPyAguAPCNcnwOEqgEKxfIC/3oLEmfyAnhTGAxF8gKlL/wgOvICdiEdCl/yAmgHmSNi8gISBUMfZvIC3w9rBmrzAmIC" +
            "fPZx8wIKGmnMW/MCHyYCyI/zAlEhetSQ8wIXL5S6fPMC2Ez6o4rzAlpXt5p38wI/WxiRfPMCG1RbpaTzAohZZpt98wLvWn2eo/MC2F+sl47zAtNmOYZm8wIx" +
            "ZNSNZfMCJWaSkIRAAYIAoYaOQAGLCFGCsEABXATmkqVAAb4G/JPBQAGhEPJ9sUAB8hHvhs9AAQQUEoLAQAHEGc93tUABfiXaYctAAQUnnl7IQAFGHrZ97kAB" +
            "CS9gV8tAAWcqeHfN8wIHJUqyp/MCzUOGnWzzAk5+6nFI8wLXjqxpivMCtKOPVJCDAzU935KVgwOaWa5rnYMDxkxTcJyDA0pqBFKVgwM3lMcloIIDogzYqtCC" +
            "A+tMJ2+IggNQDEel0YMD7YbsIZqCA/ENtpnMgwM9Rw1dcIIDBjb8aJaCAykWkoSyggOvI451moMDNIlLBoyDA7RmRiRhggNhOepPfoIDfgz6d4iDA1RDpzJF" +
            "ggN+BFJneIIDVkC3KXWCA1U0RDFvggOwB61TjYIDoSV3NXWDA21PfAGkggNFRTkNn4MDPkOOBbOCAwQoqRW7ggPuORcC2YIDNBCyIrWCA3QyUgDeggMCBbYm" +
            "toIDCAkhHq2CA6Mewge2gQNivuINuYEDD8v4COiBA4eweRavgQPGxUENzYEDJ9QcB+eBAyjdyALDgQOUwZ4StIEDarGgGrmBA9i7rxq7gQOC1VIO0YEDW929" +
            "CtCBAz2xqCCugQMv6qYHmYEDwNwmEriBA0+2GiaVgQM4xlQeroEDgKybK3aBA/rqcw2ogQPLu4QlnYADCgFPCG2BAy3fPBWngQM47EQRq4EDANFfH5uBA/Sw" +
            "uS9pgQMR6tATrIEDBdl9HY+BA8O5rzFYgAOIAckdj4ADqRRND7KAA1IMzxmYgAMTCcAgnYAD1xqiFK+AA7IpzwzMgAObAF42XYADZQ6qKLWAAyomKBS7gAMm" +
            "Gq0iyoAD5TZBDNqAA60qBhrNgAMIPVoN2oAD8zH7Gd6AAyInKiXigANpLaYh8oADLTrhGvWAA6c/9hftgAPLOA0i/oADMlZxCdCAAwkzPi28gAPtRE8h/4AD" +
            "KFptDcWAA3dRBBf3gAPsP6Yp0IADdjdcNMuAAyFYHRXrgAMCM1g6yIADNUZ5KsyAA1BnjgmsgAPPV+Ub/4ADHFBuJdiAAzNr0gqkgAMSX2YZ9YADr2JuGe+A" +
            "A+lPky7OgAOdYbEe3IADFHY5ELKAA+dimiS4gANfaxMdyoADZXIiGM6AAwR3LBbGgAMua5UkqIADYn1QE7iAA8lhYS/AgAMEYiw0roADv4FHFbKAA4WAzRmj" +
            "gAPRjnoOloADbYVcGZqAA06Z8gl8gAPQYBFFk4ADWZj5DpiAAwmYYRaMgANkpcwKj4ADyqC6EpWAA2moxQ6dgANLmgMfhoADFqZ2GoiAA0eWqCqJgAPznccj" +
            "moADerplCaeAA9qlCiOkgAP9r6samYADM6v2IKmAA/HJQgi1gAPStusivIAD9cpCEqmAA7bUuQytgAMnxpcczoADbcxDF7/zAjeOe2BE8wJWqrw+W/MCGLtL" +
            "NabzAuC5STqu8wK7xwAnt/MCtcMzM7HzAp/MwCXH8wKTyGswsPMCkNPgHc7zAqTkqwCg9AL44GIYnfQCDe9aEMz0Aq/hQBam8wIu8+0DzvQCwPFPDL30AoXj" +
            "4hKx9AI69QoIyvQCz9y7FJH0AmHrpwuj9AJf8JIIsfQCiOCdDo70Atrkkgl69AIe8PwBw/QCJtU4EXn0AtHukgG89AK+6kQDofQCPtSuDHH1AmwVawOr9QKt" +
            "DokKsfQCussiD4L0AnnkpwCY9AKp2nwFYvQCQcuAC4f0Ar/WygRo9QKRF/wLrfQCZcVKCp31AgUpxACb9QKGHfkMuPUCQxRbFrD0AinLzASA9QJOJ4AJu/UC" +
            "RywlBa71AnEYjR3C9ALMuRoJs/UCnTJ/Bq31ArkmiBPN9AIeulUFkfUCRDNZCbD1AtAmDhjK9QLDDmEwzfUC5iVJG8b1Ap4bqia/9QLSD3cz0fUCohLSNMr1" +
            "Aoo2ARGc9QJ7I+0mpvUCnhAKO9H1AiYkHiuQ9QKbFQ46t/UCFS7yIoX1An00fCFs9QJkF4w/ofUCoxqhPJD1AqEQTUq19QL2Gr9AhvUCQiARP2b1AvQYuUaJ" +
            "9QKSGaZUffUC0C2tRUj1Au0nqFJ59QK2TwQrgPUClkflOG31AqQQ63iS9QJqDgaCqvUCZDaaW471Ap4TNYSq9QKJLUlui/UCLSAlfIr1ApEzx2iH9QKQGNyE" +
            "m/UCLiIjfn31Asgpvnls9QIyNdlvaPUCyRZfmJH1AgAmhY1R9QLtDy6mi/UCpw3iu3X1AuonWqWh9QLhEya6jPUCQhpwtJ31Ar8+/o939QJeOnWXhvUCXCfS" +
            "rcD1ArQW87+o9QKlEVbFpPUCPCZPscb1AmMqsbLS9QIiP7ihpPUC8CtXudD1Aq8P1tXd9QKjNyCuwvUCsxXb0dP1AiMmwcHH9QKkHRDMxfUCuClYwcL1AsYp" +
            "58S2gAPI0s4SsYADD9frFL6AAxLUYxjPgAPn2XgXz4ADmOMFFcSAA4ndTx3UgANU1r4lqH8DshHP4Z5/A6ocedanfwNaGWjVoX8DsRMn1ZJ/Aywbm82EfwMl" +
            "GTzLfH8DgyuAtXl/AzQX58h2fwM4ICW7WX8DVQgqz2J/A50Occh5fwMIMp6bMH8DMgo/w4J/A/AJC7+MfwMDCeS4nX8Dzgi1sax/A+0I0KyyfwMTE/ehmn8D" +
            "cBZUnp5/Az8h3Y+rfwPQFY6RxX8DySeSfIt/A9BHUlxGfwPCD0mTtn8DZBihiNh/A8IeoIDLfwOVHOB+038D6jVJY5N/AyUJuI+efwM0Gnh9138DwQ1Eh65/" +
            "A34ZEnjPfwMYEVZ/wH8DvR6lZ5l/A68PrnaxfwPEO0JHbn8Dzx14Y49/AwQv91CVfwMIKVRWkX8DPDd6R3N/A48k/1aEfwMJEkppqn8DCR6sWn1/AzYYSmCP" +
            "fwPeFFVgmH8D5jO1OlJ/A1kh20p/fwNSIFpIg38DfROuU5V/A+0KtFe7fwNYFLlMl38DrwkjVcV/A9oWFEOjfwMAD7ZHv38DzwqGSNZ/A5oU7zy+fwOZF/43" +
            "yX8DdiSoKq9/A8YjpCW+fwNVGv0u5H8D5Qg2QOR/A3cR1TbYfwORHfEn6n8DpwiWO+R/A4oTSTDnfwPSGV8o+H8D+hd7Jv9/A2wT+CrzfwM4KI4Vq38DZi7L" +
            "Dp1/A+IeXxzvfwORM9cFr38DeS+GCax/A0QOfCrkfwNiKB0Qsn8DFhcvIP9/A0IbZBr/fwM5JKYOx38Dihj4GP9/A9cSAB37fgMA0RkByX8DGyCgC9R+A8TV" +
            "BwDBfwN/C6IezX8DXxK6FO9/A4IY4AzofwOtEJkU5n4DnNeEAcF+AzbHaAmkfwN+DMARxX4DDd9VAa9+A6PgvACxfgMw0CYIr38DLxfeBc9/A8oXIgLBfgOY" +
            "3dcDrn8D/xMPBct+A5bYqwa6fwO1DvsFwX4D7+qYALR+A67djgarfwMGCBcLoH4DPeFaB5x+AwDmTgWPfgNm1JkNe38DJwnDAal+A83zWgGyfgO56wMFjn4D" +
            "/+9JBJx+Azbo+gmNfgPM+PUCs34Dfu9nB4x+A2b0WwahfgNz+YsEt34DwOxeC5F+A3jl0BRxfgPw6wMSq30DgwY9C7B9A94OCQbDfQOzARAVnH4DMth9Hn59" +
            "A9wH1xDMfQN0C/QO1n0DDQIDGXh9A3AUDwfBfQN7EYwKzH0Dzgh/E7R9A+4PvhDVfQNwFfQL330DShlsCMh9A10W+g3kfQOyEkkSwH0DbR7sCdZ9AwkcrQzj" +
            "fQMEGLoSsH0D8B5CDtR9AxclvwjHfQOII44M0n0D7yLHD7F9A/go8gnGfQPIKxESd30DoSkvGYF9A4sxXRRtfQOpR8cVUPUCVRVv2971AkkTLuDl9QLqFL7f" +
            "3/UCHxAH5+j1Av8crtu89QKzQfe4iPUC/h+z3Kz1ArAtytF99gKp5WEPxPYCLcXTJJb2Aue3WS509gJMr6UiqvYCQo1JQnv2AqedCjCA9gKKrEAatfYCrKCn" +
            "Hbr2ArKY1R6/9gIsiS8tqfYCaJAcHL/2Ai+HRyPK9gLEhYgXu/YCAHzPHs72Al5nai3X9gIwdTYczPYCzmSoKOH2ArZSsy/i9gL2X70e1/YCum09Dtv2AilY" +
            "gyLe9gKeX3wW1/YCdT+0MOP2AmhINSbg9gKkN8U12fYCZ1R2Eur2AqQ9yyba9gLvRKcP/PYC7B4xNMv2AsEXSzq+9gLaMJUV7PYCFg7vN7X2AiUmthLw9gKa" +
            "BK8ql/YCMhZTEeL2AsQOJQ/V9wJf6W4Wx/cCpszzKnT3AvHYhx+h9wInsPo3S/cCgNGZHZj3ApjbTBWO9wI83yYRgPcCas+hHJX3AuPCER2X9wKwl644mPcC" +
            "XaOHK7n3AjW/8RSs9wIdh1g5ovcCkrBtGbX3AjWfqCaj9wLHg+k5m/cCZrGUFsD3AoStTxbA9wIDpRocrfcCY3d1Pnz3AkaZayGS9wIhprMUr/cCupPuFnn3" +
            "Akd72CV99wJ3i24VZvcC8IuYD2r3AhlcRDOa9wLGhmIQfPcCm2hbJq33AstqYyGp9wJUfU0SoPcCHFbFK8j3AnVpNBu89wJ0dPEQ0/cC41xtIr33Ah5qeRfP" +
            "9wJuZ08Y0fcCw1RUI733AhpEpy+09wLRZ0YT4fcC+1zwGtT3AnRaWhvT9wKlTfwktfcCrWmODdD3AuRi7hHW9wKURuMmqvcCW1byGdH3AnxexhHGfQOuIlsH" +
            "vvcC8FNaGMf3AqtDsiKz9wJsQA8gs30DBDGxBp/3Ajo4SiKx9wLVSGwTin0D4jKdC5Z9A6M3sQmSfQOfP+UEfH0DTkJQCH19A/tFoQWBfQPtS+kEhH0Dskrg" +
            "CWZ9A5VJkQ5efQMZUkgHgH0DdVb0C399A2Rc+AeNfQOBZ44Fpg==";
        const uint Hash16 = 0x9480189eu;
        const string Roots16 =
            "NgTMhQdgqTYE8pFwZY82BIqX/Fd1NgS+oUZBpzYESbZZOno2BM62JkB/NgR9wC8oeQ0Ep0/XEpQ2BOrT9CB9DQQWVCAamg0Ex24VJ6UNBFKFOTKFDQTLYxhQ" +
            "tg0E4YtNO3oNBJi79SCFDQTkYk5d0jYEb6YxLpk2BF65JSmhSASsEYzkgEgEoxQu23lIBGUaHsBjSASWGMS3akgEXRaWtWhIBPAIW7eGSARUI7OlWkgEKAk4" +
            "sZRIBGoVgZ6oSATOGkuZuUgEkx5vkKBIBJwVwJPJSATiCK2Yq0gENg5DlqJIBKAQEJWsSAQ2BtaWr0gEig95jrFIBHgifIKSSATpD0eIvEgEFQbFi6NIBLgL" +
            "NomhSARxHOeAvUgEExUXg+NIBGoSVn7aSATxKzpyj0gEwxfjd9lIBMIPjXfGSARrEpNy10gE8BjqarxIBMAOum66SATMF7hovEgEeR0/Y69IBPsVSmS5SASZ" +
            "IbNYuUgE1StpU3tIBOUV+FulSAQvDsxbqUgEqRV5V5xIBBkSUFajSAQzFUtKiUgE4g+ASJZIBA8dlkGiSAQ5HvY+oUgEqCNtN3JIBFgT0zGbSARfF2AjyUgE" +
            "cBxdH69IBEkbDxrASARBH6EXlEgEBxoBCttHBPvkbwDTSQT62KkHXEsE+95GIGtLBDLP4yidSwSE2tsRdUsEJsfSHnlLBEjQTQ+dSwQJt1EfhUsEprqsFp9L" +
            "BA6lGiicSwRss3wUsUsEw6AAHpNLBAmmyBesSwSdsKQMsUsEU559G59LBC2dWBipSwRvnlcRp0sECZUnGqBLBNKf9Q2gSwRfk0ASlksEoYcrGZJLBMV/yhuK" +
            "SwSZdeQieUsEy4gHDX1LBOh8ZhZ4SwSTbtogeksE31jzMGRLBJBnOB91SwSRYFwebUsEUllnG15LBPtCNyqMSwR/LCg8oksECDrmJ5NLBPkrODWjSwQcVdwL" +
            "l0sENzBPJpRLBMpAyRSGSwQTLZ0ih0gEPAclb3BLBIg5VhWUSwT7LfkfgUsEkzk0DL5LBHgHHTvVSASVCn5ijEsEACEFIJJMBCC/v0DRSwQNL7YKxksEOSUg" +
            "E8tLBIAQGyegSwTZJDUP0UsEchlgFNRLBFgInBzBSwR9GWoKzEsEBxbiCsxLBO4JexTVTATMsxgxwUsETwNwFtBIBHYFqUSKTATjuH4rt0gEmQpEPKlIBFYO" +
            "FjedTASr0SsbjkwEsbeGJI5IBD4HaTS5SATbDOcvq0gEdRA7LaNMBAPT4BSUTAQZ3GIQo0gEcghPLcJMBEbgUQmLTATa1e4MiEwEH+5+AbBIBJ8L/SK/SASB" +
            "BYIi1UwEDN04BnhMBGDNmgx3SAQfFPsZ4UwEm97GAXBIBIcImBjPTAQ+zbIGY00EeRdkDo1NBEEbCQ59SAQ/EbgJ/0gE4RbqAfpIBDAH/gPBTAREsIAGY0cE" +
            "qPE3Af1HBPnmmQPZRwRn7dMC/0cEBPb1A91HBK7s1gfjRwQX72sH8k0EdRw/PpZHBEbvFQzNTQQjLYI2gU0EAhvVR5xNBNBgYRGiTQRjNig0ckwEr3YJBr9N" +
            "BKAhO0mjRgSb2qkgkE0ESRLAWZZGBGDjZA6jTQQIGO5Zn0YESNU4I6lNBGA+bUSARgQ3z1knm00E+haqZqFGBCvQPySPTQTPLU1Wqk0EiivQW6tGBHTIgi6V" +
            "TQTMIzBjp00EvV+xM4JGBOnH+yuHTQSZEjp5q00EPSC6cZpGBJfK+CCVTQTgXNBFVU0EDXY0NIBNBLQRyIe0RgSfsHRDlk0EI6GtHGVGBIGpRU2STQRJsIQR" +
            "c0YE7KO/UZ9NBOWn1iBqTQR6H1uQe0YEgqFUUrRNBPG7OxNxTQQNySoMWE0E7rL0HntGBJ2PbmupTQQEJHKVZE0EjJY3PmxNBBocSqJ+RgSbmxhQhk0Ec69+" +
            "L4BNBOKPxEqCTQQcwgcjkkYEpKD8QoJGBGyRJl2tTQQevT8pmE0EDXEZaDpGBP9/s3myRgRAiChr3k0EIJstR4JGBPuTlFWKTQQpg39cfU0E0cHVLqdGBAeE" +
            "CG3NRgQffOl6000Egq07RpZGBOp10X/hTQQooo5QoE0EB41YY6lGBCVsEo3ATQT9ZyOIVEYEGW0AiN5GBN5zUHmoRgQudRt2rUYEy2a9jMhGBMpfF5jLRgQX" +
            "cph3tEYEiGfSibJNBKglD8huRgQyeBxqf0YEh3V/Z6pGBNBXg5ukRgTKSvyvmUYEzFMgoKBGBLla8pKiRgStVXqbk0YEfUBQuo9GBPVClrSVRgR8Se+mhUYE" +
            "2zjVwYdGBHg1Qr1oRgR3JWvTaEYECza3tWJGBBAh+dRZRgTCEIHqb0YEWxEk6WpmBM8LVCWoZgS0DZkbmmYEewoCVpVmBLgRLR2mZgQGET1Nk2YEXhrXA41G" +
            "BEcJkOd4ZgR1ComYdmUE3eEiGYBmBOgb5BOpZgRpHccYomYE8RjmQZZFBBYGcgiPZgRQFUpuVEUEnQFCDZNGBEsA6+9zZgRoEu6PcGYELQ7PsndmBHwKsdfB" +
            "ZgReHiFGnWYEqyY/B7JmBD0YEJRwZgS4JP8zp2YEKBOcxKBmBLIbDI9sRQQCB8AUU2QEWgNuMLdmBHkZmrN8ZgSHFkXNt0UELBcPBqtmBIcY68CjZgTVHA6g" +
            "XUUE0hRnDLZmBE8fUMioRQTrFCIRemYEhi6UbXFFBAQXlxN9RQTwGpMQh0UEJRHiGmJmBJAqNKmWRQQsKmwFw2YEODSNaXZFBPsm/gjWRQRoJnQKzUUEnhpl" +
            "F4pmBGIuiqmfZgT5NMZ9W2YECi2fvY5FBNsxAQXBRQSgJiYRlUUE7y4SDK9mBN41CbGQZgTEPAd6bGYEiz6MgYhFBFonnxeNRQTKOkUEt2YEIzoYqpVFBD4y" +
            "CQ2gRQTYOugFxWYEl0Mcd4hmBMZIi02dZgRXSQtgfmYEKUfwfa9mBH5F3pKxRQTIPvAKm2YEmE+wTZVmBMZViTPERQRzRUAKkmYEJlFNcMRmBKxWikeaZgTk" +
            "UPt7zGYEskw7nqlmBCRcuTayRQTBQ/kRlUUEmkt6CoRmBINWJXDWRQT/SasNhUUEs1Q2BJ5mBKxZTX/IZgTYYcM/omYEqWczFdVmBNReWF3ZZgQEXf9r3WYE" +
            "x1uDi89FBIRQiQ+JRQRWVx0Ld2YE1l97hNVmBNdj/WjdZgTiaJtBu2YE0m5BHLBmBJJsmTOlRQQ0YAcGiGYE0WRjd9ZmBHBvWTGmRQR4VYMTYmYEE2q+cdxl" +
            "BGWGaTm5ZgQSb6tV32YEE3DvX9dmBKJuY2/kZgSTencRkmYEZnUAQtlmBFx3GDPARQSWbAUHg0UEwWq1ColmBAl4fVXPZgTbdgxq8kUEOWn0EWBmBOV6EGTv" +
            "RQQlb38PhkUEd3g5BplmBH+FayCoZgQggEdc6GYEY4RBR7tmBAmAyG3/RQR8dykMrUUEdX8dBqpmBMSFH1zzZgRKjZhJzmYENZPDHJNFBBqDIQvNRQTEiYAF" +
            "xWYECY5EXOxFBAGBiw+WRQRwiOEK20UEt43CCOhFBB+SdAXbZQSPX9RPT2UEf1opMWpFBBeKCRSQZgRInupCyGUE5FVWGG1FBGaQ9hSpRQSrl/sNxkUEYp1h" +
            "Cf9mBDOmVEKtRQRAlmATs0UEzZ/QCvFFBOeoLAX7RQQJpEsK9WYEXbHWH6hFBIKiWA3ORQR9qbsG/2YE/rG+LqRlBL1GPZJ/ZgQgsqc7j2YEDrdTGahlBOdC" +
            "r66GRQQJsBgI+UUEHa/LCelFBMq3MgTrZgQzwLMlkmUEhzrRTW9mBPHC8BWmRQQevY8E52YEn8bsHpZFBMCs/xieZgTLyF4Zm0UEZsOnBdllBB0ydkadZQSK" +
            "MOuthkUEY8dKBdBFBEq7MxSzZQScKqQLuWUEeyprGb9FBHnPNgTCRQQmyRQLo2UEzydMNsZlBLIn2EjGRQTSyKkNrGYEYdmYE8BlBBwkEQ+2ZQQWJKLPf0UE" +
            "t8rMEaNFBLHSRgqWZgRi4F0AvWUEMx/cUshlBCMeAITBRQScyYIVekUEs84NEaFFBETTAxCgRQQ61AMVZWUEsRHuPMVlBOQQbRzeRQT94IMPkkUEme1oBZpF" +
            "BBPw8AOkZQTvCpA52mUENQo6G+hFBBzomQ+MRQRX87EEokUEAPnjBapFBGbzqAu2ZwRZp+tK12cEmVgYe7IrAfUM7wCQZwRiZQE1s2cEuDS7W7gsAc7doBnb" +
            "LAH92uId2ywBCeDqEZEsAQfnrgZ/LAFU4aQIjWcEdAdzTJ8sAfq7NT/eLAEbtgRC7CwB+sR1J58sAeW7lDWaaASldlFukCwBz9U4C6IsAQHMYxl5LAEMxbQh" +
            "fSwB/JPyZuwsAbq8HCeOLAGWmMVd1SwBpJk3W79oBIFhvmd3LAEAlhRXtiwBD5dqU6MsATmFXm6vLAFVcgeFziwBLovvW5EsAXeMDFiqLAE7b/CDq2gE2kzg" +
            "XGRoBOdjgEpdLAFPT6yr0CwBXngra8UsAYJfy4ubLAGuaEh52iwBelDJnrJpBPx354eDaQQdfBWCkGkEvXyifYFoBKsqFF1yaAQ8BL95fiwBjibA0ZEsAYMg" +
            "ydqmLAHrKTjLiiwBghJG54osAZAUOd+ILAH+JFXAsGkEg5oEZJEsAagb4MqcaQSTnmdbsC0BsPagAWxpBBmfh1ipaARnLNE6py0B3PPQA3gtASr4jgViaQQZ" +
            "qMJUnmkEEav2SZ1pBOy4Mj+vaQQFxnU0p2kEHMhmKphpBNTIlTCiaQRs0CIvy2kEIdFsK8YuAQIFo99sLgFXCHbffC4BcwYa2YJpBHrlqBKfaQT87DoNvy4B" +
            "jAaS0pVpBGDw+Qi3aQTl8BgBdS4B/wwl2FouAdQIBNSVagSmERIEaGoEfQxIA2lqBO4D7ACnLgHYB1DHsWoElQtSBmwuAZEFzcK4agTvBdMFpmoECgcOCKNq" +
            "BNcIBgmWLgHDFkzPV2oEtgrRCXkuAeQRIslnLgHsDkjEZS4BIRfwyFlqBKEH5g2YLgFgD4u/cWoEPAymD2cuAQUH6LbEagSZGL8UWC4BjASHsspqBMMDuA9u" +
            "agTQCGkRli4BuQR7rssuAdAKC7SMLgETCOGrrGoEOQlPFpkuAWIOla+ILgGMDDCtgy4B/gW0pr5qBPkGdhuLagSSDgcefS4BOQkhoopqBCES5R94LgH/Dyyj" +
            "ji4BcAtunn4uAYwMBJ+DLgGDB3KYh2oEIQsLJMEuAZcFmpKRagTXCNYksmoEbBJoKJFqBDMFKCSVagSQDT4nwC4BoQ+DlntqBCUDpSWjagTwEgMsmmoEogg0" +
            "LcRqBMAHUy7DagQyBk4vyWoETgsUMeBqBJYI0jDMagSsGZE2xWoEDRIfNK8uAZgKpIFoagTcDYkz52oEkgPwMN1qBPsQojXDagScC+8042oEuRtkOrxqBM4D" +
            "ijLkLgGeA9d0cmoEeggTNtcuAQEKmnhpagSWBcI16moEYQq6ONkuAU4P6HY4agR+Ee09v2oEswU2PfxqBEADjDzzLgHcCUhrd2oEkQhfP+FqBO0KrUDOagSV" +
            "D0pCzWoEBgU/Qf1qBEYKU0TLagRaEgRHpWoEjQXLRPkuAYsONGJAagSnEVVLo2oEIApGTMFqBL8Sd1COLgG3A15LxC4BogcxTsRqBDAHTE7gLgGxBh9Nyi4B" +
            "HBIuUXUuAWEI70bILgHgA8Y/5WoEYgdXWMBqBFsaiV9jagR4BLFYni4B6AehONZqBJ0I1Fy7LgEQBjMz7WoE4QXXXpxqBJUHm1+vLgGnBcMv72oEJxevZYku" +
            "AYEKsDKuLgHqCs8srC4BygTRJusuAZwRpDGyagQTBIFnkWoEBAZMaJdqBIUUXm2VLgH1BDQe1i4Buw4KJ7ouAeQMOCGzagRkFf1yoS4BPwceGKhqBF8LhXDT" +
            "agQ2CqlxzC4BxwvDGKpqBGwL5XLXagT9Dgt1x2oEuRK/eJsuAZsWpRycagRkDdl34S4B4QhfDJMuAR4FawibLgHKBUAFjy4BJxkcF79qBFsFY3vZagQeEaqA" +
            "wC4BmQheAY5qBNkOn4DgLwG/99UDiy8BwfaXA4hqBL8Ecn/pagS7BOaA7S8B5/OjB4pqBEsMToXVLwFi7cEBVS8BUupwAH1qBBwEA4buLwHc7SsMmS8BxeqF" +
            "B1xqBPUPvorFagQgBdaH8y8BK+lQEKAvAfzoPBSmLwG26KMWpmoEfATGjOZqBDYDgYzVagRFB+KQ4S8BDdr/CY1EBO8KdRfFLwGT3oMduGoEuwNulLtqBFUF" +
            "bpXLagT3Bw6YyC8BodYYGokvAX3XUh50agQBBU6ZsS8B9Ne4I6hEBK0N0BzjLwEn1FAigi8Bu84nIIpEBAYUQB/zagRqBNufhS8BVs/1La4vARXNmSmjagTc" +
            "Bheily8BFMsKKKZEBFoj1xb4LwEKzOEyui8BCcmcL65qBBcJl6aVRAQgJxYX+i8BXsfZLK4vAZ7GwC+3RAQJG68k5moECQeBqnZqBOULMqyCagSgDm2tW0QE" +
            "zQLSObNqBLwDCa5cagR/BkivZS8Bir4CPr1qBG0LJ7STRAQIIYMrsi8B97O1OPNqBGEJwbaGagRbA3C2bEQE/iNVLp1qBGoM37mfagRYBbq3aWoEcA+mu4Zq" +
            "BBwGALlsLwEntLtLry8Bja5eQ95qBOcTI79nRARFAC1OqkQEnEzfFKgvAW6q5UXuLwHlrHFLki8Bral3SONqBC0Ma8CsRAQEPiAjhUQEyA2KSZhqBD8YfsaH" +
            "agRNFMzFcC8B1qMUUckvAQCjNVHPagSrBCnFoS8BnqAxWJVEBKMNAlNuagSbBJ3IrkQEtCpNP3dqBLMMqs6yagTZCH7NqWoEYQrgz6dqBIIOu9KzRASJVF0o" +
            "bWoEewMC0q1qBO0E6NK/agTyCw3WoC8BBZLyZoRqBM4E89W7agT5Cd7YqS8BV420bnBEBFNNlDhvRAT/ckMfj2oE5wcY37dqBEYFwt6nagRkA7reimoEIQuy" +
            "4ZFqBFcJfuKnRAQvgrgYn2oEAg1Z5HZqBJQF0OKaRAS3YekyhWoEWQY846JqBAoOP+hlRAQHWQM9a2oEPAbK5pBEBJs6UFljRAQ3C65+aUQEYHFAMZBqBNgJ" +
            "1u2QagRJCenwimoE3APL71JEBAeOeCG2RAQjZXpBcmoEbAnx84ZrBLHx7QtuagTvBXvzWkQETDqIZYtEBL5u0D54RATOiL8sj2sEDfWHCIlEBHaONCmVawSf" +
            "9twHe2sEBehxCmREBBo+cGeLagTUA4z5UEQEEVDlW5FrBE/wcAaWRAQsjlMweWsEhviKA1xrBMr3rwJhawTz50oEf2sEnPdfAG1EBMSqMCRoawRj7FoBu2sE" +
            "lu+LALJEBG+X1jNlawRE5moAoGwETRSRB89EBLDCNRhjbAQBFW0S2kQEOcfVGFZsBMYLciGrbAQpFwIf32wEZBapKOZEBNqY9ERMbASHE+4t30QEW9gYF0ts" +
            "BNIJiUbcbAR8DJRE1WwE1wWcV8pEBL29NDRXbAQsFlNJ2GwEMwy+U+FEBDtdCYJXbAQIDsdd2kQE/d6KIHFsBHcTfF6/bAQyBsJrx0MEIAr/I31sBEEIjn/J" +
            "QwTHK9ogm0MEID9OKZtDBOtQBxy6bARFB0memGwEMQ0Om8RDBBpOGCucawSx4OMGmGwEMx5uEpxsBOgbDlWwbATpHBVgoGwESR9DgoNsBKUcnIWQbATKEXaf" +
            "r2wEFhdBmoRsBLsFXbKAQwS8eKgazUME5kGYUX1sBE4Fx8B8QwQRX5xHhkMEMJK5HcNDBIOvixbKQwS7kX5BmEMEVsYRGLZDBBjBZx6mQwQZeXlqj2wE3AVJ" +
            "645DBPvXLhmkbAQWB+rvk0MEltHaJYtCBLyBkXyoQgRKHujfiEIE3yk304FtBCv1sQStQgSgsztFvUIE1ycg0HltBAPvbgS6QgRpSXSmaEIE7n/Ib55CBD0z" +
            "p7h+QgS2ntNKlEIEIm59em5CBDCiakOLQgQ1LdS3jEIEzk+9lEpCBGZ7hGeGQgTnTuOSTUIE+XMbbIJCBM8hw72qQgTZQbidYkIEuKQIOI1CBORy2GeJQgR6" +
            "G8O52EIEuZ5kNKBCBLQ2CZyWQgTrF0S46EIEPSrzo7pCBE0+WI6eQgThaVtisUIEB31mTaNCBDdc3GvDQgQ4Q9aEsEIExxeort9CBL4/LoWzQgQulUku40IE" +
            "UY2kNNpCBPqUmyvvQgQlNTeLrEIEWCkHlqdCBK2J8DTfQgRSHmmfrUIEw0nkc8NCBAgmqJahQgSkUsFltEIEmUvaXm9CBNJcWk1qQgS3m/sKwUIEYSQmgnJC" +
            "BGkv3nZ3QgS1hn0fv0IE536XJrJCBAWbSQeqQgQYP4xiW0IE7HrIJZxCBOiHThedQgTQLndvcEIE23IpK4lCBEdzwCeGQgRFKB9ugEIECnfwHoNCBAIiOW+V" +
            "QgTuIrZpl0IEWRVgdbZCBNA3AVJrQgRFYIApjUIEvCWaY5BCBC9REjWMQgRjI4RgkkIElzBvUHtBBE91eQjOQgTSFkFmnkIEritcUXxCBN5KzDGcQgTaOKVC" +
            "g0IEHV6VGpdCBAB02wOVQgSCFhBhhkIEkDq7O4ZCBHlRKSOTQgQ9Oh0ycEIEaheXVE5CBBojX0BEQgR5JU86RUIEFh2pQj5BBOWbcwlmQQQAxjoAdEEEs6+c" +
            "F7NBBBS2ghamQQR9r2kby0EEG6KuJLRBBBWfKCirQQTavPIaokEE0L04HpdBBKm6JCGOQQSPvDckd2wECB1bmItsBG4UB6KWbASkGvWlgmwE0hDyr7hsBJoS" +
            "XrOvbAQCE6bd02wE2iMm1r1sBGoTyObcbASHHaDgp2wEvA0W8bFtBMDzGgqlbQRx4K8Z0W0E5+Y7ENdtBCbatRnjbQR15TsL3G0EYNW2GtxtBA/e1hDgbQSf" +
            "5zAG120E7uVNBtptBMnbRBDfbQTN1sYT6W0EJNzeDOttBKTNPxnjbQS422cH4m0EhNN8De1tBCDFvxe7bQSwz4QM620EXtevBLNtBFHMcAzibQTwzlQJ0W0E" +
            "zMR2E65tBKjTeASnbQTiyDIO2G0ENcMrErJtBJy/XBC4bQSeuQoSom0EDbqZEKxtBAzAQwmEbQTctWsPom0Eh6ulEp1tBGWxcwtsbQSSo9cVlm0EgrCOB2Rt" +
            "BBSaNBO2bQQunSAOi20EFJd/DJ9tBKeaHgaYbQQJkekOp20EUpbXCK5tBEiJpBXIbQTrhaYVwW0Eho/cCrxtBOaSGQaabQR+iOAOtG0EcnxXGbdtBBSG/Qy/" +
            "bQT1eCgYpW0E9oglBottBOV8lxGhbQSvdG0Yk20EmoBODLltBK90AhSFbQT2dJ8RlG0EYniSCXltBJJx5g6WbQQebOMOhW0E4Gu4CUZtBJ9g0BJ+bQT4UlIc" +
            "V20EE1j3FINtBAJLqR9tbQRyUBIYgW0En1v8CUdtBMxKshp8bQR3RuIYqm0EmU2qD39tBEhWCwZjbQS9RIwVwm0EI1KhBWxtBJM5oh2lbQQbQN4VzW0EHESb" +
            "D5ttBH07hxbWbQS5PVYTu20E0TQNHMhtBANHUwidbQSOP4kNs20ENzo3ErdtBFw7iQ68bQRRLjkb120EjDMIFcZtBCY71wixbQRjNl0MzG0EjzzNBIBtBNAs" +
            "SBO4bQRNNn0Ipm0EtSteD8ltBCIv5QvCbQTtGkgfoG0EyDPOBYJtBNkjSxOvbQQUFYUgkG0EbCz3CJFtBNkiKA+6bQTLLKcEem0EfB9MEbZCBL8iMyNzbQTa" +
            "JPYJgm0EBRYkGIltBNYjJAVwbQRHFzwQpm0EzhDnFKNtBFMEhCCUbQTBHCcHZEIEQCNTF3xtBMgYdwhgQgTCGqYcjW4ENtmTIaRtBHcLFhKrbgT30+YilUIE" +
            "vjIxAXttBBUP7ghtQQRwz4YAf20ErwauEJ9tBFAJOQx2bgQ95ZYXwEIEhhoIE3ZBBNLOhgOKbgSk7NwSw24ERtrkGbVuBHnpJBHaQQRb0BQGhW0EGQaiBo1u" +
            "BKDyMwyebgS362QNwm4EavZ1BrRuBBPtEQfYbgR30bISsm4ED+FgCvRuBEzRyRCxbgR19wQAn24EaPOXAcVuBMDt0QPobgS824IK+24EEvLLAMtuBEnvmQDc" +
            "QQRuyCYZekEEBusqBHZuBHDJRQ53bgQH6BQA7W8EbQq8DqlvBLUMBhKobgQk2q4BtDMBhBm4OXIzAeUZrzx0MwEiHJ89gDMBjSH0OIgzAfMMIFJWMwGpC9Fa" +
            "bzMBmiWKQbAzAZsYVU94MwEQDBJgfjMBqAlLZZEzAU8M1WSNMwFTIEBSwTMB4RMTZoszAXkm01PkMwGHHkFcuzMBlA13bagzASwKbHGxMwE7FOxrnDMB+xY1" +
            "a5szAbgnMV7uMwE5EsR7wzMBCiINbcQzAfETPoPCMwF1Kj1t2TMBWRwefZwzAaIoR3HOMwHPDmOLyTMBshGRiMczAY4WJ4ezMwFXC2CUuTMBqQdamLkzAXoV" +
            "Vou1MwGBLRd3vjMBwQrMm6ozAQ0Oa5mpMwH8IHqIezMBtSI5h3szAZAn0IONMwHSFAeXoTMB/Spdg5ozAecT+ZyTMwGjBwCroTMBKy46hp4zAegVc5+HMwFS" +
            "CZWxhzMBWxVtpnUzAXEv34yaMwHnM8WJqjMBpB+6sHkzAd4o06l6MwERJ5O/rDMBlwzv244zAQoqGMCxMwEJFFrWbDMBfCBKypgzAQQJQuScMwHWGZLZdDMB" +
            "PiJp1p8zAWAITfCjNAGQ3kgToTQB/ePhBp80AevZVw2LNAF51gkPiDQB6MFoH1A0AVe/fR1UNAGc0OkJeTQBL7+UF180AfK+SQxONAFbv0gIbzQBnraBCV40" +
            "AYyM5A5uNAHig0sKhkEE28VYKZhBBLnFaSy6QQQxwvIvyzMB8jpWg5YzAYoyQqeyMwH6N5yu0zQBYc9hMK40AWzP+CmvNAHGv0oslDQB/6pcMHk0AV6Q/zl7" +
            "NAGynsIhPjQBeJH5HEE0AdqI3hBpNAG3hdEPejQBE22OJ6A0ASF0Pw+aNAHsbokQnTQBrGmfFZI0AURyrwqRNAGhVi8bfTQBWVmDEo00AaVQtQqANAFrOjQR" +
            "SzQBNjIuFkQ0AcclDh5cNAE2OYAHjTQBvzBMC3o0AUgCfiKWNAG0EwcRi28EfRIEFK5BBGDsPgx5bwS7FAAUs28EIxZKFbBBBG3OXyKKbwQ/GPsWrm8E5SZR" +
            "CpxvBPkYhhiqQQSdy5MljG8E4BLVHohBBAbysw2SQQTd3OAbr0AE+APPDZdBBInUViKfbwQuGiwem0EEu90QH7lBBNjiGRzDbwTEHNcimEAEdhBmDKNABKQK" +
            "dRbEQQQP2kckt0AEHwV6HcZBBIrYBia9bwRrHiIpmEAECxfMDqhABDYY0hG3QAS4E0MYym8EUjp4F5hvBDcLCkh2bwTtG8U3hUAEwSLXEbVABJcPIiXMQASk" +
            "HScXv28EygzBSXtABEUWuiG5bwTbHkg6nEAENAyqL/9ABJYclCG0QARyI/EdoG8EbxZHSpJvBJIbkkWWQATEPiAIeEAEoSxfGo9vBOgiy0G8bwQ2EIFWnm8E" +
            "ix9sSa1vBHUK616AQASGJ1cm0G8EuxRFWLNABOUp0CrXbwRKDxJho28E8xEzYLJABFZPYAh0bwQkCTFpe28EOhprWbtvBJATmmG5QASbUAELeW8EARg1YMJv" +
            "BLobkl29QATSUaYRX0AEKjsEKbFvBJQcamC8QARjShwbZm8EugxrcopABIta2gxybwS0EmBtrEAE9kNDJKRvBLUZC2q9QATpTcsehm8Epx71Z7BABBBJxiiY" +
            "bwToHD9sskAEr1vTF2BABC5n8Q1sbwRNEkN6h28EwQt7g29vBCAiXW6VQAQlcLQLfUAEcVVoKJBvBM0nO2t5bwRbOSpbbkAEel2+I5tvBFUbo3qSQAQvcTMR" +
            "a0AE/2yBFXVABPlkUyCjbwS4KXxxZ28ERhhxg29ABI5ushqgbwQQCjWTYG8EBx+/gX5ABH1xzx+ubwT7CjWZUUAEfYgrC4lABDqCjxGLbwS2Lm92VkAEOXyI" +
            "GK9ABNB+ARiwbwTyH6OHdEAEhoouDYZABA166h21bwTILJh7Xm8EljGOd1ZvBM43j3NjQARXlE4NiW8Emhj6lzpvBKIjdY18QAT/hjwesm8EZh1mllZABGKL" +
            "1hq3QATCgL4mwUAEU565Cn5ABOeUGhWwQAQrlKUYsUAESJsvEqJvBHcZ1qE/QARylecbpW8EjAiWtTpABEenwAp1bwTxNVCKgUAEzKWPDohvBEoeOKJgQARR" +
            "nP0ZnEAEz7KcCF5vBIscVKphQATjqIATjUAEKaREG4NvBOAsFKLJQARzvTUKVm8EAibuqqxABAmJZz/QQARCxRsIR28EUyVytqtABM7IEw1MbwRJFYLHmW8E" +
            "CyTvu6ZABPCy6yehbwQ1DUDUbW8EAx0Vx6pvBLERLtWNbwSFNquxu28ERhNI2pJvBPQsC8OrQASoyy4kc28EqCKl0KVvBPsJe+5vbwQ2GMThl3AElNqPJJc/" +
            "BHcgU9xzcATj2SQfl3AEVtNZJJU/BKMXQuFqPwRgCLnvZT8EGhAY501wBBHQsSGUPwQ5F+jbeXAEidNTHHtwBKPgDAlnPwTKB0Tfaz8E3BrfyZZwBBLG/xhO" +
            "PwRRFGLPkD8E5h/+wos/BMUVXcqYPwRmD4zPfT8Eggkn1WZwBIm07yGNPwTLFPDClXAEFaFxKMQ/BBsNaMV1cATNiR48uj8EMje7l5twBD6wnBF2PwQeKImj" +
            "xT8EbjYXlZ9wBE6QFS7ocAQ9ldcgqXAEbonCK/RwBGSXHBSvcAQjhoQhxHAE03nfLP1wBPB9iCTRcARkjVcUv3AEo5iCCH8/BOghBY6LPwTiHpOQdHAEe4Oq" +
            "G9NwBFqE9hPBcAR2inkJlnAE94P/DqA/BCs+yWWFcARgT78+sD8E2CPKen1wBP1c6inEcAT5VTEsu3AEQlFaMMFwBIxkcBzRcATwbzYQmHAEF2mzFrJwBEZy" +
            "4AuecAQfXnEdyXAE0FOlJME/BGUqz2NvPwSaMjFbhHAEbmq6Cac/BLcoc1yCcASoXFsOhz8EqA/QcYM/BOYfD16gPwRXB5x1kj8EmyV0VplwBLRJjBZpPwSt" +
            "EMNpnnAED0Q3G3k/BLcWSWG9cAQAJx8ssD8EBSobRdRwBCQ6NxhhcASmSY4Ifj8EATHdPc8/BPII42WWcARPRJYNez8ENTOaOsE/BJciMku8PwSVGV9TxXAE" +
            "ijLsHHA/BNIzPjbBPwSYKS5A43AE4TFBGWQ/BNEMCVyrPwQFIn9FxnAEfDaPEnE/BA4IJV+UPwQdGD1Lwj8EUxrASL4/BBYr+jb2PwSkDB9UrD8EsSadOe1w" +
            "BB4RUy7TcARINTsIZT8EYQ7PTrM/BBAokzT4PwQUH0w6wz8ExCO5MeZwBF4q5gdjPwSuH240x3AEJRg6GZNwBFMVtBibPwRqJHAr6T8EfBC5PZdwBJYFCiOt" +
            "PwSpK0we4HAEogFVIa8/BNUTtjOBcARUBrwbs3AEeQ09FKo/BFIkuSDbcQQ13kkgtj8EAyTBHtY/BEYO7DN7PwSXG/glmj8E0BPRK25xBGDK4CvjcAQ0DNUL" +
            "hXEEC9A1J8c/BOQQNipncQSv5z8Wu3EE396TGsdxBG/aVx3DPwR1EM0jX3EEremvEqQ0AYgVFQqeNAFLBhkZdzQBwxY9B5U1Af3bISCbNAECD20KqDUBLd65" +
            "HZA0AaUD3g6/NQHZ5NMWqTUBFcYUKeA1AZTTeSCyNQGn5CIUwzUBivIpC8M1ASHbvRmgNQER6icQ0TUBwN86FMQ1ASfK1CCwNQEk8fsHxzUBkOWKDtA1ATPN" +
            "lB2YNQEH7moIxjUB4N06Esc1AUbYqxWxNQGjxVchrDUBbOM1DL81ASu5qSW3NQFE6boGvTUBMNnlD7E1AXzDiRpqNQGt30YImDUB0dH2D5I1Abfp9ADQNQGn" +
            "v1caYjUBYd6nBo41AZ3ivgKoNQEEwPwXZTUBN9R/CnI1AR+z7R50NQGt3AQDjTYBXBuBBLU1AZ2r5B+MNQGQuHEWcjUBQdayAn01Ab/D0w1vNQGDv2wOeDUB" +
            "48+fAno2AXgojgWfNQEbn1EfuTUBG7DOEqc1AXOezR22NQHxyr4BijYB7RQlH6I1AcnDiwOGNQEKncgatTYByTV0BbY1Af2mLhLBNgE+JwYWwDYB/StXE8U1" +
            "ARK5XQKhNQGSnYETvzYBmCUiI8E2AXwSpzfSNgHiP+UMvDYByiCULb42Ae87sRSzNgHyGEc5zTYBDCioKq42AUIYzz3ONgEbUd0IeTYBzxwHPro2Ab0cPkKy" +
            "NgH1WRsHVjYBFC3mNHM2AWcxazdYNgEEFfhUnTYBYB7gT4g2AT0VK157NgGuNF8/VzYBFx2BWXs2ATMq2FSFNQGdfw0AizYB6WkRGXQ2AR0jJWCFNgH3Ehly" +
            "eTYB0yC8Z4k2AXcrrl2XNgE7OZNTozYBbjeoWKQ2AWhOS0OKNgFMWAI7czYB6j5aVqE2AdlkhjBdNgHWGYV9rTYBNUNJWY42AdYgNXyjNgGBKW94izYBT3I9" +
            "MzI2ASFhlEhONgFmJIGFkTYBuCYjj4E2AfcdcpyCNgHHdutJgDYBVkZZfF02AV4dMaZ8NgFcc2FRjzYB0X0DSaE2AfFOC3lrNgEOJg2jkzYBpDeLk6Y2AVBf" +
            "KWx3NgHNZaxpiTYBhTmylro2AVxwQ2GgNgEnNpadwjYBHj1MmMk2Aaon8661NgGHM6mkxjYBJTmxoc02AZMXMsXSNgEDKk+zwzYBaGI/e5c2AcZS5Iq+NgEY" +
            "RNyczjYBeBaYy+g2AYA9WKbENgGLTDmYwzYBpx6+xuA2ARlvEnd6NgFdG5LM6zYBoE/4mLY2ATRlRYWKNgF9Og2wrjYBP1C1m6o2AYkeos7mNgGrgMxsZTYB" +
            "hCb3xtE2AXw4yregNgHoXoqRjzYBWJacWow2AR4hiNDcNgHzRCCtjjYBFohVamM2AZIv08SwNgF0OXG7lDYBEoiNbV42AfJR1aR+NgEIYnCVfzYBlhsb3dE2" +
            "AQYoEtO/NgHZSZixbzYBuSUA18A2AWEYS+W7NwGykV5ke3EEeNZLHb5xBFjRjiCzPwTmEyEaZ3EEd/JMCpNxBOvo2Q6IPwRNJNwEpD8EURzvC6U/BNAJJx11" +
            "cQQEyVwim3EEv9uTFZ4/BC4V0A2FPwRrEGISbT4EPdpsAZdxBATp1At/PgTF3KEAoD8EDQuaFXQ/BI0cWAGxcQRJ7xgFn3EEid9fD2o/BBwTHgWYPwTTDNkH" +
            "hj4EheM2BLU+BAbfkgaqPwRJCZoFjj4Eet1QCLZxBJzBtR1/PgTS8TUAnD4EFuH+BrE+BAjtxALEcQSAy3QWY3EES7LjJmE+BLz0/wCbPgQJ2y0M2T4E1Pdu" +
            "AZc+BPDrcgbTcQRRw3QYZz4Ete8LBtM+BP/1kAOpPgQr8+kGzD4E++xeCs0+BFLx6QjSPgQm+LsHsnEEI7BaHpQ+BLn0LgrGPgSs46UR/z4EhvFjDMFxBPu+" +
            "GhJKPQShAfULuT0EXAZNB6Q+BCHshxLUPQSNDJwFh3EEn7xFEFg9BJcGIQ2cPQQ2BLMPpj4E6enAFe5xBFXBsgpqPQTBCEAPlT0E0xRyBGk9BNMEpBTZcQS6" +
            "oOAdyj0EqxAFDW1xBEC7YQqHcQTFsmwPhj0E+RpGBltyBJwiUBdZcQSWuFIIlj0E6RHdFKpxBHewSAyacQQDuJsDhHIEih0sJ4M9BIsaURt8cgS7HVYtinEE" +
            "DZgCE3k9BPommxGHPQTKH48ZdT0EWTFzDII9BNc1bAp4PQTbL20UhHEEWX2jHHs9BDxCvgRkPQTvPBALmz0EiUCuB3s9BKU4VRScPQQaSTkJnXEEH400CYU9" +
            "BD5OwwV6PQR0SpENlz0EX1G5BoQ9BItQEQiPPQRiOfwfiz0EQ1L5CYw9BJtGtRXKcgQxONo0VHIEaEqdI2E9BHBLVhKnPQQvRqAYzHEEBWXNHMNxBASM0AJ7" +
            "PQRCVLwNd3IE+0TGLXI9BIdacghwPQT3UUsRl3EEuonkAIw9BB5X5RCMPQSYVnMTp3IEj07TKpU9BFlduhKTcQSieqkDvz0EEmCQEo09BO9sDgY8PQREZ1MM" +
            "RHIE3CpuV4M9BEBjyRODPQQkbjcJMD0EAnJxBTtyBJQtL1mRcgRZdPcSxnIEy4KWBL89BNVvZAtDPQRMZG8YXT0E1Gc5FWtyBNIbznHAcgSgKgRkqD0ErHUD" +
            "DW5yBNJLxEOLcgT3WbI1nHIE4nLzHLs9BHh5tgpePQQMfgoHSXIErxsPd8I9BHmCJAZWcgTvb5Mlo3IEEC9GZ6FyBM128R+mPQRchrkEYXIEGVdTQHZyBKyL" +
            "Gg2nPQS4eH0UdnIEKk43S249BKGB8gygcgRNH7h7rHIErXkAIpg9BKiAAhCbPQSthroMsT0EGXbxHX09BOqKfAmoPQTcgjUSmD0EwoeJDrFyBPFSnk5dPQSe" +
            "f3YXqXIE8GTLPV49BIeNggvAPQRXh0oSpz0EMYkrEqxyBM1sfzljPQSMiA4VwD0ERo+UDrk9BLOSSwvGcgSkO1Nsej0EGop/Fcw9BFCTVgzDcgQeZX1FXj0E" +
            "TJiNCcU9BIuJ5hnRPQQ1nX0GsnIEMV5mT2c9BGGaFwu/PQQxj/sW5j0EE5RYEss9BLuYmw+6PQRTnh0KuT0E2KEVB7M9BOaXcBLTcgTaTzpjhj0E9pYHFus9" +
            "BE2baRPgPQTJqfsEmXIEYyTNkm5yBFWTeCTGPQQxqtUGnD0EVZkEGNpyBFRtR0yZcgSXkRIow3IEoR8SmnY9BNKmYgyWcgS2WU5iqj0EYaVyEL09BCWgtxfG" +
            "PQS2sD8HgnIEVExudKpyBG+ZsifSPQQiqzUPqT0EtKOqFsQ9BCuwVAt8cgR4Pc6FmHIEk3gQS71yBIVjZmDEPQTGtn0HbnIE7UUYf6NyBN2BcES+cgR9mCYu" +
            "xnIEbGxMW8pyBJZZWW6+cgROehdPxXIExkaygqNyBK4vkJqlPQQ3tPUVknIEjUWRi5ZyBBuTHz6pPQSqvE0PrnIEmoDBULlyBNAauLbaPQQlv4MNpHIEIalK" +
            "KaNyBK1pcmmwcgTqkUBDoHIE64OQUaw9BB/IYgmMcgR7NuOfoz0EAsA8E55yBGaLiE6ZcgSlHHq9yz0E/MKuE55yBKkh2LnBPQS5za8JrHIExLrkIIFyBJc9" +
            "Op+IcgT4UxeJZ3IEOSPlubpyBAhku3lqPQSY1PcGpj0ECMivE6o9BIHD2xizcgSihTxbgz0EksnVE689BGDWRwezcgTbV2+KUD0EytZyCdNyBNGMH1d+PQRp" +
            "27QGvz0Et8ttFslyBAKLvFt3cgRmzZYZeHIE3ShfvoU9BCfVGhDRPQRE3msI33IESrP1NXQ9BBHikgXDPQQQ2fYO2j0EXNwXDOdyBHtJmaFWPQR01skS2j0E" +
            "ZeRDB9w9BKDeqRDgcgQjTWikUz0E/emwCNs9BGHmTg3VPQQg7gUGyXIE9lOuoVQ9BEPsWQjVPQQr5cQQ5j0EpuLXE/89BNnrXQzHPQQK6U0P1z0EJfA1Crw9" +
            "BCjmWxT/PQSM8AoMtnIEpUeAtmU9BO7wLQ24PQTi54EW93IEC3ePh2Q9AX3unwO4PQGC8jEGlj0BZN48DetzBJiS0khvPQEw12cX1z0BUuFRGHw3AZN5amaB" +
            "NwFfsBIttDcB0KxDGp03Ae6Zyiy4NwFzj4AptzcBBBTfobg3AWZzCDvDNwGgVsVVjzcBm4HzF643AVFKlUPUNwGPI6hpmzcBpjh7Tcg3AS5T7zLUOAHNZ9mS" +
            "xDcBKx2sZZs3AV1BSi7TNwGaLQE53zcBoUS9GeQ3AW0opTLYNwFwE8hB4jcBESyJIOY4AdOBpG+JNwF9Epc01TgB36Z/U843AT8uXhb7NwFUAyE40DgBfHa0" +
            "c3o4AaF9YW2CNwGcDlAi7jgBgKlsS8g3Aa8GlybkOAGbwOs4xDgBBlP8h3A4AXLOYS7SNwHiAQAg9DgB37JOQLg4AabUXyToOAHr5SoX+jgBmMVuLM44AZ7T" +
            "4SDqOAGynFtHkDgBiYVFVoY4Ad3SzRbHOAElt6YqvTgBlGtEYWc4AY2QRkZuOAHWrEYvrDgBY7iRJLg4AaOiEC+gOAHAuHweoDgBiphzNZI4AVuzJh2MOAG4" +
            "buRNUjgB6YCGOZA4AbWajiOBOAH0p6kVdjgBf5B1JII4AVFiwEWVOAGuNLtjYzgB/I3eIYQ4AWuCTCGZOAEAd6AomzgBlHQsI644AR06YE21OAFQV903qjgB" +
            "GigdWKQ4AdZ0rRzGOAHDN0dHqzgBy0hgOKI4AVA8RT+cOAH7Quk0njgBhCyRQYI4Aco5bDWVOAEuQCYsqTgBtlxhFqk4Aag8GiacOAHwICQ6eDgBnTOWKZM+" +
            "AXUUKDC7PgFMD/Ey9j4ByArHLt8+AT8F7ir0PgEeECc88j4BuwV7Lvk+AekWS0ubPgHhCGw48z4BPAygPeA+AUkQtkPoPgHFBu47/z4BWgQXQe4+AXcJmErz" +
            "PgHPCwFQ1T4BBgggS/0+AdgEfknoPgEpBvJN8T4BIAplVOY+AQAUamWfPgFwFn5sgz4B8AcRWuY+AYALxWLIPgG9CXJm0T4BogNOYaFzBARaxXeFPQGf0QMq" +
            "az0BAsXALos9Af2+ijSNcwQ8etosfD0BKbnvN6s9Abi9TTxZdAT1Za6Zhz0B/7XdQldzBJ5pcCWXPQHUYGyBgD0BCUs0lWA+AVUGCG2iPgEqCDpzqz4Bqgcm" +
            "epU+AQ0N4YOlPgEFC9+Cqz4BGgZrhHo+AfsLxo6qPgG3CAiRiT4B/gPkioA+AY4WqKR1PgEHC/ipqD4B5gVzqKc+AaIHI6+rPgGfCZyzqz4BNgXVr7c+AZkK" +
            "DLqyPgH3Bpa2vj4BuAoxxrw+AVQF2sbMPgGvCnHOwD4B9QihztA+AXwOR9ayPgFMCavRzj4BpA3Q2qo+ATAQsN+nPgF0BCbQuT4BUgyP4aw+AWsOr+iSPgGf" +
            "CnHnuT4B0Qgp5sI+AeUGlO2fPwFy9kgJoz8BTvLuBoA+AbMD1fBwPwGI93QFiz8BiPSjA5I/AfD2zgB+QQE+CGLsh0EBoRZ34V5BAURyH3dWQQEbXVmXd0EB" +
            "vnWqeHhBAeaMElxhQQHktMA9nkEBxs3PGH5BAe3F/yq0QAFdFBUBnUEB8eghB8FBARfajh6eQAGzEHMAx0ABbxApBphAAbkN6wt/QQEF6sgPp0ABMQvQCbpB" +
            "Af7wEQuPQAEFBkUJtUAB+AU8DMhAAQgFsgesQAGoAp0SxEABpAKjC69AAaMB7hxzQgEA778QuEIBbuhgFr1CAcfxxAu6QgFQ4YkZkkIBPfNLB71CAbzh/Ba0" +
            "QgH46QkMwUIBq+bGDbZCAV/j6Q6vQgF73N8QoUIBbt3aD6ZCAWPetQvFQgHgzTYZikIBSdY+EJxCAZbXHgeQQgGs11sEdkIBNssoDqlCATXAWxRwQgHnw7YJ" +
            "gUIBicAgCGhCAbm2lxCbQgESuHYNnUIBDLTRD6NCARqkOhqEQgGhkuEcqkIB8KN4BotCARafTgiVQgFWkQEU4kIBlZVNDr1CAQSbXQSXQgGOk3MJuUIBwosY" +
            "D9JCAb+Kbg3LQgFwhNER8EIB0olaC9FCAYB9UhfqQgEWjlwGxUIB3Hy7D+FCAeOEiwXFQgFMfTML8EIBcnz3C+1CAVaBDQfcQgHwcBIT5kIBEnkxCfNCAXFq" +
            "JRDYQgHscjYH1UIB02ypBsBCASFtegSrQgGYZ1QGsEIBLWRLCMJCAURcgQ7YQgH4VTEUpEIBgl3ZC9tCAa9ajwvRQgEXVtcOz0IBiVzBB6NCATxaEgWSQgFk" +
            "UwEJl0IBbVB2CIpCAdVJTgyqQgGWQWATnUIBNEmcCH1CAWs84xGyQgFfPRcNnUIBcD2BBn9CAc89AQSEQgE9MXgQvUIBuyv7C5JCAfor4QiUQgEKJWMLnkIB" +
            "phu1DrhCASMdagyvQgGJHXUIukIBVxECC9BCAbEJTAzWQgFQDOsGu0IBcAeGBaJCAXsDzAOSQgG5Y9khkUIB1Tl2FY1CAbUhhxHQQgGwDBgT4EIBDA7vEM5C" +
            "AWEElRPZQgHrAtcT2EQBV+aWF9dCAU0EQA7PRAEJ8DwOz0QByenjD8FEAYzXMA+qRAEL5L0Jy0QB0u+tAotEAQvVawFrRAF50xYMtkQBENntCcFEASTCjwub" +
            "RAHNoBATY0QBb7Q2C4hEAZXJ2gFbRAEKohsHgUQBvJnlCX9EAWOBowtuRAExgdYIkUQBB3uNCY5EATBq4gxyRAE4h0kBYkQBsFRGEIdEARp98AF3RAEVaPkI" +
            "okMBV2jQGGxEATFuWQSpRAFRTOoPikQB91JZCaJEAf9JRwuHRAH8V3wFx0MBmngMKp9DAcxYTEegRAHpTUkCu0QBaUlQArxDAR+k0gqkQwF2Rctrnw==";
        // END BAKED ROOTS
    }
}

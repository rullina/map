using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Private Q05 preview. Only dress the seven existing Midway entrances.
    internal static class School41R22
    {
        const string Host = "Midway opening study";
        const string Label = "R22 entrance metalwork";

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q05_context" || owned == null) return;
            var host = part.transform.Find(Host);
            if (!host || host.Find(Label)) return;

            var source = part.GetComponent<MeshFilter>();
            var wall = host.GetComponent<MeshFilter>();
            var finish = host.GetComponent<MeshRenderer>();
            if (keys == null || keys.Length != 25 || keys[1] != "q05_concrete" ||
                keys[3] != "q05_shadow" || keys[5] != "roof_128848220" || keys[6] != "roof_128848221" ||
                (host.position - new Vector3(-919, 28, -656)).sqrMagnitude > 1e-6f ||
                !source || !source.sharedMesh || !source.sharedMesh.isReadable ||
                !wall || !wall.sharedMesh || !wall.sharedMesh.isReadable ||
                !finish || !finish.sharedMaterial || !finish.sharedMaterial.shader ||
                finish.sharedMaterial.shader.name != "Tavda3D/URP/SchoolMidway")
            {
                Debug.LogWarning("[R22] Incompatible Midway inputs. Skipping Q05 entrance trim.");
                return;
            }

            var b = new Builder();
            if (!b.Build(source.sharedMesh.vertices, wall.sharedMesh.vertices))
            {
                Debug.LogWarning("[R22] Re-register the seven Midway entrances. No trim installed.");
                return;
            }

            var mesh = new Mesh { name = Label };
            owned.Add(mesh);
            mesh.SetVertices(b.points);
            mesh.SetNormals(b.normals);
            mesh.SetColors(b.colors);
            mesh.SetUVs(0, b.uv);
            mesh.SetUVs(1, b.style);
            mesh.SetTriangles(b.indices, 0, true);
            var child = new GameObject(Label) { layer = host.gameObject.layer, isStatic = true };
            child.transform.SetParent(host, false);
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = child.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = finish.sharedMaterial;
            renderer.shadowCastingMode = finish.shadowCastingMode;
            renderer.receiveShadows = finish.receiveShadows;
            mesh.UploadMeshData(true);
        }

        sealed class Builder
        {
            public readonly List<Vector3> points = new List<Vector3>(8192);
            public readonly List<Vector3> normals = new List<Vector3>(8192);
            public readonly List<Color32> colors = new List<Color32>(8192);
            public readonly List<Vector2> uv = new List<Vector2>(8192);
            public readonly List<Vector2> style = new List<Vector2>(8192);
            public readonly List<int> indices = new List<int>(12288);

            // Original Q01M vertex IDs of concrete lines 18/20/22/24 and 40/42/44.
            // Midway keeps those vertices while removing the corresponding wall indices.
            static readonly int[] Corners = { 354, 360, 366, 372, 420, 426, 432 };
            static readonly Vector3 Up = Vector3.up;
            Vector3 zero, along, outside;
            float glassHead;
            bool tall;

            Vector3 At(float u, float y, float d) => zero + along*u + Up*y + outside*d;
            static bool Near(Vector3 a, Vector3 b) => (a-b).sqrMagnitude < 1e-6f;

            public bool Build(Vector3[] source, Vector3[] skin)
            {
                if (source.Length != 4830 || skin.Length % 4 != 0) return false;
                int cursor = 0;
                for (int i = 0; i < Corners.Length; ++i)
                {
                    int k = Corners[i];
                    zero = source[k];
                    along = (source[k+1]-zero).normalized;
                    outside = Vector3.Cross(along, Up);
                    tall = i >= 4;
                    if (Mathf.Abs(along.y) > .0001f || outside.sqrMagnitude < .9999f) return false;

                    // Match the projecting surround by its top right corner. Each Midway
                    // box uses five quads. Read the actual sill, transom and canopy in
                    // that order. A missing or revised assembly cancels the whole batch.
                    const int box = 20, door = 2*box, glass = 7*box, deck = 8*box+4;
                    Vector3 corner = At(.815f, 2.25f, .121f);
                    while (cursor + 2 < skin.Length && !Near(skin[cursor+2], corner)) cursor += 4;
                    if (cursor + deck + 4*box > skin.Length) return false;
                    float wallBase = zero.y;
                    zero.y = skin[cursor+door].y - .023f;
                    glassHead = skin[cursor+glass+2].y - zero.y;
                    if (glassHead < 2.38f || glassHead > 4.34f ||
                        Mathf.Abs(zero.y+glassHead-wallBase-2.106f) > .001f ||
                        !Near(skin[cursor], At(-.815f, -.10f, .121f)) ||
                        !Near(skin[cursor+door], At(-.601f, .023f, .170f)) ||
                        !Near(skin[cursor+door+2], At(.601f, 2.095f, .170f)) ||
                        !Near(skin[cursor+6*box+2], At(.805f, 0, .25f)) ||
                        !Near(skin[cursor+glass], At(-.572f, 2.147f, .157f)) ||
                        !Near(skin[cursor+glass+2], At(.572f, glassHead, .157f)) ||
                        !Near(skin[cursor+deck], At(-.96f, 2.282f, .866f)) ||
                        !Near(skin[cursor+deck+box+2], At(.979f, 2.363f, .913f)) ||
                        !Near(skin[cursor+deck+3*box], At(.7455f, 2.169f, .668f))) return false;
                    cursor += deck + 4*box;
                    Surround();
                    Canopy();
                }
                return true;
            }

            // SchoolMidway shader expects sRGB vertex colours and (surface, seed) in UV1.
            const int Metal = 2, Matte = 5;
            const int Seal = 0x373E3D, Graphite = 0x404B4A, Edge = 0xA4ACA9;
            const int Zinc = 0x858F8D, Steel = 0x687371;

            void Quad(int surface, int rgb, Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                int j = points.Count;
                var normal = Vector3.Cross(b-a, c-a).normalized;
                var color = new Color32((byte)(rgb>>16), (byte)((rgb>>8)&255), (byte)(rgb&255), 255);
                points.Add(a); points.Add(b); points.Add(c); points.Add(d);
                uv.Add(Vector2.zero); uv.Add(Vector2.right); uv.Add(Vector2.one); uv.Add(Vector2.up);
                for (int i=0; i<4; i++)
                {
                    normals.Add(normal);
                    colors.Add(color);
                    style.Add(new Vector2(surface, 0));
                }
                indices.Add(j); indices.Add(j+1); indices.Add(j+2);
                indices.Add(j); indices.Add(j+2); indices.Add(j+3);
            }

            // Closed section between two vertical cuts. Positive lift tilts a knee brace.
            // A separate top lift makes a pitched roof with a level soffit.
            void Section(int rgb, float x, float width, float lo, float hi, float back, float front,
                         float lift = 0, float? topLift = null, int surface = Metal)
            {
                var a = At(x-width*.5f, lo, back);
                var c = At(x-width*.5f, hi, back);
                var b = At(x-width*.5f, lo+lift, front);
                var d = At(x-width*.5f, hi+(topLift ?? lift), front);
                var w = along*width;
                Quad(surface, rgb, b,b+w,d+w,d);
                Quad(surface, rgb, a+w,a,c,c+w);
                Quad(surface, rgb, a,b,d,c);
                Quad(surface, rgb, b+w,a+w,c+w,d+w);
                Quad(surface, rgb, d,d+w,c+w,c);
                Quad(surface, rgb, a,a+w,b+w,b);
            }

            void Surround()
            {
                int enamel = tall ? 0x738788 : 0x858A74;
                int returnColor = tall ? 0x4C6265 : 0x5B6357;
                float head = glassHead;
                // Fit in the reveal around the original leaf and transom. The lower
                // rails seat on the existing metal threshold, clear of the terrain.
                Section(enamel, 0, 1.424f, head+.004f, head+.068f, .145f, .208f);
                Section(Seal, 0, 1.226f, 2.100f, 2.141f, .143f, .188f, surface: Matte);
                Section(Steel, 0, 1.172f, 2.116f, 2.132f, .185f, .199f);
                for (int s=-1; s<=1; s+=2)
                {
                    Section(Seal, s*.616f, .022f, .012f, 2.118f, .144f, .194f, surface: Matte);
                    Section(enamel, s*.669f, .086f, -.004f, head+.004f, .113f, .208f);
                    Section(returnColor, s*.686f, .042f, .020f, head-.009f, .204f, .222f);
                    Section(returnColor, s*.600f, .048f, 2.14f, head+.010f, .145f, .191f);
                    Section(Steel, s*.668f, .096f, -.003f, tall ? .316f : .238f, .182f, .232f);
                }
            }

            void Canopy()
            {
                int paint = tall ? 0x536D74 : 0x69755F;
                float w = tall ? 2.196f : 2.066f;
                float reach = tall ? 1.236f : 1.112f;
                float fall = tall ? -.084f : -.108f;
                // The existing canopy is the core. A folded skin returns underneath
                // the projection and past both sides. The top drains away from the wall.
                Section(paint, 0, w, 2.246f, 2.459f, -.006f, reach, 0, fall);
                Section(Seal, 0, w-.046f, 2.227f, 2.250f, .041f, reach-.016f, surface: Matte);
                Section(tall ? 0xA6AAA4 : 0xB3B0A1, 0, w-.096f, 2.216f, 2.233f,
                        .109f, reach-.043f, surface: Matte);
                Section(Zinc, 0, w+.058f, 2.451f, 2.480f, -.009f, reach+.034f, fall);
                Section(Edge, 0, w+.066f, 2.420f+fall, 2.478f+fall, reach+.022f, reach+.052f);
                Section(Graphite, 0, w+.018f, 2.414f+fall, 2.441f+fall, reach+.009f, reach+.028f);
                for (int j=-1; j<=1; j++)
                    Section(Edge, j*w*.256f, .022f, 2.467f, 2.492f, .061f, reach+.008f, fall+.006f);
                if (tall)
                    Section(Edge, 0, w-.016f, 2.257f, 2.276f, reach-.009f, reach+.012f);
                for (int s=-1; s<=1; s+=2)
                {
                    Section(paint, s*(w*.5f+.009f), .026f, 2.439f, 2.465f, .033f, reach+.018f, fall);
                    Bracket(s*.770f, reach);
                }
                // A small, unlit, surface-mounted fitting. No new lights or labels.
                Section(Graphite, 0, .344f, 2.184f, 2.221f, .339f, .514f);
                Section(0xDAD8C7, 0, .300f, 2.151f, 2.192f, .356f, .497f, surface: Matte);
                for (int s=-1; s<=1; s+=2)
                    Section(Steel, s*.137f, .016f, 2.145f, 2.190f, .352f, .501f);
            }

            void Bracket(float x, float reach)
            {
                // The outer jamb, two anchors and a diagonal tube carry each rail.
                // Both knees remain fully outside the door width.
                float low = tall ? 1.714f : 1.735f;
                Section(Graphite, x, .088f, low, 2.20f, .111f, .237f);
                Section(Steel, x, .069f, 2.151f, 2.237f, .209f, reach-.082f);
                Section(Graphite, x, .052f, low+.089f, low+.152f, .222f, reach-.157f,
                        2.075f-low);
                Section(Zinc, x, .076f, 2.155f, 2.223f, reach-.091f, reach-.063f);
                Section(Edge, x, .032f, low+.032f, low+.064f, .233f, .253f);
                Section(Edge, x, .032f, 2.047f, 2.079f, .233f, .253f);
            }
        }
    }
}

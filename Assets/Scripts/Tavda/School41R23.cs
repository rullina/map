using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Tavda3D
{
    // Q16 / 128848226. Attach after SchoolL46. No modification of its uploaded mesh.
    internal static class School41R23
    {
        const string Label = "R23 · Ленина, 46 · примыкания";

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q16_46" || owned == null) return;
            var facade = part.GetComponentInChildren<SchoolL46>(true);
            if (!facade || !facade.gameObject.activeSelf || facade.transform.Find(Label)) return;
            Mesh mesh = null;
            GameObject child = null;
            try
            {
                var skin = facade.GetComponent<MeshFilter>().sharedMesh;
                var host = facade.GetComponent<MeshRenderer>();
                var source = part.GetComponent<MeshFilter>().sharedMesh;
                if (!source || !source.isReadable || source.vertexCount != 462 || source.subMeshCount != 5 ||
                    source.GetIndexCount(4) != 240 || keys == null || keys.Length != 5 || keys[4] != "wall" ||
                    !skin || (skin.vertexCount != 49244 && skin.vertexCount != 50068) || !host || !host.sharedMaterial ||
                    host.sharedMaterial.shader.name != "Tavda3D/URP/SchoolL46" ||
                    (part.transform.position - new Vector3(-619,24,-656)).sqrMagnitude > .000001f)
                    throw new InvalidDataException("Unexpected School40 facade");

                var trim = new Trim();
                trim.Build(source.vertices, source.GetTriangles(4));
                mesh = new Mesh { name = "Q16 · 128848226 · R23" };
                trim.Apply(mesh);
                child = new GameObject(Label) { isStatic = true, layer = facade.gameObject.layer };
                child.SetActive(false);
                child.transform.SetParent(facade.transform, false);
                child.AddComponent<MeshFilter>().sharedMesh = mesh;
                var renderer = child.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = host.sharedMaterial;
                renderer.shadowCastingMode = host.shadowCastingMode;
                renderer.receiveShadows = host.receiveShadows;
                renderer.enabled = host.enabled;

                // Cull only the fine joinery. Use height, not the 88 m facade span.
                var lod = child.AddComponent<LODGroup>();
                lod.SetLODs(new[] { new LOD(.07f, new Renderer[] { renderer }) });
                lod.localReferencePoint = mesh.bounds.center;
                lod.size = mesh.bounds.size.y;
                owned.Add(mesh);
                child.SetActive(true);
            }
            catch (Exception e)
            {
                if (mesh) owned.Remove(mesh);
                Drop(child);
                Drop(mesh);
                Debug.LogWarning("[R23] Keeping the existing facade. " + e.Message, part);
            }
        }

        static void Drop(UnityEngine.Object item)
        {
            if (!item) return;
            if (Application.isPlaying) UnityEngine.Object.Destroy(item);
            else UnityEngine.Object.DestroyImmediate(item);
        }

        internal sealed class Trim
        {
            // SchoolL46.Skin.Block station order. Checks replay the real Skin and verify every opening.
            static readonly float[] Street = {
                1.91f,4.87f,8.04f,11.13f,14.42f,17.36f,20.42f,23.54f,26.71f,29.74f,
                32.65f,35.70f,38.81f,41.78f,44.91f,47.98f,51.02f,54.22f,57.28f,60.29f,
                63.24f,66.47f,69.65f,72.72f,75.82f,79.07f,82.28f,85.52f };
            static readonly float[] East = { 1.75f, 5.38f, 9.06f, 12.63f };
            const int Metal = 0, Brick = 1, Stone = 2, Ribbed = 5;
            const int Cream = 0xe0d7c3, Seal = 0x454b4c, Zinc = 0x899293;
            const int Capacity = 18000;
            readonly List<Vector3> vertices = new List<Vector3>(Capacity);
            readonly List<Vector3> normals = new List<Vector3>(Capacity);
            readonly List<Color32> colors = new List<Color32>(Capacity);
            readonly List<Vector4> uv = new List<Vector4>(Capacity);
            readonly List<int> indices = new List<int>(Capacity*3/2);
            Vector3 origin, along, front;

            internal void Build(Vector3[] v, int[] wall)
            {
                Vector3 W(int triangle, int corner = 0) => v[wall[triangle*3+corner]];
                Run(W(72,1), W(66), -92.804f, -71.907f, 84.077f, 25.225f);
                Wing(Street, true);
                Pipe(24.95f,27.03f);
                Pipe(52.48f,27.03f);
                Pipe(86.99f,22.70f);

                Run(W(64,1), W(62), -8.727f, -46.682f, -4.177f, 13.915f);
                Wing(East, false);

                Run(W(74,1), W(74), -95.868f, -61.688f, 3.064f, -10.219f);
                for (int level=1; level<=4; ++level)
                {
                    float y = 24.42f + 3.10f*level;
                    Reveal(2.27f,y,1.57f,1.52f);
                    Reveal(5.44f,y,1.34f,1.52f);
                    Reveal(8.69f,y,1.48f,1.52f);
                }
            }

            internal void Apply(Mesh mesh)
            {
                mesh.SetVertices(vertices);
                mesh.SetNormals(normals);
                mesh.SetColors(colors);
                mesh.SetUVs(0, uv);
                mesh.SetTriangles(indices, 0, true);
                mesh.UploadMeshData(true);
            }

            void Run(Vector3 a, Vector3 b, float x, float z, float dx, float dz)
            {
                a.y = b.y = 0;
                if ((a-new Vector3(x,0,z)).sqrMagnitude > .000004f ||
                    (b-a-new Vector3(dx,0,dz)).sqrMagnitude > .000004f)
                    throw new InvalidDataException("Changed wall endpoints");
                origin = a;
                along = (b-a).normalized;
                front = Vector3.Cross(Vector3.up, along);
            }

            // x along the measured Q01M wall, y world elevation, d outwards, metres.
            Vector3 P(float x, float y, float d) => origin + along*x + Vector3.up*(y-24) + front*d;

            void Vertex(Vector3 p, Vector3 normal, int rgb, int role)
            {
                vertices.Add(p);
                normals.Add(normal);
                colors.Add(new Color32((byte)(rgb>>16), (byte)(rgb>>8), (byte)rgb, 255));
                uv.Add(new Vector4(0,0,role,0));
            }

            // First and second edge tints interpolate in the host's linear lighting space.
            void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, int ab, int cd, int role = Metal)
                => Face(a,b,c,d,ab,ab,cd,cd,role);

            void Face(Vector3 a, Vector3 b, Vector3 c, Vector3 d, int ca, int cb, int cc, int cd, int role)
            {
                int i = vertices.Count;
                Vector3 n = Vector3.Cross(b-a,d-a).normalized;
                Vertex(a,n,ca,role); Vertex(b,n,cb,role);
                Vertex(c,n,cc,role); Vertex(d,n,cd,role);
                indices.Add(i); indices.Add(i+1); indices.Add(i+2);
                indices.Add(i); indices.Add(i+2); indices.Add(i+3);
            }

            void Bar(float l, float r, float b, float t, float near, float far, int rgb)
            {
                var a = P(l,b,far); var d = P(r,b,far);
                var h = Vector3.up*(t-b); var back = front*(near-far);
                Quad(a,a+h,d+h,d,rgb,rgb);
                Quad(d+back,d+h+back,a+h+back,a+back,rgb,rgb);
                Quad(a+back,a+h+back,a+h,a,Seal,rgb);
                Quad(d,d+h,d+h+back,d+back,rgb,Seal);
                Quad(a+h,a+h+back,d+h+back,d+h,rgb,rgb);
                Quad(a+back,a,d,d+back,Seal,Seal);
            }

            void Wing(float[] stations, bool street)
            {
                Pipe(.42f,22.94f);
                for (int k=0; k<stations.Length; ++k)
                {
                    float x = stations[k];
                    bool balcony = street && (k==2 || k==6 || k==10 || k==14 || k==18 || k==21 || k==25);
                    float width = k%4==1 ? 1.95f : k%4==3 ? 1.34f : 1.48f;
                    for (int i=0; i<4; ++i)
                    {
                        float y = 27.085f + 3.04f*i;
                        if (balcony) Balcony(x,y,1+37*i+k,i);
                        else Reveal(x,y+.795f,width,1.535f);
                    }
                }
            }

            // Contact tint uses the same world-space masonry as the wall. Fade the ends into it.
            void Shade(float left, float right, float b, float t, int a, int z)
            {
                const float d = .024f;
                var l0=P(left,b+.089f,d); var l1=P(left,t-.105f,d);
                var r0=P(right,b+.089f,d); var r1=P(right,t-.105f,d);
                Face(P(left,b,d),l0,r0,P(right,b,d),Cream,a,z,Cream,Brick);
                Quad(l0,l1,r1,r0,a,z,Brick);
                Face(l1,P(left,t,d),P(right,t,d),r1,a,Cream,Cream,z,Brick);
            }

            void Under(float l, float r, float top, float bottom)
            {
                const int shade=0x827968;
                const float d=.024f;
                var a=P(l,top,d); var b=P(r,top,d);
                var c=P(r-.035f,bottom,d); var e=P(l+.035f,bottom,d);
                Quad(a,b,c,e,shade,Cream,Brick);
                Face(a,e,P(l-.132f,bottom,d),P(l-.108f,top,d),shade,Cream,Cream,Cream,Brick);
                Face(b,P(r+.108f,top,d),P(r+.132f,bottom,d),c,shade,Cream,Cream,Cream,Brick);
            }

            void Pipe(float x, float start)
            {
                const int shade = 0x8b8475;
                Shade(x-.157f,x,27.035f,39.23f,Cream,shade);
                Shade(x,x+.157f,27.035f,39.23f,shade,Cream);
                // Only flare into the clamps already present on the five residential downpipes.
                for (float y=start+.26f; y<39.16f; y+=2.95f)
                {
                    if (y<27.13f) continue;
                    var center=P(x,y,.135f);
                    Vector3 Radial(int k)
                    {
                        float a=Mathf.PI*.2f*k;
                        return Mathf.Sin(a)*along + Mathf.Cos(a)*front;
                    }
                    for (int i=0;i<10;++i)
                    {
                        var a=Radial(i); var b=Radial((i+1)%10);
                        Vector3 Rim(Vector3 axis, float h, float r) => center+axis*r+Vector3.up*h;
                        var u=Rim(a,-.055f,.076f); var v=Rim(b,-.055f,.076f);
                        Quad(Rim(a,-.092f,.061f),u,v,Rim(b,-.092f,.061f),0x646b6b,0x646b6b);
                        Face(u,Rim(a,.007f,.076f),Rim(b,.007f,.076f),v,Zinc,Seal,Seal,Zinc,Metal);
                    }
                }
            }

            // A continuous mitred section from masonry to a rolled lip and back to the sash.
            // The last fold seats inside the old jamb. The bottom fold lands on the existing sill.
            void Reveal(float x, float y, float width, float height)
            {
                float l=x-width*.5f, r=x+width*.5f, top=y+height, foot=y-.022f;
                void Fold(float u, float h, float d, float u2, float h2, float d2, int start, int end)
                {
                    var a = P(l-u,top+h,d); var b = P(r+u,top+h,d);
                    var c = P(l-u2,top+h2,d2); var e = P(r+u2,top+h2,d2);
                    Quad(P(l-u,foot,d),a,c,P(l-u2,foot,d2),start,end);
                    Quad(a,b,e,c,start,end);
                    Quad(b,P(r+u,foot,d),P(r+u2,foot,d2),e,start,end);
                }
                Fold(.079f,.074f,.012f, .066f,.054f,.132f, 0x716c62,0xb9b3a6);
                Fold(.066f,.054f,.132f, .036f,.025f,.154f, 0xc3bdae,0xddd8cc);
                Fold(.036f,.025f,.154f, .019f,-.005f,.082f, 0x969285,0x494740);
                Quad(P(l-.035f,y+.005f,.116f),P(r+.035f,y+.005f,.116f),
                     P(r+.035f,foot,.14f),P(l-.035f,foot,.14f),Seal,Zinc);
                if (height < 2) Under(l-.043f,r+.043f,y-.058f,y-.219f);
            }

            static bool Glazed(int seed) => seed%7!=1 && seed%9!=0;

            void Balcony(float x, float y, int seed, int level)
            {
                bool glazed = Glazed(seed);
                float l=x-1.32f, r=x+1.32f, head=y+2.912f;
                int cladding = seed%5==0 ? 0x829395 : seed%7==2 ? 0xb7a995 : 0xc8c6bc;
                int frame = seed%5==3 ? 0x8e7c68 : 0xddd9cc;
                int angle = seed%5==0 ? 0x627579 : seed%7==2 ? 0x968774 : 0xa09f95;
                if (!glazed) Reveal(x,y+.15f,1.96f,2.18f);

                // Wall channels join the rear of each parapet and, only if present, its enclosure.
                float end = glazed ? head+.010f : y+1.022f;
                Shade(l-.287f,l,y+.012f,end,Cream,0x877d6d);
                Shade(r,r+.287f,y+.012f,end,0x877d6d,Cream);
                for (int side=-1; side<=1; side+=2)
                {
                    float u = x+1.32f*side;
                    float center = u-.026f*side;
                    Bar(center-.07f,center+.07f,y+.011f,end,.011f,.102f,angle);
                    Bar(center-.041f,center+.041f,y+.012f,y+.986f,.996f,1.086f,angle);
                    Bar(center-.049f,center+.049f,y+.973f,y+1.023f,.088f,1.016f,0x555c61);
                    if (!glazed) continue;
                    // Side glass was bare above the rail and below the next slab.
                    Bar(u-.031f,u+.031f,y+1.021f,y+1.078f,.127f,1.012f,frame);
                    Bar(u-.031f,u+.031f,head-.060f,head+.009f,.127f,1.012f,frame);
                }

                // Folded lower flashing covers the joint at the slab, including the original 2 mm gap.
                Quad(P(l,y+.088f,1.063f),P(r,y+.088f,1.063f),
                     P(r,y+.057f,1.102f),P(l,y+.057f,1.102f),Seal,angle);
                Quad(P(l,y+.057f,1.102f),P(r,y+.057f,1.102f),
                     P(r,y+.013f,1.115f),P(l,y+.013f,1.115f),angle,Seal);
                Quad(P(l,y+.976f,1.080f),P(r,y+.976f,1.080f),
                     P(r,y+.815f,1.080f),P(l,y+.815f,1.080f),angle,cladding,Ribbed);

                Soffit(l,r,y);
                if (level>0 && !Glazed(seed-37))
                    Under(l,r,y-.156f,y-.558f);

                if (!glazed) return;
                // Fold the screen at the three existing intermediate mullion axes.
                for (int j=1; j<4; ++j)
                {
                    float u=l+j*.66f, b=y+.040f, t=y+.982f;
                    var a=P(u,b,1.099f); var z=P(u,t,1.099f);
                    Quad(P(u-.026f,b,1.064f),P(u-.026f,t,1.064f),z,a,angle,cladding);
                    Quad(a,z,P(u+.026f,t,1.064f),P(u+.026f,b,1.064f),cladding,angle);
                }
                if (level<3)
                    Bar(l-.03f,r+.03f,head-.009f,head+.014f,.993f,1.112f,Seal);
                // Two compressed seals per existing pane, including the outside corners.
                for (int i=0; i<4; ++i)
                {
                    float a = l+.66f*i, b=a+.66f;
                    float lo=y+1.073f, hi=head-.055f;
                    Quad(P(a+.026f,lo,1.073f),P(a+.026f,hi,1.073f),
                         P(a+.046f,hi,1.032f),P(a+.046f,lo,1.032f),0x555956,0x282e31);
                    Quad(P(b-.046f,lo,1.032f),P(b-.046f,hi,1.032f),
                         P(b-.026f,hi,1.073f),P(b-.026f,lo,1.073f),0x282e31,0x555956);
                }
            }

            // A 12 mm return into the original slab. The underside falls into shade at the wall.
            void Soffit(float l, float r, float y)
            {
                const int dark = 0x656156, edge = 0xaaa89e;
                float top=y-.117f, bottom=y-.135f;
                var a=P(r+.044f,top,.013f); var b=P(l-.044f,top,.013f);
                var c=P(l-.044f,top,1.135f); var d=P(r+.044f,top,1.135f);
                var e=P(r+.017f,bottom,.047f); var f=P(l-.017f,bottom,.047f);
                var g=P(l-.017f,bottom,1.080f); var h=P(r+.017f,bottom,1.080f);
                Quad(e,f,g,h,dark,edge,Stone);
                Quad(a,b,f,e,dark,dark,Stone);
                Quad(b,c,g,f,edge,0x837f74,Stone);
                Quad(c,d,h,g,edge,edge,Stone);
                Quad(d,a,e,h,edge,0x837f74,Stone);
            }
        }
    }
}

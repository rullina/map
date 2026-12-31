using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Ring 93323430, straight street runs beyond the four U33 bays on each side.
    internal sealed class School41R18 : MonoBehaviour
    {
        const string Child = "R18 street fence";
        const int Slot = 9;
        static readonly Vector3 Gate = new Vector3(-10.56f, .41424f, 40.37f);
        Material finish;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q01_g1_school1" || owned == null ||
                keys == null || keys.Length != 34 || keys[Slot] != "metal_fence_dark" ||
                part.transform.Find(Child)) return;

            // Must run last on G1. Earlier gate detail depends on the U33 index count.
            var sections = part.transform.Find("School fence sections");
            var frame = sections ? sections.GetComponent<MeshRenderer>() : null;
            var filter = part.GetComponent<MeshFilter>();
            var source = filter ? filter.sharedMesh : null;
            var collision = part.GetComponent<MeshCollider>();
            if (!frame || !source || !owned.Contains(source) || !source.isReadable || source.vertexCount != 64268 ||
                source.subMeshCount != keys.Length || source.GetIndexCount(Slot) != 8822 * 3 ||
                (collision && collision.sharedMesh == source) ||
                (part.transform.TransformPoint(Gate) -
                 new Vector3(-1229.5f, 35.99924f, -316.46f)).sqrMagnitude > .000001f) return;

            var materials = frame.sharedMaterials;
            var shader = Resources.Load<Shader>("School41R18Steel");
            if (materials.Length != 3 || !materials[2] || !materials[2].shader ||
                materials[2].shader.name != "Tavda3D/URP/SchoolFenceWire" || !shader || !shader.isSupported) return;
            var build = new Builder();
            if (!build.Fit(source.vertices, source.GetTriangles(Slot))) return;

            // Activate the owner before moving it under a potentially inactive group.
            // The district releases the mesh. U33 still owns its wire material.
            var child = new GameObject(Child) { layer = part.layer, isStatic = part.isStatic };
            try
            {
                var owner = child.AddComponent<School41R18>();
                child.transform.SetParent(part.transform, false);
                owner.finish = new Material(shader) { name = "R18 painted steel" };
                var mesh = new Mesh { name = "R18 welded frames and mesh" };
                owned.Add(mesh);
                mesh.SetVertices(build.points);
                mesh.SetNormals(build.normals);
                mesh.SetColors(build.colours);
                mesh.SetUVs(0, build.uv);
                mesh.subMeshCount = 2;
                mesh.SetTriangles(build.steel, 0, false);
                mesh.SetTriangles(build.wire, 1, false);
                mesh.RecalculateBounds();
                child.AddComponent<MeshFilter>().sharedMesh = mesh;
                child.AddComponent<MeshRenderer>().sharedMaterials = new[] { owner.finish, materials[2] };
                source.SetTriangles(build.keep, Slot, false);
            }
            catch
            {
                if (Application.isPlaying) Destroy(child);
                else DestroyImmediate(child);
                throw;
            }
        }

        void OnDestroy()
        {
            if (!finish) return;
            if (Application.isPlaying) Destroy(finish);
            else DestroyImmediate(finish);
        }

        // Gate-relative station, height, street depth. Recover grade from each baked
        // post. Corner posts are shared with the return and stay in the original mesh.
        sealed class Run
        {
            public readonly Vector3 east, street;
            public readonly int last, sign;
            readonly float pitch;
            readonly int[] posts, bays, rails;
            readonly float[] top;

            public Run(int sign, int last, float pitch, float x, float z)
            {
                this.sign = sign;
                this.last = last;
                this.pitch = pitch;
                east = new Vector3(x, 0, z);
                street = new Vector3(-z, 0, x);
                posts = new int[last+1];
                bays = new int[last+1];
                rails = new int[last+1];
                top = new float[last+1];
            }

            float Station(int j) => 2.23f + j*pitch;
            public float X(int j) => sign*Station(j);
            public float Grade(int j) => top[j]-1.79f;

            Vector3 Project(Vector3 p) => new Vector3(sign*Vector3.Dot(p, east), p.y,
                                                      Math.Abs(Vector3.Dot(p, street)));

            static bool Corner(Vector3 p, float x) =>
                Math.Abs(p.z-.05f) < .00005f && Math.Abs(Math.Abs(p.x-x)-.05f) < .00005f;

            public bool Remove(Vector3 a, Vector3 b, Vector3 c)
            {
                a = Project(a);
                if (a.x < Station(4)-.051f || a.x > Station(last)+.051f || a.z > .051f) return false;
                b = Project(b);
                c = Project(c);
                float station = ((a.x+b.x+c.x)/3 - 2.23f)/pitch;
                int j = (int)Math.Round(station);
                if (j < 4 || j > last) return false;
                float x = Station(j);
                if (Corner(a,x) && Corner(b,x) && Corner(c,x))
                {
                    posts[j]++;
                    top[j] = Math.Max(top[j], Math.Max(a.y, Math.Max(b.y,c.y)));
                    return j > 4 && j < last;
                }

                j = (int)Math.Floor(station)+1;
                if (j <= 4 || j > last || Math.Max(a.z, Math.Max(b.z,c.z)) > .02205f)
                    return false;
                float lo = Math.Min(a.x, Math.Min(b.x,c.x)), hi = Math.Max(a.x, Math.Max(b.x,c.x));
                if (lo < Station(j-1)-.00005f || hi > Station(j)+.00005f) return false;
                if (hi-lo > pitch-.0001f) rails[j]++;
                bays[j]++;
                return true;
            }

            public bool Valid()
            {
                for (int j=4; j<=last; j++)
                {
                    if (posts[j] != 10 || Math.Abs(Grade(j)) > 1.001f) return false;
                    if (j > 4 && (bays[j] != 44 || rails[j] != 12 ||
                        Math.Abs(Grade(j)-Grade(j-1)) > .162f)) return false;
                }
                return true;
            }
        }

        sealed class Builder
        {
            public readonly List<int> keep = new List<int>(6682*3);
            public readonly List<Vector3> points = new List<Vector3>(35200);
            public readonly List<Vector3> normals = new List<Vector3>(35200);
            public readonly List<Color32> colours = new List<Color32>(35200);
            public readonly List<Vector4> uv = new List<Vector4>(35200);
            public readonly List<int> steel = new List<int>(50500), wire = new List<int>(240);

            public bool Fit(Vector3[] vertices, int[] ids)
            {
                var west = new Run(-1, 33, 2.63138791f, .95940304f, .28203867f);
                var east = new Run( 1, 15, 2.53288852f, .96187964f, .27347315f);
                for (int i=0; i<ids.Length; i+=3)
                {
                    Vector3 a = vertices[ids[i]]-Gate, b = vertices[ids[i+1]]-Gate,
                            c = vertices[ids[i+2]]-Gate;
                    if (west.Remove(a,b,c) || east.Remove(a,b,c)) continue;
                    keep.Add(ids[i]); keep.Add(ids[i+1]); keep.Add(ids[i+2]);
                }
                if (!west.Valid() || !east.Valid() || keep.Count != 6682*3) return false;
                Add(west);
                Add(east);
                return points.Count < 65535;
            }

            // sRGB and gloss. The dark line post shares the original paint hue.
            static readonly Color32 Post = new Color32(61,71,70,117);
            static readonly Color32 Edge = new Color32(83,88,84,157);
            static readonly Color32 Return = new Color32(40,42,40,64);
            static readonly Color32 Face = new Color32(113,63,49,114);
            static readonly Color32 Lip = new Color32(78,49,42,82);
            static readonly Color32 Fold = new Color32(132,86,65,156);
            static readonly Color32 Strap = new Color32(100,78,62,123);
            static readonly Color32 Toe = new Color32(71,48,40,63);
            static readonly Color32 Weld = new Color32(112,88,69,145);
            Run run;

            void Add(Run line)
            {
                run = line;
                for (int i=5; i<=line.last; ++i)
                {
                    int left = line.sign < 0 ? i : i-1, right = left+line.sign;
                    Panel(line.X(left), line.Grade(left), line.X(right), line.Grade(right));
                }
                for (int i=4; i<=line.last; ++i)
                {
                    float x = line.X(i), y = line.Grade(i);
                    if (i > 4 && i < line.last) Upright(x,y);
                    int end = i == 4 ? line.sign : i == line.last ? -line.sign : 0;
                    Band(x,y+.395f,end);
                    Band(x,y+1.455f,end);
                }
            }

            Vector3 P(float x, float y, float z) => Gate + run.east*x + Vector3.up*y + run.street*z;

            void Vertex(Vector3 p, Vector3 n, Color32 colour, Vector4 tex)
            {
                points.Add(p); normals.Add(n); colours.Add(colour); uv.Add(tex);
            }

            void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Color32 colour)
            {
                int start = points.Count;
                Vector3 n = Vector3.Cross(b-a,c-a);
                n /= n.magnitude;
                Vertex(a,n,colour,Vector4.zero); Vertex(b,n,colour,Vector4.zero);
                Vertex(c,n,colour,Vector4.zero); Vertex(d,n,colour,Vector4.zero);
                Indices(steel,start);
            }

            static void Indices(List<int> ids, int start)
            {
                ids.Add(start); ids.Add(start+1); ids.Add(start+2);
                ids.Add(start); ids.Add(start+2); ids.Add(start+3);
            }

            void Tri(Vector3 a, Vector3 b, Vector3 c, Color32 colour)
            {
                Vector3 n = Vector3.Cross(b-a,c-a);
                n /= n.magnitude;
                Vertex(a,n,colour,Vector4.zero); Vertex(b,n,colour,Vector4.zero);
                Vertex(c,n,colour,Vector4.zero);
                int i = points.Count;
                steel.Add(i-3); steel.Add(i-2); steel.Add(i-1);
            }

            // Mitred, two-sided return with a recessed wire seat. All four corners
            // follow the actual end grades, including the fall towards the west.
            void Panel(float x0, float y0, float x1, float y1)
            {
                float slope = (y1-y0)/(x1-x0);
                float l = x0+.070f, r = x1-.070f;
                Vector3 Corner(int k, float insetX, float insetY, float z)
                {
                    float x = (k==0 || k==3) ? l+insetX : r-insetX;
                    float y = k<2 ? .24f+insetY : 1.61f-insetY;
                    return P(x, y0+(x-x0)*slope+y, z);
                }

                for (int k=0; k<4; k++)
                {
                    int next = (k+1)%4;
                    Vector3 a = Corner(k,0,0,-.018f), b = Corner(next,0,0,-.018f);
                    void Step(float x, float y, float z, Color32 colour)
                    {
                        Vector3 c = Corner(next,x,y,z), d = Corner(k,x,y,z);
                        Quad(a,b,c,d,colour);
                        a = d; b = c;
                    }
                    Step(0,0,.018f,Lip);
                    Step(.004f,.004f,.022f,Fold);
                    Step(.034f,.066f,.022f,Face);
                    Step(.038f,.070f,.018f,Fold);
                    Step(.038f,.070f,.008f,Lip);
                    Step(.044f,.076f,.008f,Toe);
                    Step(.046f,.078f,.006f,Fold);
                    Step(.046f,.078f,-.006f,Return);
                    Step(.044f,.076f,-.008f,Fold);
                    Step(.038f,.070f,-.008f,Toe);
                    Step(.038f,.070f,-.018f,Lip);
                    Step(.034f,.066f,-.022f,Fold);
                    Step(.004f,.004f,-.022f,Face);
                    Step(0,0,-.018f,Fold);
                    // A short raised seam on each face, seated inside the paint.
                    for (int face=-1; face<=1; face+=2)
                    {
                        var p = Corner(k,.009f,.01433f,face*.021f);
                        var q = Corner(k,.029f,.05567f,face*.021f);
                        Vector3 outwards = face*run.street;
                        Vector3 width = Vector3.Cross(outwards,q-p).normalized*.004f;
                        Vector3 ridge = outwards*.0045f;
                        Tri(p-width,p+ridge,p+width,Toe);
                        Tri(q-width,q+width,q+ridge,Toe);
                        Quad(p-width,p+width,q+width,q-width,Toe);
                        Quad(p+width,p+ridge,q+ridge,q+width,Weld);
                        Quad(p+ridge,p-width,q-width,q+ridge,Toe);
                    }
                }

                // The existing SchoolFenceWire shader takes panel metres plus signed
                // normalized extents. Overlap the lip by 2 mm to avoid light leaks.
                int first = points.Count;
                for (int k=0; k<4; k++)
                {
                    float u = k==0 || k==3 ? -1 : 1, v = k<2 ? -1 : 1;
                    Vertex(Corner(k,.044f,.076f,0), run.street, Face,
                           new Vector4(u*((r-l)*.5f-.044f), v*.609f, u, v));
                }
                Indices(wire,first);
            }

            // Chamfered square tube with a pressed, shallow lid. Use one continuous
            // skin down to the original buried cut, without an extra post inside.
            void Upright(float x, float grade)
            {
                Vector3 Ring(int i, float y, float half)
                {
                    float a = half-.005f;
                    float dx = i==0 || i==7 ? -half : i==1 || i==6 ? -a :
                               i==2 || i==5 ? a : half;
                    float z = i==1 || i==2 ? -half : i==0 || i==3 ? -a :
                              i==4 || i==7 ? a : half;
                    return P(x+dx,grade+y,z);
                }
                for (int i=0; i<8; i++)
                {
                    int j = (i+1)%8;
                    Vector3 a = Ring(i,-.27f,.050f), b = Ring(j,-.27f,.050f);
                    Tri(P(x,grade-.27f,0),a,b,Return);
                    void Rise(float y, float half, Color32 colour)
                    {
                        Vector3 c = Ring(i,y,half), d = Ring(j,y,half);
                        Quad(a,c,d,b,colour);
                        a = c; b = d;
                    }
                    Rise(1.778f,.050f,(i&1)==0 ? Edge : Post);
                    Rise(1.790f,.050f,Return);
                    Rise(1.793f,.058f,Return);
                    Rise(1.805f,.058f,Post);
                    Rise(1.812f,.051f,Edge);
                    Tri(P(x,grade+1.817f,0),b,a,Post);
                }
            }

            // A bent splice crosses the recessed jambs. Its rolled bead closes
            // down into each jamb. End stations carry only the inward half.
            void Band(float x, float y, int end)
            {
                Vector3 a = default, b = default, c = default, d = default;
                const float h = .030f;
                void Slice(float dx, float back, float front, Color32 colour, bool start=false)
                {
                    var e = P(x+dx,y-h,back);
                    var f = P(x+dx,y+h,back);
                    var g = P(x+dx,y+h,front);
                    var k = P(x+dx,y-h,front);
                    if (start) Quad(e,k,g,f,Toe);
                    else
                    {
                        Quad(a,b,f,e,Return);
                        Quad(b,c,g,f,colour);
                        Quad(c,d,k,g,colour);
                        Quad(d,a,e,k,Toe);
                    }
                    a = e; b = f; c = g; d = k;
                }
                if (end <= 0)
                {
                    Slice(-.103f,.020f,.024f,Toe,true);
                    Slice(-.099f,.020f,.031f,Toe);
                    Slice(-.095f,.020f,.028f,Weld);
                    Slice(-.081f,.020f,.028f,Strap);
                    Slice(-.043f,.049f,.057f,Fold);
                }
                else Slice(-.014f,.049f,.057f,Strap,true);
                if (end >= 0)
                {
                    Slice(.043f,.049f,.057f,Strap);
                    Slice(.081f,.020f,.028f,Fold);
                    Slice(.095f,.020f,.028f,Strap);
                    Slice(.099f,.020f,.031f,Weld);
                    Slice(.103f,.020f,.024f,Toe);
                }
                else Slice(.014f,.049f,.057f,Strap);
                Quad(a,b,c,d,Toe);
            }
        }
    }
}

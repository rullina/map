using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Private School40 variant. All dimensions in metres. Keep the closed shell,
    // underside, panes, tyre cylinders, bumpers and unlettered plates in place.
    internal static class SchoolCars
    {
        const int Coal = 4, Hub = 5, Lamp = 6, White = 7, Navy = 8, Plate = 9,
                  Silver = 10, Tail = 11, Rubber = 12, Glass = 13;
        static readonly string[] Names = {
            "car_charcoal", "car_hub", "car_lamp", "car_light", "car_navy",
            "car_plate", "car_silver", "car_tail", "car_tyre", "car_window"
        };
        static readonly int[] Paint = { White, Silver, Navy, Silver, White, Coal };
        static readonly Vector3 Y = Vector3.up;

        // The offsets below refer only to this Q01M v1 snapshot. Check the ordered
        // render indices AND their local positions before touching any submesh.
        static bool Matches(Mesh mesh, string[] keys, Vector3[] v, int[][] src)
        {
            uint tag = 2166136261u;
            void Mix(int bits) => tag = unchecked((tag ^ (uint)bits) * 16777619u);
            for (int i = Coal; i <= Glass; ++i)
            {
                if (keys[i] != Names[i-Coal]) return false;
                src[i] = mesh.GetTriangles(i);
                foreach (int k in src[i])
                {
                    Vector3 p = v[k];
                    Mix(k);
                    Mix(BitConverter.SingleToInt32Bits(p.x));
                    Mix(BitConverter.SingleToInt32Bits(p.y));
                    Mix(BitConverter.SingleToInt32Bits(p.z));
                }
            }
            return tag == 0xf12dd8b9u;
        }

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q01_optional" || keys == null || keys.Length != 18 ||
                owned == null || part.transform.Find("School car fittings")) return;
            var filter = part.GetComponent<MeshFilter>();
            var renderer = part.GetComponent<MeshRenderer>();
            Mesh mesh = filter ? filter.sharedMesh : null;
            if (!mesh || !renderer || !mesh.isReadable || mesh.vertexCount != 21829 ||
                mesh.subMeshCount != keys.Length) return;
            Material[] mats = renderer.sharedMaterials;
            if (mats.Length != keys.Length) return;
            for (int i = Coal; i <= Glass; i++) if (!mats[i]) return;
            var src = new int[keys.Length][];
            var v = mesh.vertices;
            if (!Matches(mesh, keys, v, src)) return;

            var batch = new Batch();
            for (int car = 0; car < Paint.Length; ++car)
                new Fittings(batch, car, v, src[Glass], src[Hub]).Build();
            batch.Attach(part, mats, owned);

            // Keep each shell's 78 triangles. Exchange only the two box mirrors.
            // car_tyre has the floor, bumpers, pillars and wheels interleaved.
            // Keep the inward-facing hub disks under the chassis.
            void Keep(int slot, int stride, Func<int,bool> include)
            {
                var ids = new List<int>(src[slot].Length);
                for (int t = 0; t < src[slot].Length; t += 3)
                {
                    if (!include(t / 3 % stride)) continue;
                    ids.Add(src[slot][t]);
                    ids.Add(src[slot][t+1]);
                    ids.Add(src[slot][t+2]);
                }
                mesh.SetTriangles(ids, slot, false);
            }
            foreach (int paint in new[] { Coal, White, Navy, Silver })
                Keep(paint, 102, t => t < 78);
            Keep(Rubber, 230, t => (t < 18 || t >= 30) && (t < 130 || t >= 142));
            Keep(Hub, 80, t => t/10 == 1 || t/10 == 3 || t/10 == 4 || t/10 == 6);
            mesh.SetTriangles(Array.Empty<int>(), Lamp, false);
            mesh.SetTriangles(Array.Empty<int>(), Tail, false);
        }

        sealed class Batch
        {
            readonly List<Vector3> points = new List<Vector3>(56000);
            readonly List<Vector3> normals = new List<Vector3>(56000);
            readonly List<int>[] ids = new List<int>[Glass+1];

            // Compute normals after the reflected XZ transform. Orient each face
            // toward its own outside direction, including the mirrored corners.
            public void Face(int key, Vector3 outside, Vector3 a, Vector3 b, Vector3 c, Vector3? d = null)
            {
                Vector3 normal = Vector3.Cross(b-a,c-a);
                if (d.HasValue) normal += Vector3.Cross(c-a,d.Value-a);
                float area = normal.magnitude;
                if (area < 1e-8f) throw new InvalidOperationException("School car face has no area");
                bool flip = Vector3.Dot(normal,outside) < 0;
                normal *= (flip ? -1f : 1f) / area;
                var tri = ids[key] ??= new List<int>();
                int k = points.Count;
                points.Add(a); points.Add(b); points.Add(c);
                normals.Add(normal); normals.Add(normal); normals.Add(normal);
                tri.Add(k); tri.Add(flip ? k+2 : k+1); tri.Add(flip ? k+1 : k+2);
                if (!d.HasValue) return;
                points.Add(d.Value); normals.Add(normal);
                tri.Add(k); tri.Add(flip ? k+3 : k+2); tri.Add(flip ? k+2 : k+3);
            }

            // Share adjacent sectors and their radial normals within each turned
            // surface. Keep sharp profile changes at the bead and rim flanges.
            public void Turn(int key, Vector3 centre, Vector3 axis, Vector3[] rays,
                             float ro, float xo, float ri, float xi)
            {
                var tri = ids[key] ??= new List<int>();
                int k = points.Count;
                bool flip = Vector3.Dot(Vector3.Cross(rays[0],rays[1]),axis) < 0;
                for (int i = 0; i < rays.Length; ++i)
                {
                    Vector3 u = rays[i];
                    Vector3 normal = (axis*(ro-ri) + u*(xi-xo)).normalized;
                    points.Add(centre + axis*xo + u*ro);
                    points.Add(centre + axis*xi + u*ri);
                    normals.Add(normal); normals.Add(normal);
                    int a = k+2*i, d = k+2*((i+1)%rays.Length);
                    if (flip) (a,d) = (d,a);
                    tri.Add(a); tri.Add(d); tri.Add(d+1);
                    tri.Add(a); tri.Add(d+1); tri.Add(a+1);
                }
            }

            public void Cap(int key, Vector3 outside, Vector3 c, Vector3[] rim, float scale)
            {
                var tri = ids[key] ??= new List<int>();
                int k = points.Count;
                Vector3 normal = Vector3.Cross(rim[0],rim[1]).normalized;
                bool flip = Vector3.Dot(normal,outside) < 0;
                if (flip) normal = -normal;
                for (int i = 0; i < rim.Length; ++i)
                {
                    points.Add(c + rim[i]*scale);
                    normals.Add(normal);
                    if (i < 2) continue;
                    tri.Add(k);
                    tri.Add(flip ? k+i : k+i-1);
                    tri.Add(flip ? k+i-1 : k+i);
                }
            }

            public void Attach(GameObject part, Material[] shared, List<Mesh> owned)
            {
                var detail = new Mesh {
                    name = "Q01 parking trim",
                    indexFormat = points.Count < 65535 ? IndexFormat.UInt16 : IndexFormat.UInt32
                };
                owned.Add(detail);
                detail.SetVertices(points);
                detail.SetNormals(normals);
                var mats = new List<Material>();
                for (int i = Coal; i <= Glass; ++i)
                    if (ids[i] != null) mats.Add(shared[i]);
                detail.subMeshCount = mats.Count;
                var child = new GameObject("School car fittings") { layer = part.layer, isStatic = true };
                child.transform.SetParent(part.transform, false);
                child.AddComponent<MeshFilter>().sharedMesh = detail;
                var mr = child.AddComponent<MeshRenderer>();
                mr.sharedMaterials = mats.ToArray();
                var coat = new MaterialPropertyBlock();
                int slot = 0;
                for (int i = Coal; i <= Glass; ++i)
                {
                    if (ids[i] == null) continue;
                    detail.SetTriangles(ids[i], slot, false);
                    // Only this renderer gets these highlights. No material instances.
                    if (i != Rubber && shared[i].HasProperty("_Smoothness"))
                    {
                        coat.Clear();
                        coat.SetFloat("_Smoothness", i == Glass ? .81f : i == Hub ? .51f : .44f);
                        if (i == Hub || i == Glass) coat.SetFloat("_Metallic", i == Hub ? .48f : .17f);
                        mr.SetPropertyBlock(coat, slot);
                    }
                    slot++;
                }
                detail.RecalculateBounds();
            }
        }

        sealed class Fittings
        {
            readonly Batch b;
            readonly int car, paint;
            readonly Vector3[] panes = new Vector3[16], hubs = new Vector3[4];
            readonly Vector3 origin, right, forward;
            readonly float length;

            public Fittings(Batch batch, int index, Vector3[] v, int[] glass, int[] hub)
            {
                b = batch;
                car = index;
                paint = Paint[index];
                // Pane order: rear, +side, windscreen, -side. Local positions
                // already include the bay heading. The parent supplies world origin.
                for (int p = 0; p < 4; p++)
                {
                    int k = index*24 + p*6;
                    panes[p*4]   = v[glass[k]];
                    panes[p*4+1] = v[glass[k+1]];
                    panes[p*4+2] = v[glass[k+2]];
                    panes[p*4+3] = v[glass[k+5]];
                    int cap = index*240 + (p*2 + (p >= 2 ? 1 : 0))*30;
                    // First vertex and its opposite on the original twelve-gon.
                    hubs[p] = (v[hub[cap]] + v[hub[cap+14]])*.5f;
                }
                var back = (panes[0]+panes[1])*.5f;
                var nose = (panes[8]+panes[9])*.5f;
                right = (panes[1]-panes[0]).normalized;
                forward = Vector3.Cross(Y,right);
                length = Vector3.Dot(nose-back,forward) / 2.91f;
                origin = back + forward*(1.65f*length) - Y*.91f;
            }

            Vector3 P(float x, float y, float z) => origin + right*x + Y*y + forward*(length*z);

            public void Build()
            {
                for (int p = 0; p < 4; p++) Pane(p*4);
                for (int side = -1; side <= 1; side += 2)
                {
                    Side(side);
                    Mirror(side);
                    Wheel(side, hubs[side < 0 ? 0 : 2]);
                    Wheel(side, hubs[side < 0 ? 1 : 3]);
                    End(side);
                }
            }

            // Octagonal pressed insert, with a return to the supporting panel
            // and a narrow chamfer. h and v are half axes, z faces the viewer.
            void Pad(int body, int face, Vector3 c, Vector3 h, Vector3 v, Vector3 z,
                     float depth, float bevel, float clip = .24f)
            {
                float hc = Mathf.Min(clip,clip*v.magnitude/h.magnitude);
                float vc = Mathf.Min(clip,clip*h.magnitude/v.magnitude);
                var ring = new[] {
                    -h*(1-hc)-v, h*(1-hc)-v, h-v*(1-vc), h+v*(1-vc),
                    h*(1-hc)+v, -h*(1-hc)+v, -h+v*(1-vc), -h-v*(1-vc)
                };
                float inset = 1 - Mathf.Min(.18f,bevel/Mathf.Min(h.magnitude,v.magnitude));
                for (int i = 0; i < 8; ++i)
                {
                    Vector3 a = ring[i], d = ring[(i+1)%8];
                    Vector3 p = c+a-z*bevel, q = c+d-z*bevel;
                    if (depth > bevel)
                        b.Face(body, a+d, c+a-z*depth, c+d-z*depth, q, p);
                    Vector3 pa = c+a*inset, pd = c+d*inset;
                    if (bevel > 0) b.Face(body,z,p,q,pd,pa);
                }
                b.Cap(face,z,c,ring,inset);
            }

            // A narrow solid strip, seated below the skin at its back.
            void Strip(int mat, Vector3 a, Vector3 d, Vector3 halfWidth, Vector3 depth)
            {
                Vector3 u = a-halfWidth, v = a+halfWidth, w = d+halfWidth, t = d-halfWidth;
                b.Face(mat, depth, u,v,w,t);
                b.Face(mat,-halfWidth, u,t,t-depth,u-depth);
                b.Face(mat, halfWidth, v,w,w-depth,v-depth);
                b.Face(mat, a-d, u,v,v-depth,u-depth);
                b.Face(mat, d-a, t,w,w-depth,t-depth);
            }


            void Pane(int p)
            {
                Vector3 a = panes[p], d = panes[p+1], e = panes[p+2], f = panes[p+3];
                Vector3 n = Vector3.Cross(d-a,e-a).normalized;
                Vector3 At(float x, float y, float h) =>
                    Vector3.Lerp(Vector3.Lerp(a,d,x),Vector3.Lerp(f,e,x),y) + n*h;
                bool side = p == 4 || p == 12;
                float dx = side ? .013f : .021f;
                float dy = side ? .048f : .041f;
                Vector3[] Loop(float scale, float h)
                {
                    float x = dx*scale, y = dy*scale;
                    return new[] { At(x,y,h), At(1-x,y,h), At(1-x,1-y,h), At(x,1-y,h) };
                }
                var outer = Loop(0,-.002f);
                var roll = Loop(.36f,.013f);
                var gasket = Loop(1,.006f);
                for (int i = 0; i < 4; ++i)
                {
                    int k = (i+1)%4;
                    b.Face(Rubber,n,outer[i],outer[k],roll[k],roll[i]);
                    b.Face(Rubber,n,roll[i],roll[k],gasket[k],gasket[i]);
                }
                // A small transverse crown catches the daylight as the eye moves.
                // The perimeter uses the very same points as the reveal.
                Vector3 Crown(float u, float v) =>
                    At(dx+(1-2*dx)*u,dy+(1-2*dy)*v,.006f+.010f*16*u*(1-u)*v*(1-v));
                for (int i = 0; i < 4; i++)
                {
                    float u = i*.25f, t = u+.25f;
                    for (int j = 0; j < 2; j++)
                    {
                        float y = j*.5f;
                        b.Face(Glass,n,Crown(u,y),Crown(t,y),Crown(t,y+.5f),Crown(u,y+.5f));
                    }
                }
                if (side)
                {
                    int s = p == 4 ? 1 : -1;
                    var foot = P(s*.840f,.910f,-.25f);
                    var head = P(s*.715f,1.410f,-.25f);
                    Strip(Rubber,foot+n*.021f,head+n*.021f,forward*(.044f*length),n*.024f);
                    Strip(Coal,foot+n*.024f,head+n*.024f,forward*(.026f*length),n*.004f);
                    // Bright lower lip on the rubber channel.
                    Strip(Hub,At(.01f,.011f,.015f),At(.99f,.011f,.015f),
                          (Y-right*(.25f*s))*.0045f,n*.014f);
                }
                else if (p == 8)
                {
                    Vector3 across = (f-a).normalized;
                    for (int i = 0; i < 2; ++i)
                    {
                        float x = .065f+.456f*i;
                        Strip(Rubber,At(x,.115f,.023f),At(x+.406f,.078f,.023f),
                              across*.008f,n*.015f);
                        Strip(Coal,At(x+.195f,.093f,.029f),At(x+.355f,.023f,.029f),
                              across*.008f,n*.020f);
                    }
                }
            }

            static float Width(float h) => h < .65f
                ? .824f + (h-.24f)*(.077f/.41f)
                : .901f - (h-.65f)*(.023f/.195f);

            void Side(int side)
            {
                Vector3 r = right*side;
                Vector3 At(float y, float z, float dx) => P(side*(Width(y)+dx),y,z);
                // Door cuts change slope exactly at the existing waist crease.
                void Cut(float za, float zb, float zc, float h)
                {
                    Vector3 a = At(h,za,.004f), d = At(.65f,zb,.004f), e = At(.844f,zc,.004f);
                    b.Face(Coal,r,a-forward*.005f,a+forward*.005f,d+forward*.005f,d-forward*.005f);
                    b.Face(Coal,r,d-forward*.005f,d+forward*.005f,e+forward*.005f,e-forward*.005f);
                    var top = P(side*.844f,.910f,zc);
                    b.Face(Coal,r,e-forward*.005f,e+forward*.005f,top+forward*.005f,top-forward*.005f);
                }
                Cut(-.90f,-1.070f,-1.180f,.385f);
                Cut(-.25f,-.25f,-.25f,.318f);
                Cut(.899f,.954f,1.005f,.318f);
                // Rolled sill, edge shadow and an interrupted side rubbing strip.
                Strip(Rubber,At(.259f,-.918f,.014f),At(.259f,.918f,.014f),
                      (Y+r*.188f)*.017f,r*.023f);
                Strip(paint,At(.296f,-.913f,.022f),At(.296f,.913f,.022f),
                      (Y+r*.188f)*.019f,r*.027f);
                foreach (int door in new[] { -1, 1 })
                {
                    float start = door < 0 ? -.936f : -.241f;
                    float end = door < 0 ? -.259f : .927f;
                    Strip(Coal,At(.478f,start,.014f),At(.478f,end,.014f),
                          (Y+r*.188f)*.019f,r*.019f);
                    Strip(paint,At(.506f,start,.014f),At(.506f,end,.014f),
                          (Y+r*.188f)*.008f,r*.018f);
                    float z = door < 0 ? -.930f : -.095f;
                    var seat = At(.761f,z,.006f);
                    var y = Y-r*.118f;
                    Pad(Coal,Rubber,seat,forward*.091f,y*.021f,r,.009f,.004f,.65f);
                    Pad(paint,paint,seat+r*.024f+Y*.007f,forward*.079f,y*.012f,r,.022f,.005f,.8f);
                }
                // Thin highlight where the shoulders roll into the belt line.
                void Belt(float start, float end) =>
                    Strip(paint,At(.829f,start,.010f),At(.829f,end,.010f),
                          (Y-r*.118f)*.011f,r*.013f);
                Belt(-1.73f,-1.180f);
                Belt(-1.162f,-.256f);
                Belt(-.244f,.994f);
                Belt(1.007f,1.78f);
                Pad(Hub,Lamp,At(.732f,1.661f,.008f),forward*.051f,(Y-r*.118f)*.016f,
                    r,.013f,.004f,.66f);
            }

            void Mirror(int side)
            {
                Vector3 r = right*side, outwards = -forward;
                // Sail plate and neck close the gap between the former box and
                // the sloped door pane. Keep the original tip at 1.0585 m.
                var a = P(side*.86f,.921f,.708f);
                var d = P(side*.86f,.921f,1.092f);
                var e = P(side*.81f,1.121f,.847f);
                b.Face(Rubber,r,a,d,e);
                b.Face(Rubber, -forward, a,e,e-r*.04f,a-r*.04f);
                b.Face(Rubber, forward, d,e,e-r*.04f,d-r*.04f);
                b.Face(Rubber,-Y,a,d,d-r*.04f,a-r*.04f);
                Pad(Rubber,Coal,P(side*.905f,1.013f,.819f),forward*.044f,Y*.023f,r,.113f,.008f);
                var c = P(side*.949f,1.036f,.737f);
                // Radiused body shell tapering to a smaller painted leading face.
                var h = r*.1095f;
                var v = Y*.051f;
                var front = c + forward*(.133f*length);
                Pad(paint,paint,front,h*.94f,v*.93f,forward,.097f,.029f,.62f);
                Pad(paint,Coal,c,h,v,outwards,.056f,.011f,.66f);
                Pad(Rubber,Glass,c+outwards*.005f,h*.85f,v*.81f,outwards,.007f,.003f,.70f);
            }


            void Wheel(int side, Vector3 hub)
            {
                Vector3 r = right*side;
                // hub is the centre of the original outer disk at |x|=.954.
                // The existing tyre face at .947 shows through the vent openings.
                Vector3 centre = hub-r*.954f;
                Vector3 Rad(float a) => Y*Mathf.Sin(a)+forward*Mathf.Cos(a);
                Vector3 Rim(float a, float radius, float offset) => centre + r*offset + Rad(a)*radius;

                // Follow the actual sloping flank. The inner ring disappears
                // behind the twelve-sided tyre. The crease tops out below .65.
                Vector3 Arch(float a, float radius, float lift)
                {
                    Vector3 u = Rad(a)*radius;
                    return centre + u + r*(Width(.29f+u.y)+lift);
                }
                for (int i = 0; i < 16; ++i)
                {
                    float a = -.121f + (Mathf.PI+.242f)*(i/16f);
                    float t = -.121f + (Mathf.PI+.242f)*((i+1)/16f);
                    b.Face(Rubber,r,Arch(a,.281f,.005f),Arch(t,.281f,.005f),
                           Arch(t,.328f,.006f),Arch(a,.328f,.006f));
                    b.Face(Rubber,-Rad((a+t)*.5f),Arch(a,.328f,.006f),Arch(t,.328f,.006f),
                           Arch(t,.328f,.052f),Arch(a,.328f,.052f));
                    b.Face(paint,r,Arch(a,.328f,.052f),Arch(t,.328f,.052f),
                           Arch(t,.341f,.049f),Arch(a,.341f,.049f));
                    b.Face(paint,r,Arch(a,.341f,.049f),Arch(t,.341f,.049f),
                           Arch(t,.358f,-.002f),Arch(a,.358f,-.002f));
                }

                for (int sign = -1; sign <= 1; sign += 2)
                {
                    float a = sign < 0 ? Mathf.PI+.121f : -.121f;
                    Vector3 n = forward*(sign*-.121f)-Y;
                    Vector3 inner = Arch(a,.328f,.006f), edge = Arch(a,.358f,-.002f);
                    b.Face(paint,n,inner,Arch(a,.328f,.052f),Arch(a,.341f,.049f),edge);
                }

                int slots = car == 2 || car == 5 ? 6 : 8;
                float step = 2*Mathf.PI/(slots*4);
                var rays = new Vector3[slots*4];
                for (int k = 0; k < rays.Length; ++k) rays[k] = Rad(k*step);
                void Band(int key, float ro, float xo, float ri, float xi) =>
                    b.Turn(key,centre,r,rays,ro,xo,ri,xi);
                // Rubber shoulder, bead seat, turned flange, recessed steel bowl.
                Band(Rubber,.289f,.946f,.274f,.954f);
                Band(Rubber,.274f,.954f,.214f,.959f);
                Band(Rubber,.214f,.959f,.190f,.952f);
                Band(Hub,.190f,.952f,.178f,.966f);
                Band(Plate,.178f,.966f,.168f,.966f);
                Band(Hub,.168f,.966f,.150f,.951f);
                Band(Hub,.092f,.966f,.079f,.960f);
                Band(Hub,.079f,.960f,.039f,.960f);
                Band(Coal,.039f,.960f,.033f,.968f);
                for (int i = 0; i < slots*4; ++i)
                {
                    float a = i*step, t = (i+1)*step;
                    if (i%4 < 2)
                    {
                        b.Face(Hub,r,Rim(a,.150f,.951f),Rim(t,.150f,.951f),
                               Rim(t,.092f,.966f),Rim(a,.092f,.966f));
                        // Return each edge into the dark background of a real cutout.
                        float q = i%4 == 0 ? a : t;
                        Vector3 n = (Y*Mathf.Cos(q)-forward*Mathf.Sin(q)) * (i%4 == 0 ? -1 : 1);
                        b.Face(Coal,n,Rim(q,.150f,.951f),Rim(q,.092f,.966f),
                               Rim(q,.092f,.946f),Rim(q,.150f,.946f));
                    }
                    else
                    {
                        b.Face(Hub,Rad((a+t)*.5f),Rim(a,.092f,.966f),Rim(t,.092f,.966f),
                               Rim(t,.092f,.946f),Rim(a,.092f,.946f));
                        b.Face(Coal,-Rad((a+t)*.5f),Rim(a,.150f,.951f),Rim(t,.150f,.951f),
                               Rim(t,.150f,.946f),Rim(a,.150f,.946f));
                    }
                    b.Face(Plate,r,centre+r*.970f,Rim(a,.033f,.968f),Rim(t,.033f,.968f));
                }
                var hex = new Vector3[6];
                for (int k = 0; k < 6; ++k) hex[k] = Rad(k*Mathf.PI/3)*.011f;
                for (int i = 0; i < 4; ++i)
                {
                    Vector3 bolt = Rim(Mathf.PI*(.25f+i*.5f),.061f,.967f);
                    for (int k = 0; k < 6; ++k)
                    {
                        Vector3 a = hex[k], d = hex[(k+1)%6];
                        b.Face(Rubber,r,bolt+a-r*.008f,bolt+d-r*.008f,
                               bolt+d*.66f,bolt+a*.66f);
                    }
                    b.Cap(Coal,r,bolt,hex,.66f);
                }
            }

            void End(int end)
            {
                bool front = end > 0;
                Vector3 n = forward*end;
                float z = front ? 2.17f : -2.15f;
                Vector3 At(float x, float y, float depth) => P(x,y,z)+n*depth;
                // Unmarked plate in its own recessed surround. Keep the existing
                // blank panel visible and seat its reverse against the apron.
                var plate = P(0,.515f,end*2.194f);
                Pad(Rubber,Coal,plate,right*.245f,Y*.060f,n,.112f,.005f);
                foreach (int s in new[] { -1,1 })
                {
                    Pad(Coal,Hub,P(s*.206f,.518f,end*2.208f),right*.006f,Y*.006f,n,.006f,.001f,.72f);
                    // Pressed seam on the hood or boot lid, following its slope.
                    var basePoint = P(s*.606f,.849f,front ? 2.08f : -2.07f);
                    var upper = P(s*.598f,.914f,front ? 1.26f : -1.65f);
                    Strip(Coal,basePoint,upper,right*.0045f,Y*.008f);
                    Vector3 lat = right*s;
                    // Taper each lamp around the corner. Recesses cut across the
                    // face of the lens, never across the adjacent body panel.
                    float width = front ? .179f : .159f;
                    var c = At(s*.602f,.665f,.018f);
                    var h = (lat-n*.108f)*width;
                    var y = Y-n*.188f;
                    Pad(paint,Rubber,c,h,y*.080f,n,.144f,.007f,.32f);
                    if (front)
                    {
                        Pad(Hub,Lamp,c+n*.009f-h*.205f,h*.726f,y*.064f,n,.011f,.005f,.36f);
                        Pad(Hub,Plate,c+n*.008f+h*.733f,h*.170f,y*.059f,n,.011f,.004f,.42f);
                        Strip(Plate,c+n*.014f-h*.85f-y*.025f,c+n*.014f+h*.448f-y*.025f,
                              y*.006f,n*.007f);
                    }
                    else
                    {
                        Pad(Tail,Tail,c+n*.010f,h*.923f,y*.065f,n,.012f,.005f,.30f);
                        Strip(Coal,c+n*.014f-h*.870f-y*.011f,c+n*.014f+h*.870f-y*.011f,
                              y*.005f,n*.006f);
                        Pad(Hub,Plate,c+n*.017f-h*.525f-y*.035f,h*.296f,y*.015f,n,.009f,.003f,.36f);
                    }
                    // Shallow lower corner ends on the original bumper.
                    Pad(Coal,Rubber,P(s*.728f,.365f,end*2.169f),right*.049f,Y*.052f,n,.161f,.012f,.57f);
                }
                if (front)
                {
                    Pad(Rubber,Rubber,At(0,.665f,.014f),right*.397f,Y*.077f,n,.102f,.009f,.42f);
                    for (int k = -1; k <= 1; ++k)
                    {
                        float y = .666f + k*.036f;
                        Strip(k == 1 ? Hub : Coal,At(-.359f,y,.024f),At(.359f,y,.024f),Y*.006f,n*.014f);
                    }
                }
                else
                {
                    // Boot release and the lower return below the deck edge.
                    Pad(Coal,Rubber,At(0,.637f,.012f),right*.094f,Y*.016f,n,.028f,.004f,.5f);
                    Strip(Coal,P(-.604f,.795f,-2.094f),P(.604f,.795f,-2.094f),
                          (Y-n*.41f)*.0035f,n*.012f);
                }
            }
        }
    }
}

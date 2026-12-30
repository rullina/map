using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // School40 private preview. Only a child uses these buffers and receives this component.
    internal sealed class SchoolEdges : MonoBehaviour
    {
        const string Child = "U44 ground transitions";
        const int Slots = 8;
        const float Corridor = 5.8f;
        static readonly string[] Keys = { "gravel_road", "road_shoulder", "terrain_grass", "sidewalk_grey" };
        static readonly string[] Maps = { "_Gravel", "_Soil", "_Turf", "_Walk" };
        // Widths include a guard for the smaller alpha support in the shader.
        static readonly float[] Radius = { .54f, .46f, .38f };

        // Subsequence of the School40 walk. Used only to select seams, never to draw a road.
        static readonly Vector2[] Path = {
            new(-1098.6762f,-627.2074f), new(-937.7455f,-577.5589f), new(-909.4998f,-572.8056f),
            new(-894.5285f,-568.1079f), new(-883.2397f,-564.6013f), new(-823.8555f,-546.1000f),
            new(-793.1647f,-536.5043f), new(-786.1416f,-543.2502f), new(-781.7344f,-551.6660f),
            new(-779.7960f,-564.1783f), new(-764.8660f,-616.4985f), new(-757.3892f,-644.5732f),
            new(-729.1965f,-742.7459f), new(-712.9232f,-738.2152f), new(-649.8919f,-718.6619f),
            new(-635.6000f,-718.0000f)
        };

        // Convex inner guard of U26 polygon_xz on these two tiles. All three vertices
        // must be inside. No clipped, retriangulated or offset depth proxies.
        static bool Inside(Vector2 p) =>
            p.x >= -1069 && p.x <= -610 && p.y >= -806 && p.y <= -506 &&
            p.y >= .30f * (p.x + 722) - 761;

        static float DistanceSq(Vector2 p, Vector2 a, Vector2 b)
        {
            var line = b - a;
            var v = p - a;
            float t = Mathf.Clamp01(Vector2.Dot(v,line) / Mathf.Max(line.sqrMagnitude,1e-12f));
            return (v - line*t).sqrMagnitude;
        }

        static bool NearRoute(Vector2 p)
        {
            for (int i=1; i<Path.Length; i++)
                if (DistanceSq(p,Path[i-1],Path[i]) < Corridor*Corridor) return true;
            return false;
        }

        static Vector2 Trim(Vector2 from, Vector2 to)
        {
            for (int i=0; i<14; i++)
            {
                var mid = (from + to) * .5f;
                if (NearRoute(mid)) from=mid;
                else to=mid;
            }
            return from;
        }

        readonly struct Border
        {
            readonly Vector2 a, b, min, max;
            readonly float r2;
            public Vector4 Packed => new(a.x,a.y,b.x-a.x,b.y-a.y);

            public Border(Vector2 start, Vector2 end, float radius)
            {
                a=start;
                b=end;
                min=Vector2.Min(a,b)-Vector2.one*radius;
                max=Vector2.Max(a,b)+Vector2.one*radius;
                r2=radius*radius;
            }

            bool NearSide(Vector2 p,Vector2 q) =>
                DistanceSq(p,a,b) <= r2 || DistanceSq(a,p,q) <= r2 || DistanceSq(b,p,q) <= r2;

            public bool Touches(Vector2 low,Vector2 high,Vector2 p,Vector2 q,Vector2 r) =>
                low.x<=max.x && low.y<=max.y && high.x>=min.x && high.y>=min.y &&
                (NearSide(p,q) || NearSide(q,r) || NearSide(r,p));
        }

        static List<Border>[] FindBorders(Vector3[] vertices, Vector2[] world, int[][] faces)
        {
            var result = new[] { new List<Border>(),new List<Border>(),new List<Border>() };
            // Q01M duplicates vertices between faces. Weld for lookups only, in exact local XYZ.
            var seen = new Dictionary<(Vector3,Vector3),int>(vertices.Length);
            for (int k=0; k<faces.Length; k++)
            {
                var ids = faces[k];
                for (int i=0; i<ids.Length; i++)
                {
                    int u=ids[i], v=ids[i%3==2 ? i-2 : i+1];
                    var l=vertices[u];
                    var r=vertices[v];
                    var pair = l.x<r.x || (l.x==r.x && l.z<r.z) ? (l,r) : (r,l);
                    if (!seen.TryGetValue(pair,out int previous))
                    {
                        seen.Add(pair,k);
                        continue;
                    }
                    // Consecutive entries in Keys are the three approved material pairs.
                    if (k!=previous+1) continue;
                    var a=world[u];
                    var b=world[v];
                    bool keepA=NearRoute(a), keepB=NearRoute(b);
                    if (!keepA && !keepB) continue;
                    if (!keepA) a=Trim(b,a);
                    if (!keepB) b=Trim(a,b);
                    if ((a-b).sqrMagnitude < 1e-10f) continue;
                    result[previous].Add(new Border(a,b,Radius[previous]));
                }
            }
            return result;
        }

        // Each tile loads independently. Include the other tile's finite contacts within
        // Radius of x=-769 for distance queries only. A shoulder ends beside the crossing
        // without intersecting the cut, so extending just the four through lines is wrong.
        // World XZ from FindBorders on 57166ad9. No neighbor vertices are emitted.
        static void IncludeNeighbor(List<Border>[] seams, bool west)
        {
            void Add(int k,float x,float z,float x2,float z2) =>
                seams[k].Add(new Border(new Vector2(x,z),new Vector2(x2,z2),Radius[k]));
            if (west)
            {
                Add(0,-768.817749f,-591.717285f,-769.000000f,-591.078613f);
                Add(0,-769.000000f,-612.944092f,-768.595764f,-614.360657f);
                Add(0,-765.943848f,-601.788574f,-768.817749f,-591.717285f);
                Add(1,-768.141785f,-591.717285f,-769.000000f,-588.709900f);
                Add(1,-768.777710f,-616.091858f,-768.384766f,-617.468994f);
                Add(2,-768.777710f,-616.091858f,-769.000000f,-616.017822f);
            }
            else
            {
                Add(0,-769.000000f,-591.078613f,-769.965820f,-587.693909f);
                Add(0,-769.271729f,-611.991882f,-769.000000f,-612.944092f);
                Add(0,-770.601196f,-607.332947f,-769.271729f,-611.991882f);
                Add(1,-769.947693f,-611.991882f,-769.342651f,-614.112000f);
                Add(1,-769.019897f,-588.640198f,-773.927307f,-571.442749f);
                Add(1,-769.000000f,-588.709900f,-769.019897f,-588.640198f);
                Add(2,-771.813110f,-613.289429f,-769.342651f,-614.112000f);
                Add(2,-769.000000f,-616.017822f,-771.248108f,-615.269287f);
            }
        }

        static Mesh Build(Vector3 origin, Mesh source, int[][] faces, List<Mesh> owned)
        {
            var v=source.vertices;
            var world=new Vector2[v.Length];
            for (int i=0; i<v.Length; i++)
                world[i]=new Vector2(v[i].x+origin.x,v[i].z+origin.z);
            var seams=FindBorders(v,world,faces);
            IncludeNeighbor(seams,origin.x < -769);
            var pos=new List<Vector3>();
            var header=new List<Color32>();
            var packed=new Vector4[Slots];
            var stream=new List<Vector4>[Slots];
            for (int j=0; j<Slots; j++) stream[j]=new List<Vector4>();
            for (int k=0; k<faces.Length; k++)
            {
                var ids=faces[k];
                for (int i=0; i<ids.Length; i+=3)
                {
                    var a=world[ids[i]];
                    var b=world[ids[i+1]];
                    var c=world[ids[i+2]];
                    if (!Inside(a) || !Inside(b) || !Inside(c)) continue;
                    var lo=Vector2.Min(a,Vector2.Min(b,c));
                    var hi=Vector2.Max(a,Vector2.Max(b,c));
                    int count=0, split=0;
                    // Include nearby segments beyond the direct neighbor. A long skinny
                    // face must still get the same distance on its other diagonal.
                    for (int kind=Math.Max(0,k-1); kind<=Math.Min(2,k); kind++)
                    {
                        foreach (var seam in seams[kind])
                        {
                            if (!seam.Touches(lo,hi,a,b,c)) continue;
                            if (count==Slots) return null; // Fail closed on an incompatible mesh.
                            packed[count++]=seam.Packed;
                        }
                        if (kind==k-1) split=count;
                    }
                    if (count==0) continue;
                    // r = preceding seam count, g = total, b = surface. Each original
                    // triangle is emitted once, regardless of the number of contacts.
                    var data=new Color32((byte)split,(byte)count,(byte)k,255);
                    for (int j=0; j<3; j++)
                    {
                        pos.Add(v[ids[i+j]]);
                        header.Add(data);
                        for (int n=0; n<Slots; n++) stream[n].Add(n<count ? packed[n] : Vector4.zero);
                    }
                }
            }
            if (pos.Count==0 || pos.Count>ushort.MaxValue) return null;
            var mesh=new Mesh { name=Child };
            owned.Add(mesh);
            mesh.SetVertices(pos);
            mesh.SetColors(header);
            for (int n=0; n<Slots; n++) mesh.SetUVs(n,stream[n]);
            var indices=new int[pos.Count];
            for (int i=0; i<indices.Length; i++) indices[i]=i;
            mesh.SetTriangles(indices,0);
            return mesh;
        }

        Material[] borrowed;
        Material instance;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || keys==null || owned==null || part.transform.Find(Child)) return;
            if (part.transform.rotation!=Quaternion.identity || part.transform.lossyScale!=Vector3.one) return;
            var origin=part.transform.position;
            if (part.name=="q05_ground") { if (origin!=new Vector3(-919,28,-656)) return; }
            else if (part.name=="q16_ground") { if (origin!=new Vector3(-619,24,-656)) return; }
            else return;

            var source=part.GetComponent<MeshFilter>()?.sharedMesh;
            var materials=part.GetComponent<MeshRenderer>()?.sharedMaterials;
            if (!source || !source.isReadable || materials==null ||
                source.subMeshCount!=keys.Length || materials.Length!=keys.Length) return;
            var faces=new int[Keys.Length][];
            var surfaces=new Material[Keys.Length];
            for (int k=0; k<Keys.Length; k++)
            {
                int index=Array.IndexOf(keys,Keys[k]);
                if (index<0 || !materials[index] || !materials[index].HasProperty("_Grade")) return;
                faces[k]=source.GetTriangles(index);
                surfaces[k]=materials[index];
            }

            var mesh=Build(origin,source,faces,owned);
            if (!mesh) return;
            var child=new GameObject(Child) { layer=part.layer };
            child.SetActive(false);
            child.transform.SetParent(part.transform,false);
            child.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=child.AddComponent<MeshRenderer>();
            renderer.enabled=false;
            renderer.shadowCastingMode=ShadowCastingMode.Off;
            renderer.receiveShadows=true;
            child.AddComponent<SchoolEdges>().borrowed=surfaces;
            child.SetActive(true);
        }

        // The district builds inactive. Never allocate a material on a discarded group.
        void Awake()
        {
            var shader=Resources.Load<Shader>("SchoolEdges");
            if (!shader || !shader.isSupported || borrowed==null) return;
            instance=new Material(shader) { name=Child };
            for (int i=0; i<Maps.Length; i++)
            {
                var m=borrowed[i];
                instance.SetTexture(Maps[i],m.GetTexture("_BaseMap"));
                instance.SetTexture(Maps[i]+"N",m.GetTexture("_DetailNormal"));
                instance.SetTexture(Maps[i]+"A",m.GetTexture("_Arm"));
                instance.SetVector(Maps[i]+"Gain",m.GetVector("_Gain"));
                instance.SetFloat(Maps[i]+"Metres",m.GetFloat("_Metres"));
            }
            instance.SetTexture("_Grade",borrowed[0].GetTexture("_Grade"));
            instance.SetVector("_GradeUV",borrowed[0].GetVector("_GradeUV"));
            borrowed=null;
            var renderer=GetComponent<MeshRenderer>();
            renderer.sharedMaterial=instance;
            renderer.enabled=true;
        }

        void OnDestroy()
        {
            if (instance) Destroy(instance);
        }
    }
}

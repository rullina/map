using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;

namespace Tavda3D
{
    // Estimate based on the existing shell and openings of way 873129311.
    internal sealed class SchoolAcross : MonoBehaviour
    {
        const string Label = "Across painted lap study";
        const string Input = "66522CA6B7CB712C003A7D21295F56DC8DE924208891D7E44308745DFA42C722";
        Material finish;

        internal static void Install(GameObject part,string[] names,List<Mesh> owned)
        {
            if (!part || part.name!="q01_g2_nw_row") return;
            if (part.GetComponent<SchoolAcross>()) return;
            var filter=part.GetComponent<MeshFilter>();
            var original=filter.sharedMesh;
            var collider=part.GetComponent<MeshCollider>();
            if (!original || (collider && collider.sharedMesh==original) ||
                original.vertexCount!=5151 || original.subMeshCount!=22 || names.Length!=22 ||
                names[3]!="door_dark" || names[5]!="glass_s1" || names[16]!="trim_window_white" ||
                names[21]!="wall_wood_siding" ||
                (part.transform.position-new Vector3(-1289.299f,34.999f,-255.637f)).sqrMagnitude>.000001f)
                throw new InvalidDataException("Across: unexpected G2 source");
            var v=original.vertices;
            var sets=new int[22][];
            using(var stream=new MemoryStream(98304))
            using(var hash=SHA256.Create())
            using(var w=new BinaryWriter(stream))
            {
                foreach(var pt in v){w.Write(pt.x);w.Write(pt.y);w.Write(pt.z);}
                for(int i=0;i<sets.Length;i++)
                {
                    int[] ix=sets[i]=original.GetTriangles(i);
                    w.Write(ix.Length);
                    foreach(int j in ix)w.Write(j);
                }
                w.Flush();stream.Position=0;
                if(BitConverter.ToString(hash.ComputeHash(stream)).Replace("-","")!=Input)
                    throw new InvalidDataException("Across: recheck G2 wall and opening ranges");
            }

            var shader=Resources.Load<Shader>("SchoolAcross");
            if(!shader || !shader.isSupported)throw new InvalidDataException("SchoolAcross shader missing");
            var b=new Builder();

            b.Build(v,sets[21],sets[5],sets[3]);
            if (b.openings!=9 || b.doors!=1 || v.Length+b.pts.Count>=65535)
                throw new InvalidDataException("Across: opening or index budget mismatch");

            // Keep the same renderer for visibility controls. Its source mesh and
            // the independently built collision mesh are never modified.
            var render=Instantiate(original);
            owned.Add(render);
            render.name=Label;
            var points=new List<Vector3>(v);
            var normals=new List<Vector3>(original.normals);
            var colors=new List<Color32>(v.Length+b.pts.Count);
            var uv=new List<Vector2>(v.Length+b.pts.Count);
            var style=new List<Vector2>(v.Length+b.pts.Count);
            for(int i=0;i<v.Length;i++)
            {
                colors.Add(new Color32(255,255,255,255));
                uv.Add(Vector2.zero); style.Add(Vector2.zero);
            }
            points.AddRange(b.pts); normals.AddRange(b.normals);
            colors.AddRange(b.colors); uv.AddRange(b.uv); style.AddRange(b.style);
            render.SetVertices(points); render.SetNormals(normals);
            render.SetColors(colors); render.SetUVs(0,uv); render.SetUVs(1,style);
            render.subMeshCount=23;
            void Keep(int slot,int first,int count)
            {
                var kept=new List<int>(sets[slot]);
                kept.RemoveRange(first*3,count*3);
                render.SetTriangles(kept,slot,false);
            }
            Keep(21,28,10);
            Keep(5,176,18);
            Keep(16,880,90);
            for(int i=0;i<b.tris.Count;i++)b.tris[i]+=v.Length;
            render.SetTriangles(b.tris,22,true);
            var renderer=part.GetComponent<MeshRenderer>();
            var materials=renderer.sharedMaterials;
            Array.Resize(ref materials,23);
            var owner=part.AddComponent<SchoolAcross>();
            owner.finish=materials[22]=new Material(shader){name=Label};
            filter.sharedMesh=render;
            renderer.sharedMaterials=materials;
            Debug.Log($"[School40] Across G2 873129311: {b.openings} windows, {b.doors} entry, {b.tris.Count/3} triangles");
        }

        void OnDestroy()
        {
            if (!finish)return;
            if(Application.isPlaying)Destroy(finish);
            else DestroyImmediate(finish);
        }

        sealed class Builder
        {
            public readonly List<Vector3> pts=new List<Vector3>(5000), normals=new List<Vector3>(5000);
            public readonly List<Vector2> uv=new List<Vector2>(5000),style=new List<Vector2>(5000);
            public readonly List<Color32> colors=new List<Color32>(5000);
            public readonly List<int> tris=new List<int>(7500);
            public int openings,doors;

            const int Lap=0,Paint=1,Metal=2,Glass=3,Gable=4;
            const int Cream=0xE1DCCD, Sash=0xEEEDE3, Moss=0x5C6159, Zinc=0x878883;
            static readonly Vector3 up=Vector3.up;
            Vector3 start,along,outward;
            float seed;
            float X(Vector3 p)
            {
                Vector3 v=p-start;
                return v.x*along.x+v.z*along.z;
            }

            Vector3 At(float u,float v,float d) => start+along*u+up*v+outward*d;

            void Quad(int kind,int color,Vector3 a,Vector3 b,Vector3 c,Vector3 d)
            {
                int j=pts.Count;
                Vector3 normal=Vector3.Cross(b-a,c-a).normalized;
                var rgb=new Color32((byte)(color>>16),(byte)((color>>8)&255),(byte)(color&255),255);
                pts.Add(a);pts.Add(b);pts.Add(c);pts.Add(d);
                for(int k=0;k<4;k++){normals.Add(normal);colors.Add(rgb);style.Add(new Vector2(kind,seed));}
                uv.Add(new Vector2(0,0)); uv.Add(new Vector2(1,0));
                uv.Add(new Vector2(1,1)); uv.Add(new Vector2(0,1));
                tris.Add(j);tris.Add(j+1);tris.Add(j+2);
                tris.Add(j);tris.Add(j+2);tris.Add(j+3);
            }
            void Plane(int kind,int color,float l,float r,float y,float z,float d)
            {
                if(r-l<.0002f || z-y<.0002f)return;
                Quad(kind,color,At(l,y,d),At(r,y,d),At(r,z,d),At(l,z,d));
            }
            void Box(int kind,int color,float x,float w,float y,float z,float back,float face)
            {
                float l=x-w*.5f,r=x+w*.5f;
                Plane(kind,color,l,r,y,z,face);
                Quad(kind,color,At(l,y,back),At(l,y,face),At(l,z,face),At(l,z,back));
                Quad(kind,color,At(r,y,face),At(r,y,back),At(r,z,back),At(r,z,face));
                Quad(kind,color,At(l,z,face),At(r,z,face),At(r,z,back),At(l,z,back));
                Quad(kind,color,At(l,y,back),At(r,y,back),At(r,y,face),At(l,y,face));
            }


            void LapWall(float width,float height,int face)
            {
                const int courses=18;
                int spans=width>10?3:2;
                for(int row=0;row<courses;row++)
                {
                    float y=height*row/courses, top=height*(row+1)/courses;
                    float left=0;
                    for(int s=0;s<spans;s++)
                    {
                        float x=(s+1)*width/spans+((row*11+face*3+s*5)%7-3)*.29f;
                        float right=s==spans-1?width:x;
                        int k=(face*47+row*19+s*13)%67;
                        seed=(k+1)/69f;
                        int tint=0xB9B09F+(k%9-4)*0x010101;
                        Quad(Lap,tint,At(left,y,.023f),At(right,y,.023f),
                            At(right,top,.006f),At(left,top,.006f));
                        Quad(Paint,0x736C60,At(left,y,.006f),At(right,y,.006f),
                            At(right,y,.023f),At(left,y,.023f));
                        left=right;
                    }
                }
                seed=.4f;
                Box(Paint,0xCFC7B5,.043f,.18f,0,height,-.005f,.045f);
                Box(Paint,0xCFC7B5,width-.064f,.132f,0,height,-.004f,.041f);
                Box(Metal,0x858178,width*.5f,width-.268f,-.026f,.012f,-.002f,.043f);
            }

            void Window(Vector3 lower,Vector3 upper)
            {
                float left=X(upper),right=X(lower), x=(left+right)*.5f;
                float y=lower.y-start.y, h=upper.y-start.y, w=right-left;
                seed=(++openings*23%37)/37f;
                Plane(Glass,0x405865,left,right,y,h,.054f);
                foreach(float jamb in new[]{left,right})
                {
                    Box(Paint,Cream,jamb,.107f,y,h,.011f,.103f);
                    float edge=jamb==left?jamb+.060f:jamb-.060f;
                    Box(Paint,0xC6C0AC,edge,.022f,y+.036f,h-.036f,.053f,.081f);
                }
                Box(Paint,Sash,x,.064f,y+.035f,h-.035f,.053f,.094f);
                Box(Paint,Sash,x,w-.106f,y,y+.039f,.052f,.096f);
                Box(Paint,Sash,x,w-.106f,h-.039f,h,.052f,.096f);
                Box(Paint,Cream,x,w+.16f,h,h+.10f,.007f,.117f);
                Box(Metal,Zinc,x,w+.20f,h+.10f,h+.12f,.015f,.142f);
                Box(Paint,0xD2CBBA,x,w+.131f,y-.088f,y,.009f,.104f);
                Box(Metal,0xB4B5AB,x,w+.225f,y-.024f,y+.003f,.106f,.186f);
                Box(Metal,Zinc,x,w+.225f,y-.047f,y+.004f,.184f,.197f);
            }

            void Entry(Vector3 lower,Vector3 upper)
            {
                doors++;
                seed=.79f;
                float x=(X(lower)+X(upper))*.5f;
                float h=upper.y-start.y;
                // The original door leaf, roof and step are retained.
                foreach(float sign in new[]{-1f,1f})
                {
                    float jamb=x+sign*.537f;
                    Box(Paint,Moss,jamb,.106f,.033f,h,.008f,.141f);
                    Box(Paint,0x998F7B,jamb+sign*.064f,.023f,.034f,h,.028f,.111f);
                    float outer=x+sign*.665f;
                    Box(Metal,0x534D46,outer,.048f,1.80f,2.35f,.014f,.077f);
                    Box(Metal,0x534D46,outer,.048f,2.295f,2.35f,.077f,.939f);
                    float l=outer-.019f,r=outer+.019f;
                    Vector3 a=At(l,1.851f,.073f),b=At(r,1.851f,.073f);
                    Vector3 c=At(r,2.32f,.723f),d=At(l,2.32f,.723f);
                    Vector3 upBar=up*.051f;
                    Quad(Metal,0x574C43,a,b,c,d);
                    Quad(Metal,0x66584E,d+upBar,c+upBar,b+upBar,a+upBar);
                    Quad(Metal,0x574C43,a,d,d+upBar,a+upBar);
                    Quad(Metal,0x574C43,b,b+upBar,c+upBar,c);
                }
                Box(Paint,Moss,x,1.213f,h,h+.107f,.017f,.147f);
                Box(Metal,0x655F54,x,.95f,.038f,.164f,.105f,.124f);
                Box(Metal,0x8A8476,x+.35f,.059f,.893f,1.12f,.105f,.127f);
                Box(Metal,0xB1AEA1,x+.293f,.153f,1.041f,1.067f,.127f,.187f);
            }

            public void Build(Vector3[] v,int[] walls,int[] windows,int[] doorsIn)
            {
                int glass=176*3;
                for(int s=0;s<4;s++)
                {
                    int t=(28+s*2)*3;
                    start=v[walls[t+5]];
                    Vector3 span=v[walls[t]]-start;
                    along=span.normalized;
                    outward=Vector3.Cross(along,up);
                    LapWall(span.magnitude,v[walls[t+1]].y-start.y-.09f,s);
                    for(int j=0;j<(s==3?3:2);j++,glass+=6)
                        Window(v[windows[glass]],v[windows[glass+2]]);
                    if(s==1)Entry(v[doorsIn[300]],v[doorsIn[302]]);
                }
                // Retain the exact ridge, rake edges and winding of both gables.
                for(int i=36*3;i<38*3;i+=3)
                {
                    Vector3 a=v[walls[i]],b=v[walls[i+1]],c=v[walls[i+2]];
                    int t=pts.Count;
                    Vector3 n=Vector3.Cross(b-a,c-a).normalized;
                    pts.Add(a);pts.Add(b);pts.Add(c);
                    for(int j=0;j<3;j++)
                    {
                        normals.Add(n);colors.Add(new Color32(161,151,132,255));
                        style.Add(new Vector2(Gable,.3f));tris.Add(t+j);
                    }
                    uv.Add(new Vector2(0,0));uv.Add(new Vector2(1,0));uv.Add(new Vector2(.5f,1));
                }
            }
        }
    }
}

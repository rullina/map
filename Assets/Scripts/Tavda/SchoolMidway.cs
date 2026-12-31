using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Two Q05 study envelopes only. Mapped footprints, level counts, seven entry
    // nodes and both roofs stay fixed. The bay schedule and finishes are estimates.
    internal sealed class SchoolMidway : MonoBehaviour
    {
        const string Label = "Midway opening study";
        const string Input = "0188250F587EAD8983074D78BF187EAAA45BF58E493965660672827C056B0614";
        Material finish;

        internal static void Install(GameObject part,string[] keys,List<Mesh> owned)
        {
            if (!part || part.name!="q05_context") return;
            if (part.transform.Find(Label)) return;
            var filter=part.GetComponent<MeshFilter>();
            var original=filter.sharedMesh;
            var collider=part.GetComponent<MeshCollider>();
            if (!collider || !collider.sharedMesh || collider.sharedMesh==original ||
                original.vertexCount!=4830 || original.subMeshCount!=25 || keys.Length!=25 ||
                keys[1]!="q05_concrete" || keys[3]!="q05_shadow" || keys[4]!="q05_stone" ||
                keys[5]!="roof_128848220" || keys[6]!="roof_128848221" ||
                (part.transform.position-new Vector3(-919,28,-656)).sqrMagnitude>.000001f)
                throw new InvalidDataException("Midway: unexpected Q05 source");
            var v=original.vertices;
            var sets=new int[25][];
            using(var stream=new MemoryStream(80000))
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
                    throw new InvalidDataException("Midway: recheck the two wall ranges");
            }

            var shader=Resources.Load<Shader>("SchoolMidway");
            if(!shader || !shader.isSupported)throw new InvalidDataException("SchoolMidway shader missing");
            var b=new Builder();
            b.Build(v,sets[1],sets[4],sets[3]);
            var skin=new Mesh {name=Label,indexFormat=IndexFormat.UInt32};
            owned.Add(skin);
            skin.SetVertices(b.pts); skin.SetNormals(b.normals);
            skin.SetColors(b.colors); skin.SetUVs(0,b.uv); skin.SetUVs(1,b.style);
            skin.SetTriangles(b.tris,0,true);
            // Preserve every top, underside, entry prism, roof and unrelated face.
            var rest=Instantiate(original);
            owned.Add(rest);
            rest.name="Q05 retained envelopes";
            foreach(int id in new[]{1,4})
            {
                var kept=new List<int>(sets[id]);
                kept.RemoveRange(38*3,14*3);
                kept.RemoveRange(12*3,16*3);
                rest.SetTriangles(kept,id,false);
            }
            var go=new GameObject(Label){layer=part.layer,isStatic=true};
            var owner=go.AddComponent<SchoolMidway>();
            go.transform.SetParent(part.transform,false);
            owner.finish=new Material(shader){name=Label};
            go.AddComponent<MeshFilter>().sharedMesh=skin;
            go.AddComponent<MeshRenderer>().sharedMaterial=owner.finish;
            filter.sharedMesh=rest;
            Debug.Log($"[School40] Midway Q05: {b.openings} windows, {b.doors} entries, {b.tris.Count/3} triangles");
        }

        void OnDestroy()
        {
            if (!finish)return;
            if(Application.isPlaying)Destroy(finish);
            else DestroyImmediate(finish);
        }

        sealed class Builder
        {
            public readonly List<Vector3> pts=new List<Vector3>(64000), normals=new List<Vector3>(64000);
            public readonly List<Vector2> uv=new List<Vector2>(64000),style=new List<Vector2>(64000);
            public readonly List<Color32> colors=new List<Color32>(64000);
            public readonly List<int> tris=new List<int>(96000);
            public int openings,doors;

            const int Plaster=0,Base=1,Metal=2,Glass=3,Dark=4,Paint=5;
            const int Warm=0xC7BDA8, Pale=0xC1BEB2, Stone=0x817B70, Zinc=0x8B9290;
            const int Ivory=0xE9E6DA, Shadow=0x353C3D, Ledge=0xADAAA0;
            const int Blue=0x577177, Olive=0x677466;
            static readonly Vector3 up=Vector3.up;
            Vector3 start,along,outward;
            float length,depth,top,rise;
            bool tall;
            int floors,wall,accent;
            float seed;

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

            // Opening cut in the plane, inset glazing, separate jambs, sash and folded drip.
            void Window(float x,float w,float sill,float h,int variety,bool stair=false)
            {
                ++openings;
                float head=sill+h, l=x-w*.5f, r=x+w*.5f;
                float inset=stair?.035f:-.134f;
                int frame=variety%8==1 ? 0xBCB19C : variety%12==4 ? 0x918671 : Ivory;
                if(stair)frame=0xD3D3C8;
                float sillDepth=stair?.19f:.135f;
                Plane(Glass,0x647985,l,r,sill,head,inset);
                float edge=stair?.105f:.019f;
                Box(Metal,frame,l+.027f,.102f,sill+.069f,head-.073f,inset,edge);
                Box(Metal,frame,r-.027f,.102f,sill+.069f,head-.073f,inset,edge);
                Box(Metal,frame,x,w+.048f,head-.073f,head+.025f,inset,edge);
                Box(Metal,frame,x,w+.048f,sill-.015f,sill+.069f,inset,edge);
                float split=w>1.8f?.175f:.115f;
                int count=w>1.8f?2:1;
                for(int j=0;j<count;j++)
                {
                    float dx=count==2?(j==0?-split:split):(variety%3==0?0:split);
                    Box(Metal,frame,x+w*dx,.062f,sill+.069f,head-.073f,inset,inset+.060f);
                }
                if (stair || variety%5==2)
                    Box(Metal,frame,x,w-.156f,head-.435f,head-.384f,inset,inset+.045f);
                Box(Metal,Ledge,x,w+.18f,sill-.078f,sill-.02f,-.012f,sillDepth);
                Box(Metal,Zinc,x,w+.20f,sill-.09f,sill-.064f,sillDepth-.005f,sillDepth+.017f);
                if(!stair)
                    Box(Metal,tall?0xC6C4BA:0xD8CBB6,x,w+.17f,head+.029f,head+.113f,0,.055f);
            }

            void Bay(float a,float b,float center,float width,int column,int line)
            {
                float l=center-width*.5f,r=center+width*.5f;
                for(int i=0;i<floors;++i)
                {
                    float y=rise*i,sill=y+(tall?.835f:.88f),head=sill+(tall?1.50f:1.43f);
                    int id=line*197+column*41+i*13;
                    seed=(id*97%1009)/1009f;
                    Plane(Plaster,wall,a,l,y,y+rise,0);
                    Plane(Plaster,wall,r,b,y,y+rise,0);
                    Plane(Plaster,wall,l,r,y,sill,0);
                    Plane(Plaster,wall,l,r,head,y+rise,0);
                    Window(center,width,sill,head-sill,id);
                }
            }

            void Street(int line)
            {
                // Three 5-storey sections and four 3-storey sections align to the
                // number of mapped stair cores on the opposite side.
                int sections=tall?3:4, bays=tall?6:5;
                float span=length/sections;
                for(int s=0;s<sections;++s)
                {
                    float offset=span*s;
                    for(int i=0;i<bays;++i)
                    {
                        float a=offset+i*span/bays,b=offset+(i+1)*span/bays;
                        float center=(a+b)*.5f;
                        if(tall)center+=(i%2==0?.095f:-.095f);
                        bool wide=tall?(i==1||i==4):(i==1||i==3);
                        float w=wide?(tall?1.965f:2.035f):tall?1.41f:1.485f;
                        Bay(a,b,center,w,s*bays+i,line);
                        // A shallow, raised channel separates the paired bays.
                        if(i>0 && (tall?i%2==0:i==2))
                            Box(Base,tall?0xA7A59B:0xB7AD98,a,.061f,.145f,top-.265f,0,.018f);
                        if(i==1 || i==bays-2) Vent(center);
                    }
                    if(s>0)
                    {
                        Box(Dark,0x69665F,offset,.076f,0,top-.08f,0,.026f);
                        Box(Metal,Ledge,offset-.066f,.049f,0,top-.08f,0,.047f);
                        Box(Metal,Ledge,offset+.066f,.049f,0,top-.08f,0,.047f);
                    }
                }
            }

            void Vent(float center)
            {
                Box(Dark,Shadow,center,.68f,-.508f,-.241f,0,.030f);
                for(int j=0;j<4;++j)
                    Box(Metal,0x7A7971,center,.65f,-.477f+j*.058f,-.459f+j*.058f,.030f,.056f);
            }

            void End(int line)
            {
                // Narrow end bays, with a broad unbroken central panel.
                for(int j=0;j<2;++j)
                {
                    float x=length*(j==0?.228f:.772f);
                    Bay(length*.5f*j,length*.5f*(j+1),x,tall?1.37f:1.51f,j,line);
                    if(line!=48) Vent(x);
                }
                for(int j=1;j<=3;++j)
                    Box(Base,0xA9A698,length*(.34f+.08f*j),.032f,.17f,top-.31f,0,.018f);
            }

            void Court(int line,bool entryAtStart,bool entryAtEnd)
            {
                float a=entryAtStart?1.36f:0, b=length-(entryAtEnd?1.36f:0);
                int count=(entryAtStart && entryAtEnd)?4:2;
                Plane(Plaster,wall,0,a,0,top,0);
                Plane(Plaster,wall,b,length,0,top,0);
                for(int i=0;i<count;++i)
                {
                    float l=a+(b-a)*i/count,r=a+(b-a)*(i+1)/count;
                    Bay(l,r,(l+r)*.5f,i%2==0?1.45f:1.89f,i,line);
                }
            }

            // Ground offsets at the seven mapped entry nodes, 0.2 m outside each
            // wall, from district.json. Fit a street-level lower door and transom
            // over the original 1.26 x 2.16 m dark entry marker. No new walk surface.
            void Entry(int line)
            {
                ++doors;
                float drop=line==18?.734f:line==20?.957f:line==22?.741f:line==24?.372f:
                           line==40?2.308f:line==42?1.302f:.874f;
                float sill=-drop+.086f, lintel=sill+2.095f;
                seed=line*.0137f;
                Box(Base,0x999487,0,1.63f,sill-.10f,2.25f,.0f,.121f);
                Box(Dark,Shadow,0,1.36f,sill,2.178f,.125f,.148f);
                Box(Paint,accent,0,1.202f,sill+.023f,lintel,.148f,.170f);
                Box(Metal,0x344542,.326f,.027f,sill+.074f,lintel-.006f,.170f,.190f);
                Box(Metal,Zinc,.22f,.038f,sill+.86f,sill+1.221f,.171f,.249f);
                Box(Metal,Zinc,0,1.21f,sill+.04f,sill+.195f,.170f,.185f);
                Box(Metal,Shadow,0,1.61f,sill-.10f,sill,.130f,.250f);
                if(lintel+.126f<2.146f)
                {
                    Plane(Glass,0x677779,-.572f,.572f,lintel+.052f,2.106f,.157f);
                    Box(Metal,Ivory,0,.066f,lintel+.052f,2.106f,.157f,.185f);
                }
                float y=lintel+.187f;
                Box(Metal,Zinc,0,1.92f,y,y+.091f,.121f,.866f);
                Box(Metal,accent,0,1.958f,y-.025f,y+.081f,.866f,.913f);
                for(int side=-1;side<=1;side+=2)
                    Box(Metal,Shadow,side*.77f,.049f,y-.113f,y,.121f,.668f);
                for(int i=1;i<floors;++i)
                {
                    seed+=.052f;
                    Window(0,1.29f,rise*i+.23f,1.717f,line+i,true);
                }
            }

            void Rail(float x)
            {
                Box(Metal,Zinc,x,.095f,-.22f,top-.22f,.134f,.228f);
                Box(Metal,Zinc,x,.124f,top-.258f,top-.131f,.105f,.253f);
                Box(Metal,Ledge,x,.109f,-.265f,-.192f,.129f,.302f);
                for(int i=0;i<floors;i++)
                    Box(Metal,Shadow,x,.118f,i*rise+.28f,i*rise+.332f,0,.245f);
            }

            public void Build(Vector3[] vertices,int[] concrete,int[] plinth,int[] shadows)
            {
                int[] lines={12,14,16,18,20,22,24,26,38,40,42,44,46,48,50};
                foreach(int line in lines)
                {
                    tall=line>=38;
                    floors=tall?5:3;wall=tall?Pale:Warm;accent=tall?Blue:Olive;
                    start=vertices[concrete[line*3]];
                    var b=vertices[concrete[line*3+1]];
                    along=(b-start).normalized;
                    length=(b-start).magnitude;
                    outward=Vector3.Cross(along,up);
                    top=vertices[concrete[line*3+2]].y-start.y;
                    depth=start.y-vertices[plinth[line*3]].y;
                    rise=top/floors;
                    if(Mathf.Abs(rise-2.92f)>.0001f || depth<1.8f)
                        throw new InvalidDataException("Q05 level height");
                    seed=line*.017f;
                    Plane(Base,Stone,0,length,-depth,0,0);
                    if(line==14 || line==50)Street(line);
                    else if(line==12 || line==16 || line==38 || line==48)End(line);
                    else
                    {
                        bool entry=line!=26 && line!=46;
                        Court(line,entry,line!=18 && line!=40);
                        if(entry)
                        {
                            Vector3 center=Vector3.zero;
                            // Node order on 128848221 is reversed relative to wall winding.
                            int marker=tall?10-doors:doors;
                            for(int j=0;j<36;j++)center+=vertices[shadows[marker*36+j]]/36f;
                            if((center-start-up*1.08f).sqrMagnitude>.000001f)
                                throw new InvalidDataException("Q05 entrance node drift");
                            Entry(line);
                        }
                    }
                    // Bands stay below the existing roof and follow the actual floor pitch.
                    Box(Base,0x97948B,length*.5f,length,-.135f,.042f,0,.080f);
                    for(int i=1;i<floors;++i)
                    {
                        float y=i*rise;
                        Box(Base,tall?0xABA99F:0xB8A98F,length*.5f,length,y-.048f,y+.024f,0,.028f);
                        Box(Dark,0x747872,length*.5f,length,y-.066f,y-.048f,0,.028f);
                    }
                    Box(Metal,Ledge,length*.5f,length,top-.237f,top-.123f,0,tall?.207f:.120f);
                    Box(Metal,Zinc,length*.5f,length,top-.13f,top-.077f,0,tall?.236f:.144f);
                    if(line==50 || line==14)
                    {
                        Rail(.327f);
                        Rail(length-.327f);
                    }
                }
                if(doors!=7)throw new InvalidDataException("Q05 entry coverage");
            }
        }
    }
}

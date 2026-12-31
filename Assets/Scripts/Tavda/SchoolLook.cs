using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
namespace Tavda3D
{
    // Private game preview. Source triangles and the walk and driving layers are never reassigned.
    internal static class SchoolLook
    {
        internal static readonly bool Active = Array.IndexOf(Environment.GetCommandLineArgs(),"-mapBase")<0 && (Array.IndexOf(Environment.GetCommandLineArgs(),"-school40")>=0 || File.Exists(Path.Combine(Application.streamingAssetsPath,"school40","local-preview.txt")));
        static readonly string[] Tiles = { "", "U01","U02","U03","U04","U05","U06","U07","U08","U09","U10","U11","U12" };
        static readonly float[] Size = {1,2.4f,1.6f,1.2f,2.4f,2.6f,1.8f,1.3f,1,1.65f,2.2f,2.08f,.75f};
        static int Sample(string key)
        {
            switch(key)
            {
                case "trim_window_sch_chalk":case "trim_window_sch_runoff":case "trim_window_sch_wash":
                case "wall_s1_white": case "wall_plaster_blue": case "wall_plaster_warm":case "in_wall":return 1;
                case "plinth_s1_grey":case "planter":case "concrete":return 2;
                case "porch_concrete":case "steps_concrete":return 3;
                case "sidewalk_grey":return 4;
                case "paving_asphalt":case "road_worn":return 5;
                case "terrain_grass":case "yard_green":case "yard_olive":case "stadium_grass":return 6;
                case "mulch":case "yard_earth":case "yard_loam":case "stadium_track_clay":return 7;
                case "wall_wood_siding":case "wall_wood_log":case "fence_wood":return 9;
                case "wall_brick_red":case "brick_rooftop_vent":return 11;
                case "metal_fence_dark":case "metal_pole":case "yellow_canopy":case "canopy_metal":case "garage_metal":return 12;
                case "in_oak":case "in_wood":case "in_desk":return 13;
            }
            if (key.StartsWith("roof_", StringComparison.Ordinal)) return 10;
            return 0;
        }
        static void Scan(Material mat,string color,string norm,Vector4 mean,float tone,float bump)
        {
            var a=TavdaTextureLoader.LoadTexture(color);
            var b=TavdaTextureLoader.LoadTexture(norm,true);
            if(!a||!b)throw new InvalidDataException("Missing scan "+color);
            mat.SetTexture("_Scan",a);
            mat.SetTexture("_ScanNormal",b);
            mat.SetVector("_Tone",mean);
            mat.SetVector("_Blend",new Vector4(tone,bump,0,0));
        }
        internal static Material Surface(string group,string key,Color32 tint,Dictionary<string,Material> cache)
        {
            if(group=="q01_g1_school1" && (key=="trim_window_sch_shade" || key=="trim_window_sch_haze" || key=="trim_window_sch_sky"))
            {
                key="glass_s1";
                tint=new Color32(57,84,103,255);
            }
            bool pane=group=="q01_g1_school1" && key=="glass_s1";
            int id=Sample(key);
            if (!pane && id==0) return null;
            string label="40|"+key+"|"+tint.r+"|"+tint.g+"|"+tint.b;
            if(cache.TryGetValue(label,out Material hit) && hit)return hit;
            var shader=Resources.Load<Shader>(pane?"SchoolGlass":"SchoolSurface");
            if(!shader || !shader.isSupported)throw new InvalidDataException("Missing school shader "+key);
            var mat=new Material(shader){ name="Q01_"+key };
            mat.SetColor("_BaseColor",tint);
            if(pane)mat.SetTexture("_Daylight",Resources.Load<Texture2D>("TavdaDay"));
            if(!pane)
            {
                string file=id==13?"q01_life39_veneer_color.png":"../school40/"+Tiles[id]+".png";
                string bump=id==13?"q01_life39_veneer_normal.png":"../school40/"+Tiles[id]+"n.png";
                var map=TavdaTextureLoader.LoadTexture(file);
                var normal=TavdaTextureLoader.LoadTexture(bump,true);
                if(!map||!normal)throw new InvalidDataException("Missing finish "+file);
                mat.SetTexture("_BaseMap",map);
                mat.SetTexture("_NormalMap",normal);
                mat.SetFloat("_Weight",id==1?.68f:id==6?.65f:.84f);
                mat.SetFloat("_Density",1f/(id==13?1.45f:Size[id]));
                mat.SetFloat("_Weather",id==13?0f:id==1?.45f:1f);
                mat.SetFloat("_Sheen",id==10||id==12?.55f:.12f);
                mat.SetFloat("_InvMean",id==13?1.12f:1.94f);
                if(id==1 && group=="q01_g1_school1")mat.SetFloat("_Stucco",1);
                if(group=="q01_ground"||group=="q01_roads_seams_nw"||group=="parking-clear") TavdaGround.Shade(mat);
                if(id!=13 && key!="stadium_track_clay" && key!="stadium_grass" && key!="in_wall")
                {
                    int scan=id==1?8:id==2?5:id==3||id==4?2:id==5?0:id==6?1:id==7?3:id==9?7:-1;
                    switch(scan)
                    {
                        case 0: Scan(mat,"asphalt_02_diff_2k.jpg","asphalt_02_nor_gl_1k.jpg",new Vector4(8.607f,8.745f,9.808f,0.317460f),0.54f,0.66f);break;
                        case 1: Scan(mat,"grass_ground_diff_1k.jpg","grass_ground_nor_gl_1k.jpg",new Vector4(6.324f,8.398f,20.319f,0.476190f),0.88f,0.78f);break;
                        case 2: Scan(mat,"rough_concrete_diff_1k.jpg","rough_concrete_nor_gl_1k.jpg",new Vector4(2.047f,2.129f,2.937f,0.431034f),0.68f,0.68f);break;
                        case 3: Scan(mat,"stony_dirt_path_diff_1k.jpg","stony_dirt_path_nor_gl_1k.jpg",new Vector4(12.541f,20.676f,36.939f,0.367647f),0.44f,0.56f);break;
                        case 5: Scan(mat,"../school40/scan/concrete_wall_004_color.jpg","../school40/scan/concrete_wall_004_normal.jpg",new Vector4(5.514f,5.847f,7.921f,0.471698f),0.94f,0.92f);break;
                        case 7: Scan(mat,"../school40/scan/weathered_plank_siding_color.jpg","../school40/scan/weathered_plank_siding_normal.jpg",new Vector4(13.666f,20.855f,30.572f,0.354610f),0.79f,0.6f);break;
                        case 8: Scan(mat,"../school40/scan/white_stucco_diff_1k.jpg","../school40/scan/white_stucco_nor_gl_1k.jpg",new Vector4(1.47f,1.535f,1.589f,0.632911f),1.0f,0.86f);break;
                    }
                    if(id==6)mat.SetFloat("_Plant",1);
                }
            }
            cache.Add(label,mat);
            return mat;
        }
        internal static void Finish(GameObject part, Dictionary<string,Material> cache,List<Mesh> owned)
        {
            string name=part.name;
            if(name=="q01_vegetation")SchoolGrove.Install(part);
            if(name=="q01_g1_school1" || name=="q01_optional" || name=="q01_floor_1")
            {
                string file=Path.Combine(Application.streamingAssetsPath,"school40",name+".bin");
                if (File.Exists(file)) Mount(part,cache,owned,file);
            }
            if(name=="q01_floor_1")SchoolCeiling.Install(part,1);
            if(name=="q01_floor_2")SchoolCeiling.Install(part,2);
            if(name=="q01_ground")SchoolMeadow.Install(part);
            if(name=="q01_floor_1")LibraryKit.Install(part);
        }
        static void Mount(GameObject part, Dictionary<string,Material> cache,List<Mesh> owned,string file)
        {
            using var r = new BinaryReader(File.OpenRead(file));
            int count=r.ReadInt32();
            if(count<=0 || count>1600)throw new InvalidDataException(file);
            var vertices=new List<Vector3>(count*24);
            var normals=new List<Vector3>(count*24);
            var sub=new Dictionary<Material,List<int>>();
            for(int i=0;i<count;i++)
            {
                var center=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle())-part.transform.position;
                var dim=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle())*.5f;
                var rot=Quaternion.Euler(0,r.ReadSingle(),0);
                Color32 color=new Color32(r.ReadByte(),r.ReadByte(),r.ReadByte(),255);
                var key=new[]{"metal_pole","porch_concrete","in_wood","in_wall"}[r.ReadByte()];
                var mat=Surface(part.name,key,color,cache);
                if(!sub.TryGetValue(mat,out var ids))sub.Add(mat,ids=new List<int>());
                for(int a=0;a<3;a++)
                {
                    var n=a==0?Vector3.right:a==1?Vector3.up:Vector3.forward;
                    var t=a==0?Vector3.up:a==1?Vector3.forward:Vector3.right;
                    for(int sign=-1;sign<=1;sign+=2)
                    {
                        Vector3 normal=n*sign, b=Vector3.Cross(normal,t);
                        int k=vertices.Count;
                        foreach(var v in new[]{normal-t-b,normal+t-b,normal+t+b,normal-t+b}){
                            vertices.Add(center+rot*Vector3.Scale(v,dim));normals.Add(rot*normal);
                        }
                        ids.AddRange(new[]{k,k+1,k+2,k,k+2,k+3});
                    }
                }
            }
            if(r.BaseStream.Position!=r.BaseStream.Length)throw new InvalidDataException(file);
            var mesh=new Mesh{name="School detail "+part.name};
            owned.Add(mesh);
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.subMeshCount=sub.Count;
            int j=0;
            var mats=new List<Material>();
            foreach(var g in sub){mesh.SetTriangles(g.Value,j++,false);mats.Add(g.Key);}
            mesh.RecalculateBounds();
            var extra=new GameObject("School joinery");
            extra.transform.SetParent(part.transform,false);
            extra.AddComponent<MeshFilter>().sharedMesh=mesh;
            extra.AddComponent<MeshRenderer>().sharedMaterials=mats.ToArray();
            Debug.Log("[School40] "+part.name+" mounted "+count+" details");
        }
    }
}

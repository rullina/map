using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Q06 only. The grade is shared by both presentation modes. Each mode has
    // its own visual decal mesh in a different vertex/index layout.
    internal sealed class SchoolSlope : MonoBehaviour
    {
        const int Lane = 6, Bank = 3, Decal = 9, Finish = 7;
        const string Ground = "q06_ground", Details = "q06_details", Paired = "Retained q06_details.bytes";
        static readonly int[] Lanes = {114,125, 128,129, 133,134, 136,155, 157,171};
        static readonly int[] Banks = {
            430,430, 435,435, 439,439, 441,443, 445,446, 448,454, 456,456,
            464,465, 467,468, 472,472, 475,495, 497,497, 499,500, 502,502,
            504,504, 519,521, 523,524, 526,527, 530,544
        };
        // 219-236 cover way 231316186. DistrictGround already shades this gravel across Q06/Q05.
        static readonly int[] Tracks = {0,86, 219,236};

        // Source way 93323493 in Q06 coordinates, ordered towards улица 9 Января.
        static readonly Vector2[] Way = {
            new Vector2(83.25f,151.63f), new Vector2(89.53f,130.55f),
            new Vector2(107.06f,67.06f), new Vector2(109.81f,59.05f),
            new Vector2(116.85f,39.01f), new Vector2(120.32f,28.79f)
        };
        static Vector4 Plane(int i)
        {
            var a=Way[i];
            var delta=Way[i+1]-a;
            var n=new Vector2(-delta.y,delta.x).normalized;
            return new Vector4(n.x,n.y,-Vector2.Dot(a,n),0f);
        }

        // Hash ordered triangle positions. Retained and regular indices differ.
        static uint Signature(Vector3[] v,int[] faces)
        {
            unchecked
            {
                uint h=2166136261u;
                foreach (int id in faces)
                {
                    var p=v[id];
                    h=(h^(uint)BitConverter.SingleToInt32Bits(p.x))*16777619u;
                    h=(h^(uint)BitConverter.SingleToInt32Bits(p.y))*16777619u;
                    h=(h^(uint)BitConverter.SingleToInt32Bits(p.z))*16777619u;
                }
                return h;
            }
        }

        // Inclusive triangle intervals fixed to the validated binary geometry.
        static List<int> Keep(int[] faces,int[] spans,List<int> moved)
        {
            var keep=new List<int>(faces.Length);
            int j=0;
            for(int i=0;i<faces.Length/3;i++)
            {
                if(j<spans.Length && i>spans[j+1]) j+=2;
                var dst=j<spans.Length && i>=spans[j] ? moved : keep;
                if(dst==null) continue;
                dst.Add(faces[3*i]); dst.Add(faces[3*i+1]); dst.Add(faces[3*i+2]);
            }
            return keep;
        }

        // Match SchoolTracks' lifetime. The root can be assembled while inactive.
        Material finish;
        Action bind;
        void OnEnable()
        {
            bind?.Invoke();
            bind=null;
        }
        void OnDestroy()
        {
            if(!finish) return;
            if(Application.isPlaying) Destroy(finish);
            else DestroyImmediate(finish);
        }

        internal static void Install(GameObject part,string[] keys,List<Mesh> owned)
        {
            if(!part || keys==null || owned==null || part.GetComponent<SchoolSlope>()) return;
            string label=part.name;
            if(label!=Ground && label!=Details && label!=Paired) return;
            if((part.transform.position-new Vector3(-1219,28,-656)).sqrMagnitude>.000001f) return;
            var filter=part.GetComponent<MeshFilter>();
            var renderer=part.GetComponent<MeshRenderer>();
            if(!filter || !renderer) return;
            var source=filter.sharedMesh;
            var mats=renderer.sharedMaterials;
            if(!source || !source.isReadable || !owned.Contains(source) ||
                source.subMeshCount!=keys.Length || mats.Length!=keys.Length) return;
            var shader=Resources.Load<Shader>("SchoolSlope");
            if(!shader || !shader.isSupported)
            {
                Debug.LogWarning("[School40] SchoolSlope shader unavailable",part);
                return;
            }

            if(label!=Ground)
            {
                int expected=label==Details?51301:17145;
                if(keys.Length!=11 || keys[Decal]!="road_worn" || source.vertexCount!=expected ||
                    source.GetIndexCount(Decal)!=237*3) return;
                int[] wear=source.GetTriangles(Decal);
                if(Signature(source.vertices,wear)!=0x70058ebau) return;
                var keep=Keep(wear,Tracks,null);
                if(keep.Count!=132*3) return;
                // InstantiatePart created this renderer mesh specifically for this
                // object. Its physical mesh already has independent buffers.
                var collider=part.GetComponent<MeshCollider>();
                if(!collider || !collider.sharedMesh || collider.sharedMesh==source) return;
                source.SetTriangles(keep,Decal,false);
                Debug.Log("[School41] SchoolSlope "+label+" retained 132 of 237 road_worn faces");
                return;
            }

            if(keys.Length!=Finish || keys[Lane]!="unpaved_estimate" || keys[Bank]!="road_shoulder" ||
                source.vertexCount!=6216 || source.GetIndexCount(Lane)!=208*3 ||
                source.GetIndexCount(Bank)!=637*3) return;
            int[] lane=source.GetTriangles(Lane),bank=source.GetTriangles(Bank);
            var v=source.vertices;
            if(Signature(v,lane)!=0x958a4714u || Signature(v,bank)!=0x756e38d3u) return;
            var selected=new List<int>(120*3);
            var keepLane=Keep(lane,Lanes,selected);
            var keepBank=Keep(bank,Banks,selected);
            if(keepLane.Count!=157*3 || keepBank.Count!=568*3 || selected.Count!=120*3) return;
            Material ground=mats[Lane];
            if(!ground || !ground.HasProperty("_Grade") || !ground.HasProperty("_Coverage") ||
               !ground.HasProperty("_GradeUV") || !ground.HasProperty("_CoverageUV") ||
               !ground.GetTexture("_Grade") || !ground.GetTexture("_Coverage")) return;

            var dirt=TavdaTextureLoader.LoadTexture("stony_dirt_path_diff_1k.jpg");
            var dirtN=TavdaTextureLoader.LoadTexture("stony_dirt_path_nor_gl_1k.jpg",true);
            var dirtArm=TavdaTextureLoader.LoadTexture("stony_dirt_path_arm_1k.jpg",true);
            var grit=TavdaTextureLoader.LoadTexture("sandy_gravel_diff_1k.jpg");
            var gritN=TavdaTextureLoader.LoadTexture("sandy_gravel_nor_gl_1k.jpg",true);
            var gritArm=TavdaTextureLoader.LoadTexture("sandy_gravel_arm_1k.jpg",true);
            if(!dirt || !dirtN || !dirtArm || !grit || !gritN || !gritArm) return;

            var render=Instantiate(source);
            owned.Add(render);
            render.name=Ground+" School40";
            render.subMeshCount=Finish+1;
            render.SetTriangles(keepLane,Lane,false);
            render.SetTriangles(keepBank,Bank,false);
            render.SetTriangles(selected,Finish,false);
            Array.Resize(ref mats,Finish+1);
            mats[Finish]=ground;
            filter.sharedMesh=render;
            renderer.sharedMaterials=mats;

            var owner=part.AddComponent<SchoolSlope>();
            owner.bind=() =>
            {
                var mat=owner.finish=new Material(shader){name="School40 Q06 93323493"};
                mat.SetTexture("_Grade",ground.GetTexture("_Grade"));
                mat.SetTexture("_Coverage",ground.GetTexture("_Coverage"));
                mat.SetVector("_GradeUV",ground.GetVector("_GradeUV"));
                mat.SetVector("_CoverageUV",ground.GetVector("_CoverageUV"));
                for(int i=0;i<5;i++) mat.SetVector("_Line"+i,Plane(i));
                mat.SetTexture("_Dirt",dirt);
                mat.SetTexture("_DirtN",dirtN);
                mat.SetTexture("_DirtArm",dirtArm);
                mat.SetTexture("_Grit",grit);
                mat.SetTexture("_GritN",gritN);
                mat.SetTexture("_GritArm",gritArm);
                var current=renderer.sharedMaterials;
                current[Finish]=mat;
                renderer.sharedMaterials=current;
                Debug.Log("[School40] SchoolSlope Q06 51 lane and 69 shoulder faces");
            };
            if(owner.isActiveAndEnabled) owner.OnEnable();
        }
    }
}

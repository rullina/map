using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Optional paint on an existing held proxy, never a replacement site.
    // One side of way 273447673. Leave the J comparison and both solids intact.
    internal sealed class SchoolCornerView : MonoBehaviour
    {
        const string Wall = "Retained q06_buildings.bytes";
        const string Detail = "Retained q06_details.bytes";
        static readonly Vector3 Origin=new Vector3(-1219,28,-656);
        Material finish;
        Action bind;

        // The same vertex indices can refer to different sites on a new export.
        // Match raw float positions in triangle order before splitting any material.
        static bool Move(Vector3[] v, int[] indices, int first, int count,
                         uint expected, List<int> selected, out List<int> keep)
        {
            keep=null;
            if(indices.Length<(first+count)*3) return false;
            uint h=2166136261u;
            unchecked
            {
                for(int i=first*3;i<(first+count)*3;i++)
                {
                    var p=v[indices[i]];
                    h=(h^(uint)BitConverter.SingleToInt32Bits(p.x))*16777619u;
                    h=(h^(uint)BitConverter.SingleToInt32Bits(p.y))*16777619u;
                    h=(h^(uint)BitConverter.SingleToInt32Bits(p.z))*16777619u;
                    selected.Add(indices[i]);
                }
            }
            if(h!=expected) return false;
            keep=new List<int>(indices);
            keep.RemoveRange(first*3,count*3);
            return true;
        }

        sealed class Binding
        {
            readonly MeshFilter filter;
            readonly MeshRenderer view;
            readonly Material[] mats;
            readonly Mesh source;
            readonly int left,right;
            readonly List<int> paint=new List<int>(468);
            List<int> a,b;

            public Binding(GameObject part, int slotA, int slotB)
            {
                filter=part.GetComponent<MeshFilter>();
                view=part.GetComponent<MeshRenderer>();
                mats=view?view.sharedMaterials:null;
                source=filter?filter.sharedMesh:null;
                left=slotA; right=slotB;
            }

            public bool Check(List<Mesh> owned,bool wall)
            {
                if(!source || !source.isReadable || !view || !owned.Contains(source) ||
                   source.vertexCount!=(wall?306:17145) || source.subMeshCount!=(wall?8:11) ||
                   mats.Length!=source.subMeshCount ||
                   (filter.transform.position-Origin).sqrMagnitude>.000001f) return false;
                var solid=filter.GetComponent<MeshCollider>();
                if(!solid || !solid.sharedMesh || solid.sharedMesh==source) return false;
                Vector3[] v=source.vertices;
                var x=source.GetTriangles(left);
                var y=source.GetTriangles(right);
                if(wall)
                    return Move(v,x,0,2,0x65978947u,paint,out a) &&
                           Move(v,y,70,2,0x5cb2d133u,paint,out b);
                return Move(v,x,1978,104,0x017e040au,paint,out a) &&
                       Move(v,y,992,52,0x761f6846u,paint,out b);
            }

            public void Apply(Material mat,List<Mesh> owned)
            {
                var render=UnityEngine.Object.Instantiate(source);
                owned.Add(render);
                render.name=source.name+" CornerView";
                render.subMeshCount=mats.Length+1;
                render.SetTriangles(a,left,false);
                render.SetTriangles(b,right,false);
                render.SetTriangles(paint,mats.Length,false);
                var next=new Material[mats.Length+1];
                mats.CopyTo(next,0);
                next[mats.Length]=mat;
                filter.sharedMesh=render;
                view.sharedMaterials=next;
            }
        }

        internal static void Install(GameObject part,string[] names,List<Mesh> owned)
        {
            if(!part || part.name!=Detail || part.GetComponent<SchoolCornerView>() ||
               names==null || names.Length!=11 || names[3]!="q6_frame" || names[4]!="q6_glass" ||
               Array.IndexOf(Environment.GetCommandLineArgs(),"-school40-no-cornerview")>=0) return;
            var parent=part.transform.parent;
            var wall=parent?parent.Find(Wall):null;
            var shader=Resources.Load<Shader>("SchoolCornerView");
            if(!wall || !shader || !shader.isSupported) return;
            var facade=new Binding(wall.gameObject,0,2);
            var glazing=new Binding(part,3,4);
            if(!facade.Check(owned,true) || !glazing.Check(owned,false))
            {
                Debug.LogWarning("[School40] CornerView skipped changed Q06 source",part);
                return;
            }
            // The studied root may have been instantiated while inactive.
            var owner=part.AddComponent<SchoolCornerView>();
            owner.bind=() =>
            {
                owner.finish=new Material(shader){name="CornerView Q06 273447673"};
                facade.Apply(owner.finish,owned);
                glazing.Apply(owner.finish,owned);
                Debug.Log("[School40] CornerView 273447673 retained frontage, 26 openings, 160 faces");
            };
            if(owner.isActiveAndEnabled)owner.OnEnable();
        }

        void OnEnable()
        {
            var apply=bind;
            bind=null;
            apply?.Invoke();
        }

        void OnDestroy()
        {
            if (!finish) return;
            if(Application.isPlaying)Destroy(finish);
            else DestroyImmediate(finish);
        }
    }
}

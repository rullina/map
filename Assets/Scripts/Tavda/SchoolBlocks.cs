using System;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
namespace Tavda3D
{
    public sealed partial class TavdaStudies
    {
        GameObject districtBlocks;
        static int ReadBlockSize(BinaryReader b,int max) {
            int n=b.ReadInt32();
            if(n<1||n>max)throw new InvalidDataException("Unexpected block size "+n);
            return n;
        }
        void BuildingContext(bool show)
        {
            if(!show||districtBlocks) {
                if(districtBlocks)districtBlocks.SetActive(show);
                return;
            }
            // Only cells belong directly under the district. The Q05 corridor root
            // uses district coordinates and shares the lifetime of the loaded cells.
            var corridor = district.Find("Q05");
            if (!corridor || corridor.localPosition != Vector3.zero ||
                corridor.localRotation != Quaternion.identity || corridor.localScale != Vector3.one)
                throw new InvalidDataException("Missing or transformed Q05 corridor root");
            districtBlocks=new GameObject("School40 illustrative exteriors");
            districtBlocks.transform.SetParent(corridor,false);
            using var rd=new BinaryReader(File.OpenRead(Path.Combine(Application.streamingAssetsPath,"school40","blocks.bin")));
            if(rd.ReadUInt32()!=0x30345143)throw new InvalidDataException("Wrong district context");
            int groups=ReadBlockSize(rd,200), buildings=0, tris=0;
            var facade=Own(BlockFinish.Create());
            for(int i=0;i<groups;i++){
                var root=new GameObject("Sector "+i){isStatic=true};
                root.transform.SetParent(districtBlocks.transform,false);
                buildings+=ReadBlockSize(rd,100);
                int nv=ReadBlockSize(rd,200000), nf=ReadBlockSize(rd,500000), ns=ReadBlockSize(rd,90000);
                if(nf%3!=0||ns%3!=0)throw new InvalidDataException("Partial element");
                var mesh=Own(new Mesh{name="Sector facade "+i});
                var pos=new Vector3[nv];var normals=new Vector3[nv];
                var col=new Color32[nv];var uv=new Vector2[nv];var uv2=new Vector2[nv];
                for(int j=0;j<nv;++j){
                    pos[j]=new Vector3(rd.ReadSingle(),rd.ReadSingle(),rd.ReadSingle());
                    normals[j]=new Vector3(rd.ReadSingle(),rd.ReadSingle(),rd.ReadSingle());
                    col[j]=new Color32(rd.ReadByte(),rd.ReadByte(),rd.ReadByte(),rd.ReadByte());
                    uv[j]=new Vector2(rd.ReadSingle(),rd.ReadSingle());
                    uv2[j]=new Vector2(rd.ReadSingle(),rd.ReadSingle());
                }
                var ib=new int[nf];
                Buffer.BlockCopy(rd.ReadBytes(nf*4),0,ib,0,nf*4);
                if(nv>65534)mesh.indexFormat=IndexFormat.UInt32;
                mesh.vertices=pos;
                mesh.normals=normals;
                mesh.colors32=col;
                mesh.uv=uv;
                mesh.uv2=uv2;
                mesh.triangles=ib;
                mesh.RecalculateBounds();
                var bounds=mesh.bounds;
                if(bounds.size.y<1 || bounds.size.x>350 || bounds.size.z>350 || bounds.min.y<0 || bounds.max.y>110)throw new InvalidDataException("Building bounds "+i+" "+bounds);
                root.AddComponent<MeshFilter>().sharedMesh=mesh;
                root.AddComponent<MeshRenderer>().sharedMaterial=facade;
                mesh.UploadMeshData(true);
                tris+=nf/3;
                var walls=Own(new Mesh{name="Sector wall support "+i});
                var xyz=new Vector3[ns];
                var idx=new int[ns];
                for(int n=0;n<ns;n++){
                    xyz[n]=new Vector3(rd.ReadSingle(),rd.ReadSingle(),rd.ReadSingle());
                    idx[n]=n;
                }
                if(ns>65534)walls.indexFormat=IndexFormat.UInt32;
                walls.vertices=xyz; walls.triangles=idx;
                root.AddComponent<MeshCollider>().sharedMesh=walls;
            }
            if(rd.BaseStream.Position!=rd.BaseStream.Length)throw new InvalidDataException("Trailing sector bytes");
            Debug.Log($"[School40] {buildings} illustrative facades in {groups} groups with {tris} triangles");
        }
    }
}

using System;
using System.IO;
using UnityEngine;
using UnityEditor;
using System.Globalization;
using System.Collections.Generic;

public static class Q04Probe {
    public static void Run() {
        var path=Application.streamingAssetsPath+"/quarters/q04_ground.bytes";
        var urp=UnityEditor.PackageManager.PackageInfo.FindForAssetPath("Packages/com.unity.render-pipelines.universal/package.json");
        if(Application.unityVersion!="6000.3.30f1" || urp.version!="17.3.0") throw new Exception("Version mismatch");
        var go=new GameObject("Q04 temporary probe");
        go.transform.position=new Vector3(-919,34,-356);
        Mesh ReadMesh(string path) {
        var mesh=new Mesh();
        using(var r=new BinaryReader(File.OpenRead(path))){
            if(new string(r.ReadChars(4))!="Q01M"||r.ReadInt32()!=1)throw new Exception("header");
            var a=new Vector3[r.ReadInt32()];int count=r.ReadInt32();
            for(int i=0;i<a.Length;i++){a[i]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());r.ReadBytes(12);}
            var ix=new List<int>();
            for(int i=0;i<count;i++){r.ReadBytes(r.ReadByte()+3);int size=r.ReadInt32();for(int j=0;j<size;j++)ix.Add(r.ReadInt32());}
            mesh.vertices=a;mesh.triangles=ix.ToArray();
        }
        return mesh;
        }
        var mesh=ReadMesh(path);
        var walls=new GameObject("Q04 building clearance");
        walls.transform.position=go.transform.position;
        walls.layer=8;
        walls.AddComponent<MeshCollider>().sharedMesh=ReadMesh(path.Replace("ground","homes"));
        int blocked=0;
        go.AddComponent<MeshFilter>().sharedMesh=mesh;
        var c=go.AddComponent<MeshCollider>();c.sharedMesh=mesh;
        Physics.SyncTransforms();
        int n=0,miss=0;float max=0;
        foreach(string row in File.ReadLines("docs/Q04/profiles.csv")){
            string[] f=row.Split(',');if(f[2]!="preview")continue;
            float x=float.Parse(f[4],CultureInfo.InvariantCulture),z=float.Parse(f[5],CultureInfo.InvariantCulture),y=float.Parse(f[6],CultureInfo.InvariantCulture)-44;
            if(x<=-1068.99f||x>=-769.01f||z<=-505.99f||z>=-206.01f)continue;
            n++;
            if(!c.Raycast(new Ray(new Vector3(x,80,z),Vector3.down),out var hit,100)){miss++;continue;}
            if(Physics.CheckCapsule(hit.point+Vector3.up*.36f,hit.point+Vector3.up*1.5f,.32f,1<<8,QueryTriggerInteraction.Ignore))blocked++;
            max=Mathf.Max(max,Mathf.Abs(hit.point.y-y));
        }
        Debug.Log($"Q04_RESULT editor={Application.unityVersion} URP={urp.version} sameMesh={go.GetComponent<MeshFilter>().sharedMesh==c.sharedMesh} rays={n} miss={miss} max_m={max:F7} blocked={blocked}");
        if(blocked!=0||miss!=0||max>.001f||n<1000)throw new Exception("Q04 route sampling");
    }
}

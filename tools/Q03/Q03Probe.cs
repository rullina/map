#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Globalization;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using Tavda3D;

// Execute only from Assets in an isolated disposable editor project.
public static class Q03Probe {
    public static void Run(){
        var version=UnityEditor.PackageManager.PackageInfo.FindForAssembly(typeof(UniversalRenderPipeline).Assembly).version;
        if(Application.unityVersion!="6000.3.30f1" || version!="17.3.0") throw new Exception("Version mismatch");
        string dir=Application.streamingAssetsPath+"/quarters/";
        var m=(Dictionary<string,object>)TavdaMiniJson.Deserialize(File.ReadAllText(dir+"q03_override.json"));
        var owner=new GameObject("Q03 temporary check");
        var meshes=new List<Mesh>();
        var materials=new Dictionary<string,Material>();
        var shader=Shader.Find("Universal Render Pipeline/Lit");
        int faces=0;
        foreach(Dictionary<string,object> module in (List<object>)m["modules"]){
            string name=(string)module["cache"];
            int n=Convert.ToInt32(module["triangles"]);
            var data=TavdaQuarterMesh.Read(dir+name,n);
            TavdaQuarterMesh.InstantiatePart(data,owner.transform,name,new Vector3(-919,37,-56),shader,null,materials,meshes,name.Contains("houses")||name.Contains("estimates"));
            faces+=n;
        }
        TavdaQuarterMesh.ReadFloor(m,out var vertices,out var indices);
        var mesh=new Mesh { vertices=vertices,triangles=indices };
        var floor=new GameObject("Q03 ground");
        floor.transform.position=new Vector3(-919,37,-56);
        var collider=floor.AddComponent<MeshCollider>();collider.sharedMesh=mesh;
        Physics.SyncTransforms();
        float worst=0;
        int hits=0,blocked=0;
        float F(string a)=>float.Parse(a,CultureInfo.InvariantCulture);
        foreach(string line in File.ReadLines("profiles.csv")){
            string[] t=line.Split(',');
            if(t[0]=="way"||t[0]=="274483442")continue;
            var p=new Vector3(F(t[3]),F(t[5])-44,F(t[4]));
            if(p.x<=-1068.98f||p.z<=-205.98f||p.x>=-769.02f||p.z>=93.98f)continue;
            if(!collider.Raycast(new Ray(p+Vector3.up*3,Vector3.down),out var hit,6))throw new Exception("Miss "+line);
            worst=Mathf.Max(worst,Mathf.Abs(hit.point.y-p.y));
            foreach(var c in Physics.OverlapCapsule(p+Vector3.up*.36f,p+Vector3.up*1.52f,.30f))
                if(c!=collider && c.transform.IsChildOf(owner.transform))blocked++;
            hits++;
        }
        Debug.Log($"Q03_RESULT Unity {Application.unityVersion} URP {version} modules {owner.transform.childCount} triangles {faces} collider vertices {vertices.Length} road rays {hits} max error {worst:F7} m capsule overlaps {blocked}");
        if(worst>.001f||hits<1800||blocked!=0)throw new Exception("Q03 validation failed");
        UnityEngine.Object.DestroyImmediate(owner);UnityEngine.Object.DestroyImmediate(floor);
        UnityEngine.Object.DestroyImmediate(mesh);
        foreach(var mat in materials.Values)UnityEngine.Object.DestroyImmediate(mat);
        foreach(var part in meshes)UnityEngine.Object.DestroyImmediate(part);
    }
}
#endif

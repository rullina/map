using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // The native prefabs have baked axis conversion and world transforms.
    // Keep both variants under the same identity tile and load terrain exactly once.
    public sealed class TavdaEast
    {
        [Serializable] public class Site
        {
            public int way, beds;
            public float x,y,z,yaw;
            public bool yardOnly;
        }
        [Serializable] class Part
        {
            public string cache;
            public float[] origin_world;
            public int triangles;
        }
        [Serializable] class Index { public Site[] sites; public int[] held; public Part[] parts; }

        public readonly GameObject Previous, Studies;
        public readonly Dictionary<int, GameObject> Lots = new Dictionary<int, GameObject>();
        public readonly Site[] Sites;
        public int Triangles { get; private set; }
        public int Solids { get; private set; }

        internal TavdaEast(Transform tile,List<object> ids, Shader shader,Shader tri,
            Dictionary<string,Material> materials,List<Mesh> meshes,bool detailed)
        {
            Previous=new GameObject("East previous");
            Studies=new GameObject("East studies");
            Previous.transform.SetParent(tile,false);
            Studies.transform.SetParent(tile,false);
            var folder=Path.Combine(Application.streamingAssetsPath,"East");
            var data=JsonUtility.FromJson<Index>(File.ReadAllText(Path.Combine(folder,"index.json")));
            Sites=data.sites;
            var missing=new HashSet<int>();
            foreach(var id in ids) missing.Add(Convert.ToInt32(id));
            if(missing.Count!=62 || data.held.Length!=6 || Sites.Length!=56 || data.parts.Length!=2)
                throw new InvalidDataException("Invalid east site count");
            foreach(int id in data.held)
                if(!missing.Remove(id)) throw new InvalidDataException("Invalid east hold "+id);

            int yards=0;
            foreach(var s in Sites)
            {
                if(!missing.Remove(s.way)) throw new InvalidDataException("Duplicate or unknown site "+s.way);
                var prefab=Resources.Load<GameObject>("East/Q04_"+s.way);
                if(!prefab) throw new InvalidDataException("Missing east site "+s.way);
                var go=UnityEngine.Object.Instantiate(prefab,Studies.transform,false);
                go.name=prefab.name;
                Lots.Add(s.way,go);
                if(s.yardOnly) yards++;
                var t=go.transform;
                if(Vector3.Distance(t.position,new Vector3(s.x,s.y,s.z))>.001f ||
                   Mathf.Abs(Mathf.DeltaAngle(t.eulerAngles.y,s.yaw))>.01f ||
                   Vector3.Distance(t.lossyScale,Vector3.one)>.0001f)
                    throw new InvalidDataException("East transform mismatch "+s.way);
                foreach(var mf in go.GetComponentsInChildren<MeshFilter>(true))
                {
                    var mesh=mf.sharedMesh;
                    if(!mesh) throw new InvalidDataException("Missing mesh "+s.way);
                    for(int k=0;k<mesh.subMeshCount;k++) Triangles+=(int)mesh.GetIndexCount(k)/3;
                }
                foreach(var c in go.GetComponentsInChildren<MeshCollider>(true))
                {
                    if(!c.sharedMesh) throw new InvalidDataException("Missing solid "+s.way);
                    Solids++;
                }
            }
            if(yards!=3 || missing.Count!=0) throw new InvalidDataException("Incomplete east assignment");
            foreach(var part in data.parts)
            {
                if(part.cache!="q04_homes.bytes" && part.cache!="q04_details.bytes")
                    throw new InvalidDataException("Unexpected retained part");
                float[] p=part.origin_world;
                TavdaQuarterMesh.InstantiatePart(TavdaQuarterMesh.Read(Path.Combine(folder,part.cache),part.triangles),
                    Studies.transform,"Retained "+part.cache,new Vector3(p[0],p[1],p[2]),shader,tri,materials,meshes,true);
            }
            if(Triangles!=4786156 || Solids!=565) throw new InvalidDataException("Unexpected Q04 mesh totals");
            Show(detailed);
            Debug.Log($"[East] {Lots.Count} sites, {yards} yard only, {data.held.Length} held, {Triangles} prefab triangles, {Solids} mesh colliders");
        }

        internal void Show(bool detailed)
        {
            (detailed ? Previous : Studies).SetActive(false);
            (detailed ? Studies : Previous).SetActive(true);
            Physics.SyncTransforms();
        }

        public void AddViews(List<TavdaTeleportPoint> views)
        {
            void View(string label,Vector3 p,Vector3 target,float fov)
            {
                views.Add(new TavdaTeleportPoint {Name="East · "+label,Position=p,LookTarget=target,VerticalFieldOfView=fov});
            }
            View("Pushkina 35",new Vector3(-1055,37.2f,-242),new Vector3(-1052,37,-261),46);
            View("Behind Pushkina 35",new Vector3(-1041,52,-287),new Vector3(-1052,35,-263),51);
            View("Northern gardens",new Vector3(-1018,75,-443),new Vector3(-1003,35,-410),54);
            View("Across the block",new Vector3(-952,132,-245),new Vector3(-924,34,-369),58);
            foreach(var site in Sites)
            {
                var c=new Vector3(site.x,site.y,site.z);
                string label=site.way.ToString()+(site.yardOnly ? " · yard" : "");
                View(label,c+new Vector3(0,53,-.04f),c,62);
            }
        }

        static void CheckRoute(TavdaWorldBootstrap root)
        {
            var floor=root.ActiveTile.Find("q01_ground").GetComponent<MeshCollider>();
            var path=Path.Combine(Application.streamingAssetsPath,"East","route.txt");
            int checkedPoints=0;
            float worst=0;
            var hits=new Collider[16];
            foreach(string line in File.ReadLines(path))
            {
                var f=line.Split(' ');
                float Value(int i)=>float.Parse(f[i],System.Globalization.CultureInfo.InvariantCulture);
                var p=new Vector3(Value(0),Value(1),Value(2));
                if(!floor.Raycast(new Ray(p+Vector3.up*4,Vector3.down),out var ground,8))
                    throw new Exception("Missing district terrain at "+p);
                worst=Mathf.Max(worst,Mathf.Abs(ground.point.y-p.y));
                int n=Physics.OverlapCapsuleNonAlloc(ground.point+.42f*Vector3.up,ground.point+1.48f*Vector3.up,
                    .34f,hits,Physics.AllLayers,QueryTriggerInteraction.Ignore);
                for(int i=0;i<n;i++)
                    if(hits[i]!=floor && hits[i].transform.IsChildOf(root.ActiveGroup))
                        throw new Exception("East approach blocked by "+hits[i].name+" at "+p);
                checkedPoints++;
            }
            if(checkedPoints!=5414 || worst>.001f) throw new Exception("East sampling error "+checkedPoints+" / "+worst);
            Debug.Log($"[East] {checkedPoints} clear district approaches, max height error {worst:F6} m");
        }

        public static void Check(TavdaWorldBootstrap root)
        {
            var east=root.East ?? throw new InvalidOperationException("East preview absent");
            bool state=root.EastDetailed;
            try
            {
                foreach(bool on in new[]{false,true})
                {
                    root.ShowEast(on);
                    if(on) CheckRoute(root);
                    if(east.Previous.activeInHierarchy==on || east.Studies.activeInHierarchy!=on)
                        throw new Exception("East layers overlap or missing");
                    foreach(var pair in east.Lots)
                    {
                        if(pair.Value.activeInHierarchy!=on) throw new Exception("Site visibility "+pair.Key);
                        if(!on) continue;
                        foreach(var renderer in pair.Value.GetComponentsInChildren<MeshRenderer>())
                            foreach(var material in renderer.sharedMaterials)
                                if(!material || !material.shader || !material.shader.isSupported)
                                    throw new Exception("East missing material "+pair.Key);
                        foreach(var c in pair.Value.GetComponentsInChildren<MeshCollider>())
                            if(c.enabled && c.bounds.size.sqrMagnitude==0) throw new Exception("East empty collider "+pair.Key);
                    }
                }
            }
            finally { root.ShowEast(state); }
            Debug.Log("[East] Matched transforms and both visibility states for "+east.Lots.Count+" sites");
        }
    }
}

using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // Q03 and Q06 each keep one terrain mesh and a pair of mutually exclusive study roots.
    // The partial building cache is baked from the full enabled ID set, never per distance.
    public sealed class TavdaNeighborhood
    {
        [Serializable] public class Site
        {
            public int id;
            public string resource, label;
            public float[] position;
            public float yaw;
        }
        [Serializable] class Index { public string cell; public Site[] sites; public int[] held; }
        [Serializable] class Parts { public Part[] parts; }
        [Serializable] class Part
        {
            public string cache;
            public float[] origin_world;
            public int vertices, triangles;
        }

        public readonly GameObject Original, Current;
        public readonly string Cell;
        public readonly Dictionary<int,GameObject> Sites = new Dictionary<int,GameObject>();
        readonly HashSet<string> replaced = new HashSet<string>();
        readonly Site[] entries;
        static Vector3 Point(float[] a) => new Vector3(a[0],a[1],a[2]);

        public bool Replaces(string file) => replaced.Contains(file);

        internal TavdaNeighborhood(Transform tile, List<object> ids, Shader shader, Shader triplanar,
            Dictionary<string,Material> materials, List<Mesh> meshes, List<GameObject> optional, bool detailed)
        {
            Cell=tile.name;
            string path=Path.Combine(Application.streamingAssetsPath,"Paired",Cell);
            var list=JsonUtility.FromJson<Index>(File.ReadAllText(Path.Combine(path,"sites.json")));
            var parts=JsonUtility.FromJson<Parts>(File.ReadAllText(Path.Combine(path,"parts.json")));
            var remaining=new HashSet<int>();
            foreach (object id in ids) remaining.Add(Convert.ToInt32(id));
            if (list.cell!=Cell || list.sites.Length!=(Cell=="Q03"?36:19) ||
                parts.parts.Length!=(Cell=="Q03"?2:3)) throw new InvalidDataException(Cell+" unexpected assembly");
            foreach (int id in list.held)
                if (!remaining.Remove(id)) throw new InvalidDataException("Invalid hold "+id);

            entries=list.sites;
            Original=new GameObject(Cell+" previous");
            Current=new GameObject(Cell+" studied");
            Original.transform.SetParent(tile,false);
            Current.transform.SetParent(tile,false);
            int triangles=0,colliders=0;
            foreach (var s in entries)
            {
                if (!remaining.Remove(s.id) || !s.resource.StartsWith(Cell+"/",StringComparison.Ordinal) ||
                    s.resource.Contains("..")) throw new InvalidDataException("Unexpected study "+s.id);
                var source=Resources.Load<GameObject>(s.resource);
                if (!source) throw new InvalidDataException("Missing study "+s.resource);
                var go=UnityEngine.Object.Instantiate(source,Current.transform,false);
                go.name=source.name;
                var t=go.transform;
                if (Vector3.Distance(t.position,Point(s.position))>.001f ||
                    Quaternion.Angle(t.rotation,Quaternion.Euler(0,s.yaw,0))>.1f ||
                    (t.lossyScale-Vector3.one).sqrMagnitude>1e-8f)
                    throw new InvalidDataException("Misplaced "+s.id+" at "+t.position+" yaw "+t.eulerAngles);
                Sites.Add(s.id,go);
                var renderers=go.GetComponentsInChildren<MeshFilter>(true);
                if (renderers.Length==0) throw new InvalidDataException("Empty study "+s.id);
                foreach (var part in renderers)
                {
                    var mesh=part.sharedMesh;
                    if (!mesh) throw new InvalidDataException("Missing mesh "+s.id);
                    for (int i=0;i<mesh.subMeshCount;i++) triangles+=(int)mesh.GetIndexCount(i)/3;
                }
                colliders+=go.GetComponentsInChildren<Collider>(true).Length;
            }
            if (remaining.Count!=0) throw new InvalidDataException("Unassigned "+Cell+" sites");
            foreach (var a in parts.parts)
            {
                if (Path.GetFileName(a.cache)!=a.cache || !a.cache.StartsWith(Cell.ToLowerInvariant()+"_") ||
                    a.cache.EndsWith("_ground.bytes") || !replaced.Add(a.cache))
                    throw new InvalidDataException("Invalid replacement part "+a.cache);
                var mesh=TavdaQuarterMesh.Read(Path.Combine(path,a.cache),a.triangles);
                if (mesh.vertices.Length!=a.vertices) throw new InvalidDataException(a.cache);
                var go=TavdaQuarterMesh.InstantiatePart(mesh,Current.transform,"Retained "+a.cache,
                    Point(a.origin_world),shader,triplanar,materials,meshes,true);
                if (a.cache.EndsWith("_estimates.bytes") || a.cache.EndsWith("_optional.bytes")) optional.Add(go);
            }
            Show(detailed);
            Debug.Log($"[Neighborhood] {Cell} {Sites.Count} studies, {list.held.Length} holds, {triangles} triangles, {colliders} colliders incl. optional");
        }

        public void Show(bool detailed)
        {
            (detailed ? Original : Current).SetActive(false);
            (detailed ? Current : Original).SetActive(true);
        }

        public void Views(List<TavdaTeleportPoint> list)
        {
            foreach (var s in entries)
            {
                Vector3 p=Point(s.position);
                string title=Cell=="Q03" ? "Kirova east" : "North";
                string label=s.label;
                if (Cell=="Q03")
                {
                    if (label.StartsWith("P")) label="Proletarskaya "+label.Substring(1);
                    else if (label.StartsWith("U")) label="Uritskogo "+label.Substring(1);
                    else if (label.StartsWith("K")) label="Pushkina "+label.Substring(1);
                    else if (label.StartsWith("Z")) label="Zavodskaya "+label.Substring(1);
                    else label="Kirova "+label;
                }
                list.Add(new TavdaTeleportPoint { Name=title+" · "+label, Position=p+new Vector3(-14,33,19),
                    LookTarget=p+Vector3.up*1.8f, VerticalFieldOfView=53 });
            }
        }

        public void Check()
        {
            bool active=Current.activeSelf;
            try
            {
                foreach(bool detailed in new[]{false,true})
                {
                    Show(detailed);
                    Physics.SyncTransforms();
                    if (Original.activeInHierarchy==detailed || Current.activeInHierarchy!=detailed)
                        throw new Exception(Cell+" replacement visibility");
                    foreach (var s in entries)
                    {
                        GameObject go=Sites[s.id];
                        if (go.activeInHierarchy!=detailed || Vector3.Distance(go.transform.position,Point(s.position))>.001f)
                            throw new Exception(Cell+" study pose "+s.id);
                        if (!detailed) continue;
                        foreach (var col in go.GetComponentsInChildren<Collider>())
                        {
                            if (col is MeshCollider mc && !mc.sharedMesh)
                                throw new Exception(Cell+" missing collider "+s.id);
                            if (col.enabled && col.bounds.size.sqrMagnitude<1e-9f)
                                throw new Exception(Cell+" empty collider "+s.id+" "+col.name);
                        }
                    }
                }
                Debug.Log($"[Neighborhood] {Cell} {entries.Length} study transforms, colliders and visibility passed");
            }
            finally { Show(active);Physics.SyncTransforms(); }
        }
    }
}

using System;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;

namespace Tavda3D
{
    public sealed partial class TavdaStudies
    {
        GameObject n2Tree,verge57;
        MeshCollider n2Layer;
        Mesh n2Context,n2Clear;

        // Inventory N2 is illustrative. The June street views show an open verge
        // between the camera and 57. Suppress the trunk and its collision together.
        void SelectVerge(bool at57)
        {
            if (!n2Tree) return;
            if (verge57.activeSelf!=at57) verge57.SetActive(at57);
            bool clear=at57 || (Enabled && Current==1);
            if (n2Tree.activeSelf==clear) n2Tree.SetActive(!clear);
            var target=clear ? n2Clear : n2Context;
            if (n2Layer.sharedMesh!=target) n2Layer.sharedMesh=target;
        }

        // Preserve the original collision faces exactly in the district view.
        // The separate Previous street mesh remains untouched.
        void ReplaceN2Visual(TavdaKirova row)
        {
            const string digest = "F0BB713CB15ACCD6394CAD3918BDE123BC196B1C8DB481934EAF8E4A149796F6";
            var parent = row.transform.Find("q02_green");
            if (!parent || parent.childCount != 0 ||
                (parent.position - new Vector3(-1219,35,-156)).sqrMagnitude > .000001f)
                throw new InvalidDataException("Unexpected N2 parent");
            using var hash = SHA256.Create();
            using var source = File.OpenRead(Path.Combine(Application.streamingAssetsPath,"Kirova","q02_green.bytes"));
            if (BitConverter.ToString(hash.ComputeHash(source)).Replace("-","") != digest)
                throw new InvalidDataException("Recheck N2 ranges against the revised boulevard");

            Mesh mesh = parent.GetComponent<MeshFilter>().sharedMesh;
            Mesh collider = parent.GetComponent<MeshCollider>().sharedMesh;
            var materials = parent.GetComponent<MeshRenderer>().sharedMaterials;
            if (!mesh || !collider || mesh == collider || collider.GetIndexCount(0) != 1920*3 ||
                mesh.vertexCount != 47088 || mesh.subMeshCount != 6 || materials.Length != 6 ||
                materials[4].name != "Q01_foliage_olive" || materials[5].name != "Q01_k_birch")
                throw new InvalidDataException("Unexpected N2 mesh layout");

            int[] Excluding(int submesh, int total, int begin, int end, int vertex)
            {
                var src = mesh.GetTriangles(submesh);
                if (src.Length != 3*total) throw new InvalidDataException("N2 group length");
                for (int i=begin*3; i<end*3; i++)
                    if (src[i] != vertex+i-begin*3) throw new InvalidDataException("N2 vertex order");
                var dst = new int[3*(total-end+begin)];
                Array.Copy(src, dst, 3*begin);
                Array.Copy(src, end*3, dst, begin*3, (total-end)*3);
                return dst;
            }

            var crown = Excluding(4,3528,3360,3528,43632);
            var trunk = Excluding(5,984,960,972,47016);
            var ids = collider.GetTriangles(0);
            var positions = collider.vertices;
            var visual = mesh.vertices;
            // Last material in the physical list, final twelve faces are another trunk.
            int start=ids.Length-24*3;
            for (int i=0;i<36;i++)
                if (!positions[ids[start+i]].Equals(visual[47016+i]))
                    throw new InvalidDataException("N2 collider no longer matches the visible trunk");
            n2Layer=parent.GetComponent<MeshCollider>();
            n2Context=collider;
            n2Clear=Own(new Mesh { name="Kirova verge at 57",indexFormat=collider.indexFormat });
            var retained=new int[ids.Length-36];
            Array.Copy(ids,retained,start);
            Array.Copy(ids,start+36,retained,start,retained.Length-start);
            n2Clear.vertices=positions;
            n2Clear.SetTriangles(retained,0);

            var shape = JsonUtility.FromJson<Shape>(File.ReadAllText(Path.Combine(path,"N2-birch.json")));
            var tree = Attach(parent,shape,false);
            n2Tree=tree.gameObject;
            tree.transform.localPosition = new Vector3(76.7236595f,1.9685687f,.9484725f);
            mesh.SetTriangles(crown,4,false);
            mesh.SetTriangles(trunk,5,false);
            Debug.Log($"[Kirova] N2 illustrative birch {shape.vertices} vertices, {shape.triangles} triangles, original collider");
        }
    }
}

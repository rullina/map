using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // The general character follows the July panorama. Individual stems are reconstructions.
    // Keep the footpath open and never add triangles to the driving or pedestrian layers.
    internal sealed class SchoolFringe : MonoBehaviour
    {
        const string Label = "Rail-side weeds";
        Shader shader;
        Material finish;
        Transform trees;
        Renderer grass;
        void OnEnable()
        {
            if (finish || !shader) return;
            finish = new Material(shader) { name = Label };
            grass = GetComponent<MeshRenderer>();
            grass.sharedMaterial = finish;
            trees = transform.parent.parent.Find("q01_vegetation");
        }
        void LateUpdate()
        {
            if (trees && grass && grass.enabled != trees.gameObject.activeInHierarchy)
                grass.enabled = trees.gameObject.activeInHierarchy;
        }
        void OnDestroy()
        {
            if (!finish) return;
            if (Application.isPlaying) Destroy(finish);
            else DestroyImmediate(finish);
        }
        internal static void Install(GameObject part,List<Mesh> owned)
        {
            if (!part.transform.Find("U45 low white rail") || part.transform.Find(Label)) return;
            var shader = Resources.Load<Shader>("SchoolFringe");
            if (!shader || !shader.isSupported) return;
            var plant = new Batch();
            plant.Strip(-20.62f,-5.57f);
            plant.Strip(-3.88f,-2.37f);
            plant.Strip(2.42f,21.78f);
            var mesh = new Mesh { name=Label, indexFormat=IndexFormat.UInt32 };
            owned.Add(mesh);
            mesh.SetVertices(plant.points);
            mesh.SetColors(plant.color);
            mesh.SetTriangles(plant.triangles,0);
            var go = new GameObject(Label){layer=part.layer,isStatic=true};
            go.SetActive(false);
            go.transform.SetParent(part.transform,false);
            go.transform.localPosition = new Vector3(-11.87f,.37324f,43.39f);
            go.AddComponent<MeshFilter>().sharedMesh=mesh;
            var mr=go.AddComponent<MeshRenderer>();
            mr.shadowCastingMode=ShadowCastingMode.Off;
            mr.lightProbeUsage=LightProbeUsage.Off;
            mr.reflectionProbeUsage=ReflectionProbeUsage.Off;
            go.AddComponent<SchoolFringe>().shader=shader;
            go.SetActive(true);
        }
        sealed class Batch
        {
            internal readonly List<Vector3> points=new List<Vector3>();
            internal readonly List<Color32> color=new List<Color32>();
            internal readonly List<int> triangles=new List<int>();
            uint seed=27482933;
            float Rand()
            {
                seed^=seed<<13; seed^=seed>>17; seed^=seed<<5;
                return (seed & 0xffffff)/16777216f;
            }
            public void Strip(float start,float end)
            {
                var axis = start<0 ? new Vector3(.95333121f,0,.30192648f) : new Vector3(.95732771f,0,.28900459f);
                var face = Vector3.Cross(axis,Vector3.up);
                for(float s=start; s<end; s+=.008f+.016f*Rand())
                {
                    float patch = Mathf.PerlinNoise(21.1f+s*.83f,67.27f);
                    if (Rand() > .51f+patch*.69f) continue;
                    float f=(Rand()+Rand()-1)*(.25f+patch*.41f);
                    bool dry = Rand()<.09f+(.66f-patch)*.58f;
                    bool wide = !dry && Rand()<.155f;
                    float h = (.04f+.13f*Rand())*(.54f+.96f*patch)*Mathf.Clamp(1.21f-Mathf.Abs(f)*2.56f,.23f,1);
                    var p=axis*s+face*(1.16f+f)-Vector3.up*.006f;
                    float tone = .69f+.74f*Rand();
                    Color c = (wide ? new Color(.078f,.164f,.025f) : dry ? new Color(.44f,.322f,.119f) :
                        Color.Lerp(new Color(.133f,.195f,.037f),new Color(.288f,.32f,.07f),Rand()))*tone;
                    int count=wide?6:5+(int)(Rand()*4);
                    float angle=Rand()*6.28318f;
                    for(int n=0;n<count;n++)
                    {
                        angle+=2.4f;
                        float length=h*(.54f+Rand()*.8f);
                        var along = new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle));
                        var basePoint=p+along*(.007f+.011f*Rand());
                        var width=Vector3.Cross(along,Vector3.up)*(wide?.0125f:.0023f+.002f*Rand());
                        var lift = Vector3.up*(wide?.68f:1)*length;
                        var bend = along*(wide?1.23f:.21f+.56f*Rand())*length;
                        var mid = basePoint+lift*.63f+bend*.31f;
                        var tip = basePoint+lift+bend;
                        var broad=width*(wide?1.2f:.74f);
                        int i=points.Count;
                        points.Add(basePoint-width*.61f);points.Add(basePoint+width*.61f);
                        points.Add(mid-broad);points.Add(mid+broad);points.Add(tip);
                        color.Add(c*.27f);color.Add(c*.31f);color.Add(c*.72f);color.Add(c*.98f);color.Add(c*1.17f);
                        triangles.Add(i);triangles.Add(i+2);triangles.Add(i+1);
                        triangles.Add(i+1);triangles.Add(i+2);triangles.Add(i+3);
                        triangles.Add(i+2);triangles.Add(i+4);triangles.Add(i+3);
                    }
                }
            }
        }
    }
}

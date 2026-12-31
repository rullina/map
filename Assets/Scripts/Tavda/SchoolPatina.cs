using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // U32 owns the mesh and the shared finish. Only its wall slot gets a private material.
    [DefaultExecutionOrder(500)]
    [DisallowMultipleComponent]
    internal sealed class SchoolPatina : MonoBehaviour
    {
        const int Wall = 2, Panel = 3;
        MeshRenderer target;
        Material original, finish;

        internal static void Install(GameObject part, string[] keys, List<Mesh> owned)
        {
            if (!part || part.name != "q01_g1_school1" || !SchoolLook.Active || owned == null) return;
            var end = part.transform.Find("Gym street end");
            if (!end || !end.GetComponent<SchoolGable>() || end.GetComponent<SchoolPatina>()) return;
            var filter = end.GetComponent<MeshFilter>();
            var mesh = filter ? filter.sharedMesh : null;
            if (!mesh || mesh.name != "Q01 gym street end" || !owned.Contains(mesh) ||
                mesh.vertexCount != 3312 || mesh.subMeshCount != 4 || mesh.GetIndexCount(Wall) != 792 ||
                mesh.GetVertexAttributeDimension(UnityEngine.Rendering.VertexAttribute.TexCoord0) != 3) return;
            end.gameObject.AddComponent<SchoolPatina>();
        }

        // An active child calls Awake during AddComponent. A dormant tile defers both installers.
        void Awake() => Bind();
        void Start() { if (!original) Bind(); }

        void Bind()
        {
            target = GetComponent<MeshRenderer>();
            if (!target) return;
            var slots = target.sharedMaterials;
            if (slots.Length != 4 || !slots[Wall] || slots[Wall] != slots[Panel]) return;
            var source = slots[Wall];
            if (!source.shader || source.shader.name != "Tavda3D/URP/SchoolGable") return;
            original = source;
            var shader = Resources.Load<Shader>("SchoolPatina");
            if (!shader || !shader.isSupported) return;

            finish = new Material(shader) { name = "Q01 gym end plaster U47" };
            finish.SetColor("_BaseColor", source.GetColor("_BaseColor"));
            finish.SetTexture("_BaseMap", source.GetTexture("_BaseMap"));
            finish.SetTexture("_NormalMap", source.GetTexture("_NormalMap"));
            slots[Wall] = finish;
            target.sharedMaterials = slots;
        }

        void OnDestroy()
        {
            if (!finish) return;
            if (target && original)
            {
                var slots = target.sharedMaterials;
                if (slots.Length == 4 && slots[Wall] == finish && slots[Panel] == original)
                {
                    slots[Wall] = original;
                    target.sharedMaterials = slots;
                }
            }
            Destroy(finish);
        }
    }
}

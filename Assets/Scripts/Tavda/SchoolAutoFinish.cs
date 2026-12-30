using UnityEngine;

namespace Tavda3D
{
    internal static class SchoolAutoFinish
    {
        // TavdaStudies.Finish owns a distinct pair per visual shell. Retain
        // those objects, their authored names and the usual Release lifetime.
        internal static void Install(MeshRenderer near)
        {
            if (!near || !near.transform.parent || near.GetComponent<MeshCollider>()) return;
            var filter = near.GetComponent<MeshFilter>();
            var mesh = filter ? filter.sharedMesh : null;
            var slots = near.sharedMaterials;
            string key = near.transform.parent.name;
            if (!mesh || key.Length != 6 || !key.StartsWith("V01-0", System.StringComparison.Ordinal) ||
                key[5] < '1' || key[5] > '6' || mesh.name != key + "-visual.bytes" ||
                mesh.subMeshCount != 7 || slots.Length != 7 || !slots[0] || !slots[1] ||
                (slots[0].name != "V01_pale" && slots[0].name != "V01_deep") ||
                slots[1].name != "V01_glazing") return;
            var finish = Resources.Load<Shader>("SchoolAutoFinish");
            var daylight = Resources.Load<Texture2D>("TavdaDay");
            if (!finish || !finish.isSupported || !daylight) return;

            Vector3 extent = mesh.bounds.extents;
            var shell = new Vector4(extent.x, mesh.bounds.max.y, extent.z, key[5] - '0');
            for (int i = 0; i < 2; ++i)
            {
                Material mat = slots[i];
                float roughness = mat.GetFloat("_Roughness");
                float metallic = mat.GetFloat("_Metallic");
                mat.shader = finish;
                mat.SetTexture("_Daylight", daylight);
                mat.SetVector("_Shell", shell);
                mat.SetFloat("_Glass", i);
                mat.SetFloat("_Roughness", roughness);
                mat.SetFloat("_Metallic", metallic);
            }
        }
    }
}

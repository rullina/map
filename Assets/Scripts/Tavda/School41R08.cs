using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // One visual child of q16_ground. The district owns the mesh and the shared sidewalk.
    internal sealed class School41R08 : MonoBehaviour
    {
        const string Label = "School41 R08 approach";
        MeshRenderer ground, path;

        void OnEnable() => LateUpdate();

        void LateUpdate()
        {
            bool show = ground && ground.enabled && !ground.forceRenderingOff;
            if (path && path.enabled != show) path.enabled = show;
        }

        static uint Mix(uint h, uint x) => unchecked((h ^ x) * 16777619u);
        static uint Bits(float x) => unchecked((uint)BitConverter.SingleToInt32Bits(x));

        // Validate the loaded floor, including its road and sidewalk boundaries.
        static bool Matches(Mesh src, byte[] roots)
        {
            if (!src || !src.isReadable || src.vertexCount != 8520 || src.subMeshCount != 7 ||
                roots == null || roots.Length != 15295) return false;
            uint hash = 2166136261u;
            foreach (byte b in roots) hash = Mix(hash, b);
            if (hash != RootsHash) return false;
            var v = src.vertices;
            hash = 2166136261u;
            for (int k = 0; k < src.subMeshCount; k++)
                foreach (int i in src.GetTriangles(k))
                {
                    Vector3 a = v[i];
                    hash = Mix(Mix(Mix(Mix(hash, (uint)i), Bits(a.x)), Bits(a.y)), Bits(a.z));
                }
            return hash == 0x22df1291u;
        }

        // Called once from the validated SchoolVerge install. Keep all original
        // record numbers for its random seeds. Return no omissions on failure.
        internal static bool[] Install(GameObject part, string[] keys, List<Mesh> owned, byte[] roots)
        {
            if (!part || part.name != "q16_ground" || owned == null || keys == null || keys.Length != 7 ||
                keys[1] != "paving_asphalt" || keys[3] != "sidewalk_grey" || keys[5] != "terrain_grass" ||
                part.transform.position != new Vector3(-619,24,-656) ||
                part.transform.rotation != Quaternion.identity || part.transform.lossyScale != Vector3.one ||
                part.transform.Find(Label)) return null;
            var parent = part.GetComponent<MeshRenderer>();
            if (!parent || !Matches(part.GetComponent<MeshFilter>()?.sharedMesh, roots)) return null;
            var mats = parent.sharedMaterials;
            if (mats == null || mats.Length != keys.Length || !mats[3]) return null;

            var skip = new bool[roots.Length / 7];
            foreach (int i in Omit) skip[i] = true;
            GameObject child = null;
            Mesh mesh = null;
            try
            {
                // The top follows each source triangle at +4 mm. Close the cut
                // edges back down to the floor without adding a physical step.
                int n = Rim.Length;
                var v = new Vector3[2*n];
                var indices = new int[Top.Length + 6*n];
                Top.CopyTo(indices, 0);
                int k = Top.Length;
                for (int i = 0; i < n; ++i)
                {
                    int j = (i+1)%n;
                    v[i] = Rim[i];
                    v[i+n] = Rim[i] - Vector3.up*.004f;
                    indices[k++] = j; indices[k++] = i; indices[k++] = i+n;
                    indices[k++] = j; indices[k++] = i+n; indices[k++] = j+n;
                }
                mesh = new Mesh { name = Label };
                mesh.vertices = v;
                mesh.triangles = indices;
                mesh.RecalculateNormals();
                mesh.UploadMeshData(true);

                child = new GameObject(Label) { layer = part.layer };
                child.SetActive(false);
                child.transform.SetParent(part.transform, false);
                child.AddComponent<MeshFilter>().sharedMesh = mesh;
                var r = child.AddComponent<MeshRenderer>();
                r.sharedMaterial = mats[3];
                r.shadowCastingMode = ShadowCastingMode.Off;
                r.receiveShadows = true;
                r.lightProbeUsage = LightProbeUsage.Off;
                r.reflectionProbeUsage = ReflectionProbeUsage.Off;
                r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                r.enabled = false;
                var host = child.AddComponent<School41R08>();
                host.ground = parent;
                host.path = r;
                child.SetActive(true);
                owned.Add(mesh);
                return skip;
            }
            catch (Exception error)
            {
                if (child) { child.SetActive(false); Release(child); }
                if (mesh) Release(mesh);
                Debug.LogWarning("[R08] Skipped approach. " + error.Message, part);
                return null;
            }
        }

        static void Release(UnityEngine.Object obj)
        {
            if (Application.isPlaying) Destroy(obj);
            else DestroyImmediate(obj);
        }

        // Generated by bake.py. Q16 local metres, clockwise in XZ.
        const uint RootsHash = 0xcf8561a8u;
        static readonly int[] Omit = {
            1788,1791,1800,1809,1824,1829,1836,1842,1847,1849,1851,1856,
            1857,1859,1860,1861,1863,1864,1865,1867,1868,1869,1871,1872,
            1873,1874,1875,1876,1877,1878,1880,1881,1883,1884,1885,1887,
            1888,1992,1993,1994,1996,1997,1999,2001,2002,
        };
        static readonly Vector3[] Rim = {
            new Vector3(-16.0059376f,-3.02138948f,-78.143425f),
            new Vector3(-16.031147f,-3.00752544f,-77.8622665f),
            new Vector3(-16.0511322f,-2.99653411f,-77.6393738f),
            new Vector3(-16.6273556f,-2.67963266f,-71.2128601f),
            new Vector3(-17.1331577f,-2.40145922f,-65.5717239f),
            new Vector3(-17.3131733f,-2.30245733f,-63.5640373f),
            new Vector3(-17.3505974f,-2.29229546f,-63.3579636f),
            new Vector3(-17.4223862f,-2.28407526f,-63.1912651f),
            new Vector3(-17.5285358f,-2.27779675f,-63.063942f),
            new Vector3(-17.6690521f,-2.27345991f,-62.9759903f),
            new Vector3(-17.8439312f,-2.27106452f,-62.9274139f),
            new Vector3(-18.0531731f,-2.27061081f,-62.9182167f),
            new Vector3(-19.7091007f,-2.27439284f,-62.9949112f),
            new Vector3(-20.7768574f,-2.27683139f,-63.0443649f),
            new Vector3(-22.4052105f,-2.28055024f,-63.1197815f),
            new Vector3(-25.3373184f,-2.28724694f,-63.2555809f),
            new Vector3(-30.7438622f,-2.29959488f,-63.5059891f),
            new Vector3(-25.3373184f,-2.21688962f,-61.8287888f),
            new Vector3(-24.2951279f,-2.20094705f,-61.5054893f),
            new Vector3(-22.0582981f,-2.19583845f,-61.4018898f),
            new Vector3(-21.6214924f,-2.19484091f,-61.3816605f),
            new Vector3(-21.3350677f,-2.19418669f,-61.3683929f),
            new Vector3(-17.1546745f,-2.18463922f,-61.174778f),
            new Vector3(-16.7454224f,-2.18552661f,-61.1927719f),
            new Vector3(-16.4033794f,-2.19021153f,-61.2877808f),
            new Vector3(-16.1285496f,-2.19869399f,-61.4598007f),
            new Vector3(-15.9209299f,-2.21097422f,-61.7088318f),
            new Vector3(-15.7805214f,-2.22705197f,-62.034874f),
            new Vector3(-15.707324f,-2.24692726f,-62.4379311f),
            new Vector3(-15.2581625f,-2.49394941f,-67.4473495f),
            new Vector3(-14.554697f,-2.88082981f,-75.292984f),
            new Vector3(-14.3443117f,-2.99653411f,-77.6393738f),
            new Vector3(-14.3213301f,-3.00917315f,-77.8956833f),
            new Vector3(-14.3180962f,-3.01095009f,-77.9317245f),
            new Vector3(-14.3350801f,-3.0112083f,-77.9369583f),
            new Vector3(-14.3472004f,-3.00951433f,-77.9026031f),
            new Vector3(-15.1592989f,-3.02364469f,-78.1891556f),
            new Vector3(-15.9793568f,-3.03600669f,-78.4398499f),
        };
        static readonly int[] Top = {
            0,36,37,33,34,35,35,32,33,1,35,36,36,0,1,
            31,35,1,1,2,31,35,31,32,20,13,14,14,19,20,
            30,2,3,2,30,31,18,14,15,15,17,18,14,18,19,
            21,12,13,13,20,21,29,3,4,3,29,30,26,8,24,
            24,25,26,8,27,28,28,29,4,22,12,21,24,8,23,
            8,26,27,28,4,5,12,22,11,23,8,22,28,5,6,
            11,22,10,28,6,7,10,22,9,28,7,8,22,8,9,
            16,17,15,
        };
    }
}

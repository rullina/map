using System;
using System.Linq;
using UnityEngine;

namespace Tavda3D
{
    // QA copy only. Call from the same assembly after the district loads, with vegetation on.
    internal static class ToggleProbe
    {
        internal static void Run(TavdaWorldBootstrap world)
        {
            var s = world.Studies;
            if (!world.loadDistrict || s.ActiveParcel >= 0)
                throw new InvalidOperationException("Start with the district and no inspection.");
            bool enabled = s.Enabled;
            int frame = s.Current;
            var parcels = Enumerable.Range(0,s.ParcelCount).Where(i =>
                s.ParcelId(i).StartsWith("P3") || s.ParcelId(i).StartsWith("Q01")).ToArray();
            if (parcels.Length < 2) throw new Exception("Missing Q01 masks");
            int[] Snapshot() => world.ActiveGroup.GetComponentsInChildren<MeshCollider>(true)
                .Select(c => c.sharedMesh.GetInstanceID()).OrderBy(id => id).ToArray();
            void Verify(int current)
            {
                if (s.ActiveParcel != current || !parcels.All(s.PartsMatch))
                    throw new Exception("Stale Q01 layers");
                bool fitted = current >= 0 && s.ParcelId(current) == "P31-274846129";
                var ray = new Ray(new Vector3(-1137.085083f,36.25f,-276.961121f),
                    new Vector3(.26723838f,0,-.96363045f));
                if (!Physics.Raycast(ray,out var hit,10f,~0,QueryTriggerInteraction.Ignore) ||
                    hit.collider.name != (fitted ? "P31-274846129-solid" : "q01_static_details") ||
                    Mathf.Abs(hit.distance-(fitted ? 7.707991f : 4.219762f)) >= .002f)
                    throw new Exception("31 Pushkina gate after switch " + current);
            }
            try
            {
                foreach (int i in parcels) s.InspectParcel(i);
                s.Select(true,0);
                Verify(-1);
                int[] warm = Snapshot();
                for (int pass=0;pass<8;pass++)
                {
                    foreach (int i in parcels)
                    {
                        s.InspectParcel(i);
                        if (s.ActiveParcel != i || !s.SelectedLot.activeInHierarchy || !parcels.All(s.PartsMatch))
                            throw new Exception("Stale mask " + s.ParcelId(i));
                        // Other parcels have their own retained gate mesh names.
                        if (s.ParcelId(i) == "P31-274846129") Verify(i);
                    }
                    s.Select(true,0);
                    Verify(-1);
                    if (!warm.SequenceEqual(Snapshot())) throw new Exception("Collider mesh ownership changed");
                }
                Debug.Log($"[Q01M] {8*parcels.Length} direct switches and 8 resets passed");
            }
            finally { s.Select(enabled,frame); }
        }
    }
}

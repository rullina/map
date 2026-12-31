using System;
using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    internal static class RoomWindow
    {
        // Called inside Visit, before Current is assigned. The existing finishes
        // cache owns each material and already releases it in OnDestroy.
        internal static Material For(TavdaInteriors.View view, TavdaInteriors.Part part,
                                     Dictionary<string, Material> finishes)
        {
            if (part.label != "window glow" || part.finish != "light" || part.shape != "box" ||
                part.solid || view.pin || view.id == null ||
                !view.id.StartsWith("fiction-H", StringComparison.Ordinal)) return null;

            string key = "RoomWindow/" + view.id;
            if (finishes.TryGetValue(key, out var existing)) return existing;
            var shader = Resources.Load<Shader>("RoomWindow");
            if (!shader || !shader.isSupported) return null; // Keep the original lit panel.

            // All windows on one wall see the same scene. The house is placed
            // at (0,-400,0), so its floor plan uses room-local XZ directly.
            float w = view.right - view.left, d = view.far - view.near;
            float radius = .5f * Mathf.Sqrt(w * w + d * d);
            uint hash = 2166136261u;
            foreach (char ch in view.id) hash = unchecked((hash ^ ch) * 16777619u);
            float seed = (hash & 65535u) * (1f / 65536f);
            var window = new Material(shader) { name = key };
            window.SetVector("_Study", new Vector4(.5f * (view.left + view.right),
                .5f * (view.near + view.far), radius, seed));
            finishes.Add(key, window);
            return window;
        }
    }
}

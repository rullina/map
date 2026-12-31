using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    // The district can be discarded before any of its vegetation becomes visible.
    // SchoolGrove creates this component while active, before attaching the group.
    public sealed class SchoolGroveOwner : MonoBehaviour
    {
        readonly List<Object> assets = new List<Object>(13);

        internal T Own<T>(T asset) where T : Object
        {
            assets.Add(asset);
            return asset;
        }

        void OnDestroy()
        {
            for (int i = assets.Count - 1; i >= 0; --i)
                if (assets[i]) Discard(assets[i]);
            assets.Clear();
        }

        internal static void Discard(Object target)
        {
            if (Application.isPlaying) Destroy(target);
            else DestroyImmediate(target);
        }
    }
}

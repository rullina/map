using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Tavda3D
{
    public static class TavdaTextureLoader
    {
        private static readonly Dictionary<string, Texture2D> Cache = new Dictionary<string, Texture2D>();

        public static Texture2D LoadTexture(string fileName, bool isNormalMap = false)
        {
            if (string.IsNullOrEmpty(fileName)) return null;
            string key = isNormalMap ? ("N_" + fileName) : fileName;
            if (Cache.TryGetValue(key, out var cached) && cached != null)
                return cached;

            string path = Path.Combine(Application.streamingAssetsPath, "textures", fileName);
            if (!File.Exists(path)) return null;

            byte[] bytes = File.ReadAllBytes(path);
            var tex = new Texture2D(2, 2, TextureFormat.RGBA32, true, isNormalMap);
            tex.LoadImage(bytes, false);
            tex.wrapMode = TextureWrapMode.Repeat;
            tex.filterMode = FilterMode.Trilinear;
            tex.anisoLevel = 8;
            tex.Apply(true, true);
            Cache[key] = tex;
            return tex;
        }

        public static void ClearCache()
        {
            foreach (var kv in Cache)
            {
                if (kv.Value != null)
                {
                    if (Application.isPlaying) Object.Destroy(kv.Value);
                    else Object.DestroyImmediate(kv.Value);
                }
            }
            Cache.Clear();
        }

    }
}

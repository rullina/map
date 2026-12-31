using System;
using UnityEngine;

namespace Tavda3D
{
    internal static class BlockFinish
    {
        const string School = "../school40/";
        const string Scan = School + "scan/";

        // One material for all visible block batches. District owns the material,
        // TavdaTextureLoader and Resources retain ownership of the textures.
        internal static Material Create()
        {
            var shader = Resources.Load<Shader>("BlockFinish");
            if (!shader || !shader.isSupported)
            {
                Debug.LogWarning("BlockFinish unavailable, using basic district material.");
                shader = Resources.Load<Shader>("FieldSurface");
                if (shader && shader.isSupported) return new Material(shader) { name = "Blocks_Basic" };
                var lit = Resources.Load<Material>("Q01_Lit");
                if (lit && lit.shader && lit.shader.isSupported) return new Material(lit) { name = "Blocks_Lit" };
                throw new InvalidOperationException("No supported district material in Resources.");
            }

            var mat = new Material(shader) { name = "Blocks_Finish" };
            var sky = Resources.Load<Texture2D>("TavdaDay");
            mat.SetTexture("_Daylight", sky ? sky : Texture2D.blackTexture);

            // RGB = inverse channel means measured after sRGB decoding, W = normal strength.
            Bind(mat, "_Stucco", Scan + "white_stucco_diff_1k.jpg", Scan + "white_stucco_nor_gl_1k.jpg",
                 new Vector4(1.4702f, 1.5354f, 1.5888f, .86f));
            Bind(mat, "_Siding", Scan + "weathered_plank_siding_color.jpg", Scan + "weathered_plank_siding_normal.jpg",
                 new Vector4(13.6659f, 20.8555f, 30.5722f, .60f));
            Bind(mat, "_Concrete", Scan + "concrete_wall_004_color.jpg", Scan + "concrete_wall_004_normal.jpg",
                 new Vector4(5.514f, 5.8472f, 7.9206f, .92f));
            Bind(mat, "_Brick", School + "U11.png", School + "U11n.png",
                 new Vector4(1.9401f, 1.9392f, 1.9374f, .90f));
            Bind(mat, "_Zinc", School + "U10.png", School + "U10n.png",
                 new Vector4(1.9374f, 1.9375f, 1.9374f, 1.0f));
            Bind(mat, "_Enamel", School + "U12.png", School + "U12n.png",
                 new Vector4(1.9187f, 1.9187f, 1.9187f, .95f));
            Bind(mat, "_Tar", "asphalt_02_diff_2k.jpg", "asphalt_02_nor_gl_1k.jpg",
                 new Vector4(8.6065f, 8.7455f, 9.8083f, .66f));
            return mat;
        }

        static Texture2D Tile(string path, bool normal)
        {
            try
            {
                var tex = TavdaTextureLoader.LoadTexture(path, normal);
                if (tex && tex.width > 2 && tex.height > 2) return tex;
                Debug.LogWarning("BlockFinish missing or invalid tile " + path);
            }
            catch (Exception e)
            {
                Debug.LogWarning("BlockFinish cannot load " + path + " (" + e.Message + ")");
            }
            return null;
        }

        static void Bind(Material mat, string slot, string color, string bump, Vector4 gain)
        {
            var albedo = Tile(color, false);
            var normal = Tile(bump, true);
            if (!albedo) gain.x = gain.y = gain.z = 1f;
            if (!normal) gain.w = 0f;
            mat.SetTexture(slot, albedo ? albedo : Texture2D.whiteTexture);
            mat.SetTexture(slot + "Normal", normal ? normal : Texture2D.whiteTexture);
            mat.SetVector(slot + "Gain", gain);
        }
    }
}

using System;
using System.IO;
using System.IO.Compression;
using UnityEngine;

namespace Tavda3D
{
    // A single world field keeps illumination and worn verges continuous across tiles.
    // The buffers describe lighting and surface coverage. They never move a vertex.
    internal static class TavdaGround
    {
        static Texture2D grade, verges, nearField;
        public static void Shade(Material mat)
        {
            if (!SchoolLook.Active) return;
            if (!nearField)
            {
                const int width=3584, height=2496;
                var bytes=new byte[width*height*2];
                using var file=File.OpenRead(Path.Combine(Application.streamingAssetsPath,"school40","canopy-ground.rg"));
                using var stream=new DeflateStream(file,CompressionMode.Decompress);
                int offset=0;
                while(offset<bytes.Length){
                    int n=stream.Read(bytes,offset,bytes.Length-offset);
                    if(n<=0)throw new InvalidDataException("School40 shade field");
                    offset+=n;
                }
                if(stream.ReadByte()!=-1)throw new InvalidDataException("Shade field bounds");
                nearField=new Texture2D(width,height,TextureFormat.RG16,false,true){
                    name="School40 grade light",filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp
                };
                nearField.LoadRawTextureData(bytes);
                nearField.Apply(false,true);
            }
            mat.SetTexture("_NearField",nearField);
        }
        static Vector4 gradeUV, vergeUV;

        static Texture2D Field(string file, uint magic, TextureFormat format, int stride,
            bool compressed, bool centres, out Vector4 transform)
        {
            var path = Path.Combine(Application.streamingAssetsPath, "textures", file);
            using var stream = File.OpenRead(path);
            using var header = new BinaryReader(stream);
            if (header.ReadUInt32() != magic) throw new InvalidDataException(file);
            int w = header.ReadInt32(), h = header.ReadInt32();
            float x = header.ReadSingle(), z = header.ReadSingle(), step = header.ReadSingle();
            if (w < 2 || h < 2 || w > 8192 || h > 8192 || w*h > 36000000 ||
                !(step > 0 && step <= 10) || !float.IsFinite(x) || !float.IsFinite(z))
                throw new InvalidDataException("Invalid district lighting field " + file);
            float bias = centres ? step * .5f : 0;
            transform = new Vector4((bias-x)/(w*step),(bias-z)/(h*step),1/(w*step),1/(h*step));
            var bytes = new byte[checked(w*h*stride)];
            using var zip = compressed ? new DeflateStream(stream,CompressionMode.Decompress,true) : null;
            Stream source = compressed ? (Stream)zip : stream;
            int offset = 0;
            while (offset != bytes.Length)
            {
                int n = source.Read(bytes,offset,bytes.Length-offset);
                if (n == 0) throw new EndOfStreamException(file);
                offset += n;
            }
            if (source.ReadByte()!=-1) throw new InvalidDataException("Trailing data " + file);
            var tex = new Texture2D(w,h,format,false,true)
            {
                name=file, filterMode=FilterMode.Bilinear, wrapMode=TextureWrapMode.Clamp
            };
            tex.LoadRawTextureData(bytes);
            tex.Apply(false,true);
            return tex;
        }

        static Texture2D Texture(string name,bool linear)
        {
            var t = TavdaTextureLoader.LoadTexture(name,linear);
            if (!t) throw new InvalidDataException("Missing ground map " + name);
            return t;
        }

        // Work in diffuse reflectance after sRGB conversion. This maps the scanned
        // material mean onto its local color range without discarding fine contrast.
        public static Material Create(string key)
        {
            string asset;
            int type;
            float period, strength;
            Vector3 gain;
            switch (key)
            {
                case "terrain_grass":
                    type=1; asset="grass_ground"; period=2.51f; strength=.67f;
                    gain=new Vector3(.72f,1.23f,.94f); break;
                case "paving_asphalt":
                    type=2; asset="asphalt_02"; period=3; strength=.50f;
                    gain=new Vector3(.86f,.89f,.99f); break;
                case "road_shoulder":
                case "unpaved_estimate":
                case "road_worn":
                    type=3; asset="stony_dirt_path"; period=2.17f; strength=.56f;
                    gain=new Vector3(2.04f,2.36f,2.95f); break;
                case "sand_road":
                case "gravel_road":
                    type=4; asset="sandy_gravel"; period=2.10f; strength=.70f;
                    gain=new Vector3(.62f,.54f,.44f); break;
                case "sidewalk_grey":
                    type=5; asset="rough_concrete"; period=1.23f; strength=.62f;
                    gain=new Vector3(.41f,.41f,.49f); break;
                default: return null;
            }
            var shader=Resources.Load<Shader>("DistrictGround");
            if (!shader || !shader.isSupported) throw new InvalidOperationException("DistrictGround shader");
            if (!grade) grade=Field("grade.bytes",0x31474e54,TextureFormat.RGHalf,4,false,true,out gradeUV);
            if (!verges) verges=Field("verges.bytes",0x32475654,TextureFormat.R8,1,true,false,out vergeUV);
            var color=Texture(asset+(type==2 ? "_diff_2k.jpg" : "_diff_1k.jpg"),false);
            var bump=Texture(asset+"_nor_gl_1k.jpg",true);
            var arm=Texture(asset+"_arm_1k.jpg",true);
            var mat=new Material(shader) {name="Q01_"+key};
            mat.SetTexture("_BaseMap",color);
            mat.SetTexture("_DetailNormal",bump);
            mat.SetTexture("_Arm",arm);
            mat.SetTexture("_Grade",grade);
            mat.SetTexture("_Coverage",verges);
            mat.SetVector("_Gain",new Vector4(gain.x,gain.y,gain.z,strength));
            mat.SetVector("_GradeUV",gradeUV);
            mat.SetVector("_CoverageUV",vergeUV);
            mat.SetFloat("_Metres",period);
            mat.SetFloat("_Kind",type);
            Shade(mat);
            return mat;
        }

        public static void Clear()
        {
            if(nearField) UnityEngine.Object.Destroy(nearField);
            nearField=null;
            if (grade) UnityEngine.Object.Destroy(grade);
            if (verges) UnityEngine.Object.Destroy(verges);
            grade=verges=null;
        }
    }
}

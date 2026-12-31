using System;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Only the July gate observation. Candidate trees are independent of the pollard,
    // the 293 registered anchors and all physics. Branch shape and species are illustrative.
    internal static class School41Birches
    {
        const string Label = "July verge canopy";
        const string Fingerprint = "7965d490188ae286fc5121c49de246adc659936168a48b33c04690f22f21ffea";
        const string Atlas = "2bba42733341ae5a0866f4a32df91b3bfa2d2cb03bf8b0475d74d4f3b9bbb2bc";
        static readonly string[] Names = { "West 1", "West 2", "West 3", "Far gable", "Lane bend", "East 1", "East 2" };

        static byte[] Load(string name, int expected, string fingerprint)
        {
            string file = Path.Combine(Application.streamingAssetsPath, "school40", name);
            if (new FileInfo(file).Length != expected) throw new InvalidDataException(name);
            byte[] buffer = File.ReadAllBytes(file);
            using var sha = SHA256.Create();
            if (!string.Equals(BitConverter.ToString(sha.ComputeHash(buffer)).Replace("-",""),
                           fingerprint, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Unverified " + name);
            return buffer;
        }

        internal static void Install(GameObject gate)
        {
            if (!gate || !SchoolLook.Active || gate.name!="plants-gate" || gate.transform.Find(Label) ||
                Vector3.Distance(gate.transform.position,new Vector3(-1219,35,-356))>.001f ||
                Array.IndexOf(Environment.GetCommandLineArgs(),"-noBirches41")>=0) return;
            GameObject holder=null;
            try
            {
                var source=gate.transform.parent.Find("School grove/Timber").GetComponent<MeshRenderer>().sharedMaterial;
                var shader = Resources.Load<Shader>("SchoolFoliage");
                if (!shader || !shader.isSupported || !source || !BitConverter.IsLittleEndian) return;
                holder=new GameObject(Label){layer=gate.layer,isStatic=true};
                var meshes=holder.AddComponent<SchoolGroveOwner>();
                holder.SetActive(false);
                holder.transform.SetParent(gate.transform,false);
                // Keep winding, positions and tangents fixed. Never rotate cards toward the eye.
                var texture=meshes.Own(new Texture2D(2,2,TextureFormat.RGBA32,true,false));
                if(!ImageConversion.LoadImage(texture,Load("birch41.png",2508400,Atlas),true) ||
                  texture.width!=2048 || texture.height!=2048 || texture.mipmapCount<9)
                    throw new InvalidDataException("July spray atlas");
                texture.wrapMode=TextureWrapMode.Clamp;
                texture.filterMode=FilterMode.Trilinear;
                texture.anisoLevel=2;
                var wood=meshes.Own(new Material(source){name="July wood"});
                wood.SetVector("_Tint",new Vector4(1.48f,1.55f,1.63f,1));
                var leaves=meshes.Own(new Material(shader){name="July foliage"});
                leaves.SetTexture("_BaseMap",texture);
                leaves.SetFloat("_Cutoff",.42f);
                leaves.SetVector("_Tint",Vector4.one);
                var surfaces=new[]{wood,leaves};
                byte[] data=Load("july41.bin",9239396,Fingerprint);
                using var input=new BinaryReader(new MemoryStream(data));
                if (input.ReadInt32()!=0x31344241 || input.ReadInt32()!=Names.Length)
                    throw new InvalidDataException("Gate trees header");
                int total=0;
                foreach(string tag in Names)
                {
                    int n=input.ReadInt32(), b=input.ReadInt32(), f=input.ReadInt32();
                    var mesh=meshes.Own(new Mesh{name="Birch "+tag});
                    mesh.SetVertexBufferParams(n,
                        new VertexAttributeDescriptor(VertexAttribute.Position,VertexAttributeFormat.Float32,3),
                        new VertexAttributeDescriptor(VertexAttribute.Normal,VertexAttributeFormat.Float32,3),
                        new VertexAttributeDescriptor(VertexAttribute.Color,VertexAttributeFormat.UNorm8,4),
                        new VertexAttributeDescriptor(VertexAttribute.TexCoord0,VertexAttributeFormat.Float32,2));
                    if (mesh.GetVertexBufferStride(0)!=36) throw new InvalidDataException("Birch stride");
                    mesh.SetVertexBufferData(data,(int)input.BaseStream.Position,0,n*36);
                    input.BaseStream.Position+=n*36;
                    int[] ids=new int[b+f];
                    Buffer.BlockCopy(data,(int)input.BaseStream.Position,ids,0,4*ids.Length);
                    input.BaseStream.Position+=4*ids.Length;
                    mesh.SetIndexBufferParams(ids.Length,IndexFormat.UInt32);
                    mesh.SetIndexBufferData(ids,0,0,ids.Length);
                    mesh.subMeshCount=2;
                    mesh.SetSubMesh(0,new SubMeshDescriptor(0,b));
                    mesh.SetSubMesh(1,new SubMeshDescriptor(b,f));
                    mesh.RecalculateBounds();
                    mesh.UploadMeshData(true);
                    var branch=new GameObject(mesh.name){layer=gate.layer,isStatic=true};
                    branch.transform.SetParent(holder.transform,false);
                    branch.AddComponent<MeshFilter>().sharedMesh=mesh;
                    var view=branch.AddComponent<MeshRenderer>();
                    view.sharedMaterials=surfaces;
                    var group=branch.AddComponent<LODGroup>();
                    group.SetLODs(new[]{new LOD(.034f,new Renderer[]{view})});
                    group.RecalculateBounds();
                    total+=ids.Length/3;
                }
                if(input.BaseStream.Position!=data.Length) throw new InvalidDataException("July canopy bounds");
                holder.SetActive(true);
                Debug.Log("[School41] July canopy "+Names.Length+", "+total+" triangles");
            }
            catch (Exception ex)
            {
                if (holder) {holder.SetActive(false); SchoolGroveOwner.Discard(holder);}
                Debug.LogWarning("[School41] Gate tree fallback "+ex.Message,gate);
            }
        }
    }
}

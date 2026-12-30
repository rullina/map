using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Tavda3D
{
    // Private inspection layer. Align to the baked cap heights and the exterior gym eaves.
    // The original shells, walk surfaces and all collision meshes are untouched.
    public sealed class SchoolCeiling : MonoBehaviour
    {
        const string Label = "School ceiling";
        const float U = .96267927f, V = .27064483f;
        const float Low = 3.045f, High = 6.55f;
        const float GymX = 71.81f, GymN = 43.48f, GymDepth = 280f / 13.8f;
        const float East = GymX + 6.9f - .094f, West = GymX - 6.9f + .094f;
        const float North = GymN + GymDepth * .5f - .094f, South = GymN - GymDepth * .5f + .094f;
        const int Board = 0, Shadow = 1, Enamel = 2, Lens = 3, Plaster = 4, Pane = 5;
        readonly List<UnityEngine.Object> owned = new List<UnityEngine.Object>(9);
        MeshRenderer ceiling;
        int level;

        // X follows the classroom row. Positive N points from desks to the board.
        static Vector3 Axes(Vector3 p) => new Vector3(U*p.x + V*p.z, p.y, V*p.x - U*p.z);

        public static void Install(GameObject floor, int number)
        {
            if ((number != 1 && number != 2) || !floor || floor.name != "q01_floor_" + number)
                throw new ArgumentException("Expected one Q01 school floor");
            if (floor.transform.Find(Label)) return;
            var src = floor.GetComponent<MeshFilter>();
            if (!src || !src.sharedMesh || src.sharedMesh.vertexCount != (number == 1 ? 97741 : 93508) ||
                (floor.transform.position - new Vector3(-1219,35,-356)).sqrMagnitude > .000001f)
                throw new InvalidDataException("School ceiling needs the School36 Q01 floor anchors");
            // Create the component while active so its owned resources are always released.
            var go = new GameObject(Label) {layer = floor.layer};
            var layer = go.AddComponent<SchoolCeiling>();
            try
            {
                layer.level = number;
                go.transform.SetParent(floor.transform, false);
                go.transform.localPosition = new Vector3(-47.89f, 1.54924f + (number-1)*3.59f, 13.64f);
                var builder = new Builder();
                builder.Build(number);
                var mesh = layer.Own(new Mesh { name = Label + " " + number });
                var materials = layer.Palette(number);
                builder.Upload(mesh, materials.Length);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                layer.ceiling = go.AddComponent<MeshRenderer>();
                layer.ceiling.sharedMaterials = materials;
                // The cutaway has no real exterior window openings. Preserve its existing daylight.
                layer.ceiling.shadowCastingMode = ShadowCastingMode.Off;
                layer.ceiling.enabled = false;
                layer.Show(Camera.main);
                Debug.Log($"[School40] Ceiling {number}, {builder.Lamps} fixtures, {mesh.vertexCount} vertices");
            }
            catch
            {
                go.SetActive(false);
                Discard(go);
                throw;
            }
        }

        void OnEnable() => RenderPipelineManager.beginCameraRendering += BeforeCamera;
        void OnDisable() => RenderPipelineManager.beginCameraRendering -= BeforeCamera;
        void BeforeCamera(ScriptableRenderContext context, Camera camera) => Show(camera);

        void Show(Camera camera)
        {
            if (!ceiling || !camera) return;
            Vector3 p = Axes(transform.InverseTransformPoint(camera.transform.position));
            bool inGym = level == 1 && p.x >= West && p.x <= East && p.z >= South && p.z <= North;
            bool show = p.y >= -.25f && p.y < (inGym ? High : Low);
            if (ceiling.enabled != show) ceiling.enabled = show;
        }

        T Own<T>(T value) where T : UnityEngine.Object
        {
            owned.Add(value);
            return value;
        }

        static void Discard(UnityEngine.Object value)
        {
            if (!value) return;
            if (Application.isPlaying) Destroy(value);
            else DestroyImmediate(value);
        }
        void OnDestroy()
        {
            for (int i=owned.Count-1; i>=0; --i) Discard(owned[i]);
            owned.Clear();
        }

        // Small original tile and prismatic diffuser maps shared by all fixtures on this floor.
        Texture2D Surface(bool glass)
        {
            const int width = 256;
            int height = glass ? 64 : 128;
            var t = Own(new Texture2D(width, height, TextureFormat.RGBA32, true, false));
            t.name = glass ? "Fluted opal lens" : "Mineral board";
            t.wrapMode = glass ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
            t.filterMode = FilterMode.Trilinear;
            t.anisoLevel = 4;
            var pixels = new Color32[width*height];
            var random = new System.Random(719);
            for (int y=0; y<height; ++y)
            for (int x=0; x<width; ++x)
            {
                int a = Math.Min(x, width-1-x), b = Math.Min(y, height-1-y);
                int c;
                if (glass)
                {
                    c = 237 + (int)(11*Math.Sin(b*.183)) - (x%4 == 0 ? 8 : 0);
                    if (a<4 || b<2 || b==31) c=152;
                    else if (a<9) c-=22;
                    else if (a==42 || a==43) c-=30;
                }
                else
                {
                    int edge = Math.Min(a,b);
                    c = 239 + random.Next(-4,5) - (edge==0 ? 55 : edge==1 ? 17 : 0);
                    if (random.Next(43)==0) c -= 24;
                }
                pixels[x+y*width] = new Color32((byte)c,(byte)(c-1),(byte)(c-(glass?5:9)),255);
            }
            t.SetPixels32(pixels);
            t.Apply(true, true);
            return t;
        }

        Material[] Palette(int number)
        {
            var stock = Resources.Load<Material>("Q01_Lit");
            if (!stock || !stock.shader || !stock.shader.isSupported)
                throw new InvalidDataException("School ceiling requires Q01_Lit");
            Material Finish(string label, Color tint, float sheen, float glow=0, Texture2D tex=null)
            {
                var m = Own(new Material(stock.shader) {name = label});
                m.SetColor("_BaseColor", tint);
                m.SetFloat("_Smoothness", sheen);
                if (tex) m.SetTexture("_BaseMap",tex);
                if (glow>0)
                {
                    m.EnableKeyword("_EMISSION");
                    m.SetColor("_EmissionColor", new Color(glow,glow*.988f,glow*.955f,1));
                    if (tex) m.SetTexture("_EmissionMap",tex);
                }
                return m;
            }
            var m = new Material[number==1 ? 6 : 4];
            m[Board] = Finish("Acoustic board",Color.white,.11f,.105f,Surface(false));
            m[Shadow] = Finish("Inset rail",new Color(.36f,.425f,.42f),.23f);
            m[Enamel] = Finish("Warm white enamel",new Color(.88f,.89f,.87f),.32f,.036f);
            m[Lens] = Finish("Opal diffuser",Color.white,.18f,.87f,Surface(true));
            if (number==1)
            {
                m[Plaster] = Finish("Gym upper plaster",new Color(.86f,.843f,.782f),.11f,.042f);
                m[Pane] = Finish("Gym high glazing",new Color(.63f,.755f,.795f),.37f,.21f);
            }
            return m;
        }

        sealed class Builder
        {
            readonly List<Vector3> v = new List<Vector3>(9000), n = new List<Vector3>(9000);
            readonly List<Vector2> uv = new List<Vector2>(9000);
            readonly List<int>[] tris = {new List<int>(),new List<int>(),new List<int>(),
                                         new List<int>(),new List<int>(),new List<int>()};
            public int Lamps {get; private set;}

            void Face(int slot, Vector3 center, Vector3 along, Vector3 across, Vector3 normal,
                      float repeatX=1, float repeatY=1)
            {
                var p=Axes(center);
                var a=Axes(along)*.5f;
                var b=Axes(across)*.5f;
                normal=Axes(normal);
                int k=v.Count;
                v.Add(p-a-b); v.Add(p+a-b); v.Add(p+a+b); v.Add(p-a+b);
                uv.Add(Vector2.zero); uv.Add(new Vector2(repeatX,0));
                uv.Add(new Vector2(repeatX,repeatY)); uv.Add(new Vector2(0,repeatY));
                for (int i=0;i<4;++i) n.Add(normal);
                bool f=Vector3.Dot(Vector3.Cross(a,b),normal)>0;
                var indices=tris[slot];
                indices.Add(k); indices.Add(k+(f?1:3)); indices.Add(k+2);
                indices.Add(k); indices.Add(k+2); indices.Add(k+(f?3:1));
            }

            void Slab(float left, float right, float low, float high, float h=Low)
            {
                float w=right-left, d=high-low;
                Face(Board, new Vector3((left+right)*.5f,h,(low+high)*.5f),
                     Vector3.right*w,Vector3.forward*d,Vector3.down,w/1.2f,d/.6f);
            }

            // Every fixture part touches the one directly above it. Omit hidden top faces.
            void Trim(int slot, float x, float z, float w, float d, float bottom, float top)
            {
                var p=new Vector3(x,(bottom+top)*.5f,z);
                var a=Vector3.right*w; var b=Vector3.forward*d; var h=Vector3.up*(top-bottom);
                Face(slot,p-h*.5f,w>d?a:b,w>d?b:a,Vector3.down);
                Face(slot,p+a*.5f,b,h,Vector3.right);
                Face(slot,p-a*.5f,b,h,Vector3.left);
                Face(slot,p+b*.5f,a,h,Vector3.forward);
                Face(slot,p-b*.5f,a,h,Vector3.back);
            }

            void Lamp(float x, float z, bool parallelX=false, float h=Low)
            {
                void Tier(int slot,float len,float width,float a,float b) =>
                    Trim(slot,x,z,parallelX?len:width,parallelX?width:len,h-a,h-b);
                Tier(Shadow,1.14f,.262f,.015f,0);
                Tier(Enamel,1.248f,.332f,.056f,.015f);
                Tier(Shadow,1.190f,.283f,.061f,.056f);
                Tier(Lens,1.174f,.268f,.086f,.061f);
                ++Lamps;
            }

            public void Build(int floor)
            {
                // Continuous plates over the teaching block and both return wings.
                Slab(0,50.11f,0,11.90f);
                for (int j=0;j<6;++j)
                {
                    float width=floor==1 && j==5 ? 55f/(532f/11/6.45f) : 6.45f;
                    float center=.28f+j*6.61f+width*.5f;
                    for (int row=-1;row<=1;++row)
                    for (int i=0;i<3;++i) Lamp(center+row*width*.305f,1.54f+2.395f*i);
                }
                for (int side=0;side<2;++side)
                {
                    float left=40.69f*side, mid=left+4.66f;
                    Slab(left,left+9.32f,11.90f,24.74f);
                    for (int row=-1;row<=1;++row)
                    for (int col=-1;col<=1;++col) Lamp(mid+col*2.52f,17.63f+row*1.82f,true);
                    Lamp(mid,13.23f,true);
                    Lamp(mid-2.03f,22.65f,true);
                    Lamp(mid+2.03f,22.65f,true);
                }
                for (int i=0;i<16;++i) Lamp(1.7f+3.1f*i,9.67f,true);
                for (int row=0;row<3;++row)
                for (int col=0;col<3;++col) Lamp(42.22f+col*3.15f,1.57f+row*2.36f);
                if (floor==2) return;

                Slab(46.68f,49.70f,24.74f,44.96f);
                Slab(49.70f,West,42,44.96f);
                for (int i=0;i<6;++i) Lamp(48.19f,26.38f+i*3.1f);
                for (int i=0;i<5;++i) Lamp(50.84f+i*3.05f,GymN,true);
                Hall();
            }

            void Hall()
            {
                // The existing cutaway walls stop at 3.045 m. Close the higher volume
                // on their inner cap edges, including the space over the covered link.
                Slab(West,East,South,North,High);
                float width=East-West, depth=North-South;
                var h=Vector3.up*(High-Low);
                for (int side=-1;side<=1;side+=2)
                {
                    Face(Plaster,new Vector3(GymX+side*width*.5f,(High+Low)*.5f,GymN),
                         Vector3.forward*depth,h,Vector3.left*side);
                    Face(Plaster,new Vector3(GymX,(High+Low)*.5f,GymN+side*depth*.5f),
                         Vector3.right*width,h,Vector3.back*side);
                    // The top of each basketball board reaches 3.09 m.
                    Trim(Shadow,GymX,GymN+side*(depth*.5f-.024f),width,.048f,3.19f,3.25f);
                    for (int j=-1;j<=1;++j)
                        Trim(Enamel,GymX+j*4.12f,GymN+side*(depth*.5f-.046f),.18f,.092f,3.25f,6.55f);
                }
                // Upper lights above the ten existing lower bays in the cutaway.
                for (int j=0;j<10;++j)
                {
                    float z=GymN-8.77f+1.95f*j;
                    Face(Pane,new Vector3(East-.009f,4.5f,z),Vector3.forward*1.32f,Vector3.up*2.46f,Vector3.left);
                    Trim(Enamel,East-.023f,z,.028f,.054f,3.27f,5.73f);
                    Trim(Enamel,East-.047f,z,.020f,1.32f,4.38f,4.44f);
                }
                for (int i=-2;i<=2;++i)
                {
                    float z=GymN+i*3.9f;
                    Trim(Enamel,GymX,z,width,.19f,High-.24f,High);
                    Trim(Shadow,GymX,z,width,.24f,High-.27f,High-.24f);
                    for (int j=-1;j<=1;++j) Lamp(GymX+j*4.05f,z,true,High-.27f);
                }
            }

            public void Upload(Mesh mesh,int slots)
            {
                mesh.SetVertices(v);
                mesh.SetNormals(n);
                mesh.SetUVs(0,uv);
                mesh.subMeshCount=slots;
                for (int i=0;i<slots;++i) mesh.SetTriangles(tris[i],i,false);
                mesh.RecalculateBounds();
            }
        }
    }
}

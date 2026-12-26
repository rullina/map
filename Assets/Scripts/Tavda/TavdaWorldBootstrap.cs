using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using Row = System.Collections.Generic.Dictionary<string,object>;

namespace Tavda3D
{
    // One local tile. No city manager and no implicit fallback to a background map.
    public sealed class TavdaWorldBootstrap : MonoBehaviour
    {
        public bool buildOnStart = true;
        public bool showVegetation = true;
        public bool showIllustrativeDetails = true;
        public Transform ActiveTile {get; private set;}
        readonly Dictionary<string,Material> materials = new Dictionary<string,Material>();
        List<Mesh> meshes = new List<Mesh>();
        GameObject vegetation, optional;
        Material sky, previousSky;

        void Start()
        {
            if (!buildOnStart) return;

            Debug.Log($"[Q01] Unity {Application.unityVersion}. Starting Q01.");
            Rebuild();
        }

        void Update()
        {
            if (Input.GetKeyDown(KeyCode.B)) showIllustrativeDetails = !showIllustrativeDetails;
            if (optional && optional.activeSelf!=showIllustrativeDetails) optional.SetActive(showIllustrativeDetails);
            if (Input.GetKeyDown(KeyCode.V)) showVegetation = !showVegetation;
            if (vegetation && vegetation.activeSelf != showVegetation) vegetation.SetActive(showVegetation);
        }

        public void Rebuild()
        {
            if (!Application.isPlaying) throw new InvalidOperationException("Run Q01 in Play Mode.");
            string dir = Path.Combine(Application.streamingAssetsPath, "quarters");
            var manifest = (Row)TavdaMiniJson.Deserialize(File.ReadAllText(Path.Combine(dir,"q01_override.json")));
            var items = (List<object>)manifest["modules"];
            if ((string)manifest["quarter_id"] != "Q01" || items.Count != 12)
                throw new InvalidDataException("Expected twelve Q01 modules including ground and vegetation.");
            var shader = Resources.Load<Material>("Q01_Lit")?.shader;
            var tri = Shader.Find("Tavda3D/URP/LandmarkTriplanar");
            if (!shader || !shader.isSupported || !tri || !tri.isSupported)
                throw new InvalidOperationException("Check Q01_Lit and LandmarkTriplanar in URP.");
            var tile = new GameObject("Q01") { isStatic = true };
            tile.SetActive(false);
            tile.transform.SetParent(transform,false);
            var fresh = new List<Mesh>();
            var seen = new HashSet<string>();
            GameObject green = null, props = null;
            try
            {
                foreach (Row item in items)
                {
                    var a = (List<object>)item["origin_world"];
                    var pos = new Vector3(Convert.ToSingle(a[0]), Convert.ToSingle(a[1]), Convert.ToSingle(a[2]));
                    var file = (string)item["cache"];
                    if (Path.GetFileName(file) != file || !file.StartsWith("q01_") || !file.EndsWith(".bytes") || !seen.Add(file))
                        throw new InvalidDataException("Invalid Q01 part " + file);
                    var data = TavdaQuarterMesh.Read(Path.Combine(dir,file),Convert.ToInt32(item["triangles"]));
                    var part = TavdaQuarterMesh.InstantiatePart(data,tile.transform,Path.GetFileNameWithoutExtension(file),pos,
                        shader,tri,materials,fresh,true);
                    if (file=="q01_ground.bytes")
                    {
                        TavdaQuarterMesh.ReadFloor(manifest,out var points,out var ids);
                        var floor=new Mesh { name="Q01_continuous_floor" };
                        fresh.Add(floor);
                        floor.vertices=points;
                        floor.triangles=ids;
                        floor.RecalculateBounds();
                        part.AddComponent<MeshCollider>().sharedMesh=floor;
                    }
                    if (file=="q01_optional.bytes") props = part;
                    if (file=="q01_vegetation.bytes") green = part;
                }
                if (!seen.Contains("q01_floor_1.bytes") || !seen.Contains("q01_floor_2.bytes") || !green || !props || !seen.Contains("q01_ground.bytes") || !seen.Contains("q01_g1_school1.bytes") ||
                    !seen.Contains("q01_roads_seams_nw.bytes")) throw new InvalidDataException("Incomplete Q01.");
            }
            catch
            {
                Destroy(tile);
                foreach(var m in fresh) Destroy(m);
                throw;
            }
            if (ActiveTile)
            {
                ActiveTile.gameObject.SetActive(false);
                Destroy(ActiveTile.gameObject);
                foreach (var m in meshes) Destroy(m);
            }
            ActiveTile=tile.transform;
            meshes=fresh;
            optional=props;
            props.SetActive(showIllustrativeDetails);
            vegetation=green;
            green.SetActive(showVegetation);
            var first=ActiveTile.Find("q01_floor_1").gameObject;
            var second=ActiveTile.Find("q01_floor_2").gameObject;
            var shell=ActiveTile.Find("q01_g1_school1").gameObject;
            first.SetActive(false);
            second.SetActive(false);
            tile.SetActive(true);
            Physics.SyncTransforms();
            var skyShader=Shader.Find("Tavda3D/URP/SkyDayStatic");
            if (!sky && skyShader)
            {
                previousSky=RenderSettings.skybox;
                sky=new Material(skyShader);
                RenderSettings.skybox=sky;
            }
            var cam=Camera.main?.GetComponent<TavdaFreeCameraController>();
            if (cam == null) return;
            cam.DisplaySection=level=>{
                if (!shell) return;
                shell.SetActive(level==0);
                first.SetActive(level==1);
                second.SetActive(level==2);
                Physics.SyncTransforms();
            };
            Vector3 Local(float x,float n,float h) => new Vector3(-1266.89f+.96267927f*x+.27064483f*n,36.549f+h,-342.36f+.27064483f*x-.96267927f*n);
            var ground=ActiveTile.Find("q01_ground").GetComponent<MeshCollider>();
            cam.Ground = ground;
            Vector3 Eye(float x,float z)
            {
                if (!ground.Raycast(new Ray(new Vector3(x,120,z),Vector3.down),out var hit,150))
                    throw new InvalidOperationException("Camera outside the Q01 terrain.");
                return hit.point+Vector3.up*1.72f;
            }
            bool russian = TavdaFreeCameraController.RussianUI;
            cam.teleportPoints=new List<TavdaTeleportPoint>{
                new TavdaTeleportPoint
                {
                    Name = russian ? "Обзор школы № 1" : "School No. 1 overview",
                    Position = new Vector3(-1150, 119, -220),
                    LookTarget = new Vector3(-1228, 37, -361),
                    VerticalFieldOfView = 32.8f
                },
                new TavdaTeleportPoint {Name=russian ? "Пушкина · у ворот" : "Pushkina · Gate", Position=Eye(-1229.36f,-317.85f), LookTarget=Local(43.15f,1,2.34f)},
                new TavdaTeleportPoint {Name=russian ? "Народная · спортзал" : "Narodnaya · Gym", Position=Eye(-1164,-387.79f), LookTarget=new Vector3(-1187,39,-365)},
                new TavdaTeleportPoint {Name=russian ? "Рабочая · переход" : "Rabochaya · Crossing", Position=Eye(-1346.84f,-351.68f), LookTarget=new Vector3(-1318,36.2f,-342)},
                new TavdaTeleportPoint {Name=russian ? "Планировка · этаж 1 (эскиз)" : "Floor 1 plan (sketch)",StudyFloor=1, Position=Local(48,-5,69), LookTarget=Local(40,22,0)},
                new TavdaTeleportPoint {Name=russian ? "Планировка · этаж 2 (эскиз)" : "Floor 2 plan (sketch)",StudyFloor=2, Position=Local(29,-2,44), LookTarget=Local(25,12,3.8f)},
                new TavdaTeleportPoint {Name=russian ? "Внутри · учебный класс" : "Interior · Classroom",StudyFloor=2, Position=Local(20.85f,.60f,5.46f), LookTarget=Local(23.76f,5.4f,4.76f)},
                new TavdaTeleportPoint {Name=russian ? "Внутри · библиотека" : "Interior · Library",StudyFloor=1, Position=Local(40.15f,1,1.65f), LookTarget=Local(36,4.3f,1.04f)},
                new TavdaTeleportPoint {Name=russian ? "Внутри · спортзал" : "Interior · Gym",StudyFloor=1, Position=Local(68,34.5f,2.6f), LookTarget=Local(72,45,1.25f)},
                new TavdaTeleportPoint {Name=russian ? "Парковка · Пушкина" : "Parking · Pushkina",Position=new Vector3(-1208,46,-287),LookTarget=new Vector3(-1226,36,-321)},
                new TavdaTeleportPoint {Name=russian ? "Стадион" : "Stadium",Position=Local(39,13,13),LookTarget=Local(-3,47,1)},
                new TavdaTeleportPoint {Name="Narodnaya · Downhill", FollowGround=true, Position=Eye(-1165.3f,-404.8f), LookTarget=Eye(-1136.2f,-502.8f), VerticalFieldOfView=42f},
                new TavdaTeleportPoint {Name="Narodnaya · Uphill", FollowGround=true, Position=Eye(-1136.2f,-502.8f), LookTarget=Eye(-1165.3f,-404.8f), VerticalFieldOfView=42f},
                new TavdaTeleportPoint {Name="Rabochaya · Uphill", FollowGround=true, Position=Eye(-1296.2f,-501f), LookTarget=Eye(-1337.6f,-357.8f), VerticalFieldOfView=42f}
            };
            cam.MoveTo(cam.teleportPoints[0]);
        }

        void OnDestroy()
        {
            if (sky && RenderSettings.skybox==sky) RenderSettings.skybox=previousSky;
            if (sky) Destroy(sky);
            foreach (var m in meshes) if(m) Destroy(m);
            foreach (var mat in materials.Values) if(mat) Destroy(mat);
            TavdaTextureLoader.ClearCache();
        }
    }
}

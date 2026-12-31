using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using Row = System.Collections.Generic.Dictionary<string,object>;

namespace Tavda3D
{
    // Load the explicit district or the independently playable school.
    public sealed class TavdaWorldBootstrap : MonoBehaviour
    {
        public bool loadDistrict;
        public TavdaStudies Studies { get; private set; }
        public void SetStudy(bool enabled,int frame)
        {
            if (Studies==null) return;
            if (enabled && Kirova && !Detailed) ShowKirova(true);
            Studies.Select(enabled,frame);
        }
        public TavdaKirova Kirova { get; private set; }
        public IReadOnlyList<TavdaNeighborhood> Neighborhoods { get; private set; } = Array.Empty<TavdaNeighborhood>();
        public bool NeighborhoodDetail { get; private set; } = true;
        public void ShowNeighborhoods(bool enabled)
        {
            if (!enabled) Studies?.LeaveReplacedLayer(false);
            NeighborhoodDetail=enabled;
            foreach(var area in Neighborhoods) area.Show(enabled);
            Physics.SyncTransforms();
        }
        public TavdaEast East { get; private set; }
        public bool EastDetailed { get; private set; } = true;
        public void ShowEast(bool detailed)
        {
            if (East == null) return;
            if (!detailed) Studies?.LeaveEastLayer();
            EastDetailed = detailed;
            East.Show(detailed);
            Physics.SyncTransforms();
        }
        GameObject proxies;
        public bool Detailed { get; private set; } = true;

        public void ShowKirova(bool detailed)
        {
            if (!Kirova) return;
            if (!detailed) Studies?.LeaveReplacedLayer(true);
            Detailed = detailed;
            if (detailed) proxies.SetActive(false);
            Kirova.gameObject.SetActive(detailed);
            if (!detailed) proxies.SetActive(true);
            Physics.SyncTransforms();
        }
        public Transform ActiveGroup { get; private set; }
        public bool buildOnStart = true;
        public bool showVegetation = true;
        public bool showIllustrativeDetails = true;
        public Transform ActiveTile {get; private set;}
        readonly Dictionary<string,Material> materials = new Dictionary<string,Material>();
        List<Mesh> meshes = new List<Mesh>();
        List<GameObject> vegetation = new List<GameObject>(), optional = new List<GameObject>();

        static void SetVisible(List<GameObject> parts, bool visible)
        {
            foreach (var part in parts)
                if (part && part.activeSelf != visible) part.SetActive(visible);
        }
        Material sky, previousSky;
        public TavdaDaylight Daylight { get; private set; }

        void Start()
        {
            if (!buildOnStart) return;

            Debug.Log($"[Q01] Unity {Application.unityVersion}. Starting Q01.");
            Rebuild();
            if (!GetComponent<TavdaInteriors>()) gameObject.AddComponent<TavdaInteriors>();
            // Match the fixed sky for inspection lighting. No capture time is implied.
            var sun = RenderSettings.sun ? RenderSettings.sun : FindFirstObjectByType<Light>();
            if (sun && sun.type==LightType.Directional && sky)
            {
                sun.transform.rotation = Quaternion.LookRotation(-(Vector3)sky.GetVector("_SunDir"));
                Daylight = new TavdaDaylight(sun, sky);
                Daylight.SkyChanged += () => Studies?.BindPaneSky(sky);
                if (SchoolLook.Active) School41Shadows.Install(Camera.main, sun);
            }
            if (Kirova)
            {
                var cam = Camera.main.GetComponent<TavdaFreeCameraController>();
                var opening = cam.teleportPoints.Find(p => p.Name == "Kirova · 57 and 59");
                if (Array.IndexOf(Environment.GetCommandLineArgs(),"-checkEast") >= 0)
                {
                    TavdaEast.Check(this);
                    TavdaKirova.Check(this,cam);
                    cam.MoveTo(cam.teleportPoints.Find(p => p.Name == "East · Pushkina 35"));
                    StartCoroutine(ComparePlayer(cam,true));
                }
                else if (Array.IndexOf(Environment.GetCommandLineArgs(),"-checkKirova") >= 0)
                {
                    TavdaKirova.Check(this,cam);
                    cam.MoveTo(opening);
                    StartCoroutine(ComparePlayer(cam));
                }
                else
                {
                    OpenKirova59(cam);
                    var args = Environment.GetCommandLineArgs();
                    bool check = Array.IndexOf(args,"-verifyTraction") >= 0;
                    if (check || Array.IndexOf(args,"-tavdaDrive") >= 0)
                        TavdaDriveTrial.Open(this,check);
                }
            }
        }

        public void OpenKirova59(TavdaFreeCameraController cam)
        {
            if (!Kirova) return;
            SetStudy(true,1);
            cam.MoveTo(cam.teleportPoints.Find(p=>p.Name=="Kirova · 59 · June 2019"));
        }

        // Explicit desktop QA mode only. Save matched Player views beside the build log.
        System.Collections.IEnumerator ComparePlayer(TavdaFreeCameraController cam,bool east=false)
        {
            var position=cam.transform.position;
            var rotation=cam.transform.rotation;
            foreach (bool detailed in new[]{false,true})
            {
                if (east) ShowEast(detailed); else ShowKirova(detailed);
                yield return new WaitForSecondsRealtime(1);
                if (Vector3.Distance(position,cam.transform.position)>.001f ||
                    Quaternion.Angle(rotation,cam.transform.rotation)>.01f)
                    throw new InvalidOperationException("Comparison moved the camera");
                string file=detailed ? "TavdaStudy.png" : "TavdaPrevious.png";
                ScreenCapture.CaptureScreenshot(Path.Combine(Path.GetDirectoryName(Application.consoleLogPath),file));
                yield return new WaitForSecondsRealtime(1);
            }
            Debug.Log((east ? "[East]" : "[Kirova]")+" Player comparison complete at "+position);
        }

        void Update()
        {
            if (TavdaInteriors.BlocksCity(this)) return;
            if (Input.GetKeyDown(KeyCode.F7))
            {
                TavdaDriveTrial.Open(this,false);
                return;
            }
            if (Studies!=null && Input.GetKeyDown(KeyCode.T)) SetStudy(!Studies.Enabled,Studies.Current);
            if (Studies!=null && Input.GetKeyDown(KeyCode.Y)) SetStudy(true,(Studies.Current+1)%TavdaStudies.Labels.Length);
            if (Input.GetKeyDown(KeyCode.J)) ShowNeighborhoods(!NeighborhoodDetail);
            if (Input.GetKeyDown(KeyCode.U)) ShowEast(!EastDetailed);
            if (Input.GetKeyDown(KeyCode.K)) ShowKirova(!Detailed);
            if (Input.GetKeyDown(KeyCode.B)) showIllustrativeDetails = !showIllustrativeDetails;
            SetVisible(optional, showIllustrativeDetails);
            Studies?.SetDetails(showIllustrativeDetails);
            if (Input.GetKeyDown(KeyCode.V)) showVegetation = !showVegetation;
            SetVisible(vegetation, showVegetation);
            if (Input.GetKeyDown(KeyCode.M))
            {
                loadDistrict = !loadDistrict;
                try { Rebuild(); }
                catch { loadDistrict = !loadDistrict; throw; }
                if (loadDistrict && TryGetComponent<SchoolVisit>(out var tour)) tour.ResumeTour();
                else if (loadDistrict && Kirova) OpenKirova59(Camera.main.GetComponent<TavdaFreeCameraController>());
            }
        }

        public void Rebuild()
        {
            if (!Application.isPlaying) throw new InvalidOperationException("Enter Play Mode first.");
            string dir = Path.Combine(Application.streamingAssetsPath, "quarters");
            Row Read(string file) => (Row)TavdaMiniJson.Deserialize(File.ReadAllText(Path.Combine(dir, file)));
            var district = loadDistrict ? Read("district.json") : null;
            var ids = loadDistrict ? (List<object>)district["cells"] : new List<object> { "Q01" };
            if (ids.Count == 0 || (string)ids[0] != "Q01")
                throw new InvalidDataException("The school must anchor the district.");
            var shader = Resources.Load<Material>("Q01_Lit")?.shader;
            var tri = Shader.Find("Tavda3D/URP/LandmarkTriplanar");
            if (!shader || !shader.isSupported || !tri || !tri.isSupported)
                throw new InvalidOperationException("Check Q01_Lit and LandmarkTriplanar in URP.");

            // Construct the replacement while inactive. An incomplete read leaves the old district intact.
            var group = new GameObject(loadDistrict ? "School District" : "School Only");
            group.SetActive(false);
            group.transform.SetParent(transform,false);
            var fresh = new List<Mesh>();
            var seen = new HashSet<string>();
            var owners = new HashSet<long>();
            var cells = new HashSet<string>();
            var green = new List<GameObject>();
            var props = new List<GameObject>();
            Transform school = null;
            var blocks=new List<TavdaNeighborhood>();
            TavdaEast east = null;
            TavdaKirova row = null;
            GameObject baseline = null;
            var studies=new TavdaStudies();
            static Vector3 Origin(Row item)
            {
                var p = (List<object>)item["origin_world"];
                return new Vector3(Convert.ToSingle(p[0]), Convert.ToSingle(p[1]), Convert.ToSingle(p[2]));
            }
            try
            {
                foreach (string id in ids)
                {
                    if (!System.Text.RegularExpressions.Regex.IsMatch(id, @"^Q[0-9]{2,}$") || !cells.Add(id))
                        throw new InvalidDataException("Invalid or duplicate cell " + id);
                    string prefix = id.ToLowerInvariant() + "_";
                    var manifest = Read(prefix + "override.json");
                    var items = (List<object>)manifest["modules"];
                    if ((string)manifest["quarter_id"] != id || Convert.ToInt32(manifest["mesh_version"]) != 1 ||
                        items.Count == 0 || (id == "Q01" && items.Count != 12))
                        throw new InvalidDataException("Invalid cell manifest " + id);
                    foreach (object house in (List<object>)manifest["house_ids"])
                        if (!owners.Add(Convert.ToInt64(house)))
                            throw new InvalidDataException("Duplicate building " + house);
                    var tile = new GameObject(id) { isStatic = true };
                    tile.transform.SetParent(group.transform,false);
                    if (id == "Q01") school = tile.transform;
                    TavdaNeighborhood area=null;
                    if (id=="Q03" || id=="Q06")
                    {
                        area=new TavdaNeighborhood(tile.transform,(List<object>)manifest["house_ids"],shader,tri,materials,fresh,props,NeighborhoodDetail);
                        blocks.Add(area);
                    }
                    if (id == "Q04")
                        east = new TavdaEast(tile.transform,(List<object>)manifest["house_ids"],shader,tri,materials,fresh,EastDetailed);
                    if (id == "Q02")
                    {
                        baseline = new GameObject("Previous street");
                        baseline.transform.SetParent(tile.transform,false);
                        baseline.SetActive(!Detailed);
                        row = new GameObject("Kirova mixed dates").AddComponent<TavdaKirova>();
                        row.transform.SetParent(tile.transform,false);
                        row.gameObject.SetActive(Detailed);
                        var sites = new HashSet<int>();
                        foreach (object h in (List<object>)manifest["house_ids"]) sites.Add(Convert.ToInt32(h));
                        row.Build(sites,shader,tri,materials,fresh,green,props);
                    }
                    foreach (Row item in items)
                    {
                        string file = (string)item["cache"];
                        if (Path.GetFileName(file) != file || !file.StartsWith(prefix,StringComparison.Ordinal)
                            || !file.EndsWith(".bytes",StringComparison.Ordinal) || !seen.Add(file))
                            throw new InvalidDataException("Invalid part " + file);
                        var data = TavdaQuarterMesh.Read(Path.Combine(dir,file),Convert.ToInt32(item["triangles"]));
                        if (data.vertices.Length != Convert.ToInt32(item["vertices"]))
                            throw new InvalidDataException("Wrong vertex count in " + file);
                        var pos = Origin(item);
                        bool isGround = file == prefix + "ground.bytes";
                        var parent = area!=null && area.Replaces(file) ? area.Original.transform :
                            id=="Q02" && !isGround ? baseline.transform :
                            id=="Q04" && !isGround ? east.Previous.transform : tile.transform;
                        var part = TavdaQuarterMesh.InstantiatePart(data,parent,Path.GetFileNameWithoutExtension(file),
                            pos,shader,tri,materials,fresh,!isGround &&
                            file!="q08_patches.bytes" && file!="q08_garden.bytes" &&
                            file!="q23_soil.bytes" && file!="q23_trees.bytes" && file!="q23_yard.bytes");
                        // One continuous collider covers all roads, paint and terrain in the selection.
                        if (file == "q01_ground.bytes")
                        {
                            if (district != null && Origin(district) != pos)
                                throw new InvalidDataException("District ground origin mismatch.");
                            TavdaQuarterMesh.ReadFloor(district ?? manifest,out var points,out var indices);
                            var floor = new Mesh { name = group.name + " walk surface" };
                            fresh.Add(floor);
                            floor.vertices = points;
                            floor.triangles = indices;
                            floor.RecalculateBounds();
                            part.AddComponent<MeshCollider>().sharedMesh = floor;
                        }
                        if (file == prefix + "optional.bytes" || file == prefix + "estimates.bytes") props.Add(part);
                        if (file == prefix + "vegetation.bytes" || file == prefix + "green.bytes") green.Add(part);
                    }
                    if (!seen.Contains(prefix+"ground.bytes"))
                        throw new InvalidDataException("Missing ground in " + id);
                }
                foreach (string required in new [] { "floor_1", "floor_2", "vegetation", "optional", "g1_school1", "roads_seams_nw" })
                    if (!seen.Contains("q01_" + required + ".bytes"))
                        throw new InvalidDataException("Incomplete school " + required);
                studies.Build(group.transform,row,shader,tri,materials,fresh,green,props);
                studies.Select(Studies?.Enabled ?? true,Studies?.Current ?? 0);
            }
            catch
            {
                studies.Release();
                if (row) row.Release();
                Destroy(group);
                foreach (var mesh in fresh) Destroy(mesh);
                throw;
            }
            if (ActiveGroup)
            {
                ActiveGroup.gameObject.SetActive(false);
                Destroy(ActiveGroup.gameObject);
                foreach (var mesh in meshes) Destroy(mesh);
            }
            if (Kirova) Kirova.Release();
            Studies?.Release();
            Studies=studies;
            Neighborhoods=blocks;
            East = east;
            Kirova = row;
            proxies = baseline;
            ActiveGroup = group.transform;
            ActiveTile = school;
            meshes = fresh;
            optional = props;
            vegetation = green;
            SetVisible(optional,showIllustrativeDetails);
            Studies?.SetDetails(showIllustrativeDetails);
            SetVisible(vegetation,showVegetation);
            var first=ActiveTile.Find("q01_floor_1").gameObject;
            var second=ActiveTile.Find("q01_floor_2").gameObject;
            var shell=ActiveTile.Find("q01_g1_school1").gameObject;
            first.SetActive(false);
            second.SetActive(false);
            group.SetActive(true);
            Debug.Log($"[Tavda] {cells.Count} cells, {owners.Count} site IDs, {seen.Count} base modules. " +
                (row ? $"Kirova {row.Sites.Length} sites, {row.Triangles} triangles, {row.Solids} colliders." : ""));
            Physics.SyncTransforms();
            var skyShader=Shader.Find("Tavda3D/URP/SkyDayStatic");
            if (!sky && skyShader)
            {
                previousSky=RenderSettings.skybox;
                var panorama=Resources.Load<Texture2D>("TavdaDay");
                if (!panorama) throw new InvalidDataException("Missing daylight panorama");
                sky=new Material(skyShader);
                sky.SetTexture("_Daylight", panorama);
                RenderSettings.skybox=sky;
            }
            studies.BindPaneSky(sky);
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
            cam.DistrictLoaded = loadDistrict;
            cam.Source = this;
            if (loadDistrict)
            {
                cam.teleportPoints.Add(new TavdaTeleportPoint {
                    Name="District · Overview", FitDistrict=true, Position=new Vector3(-1660,540,-240),
                    LookTarget=new Vector3(-1140,34,-325), VerticalFieldOfView=54f });
                void Street(string label,float x,float z,float tx,float tz)
                {
                    cam.teleportPoints.Add(new TavdaTeleportPoint {
                        Name=label, FollowGround=true, Position=Eye(x,z),
                        LookTarget=new Vector3(tx,0,tz), VerticalFieldOfView=50f });
                }
                Street("Kirova · Q01 to Q02", -1357f,-213.05f,-1230f,-174.7f);
                Street("Kirova · Q02 to Q03", -1124f,-143.95f,-929f,-85.9f);
                Street("Uritskogo · Q02 to Q03", -1090f,23.23f,-976f,58.05f);
                Street("Pushkina · Q01 to Q04", -1112f,-263.38f,-988f,-225.7f);
                Street("Kalinina · Q04 to Q01", -1028f,-487.7f,-1080f,-504.1f);
                Street("Rabochaya · Q01 to Q06", -1310f,-454.4f,-1247f,-665f);
                Street("Q06 · Northern descent", -1352.005f,-713.552f,-1345.41f,-737.666f);
                Street("Proletarskaya · Q03 to Q04", -889f,-168.2f,-857f,-286f);
                if (Kirova)
                {
                    void View(string label,float x,float z,float bearing,float fov,float pitch=-2f,float lift=0)
                    {
                        var origin=Eye(x,z)+Vector3.up*lift;
                        cam.teleportPoints.Add(new TavdaTeleportPoint {
                            Name="Kirova · "+label, Position=origin,
                            LookTarget=origin+Quaternion.Euler(pitch,180f-bearing,0)*Vector3.forward*16f,
                            VerticalFieldOfView=fov });
                    }
                    View("57 and 59",-1134,-145,4,45,-5);
                    View("57 west · uncertain",-1164.5f,-157,16.2f,36);
                    View("57 east · candidate",-1146.8f,-152,16.7f,37);
                    View("59 · June 2019",-1133,-148,20,46,-5);
                    View("59 · June 2024",-1133,-148,20,46,-5);
                    View("Behind 57 and 59",-1135,-192,197,55,4,2);
                    View("Roof lines",-1142,-171,0,56,81,40);
                    foreach (var site in Kirova.Sites)
                        View(site.label,site.front[0],site.front[1],site.front[2],40,-3);
                }
                void Yard(string label, float x, float y, float z, float pitch)
                {
                    var pos = new Vector3(x, y, z);
                    cam.teleportPoints.Add(new TavdaTeleportPoint {
                        Name = "Yards · " + label, Position = pos, VerticalFieldOfView = 44,
                        LookTarget = pos + Quaternion.Euler(pitch, 0, 0) * Vector3.forward * 16
                    });
                }
                if (Kirova)
                {
                    void Plot(string label,float x,float y,float z,float bearing,float pitch,float fov)
                    {
                        var pos = new Vector3(x,y,z);
                        cam.teleportPoints.Add(new TavdaTeleportPoint {
                            Name = "Yards · " + label, Position = pos, VerticalFieldOfView = fov,
                            LookTarget = pos + Quaternion.Euler(pitch,180f-bearing,0)*Vector3.forward*16
                        });
                    }
                    Plot("Behind 59",-1126,40.69901f,-193,142,7,54);
                    Plot("South block",-1209,40.235695f,-91,24,17,59);
                    foreach (var site in Kirova.Sites)
                    {
                        float[] v=site.yard;
                        Plot("Kirova " + site.label,v[0],v[1],v[2],v[3],v[4],v[5]);
                    }
                }
                Yard("Kirova and Pushkina", -1308, 130, -247, 89.95f);
                Yard("Behind 45 and 47", -1296, 63, -266, 46);
                Yard("43 and Rabochaya", -1340, 58, -275, 47);
                Yard("49 and east plot", -1274, 63, -257, 52);
                East?.AddViews(cam.teleportPoints);
                foreach (var block in blocks) block.Views(cam.teleportPoints);
                if(cells.Contains("Q14"))
                {
                    void Survey(string label,Vector3 pos,Vector3 target,float fov,bool followGround=false)
                    {
                        cam.teleportPoints.Add(new TavdaTeleportPoint {Name="Survey · "+label, FitDistrict=label=="Full district",
                            Position=pos, LookTarget=target, VerticalFieldOfView=fov, FollowGround=followGround});
                    }
                    // Center the survey over the 1800 x 1500 m envelope. The near-vertical
                    // northward offset keeps orientation stable. FitDistrict protects narrower views.
                    Survey("Full district",new Vector3(-1069,1400,-354),new Vector3(-1069,34,-356),62);
                    Survey("60 Kirova trees",new Vector3(-1186,44,-127),new Vector3(-1166,46,-111),51);
                    Survey("School parking",new Vector3(-1209,51,-283),new Vector3(-1223,36,-309),42);
                    Survey("School trees · July 2020",new Vector3(-1214,42,-318),new Vector3(-1195,44.5f,-336),42);
                    Survey("Kirova median",new Vector3(-917,43,-44),new Vector3(-894,43,-51),46);
                    Survey("Junction across Q15, Q16 and Q35",new Vector3(-472,56,-495),new Vector3(-469,29,-510),48);
                    Survey("57 Kirova · June 2019",new Vector3(-1158,38.95f,-160),new Vector3(-1151.44f,36.9f,-167.02f),36);
                    Survey("Northern grade",new Vector3(-1360,102,-555),new Vector3(-1210,28,-878),49);
                    Survey("Bazhova 17",new Vector3(-1702,52,-241),new Vector3(-1681,38,-251),50);
                    Survey("Lenina 46",new Vector3(-717,80,-545),new Vector3(-689,27,-651),46);
                    Survey("Kirova west",new Vector3(-1480,94,-100),new Vector3(-1381,37,-184),54);
                    Survey("Uritskogo link",new Vector3(-1410,54,-67),new Vector3(-1343,38,-52),51);
                    Survey("Sverdlova link",new Vector3(-1416,59,42),new Vector3(-1350,38,68),52);
                    Survey("79 Kirova",new Vector3(-750,39,-28),new Vector3(-741,39,-52),44);
                    Survey("79 Kirova garden",new Vector3(-727,65,-96),new Vector3(-740,37,-62),54);
                    Survey("Northeast corner",new Vector3(-1069.69f,32.96f,-493),new Vector3(-1063.89f,33.65f,-511.13f),36);
                    Survey("Northeast grade",new Vector3(-1028,76,-531),new Vector3(-943,25,-703),52);
                    Survey("West of school",new Vector3(-1344,43,-344),new Vector3(-1371,36,-323),40);
                    Survey("Western plot",new Vector3(-1410,60,-300),new Vector3(-1379,35,-318),50);
                    Survey("Northwest corner",new Vector3(-1402,46,-676),new Vector3(-1425,28,-700),54);
                    Survey("Northwest grade",new Vector3(-1490,92,-594),new Vector3(-1413,24,-724),52);
                    if (cells.Contains("Q16") && cells.Contains("Q17"))
                    {
                        // Two level views 1.72 m above the shared floor and a north-up plan.
                        Survey("улица Ленина · вход в ГПКиО",new Vector3(-625.9944f,21.78076f,-752.6756f),new Vector3(-618.69f,21.78076f,-776f),58,true);
                        Survey("ГПКиО · аллея",new Vector3(-611.55202f,20.15041f,-806f),new Vector3(-585.92374f,20.15041f,-891.85836f),58,true);
                        Survey("ГПКиО · вид сверху",new Vector3(-645,223,-840),new Vector3(-645,18,-842),62);
                        Survey("улица Ленина · западнее ворот",new Vector3(-622,22.89893f,-730),new Vector3(-644,24.45f,-752),52,true);
                        Survey("улица Ленина · к светлым стволам",new Vector3(-631,22.20857f,-744),new Vector3(-610,24.4f,-742),55,true);
                    }
                }
            }
            cam.MoveTo(cam.teleportPoints[0]);
        }

        void OnDestroy()
        {
            Studies?.Release();
            Daylight?.Restore();
            if (sky && RenderSettings.skybox==sky) RenderSettings.skybox=previousSky;
            if (sky) Destroy(sky);
            foreach (var m in meshes) if(m) Destroy(m);
            foreach (var mat in materials.Values) if(mat) Destroy(mat);
            TavdaGround.Clear();
            TavdaTextureLoader.ClearCache();
        }
    }
}

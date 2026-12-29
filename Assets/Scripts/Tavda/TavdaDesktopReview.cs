using System;
using System.Collections;
using System.IO;
using System.Linq;
using UnityEngine;

namespace Tavda3D
{
    // Explicit desktop regression run only. The normal player has no review component.
    public static class TavdaDesktopReview
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void OnLoad()
        {
            if (!Application.isEditor && Array.IndexOf(Environment.GetCommandLineArgs(), "-verifyTavda") >= 0)
                Begin();
        }

        public static void Begin()
        {
            var world = UnityEngine.Object.FindFirstObjectByType<TavdaWorldBootstrap>();
            if (!world || !Application.isPlaying) throw new InvalidOperationException("Open TavdaMain in Play Mode");
            world.StartCoroutine(Run(world));
        }

        static void Check(bool ok, string reason)
        {
            if (!ok) throw new InvalidOperationException(reason);
        }

        static IEnumerator Run(TavdaWorldBootstrap world)
        {
            string dir = Path.Combine(Path.GetDirectoryName(Application.consoleLogPath), "Review");
            Directory.CreateDirectory(dir);
            var steps = Exercise(world, dir);
            string fault = null;
            void Watch(string message, string stack, LogType kind)
            {
                if (kind == LogType.Exception || kind == LogType.Error || kind == LogType.Assert) fault ??= message;
            }
            Application.logMessageReceived += Watch;
            try
            {
                while (fault == null)
                {
                    try { if (!steps.MoveNext()) break; }
                    catch (Exception e) { fault = e.ToString(); break; }
                    yield return steps.Current;
                }
            }
            finally { Application.logMessageReceived -= Watch; }
            string result = fault == null ? "PASS" : "FAIL " + fault;
            File.WriteAllText(Path.Combine(dir,"result.txt"),result);
            if (fault == null) Debug.Log("[Desktop] PASS");
            else Debug.LogError("[Desktop] " + result);
            if (!Application.isEditor) Application.Quit(fault == null ? 0 : 1);
        }

        const float CaptureAspect = 16f / 9f;

        static void Frame(Camera camera, string path)
        {
            var previous = RenderTexture.active;
            var old = camera.targetTexture;
            var rt = RenderTexture.GetTemporary(1600,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB,4);
            var resolved = RenderTexture.GetTemporary(1600,900,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var tex = new Texture2D(1600,900,TextureFormat.RGB24,false);
            try
            {
                camera.targetTexture = rt;
                camera.aspect = CaptureAspect;
#if UNITY_EDITOR
                // A cold Editor can draw a fallback variant before the first capture finishes.
                bool asyncShaders = UnityEditor.ShaderUtil.allowAsyncCompilation;
                try
                {
                    UnityEditor.ShaderUtil.allowAsyncCompilation = false;
                    camera.Render();
                }
                finally { UnityEditor.ShaderUtil.allowAsyncCompilation = asyncShaders; }
#else
                camera.Render();
#endif
                Graphics.Blit(rt,resolved);
                RenderTexture.active = resolved;
                tex.ReadPixels(new Rect(0,0,1600,900),0,0);
                if (path == null) return;
                tex.Apply();
                File.WriteAllBytes(path,tex.EncodeToPNG());
            }
            finally
            {
                camera.targetTexture = old;
                camera.ResetAspect();
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(rt);
                RenderTexture.ReleaseTemporary(resolved);
                UnityEngine.Object.Destroy(tex);
            }
        }

        static IEnumerator Exercise(TavdaWorldBootstrap w, string dir)
        {
            yield return null;
            yield return null;
            var c = Camera.main;
            var f = c.GetComponent<TavdaFreeCameraController>();
            var rooms = w.GetComponent<TavdaInteriors>();
            var s = w.Studies;
            Check(w.ActiveGroup.childCount == 25 && w.ActiveGroup.Find("Q32") != null && w.ActiveTile.childCount == 12 && f.DistrictLoaded,"District");
            Check(rooms && rooms.Views.Count == 105 && rooms.Current == -1,"Room catalogue");
            Check(QualitySettings.activeColorSpace == ColorSpace.Linear,"Color space");
            Debug.Log($"[Desktop] {Application.unityVersion}, {Screen.width}x{Screen.height}, {f.teleportPoints.Count} cameras");
            void Photo(string name) => Frame(c, Path.Combine(dir,name+".png"));
            void View(string name) => f.MoveTo(f.teleportPoints.Single(p=>p.Name == name));
            void Shot(string name, Vector3 eye, Vector3 at, float fov)
            {
                f.MoveTo(new TavdaTeleportPoint { Name=name,Position=eye,LookTarget=at,VerticalFieldOfView=fov });
                Photo(name);
            }
            var hist = w.Kirova.transform.Find("2019 Q02 274846205");
            var later = w.Kirova.Lots[274846205].gameObject;
            var eye = c.transform.position;
            var rotation = c.transform.rotation;
            bool SamePose() => Vector3.Distance(eye,c.transform.position)<.001f && Quaternion.Angle(rotation,c.transform.rotation)<.04f;
            Check(s.Current == 1 && hist.gameObject.activeInHierarchy && !later.activeInHierarchy &&
                  hist.GetComponentsInChildren<MeshCollider>().Single().sharedMesh.triangles.Length==3672,"Historical lot");
#if UNITY_EDITOR
            // A cold first offscreen draw differs even on an unchanged camera.
            // Complete one readback at the capture aspect before measuring either date.
            Frame(c, null);
#endif
            Photo("Opening");
            if (!Application.isEditor)
            {
                double deadline = Time.realtimeSinceStartupAsDouble + 20;
                while (!UnityEngine.Rendering.SplashScreen.isFinished && Time.realtimeSinceStartupAsDouble < deadline)
                    yield return null;
                Check(UnityEngine.Rendering.SplashScreen.isFinished, "Player splash timeout");
                yield return null;
                yield return new WaitForEndOfFrame();
                var screen = ScreenCapture.CaptureScreenshotAsTexture();
                try
                {
                    Check(screen && screen.width == Screen.width && screen.height == Screen.height, "Player framebuffer");
                    var pixels = screen.GetPixels32();
                    Check(pixels.Count(p => p.r > 25 || p.g > 25 || p.b > 25) > pixels.Length / 5 &&
                          pixels.Any(p => p.r < 100 && p.g < 100 && p.b < 100), "Blank player frame");
                    File.WriteAllBytes(Path.Combine(dir,"Screen.png"), screen.EncodeToPNG());
                }
                finally { if (screen) UnityEngine.Object.Destroy(screen); }
                yield return null;
            }
            w.SetStudy(true,3);
            View("Kirova · 59 · June 2024");
            Check(!hist.gameObject.activeInHierarchy && later.activeInHierarchy && SamePose(),"Date switch");
            Photo("Later");
            // Independent fixtures pinned to reviewed collider faces. Reordering the menu
            // must never change a named visit, suppress another lot or leave invisible walls.
            var probes = new (string id,int faces,Vector3 roof,Vector3 wall,Vector3 normal)[]
            {
                ("Q18-129302144",72,new Vector3(-963.08213f,29.27000f,-855.43661f),new Vector3(-966.37520f,26.76500f,-867.29729f),new Vector3(0.29807f,0.00000f,-0.95454f)),
                ("Q36-144903977",256,new Vector3(-339.17529f,20.44000f,-823.65343f),new Vector3(-337.28210f,19.25300f,-828.89820f),new Vector3(0.33952f,0.00000f,-0.94060f)),
                ("Q16-128848227",1190,new Vector3(-618.72377f,38.28000f,-654.22031f),new Vector3(-623.29687f,32.65333f,-655.61829f),new Vector3(-0.95631f,0.00000f,-0.29234f)),
                ("Q33-128818913",1032,new Vector3(-311.69040f,54.20000f,71.67873f),new Vector3(-312.92780f,42.95333f,76.02952f),new Vector3(-0.27356f,0.00000f,0.96186f)),
                ("Q35-129401382",1012,new Vector3(-380.51216f,27.62600f,-696.01746f),new Vector3(-378.99755f,21.76000f,-701.09647f),new Vector3(0.28216f,0.00000f,-0.95937f)),
                ("Q02-274846201",628,new Vector3(-1140.49904f,40.06245f,-168.73475f),new Vector3(-1141.14610f,37.43761f,-174.89834f),new Vector3(0.32976f,0.00000f,-0.94407f)),
                ("Q14-274846259",644,new Vector3(-699.29288f,42.33353f,-41.41670f),new Vector3(-706.86002f,38.04901f,-43.72472f),new Vector3(-0.95650f,0.00000f,-0.29174f)),
                ("Q15-273447653",864,new Vector3(-643.26558f,33.27209f,-388.38531f),new Vector3(-640.33517f,30.78542f,-390.25481f),new Vector3(0.95603f,0.00000f,0.29326f)),
                ("Q17-129176945",64,new Vector3(-746.24961f,32.13238f,-902.74170f),new Vector3(-741.69086f,27.60738f,-901.29579f),new Vector3(0.95320f,0.00000f,0.30233f)),
                ("Q20-129176850",340,new Vector3(-1471.33362f,26.69000f,-959.84860f),new Vector3(-1474.56434f,24.12000f,-965.69287f),new Vector3(0.28552f,0.00000f,-0.95837f)),
                ("Q22-274846127",348,new Vector3(-1917.62613f,24.87201f,-598.91284f),new Vector3(-1912.76426f,23.41201f,-600.82398f),new Vector3(0.30902f,0.00000f,-0.95106f)),
                ("Q23-274254813",624,new Vector3(-1693.55820f,40.68901f,-210.27300f),new Vector3(-1697.01733f,39.41901f,-208.62296f),new Vector3(-0.30053f,0.00000f,0.95377f)),
                ("Q34-336079959",348,new Vector3(-359.96427f,29.64520f,-348.14037f),new Vector3(-362.66000f,26.77187f,-352.68185f),new Vector3(0.30570f,0.00000f,-0.95213f)),
                ("K53-274846187",252,new Vector3(-1201.83275f,38.70538f,-188.91863f),new Vector3(-1197.69759f,36.13871f,-191.37098f),new Vector3(0.95174f,0.00000f,0.30690f)),
                ("K61-274846215",980,new Vector3(-1086.59105f,42.51804f,-151.18666f),new Vector3(-1092.65181f,38.15771f,-155.55925f),new Vector3(-0.94877f,0.00000f,-0.31595f)),
                ("K63-274846219",516,new Vector3(-1048.92028f,39.81020f,-134.09980f),new Vector3(-1032.57022f,37.80214f,-153.76322f),new Vector3(0.96502f,0.00000f,0.26219f)),
                ("K65-274846224",804,new Vector3(-996.33473f,40.34901f,-125.68363f),new Vector3(-997.15139f,38.02901f,-123.08563f),new Vector3(-0.29987f,0.00000f,0.95398f)),
                ("K67-274846228",252,new Vector3(-965.58080f,40.39301f,-119.63754f),new Vector3(-961.84290f,39.19834f,-121.41832f),new Vector3(0.31896f,-0.00000f,-0.94777f)),
                ("Q06-129704237",256,new Vector3(-1276.95559f,36.22275f,-656.93062f),new Vector3(-1279.97282f,33.86042f,-646.77467f),new Vector3(-0.28479f,0.00000f,0.95859f)),
                ("P31A-274846130",960,new Vector3(-1120.56246f,38.12116f,-284.42440f),new Vector3(-1106.04921f,36.68733f,-286.25263f),new Vector3(0.26556f,0.00000f,-0.96410f)),
                ("P33-274846134",248,new Vector3(-1081.31118f,38.27000f,-277.98180f),new Vector3(-1084.84037f,35.47837f,-272.99156f),new Vector3(-0.95047f,0.00000f,-0.31082f)),
                ("Q01P-274846184",376,new Vector3(-1095.17553f,38.68000f,-236.31298f),new Vector3(-1092.01447f,36.30696f,-239.22368f),new Vector3(0.95581f,0.00000f,0.29398f)),
                ("P31-274846129",1916,new Vector3(-1132.96848f,39.07533f,-287.36470f),new Vector3(-1135.05298f,36.27167f,-288.44228f),new Vector3(0.96363f,0.00000f,0.26724f)),
                ("Q01-274846178",1780,new Vector3(-1133.87569f,39.56800f,-251.45104f),new Vector3(-1131.53785f,37.49267f,-246.41765f),new Vector3(0.96222f,0.00000f,0.27228f)),
                ("Q03-274846233",248,new Vector3(-929.466737f,41.472341f,-108.625227f),new Vector3(-935.068061f,39.165675f,-104.961906f),new Vector3(-0.307523f,0.000000f,0.951541f)),
                ("Q04-128848219",6708,new Vector3(-822.797977f,45.801542f,-494.757511f),new Vector3(-818.028503f,35.810875f,-525.509601f),new Vector3(-0.285113f,0.000000f,0.958494f)),
            };
            Check(s.ParcelCount==probes.Length && s.ActiveParcel<0,"Inspection catalogue");
            void Gate31(bool fitted)
            {
                var ray=new Ray(new Vector3(-1137.085083f,36.25f,-276.961121f),
                                new Vector3(.26723838f,0,-.96363045f));
                string owner=fitted ? "P31-274846129-solid" : "q01_static_details";
                Check(Physics.Raycast(ray,out var contact,10f,~0,QueryTriggerInteraction.Ignore) &&
                    contact.collider.name==owner && Mathf.Abs(contact.distance-(fitted ? 7.707991f : 4.219762f))<.002f,
                    "31 Pushkina front gate "+owner);
            }
            void Verge57(bool open)
            {
                Vector3 start=new Vector3(-1142.27634f,37.81f,-154.25f);
                Check(Physics.Raycast(start,Vector3.back,1.3f,~0,QueryTriggerInteraction.Ignore)!=open,
                      "57 foreground trunk mismatch");
            }
            void Check69(bool active)
            {
                var block=w.Neighborhoods.Single(b=>b.Cell=="Q03");
                var old=block.Sites[274846233];
                var adjoining=block.Sites[274846296];
                Check(adjoining.activeInHierarchy && old.activeInHierarchy!=active,"69 Kirova storage or site");
                var gates=new Ray(new Vector3(-943.796438f,38.229008f,-100.315940f),
                                  new Vector3(.3075227f,0,-.9515407f));
                Check(Physics.Raycast(gates,out var wicket,7.3f,~0,QueryTriggerInteraction.Ignore) &&
                      Mathf.Abs(wicket.distance-(active ? 7.1f : 7.118991f))<.002f &&
                      wicket.transform.IsChildOf(active ? s.SelectedLot.transform : old.transform),
                      "69 Kirova wicket");
                var side=new Ray(new Vector3(-942.573686f,38.499008f,-111.480965f),
                                 new Vector3(-.9515407f,0,-.3075227f));
                Check(Physics.Raycast(side,out var neighbor,1.6f,~0,QueryTriggerInteraction.Ignore) &&
                      neighbor.transform.IsChildOf(active ? adjoining.transform : old.transform) &&
                      Mathf.Abs(neighbor.distance-(active ? 1.519265f : 1.116537f))<.002f,"69 Kirova storage clearance");
            }
            var eastHomes=w.East.Studies.transform.Find("Retained q04_homes.bytes").GetComponent<MeshCollider>();
            var northHomes=w.ActiveGroup.Find("Q05/q05_context").GetComponent<MeshCollider>();
            void Check6(MeshCollider selected=null)
            {
                // The old roof is only 8.65 mm below the study. Include both in the ray
                // and stop above the next slab so a stale collider cannot hide behind the first.
                void Roof(float x,float z,float y,MeshCollider expected)
                {
                    var hits=Physics.RaycastAll(new Vector3(x,60,z),Vector3.down,60-y+.05f,~0,QueryTriggerInteraction.Ignore);
                    Check(hits.Length==1 && hits[0].collider==expected && Mathf.Abs(hits[0].point.y-y)<.001f,
                          $"6 Proletarskaya ({x}, {z}) expected {expected.name} at {y:F6}, got {hits.Length} hits");
                }
                var house=selected ? selected : eastHomes;
                float height=selected ? 45.801542f : 45.792889f;
                Roof(-820,-515,height,house);
                Roof(-822,-506.1f,height,house);
                Roof(-822,-505.9f,height,house);
                Roof(-825,-495,height,house);
                var retained=selected ? eastHomes.transform.Find("Q04-128848219-q04_homes").GetComponent<MeshCollider>() : eastHomes;
                Roof(-1041.640892f,-501.290222f,36.269982f,retained);
                Roof(-839.22f,-523.256f,39.195282f,northHomes);
            }
            void CheckBraces(MeshCollider selected)
            {
                // Each of the two rear doors has a brace on both sides.
                void Underside(float x,float z)
                {
                    var hits=Physics.RaycastAll(new Vector3(x,21,z),Vector3.up,1.6f,~0,QueryTriggerInteraction.Ignore);
                    if (selected)
                        Check(hits.Length==1 && hits[0].collider==selected && Mathf.Abs(hits[0].distance-1.371f)<.006f,
                              $"22 Lenina brace ({x}, {z}), hits {hits.Length}");
                    else Check(!hits.Any(h=>h.collider.name=="Q20-129176850-solid"),"Inactive support");
                }
                Underside(-1463.35590f,-944.01250f);
                Underside(-1465.15769f,-944.54909f);
                Underside(-1480.16245f,-949.01821f);
                Underside(-1481.96410f,-949.55530f);
            }
            CheckBraces(null);
            s.Select(true,0);
            Gate31(false);
            Check69(false);
            Verge57(false);
            GameObject last=null, previous=null;
            foreach (var probe in probes)
            {
                int i=Enumerable.Range(0,s.ParcelCount).Single(j=>s.ParcelId(j)==probe.id);
                if (probe.id=="Q04-128848219") Check6();
                var point=s.InspectParcel(i);
                f.MoveTo(point);
                var lot=s.SelectedLot;
                Check(s.ActiveParcel==i && lot && lot.name==probe.id && lot.activeInHierarchy,
                    "Inactive inspection "+probe.id);
                bool row=probe.id.StartsWith("K63-") || probe.id.StartsWith("K65-") || probe.id.StartsWith("K67-");
                for (int j=0;j<s.ParcelCount;j++)
                {
                    string id=s.ParcelId(j);
                    bool expected=j==i || (row && (id.StartsWith("K63-") || id.StartsWith("K65-") || id.StartsWith("K67-")));
                    var replacement=s.LotAt(j);
                    var original=s.OriginalAt(j);
                    Check((replacement && replacement.activeInHierarchy)==expected,"Wrong selection "+id);
                    Check(s.PartsMatch(j),"Wrong shared faces "+id);
                    if (original) Check(original.activeInHierarchy!=expected,"Wrong original "+id);
                }
                last=lot;
                previous=s.HiddenLot;
                var solid=lot.GetComponentsInChildren<MeshCollider>().Single();
                var view=lot.GetComponentsInChildren<MeshRenderer>().Single();
                Check(view.enabled && view.sharedMaterials.All(m=>m && m.shader.isSupported) &&
                      solid.enabled && solid.sharedMesh.triangles.Length==3*probe.faces,"Parcel layers "+probe.id);
                Check(!previous || !previous.activeInHierarchy,"Double lot "+probe.id);
                Check(solid.Raycast(new Ray(probe.roof+Vector3.up*25,Vector3.down),out var roof,26)
                      && roof.point.y>=probe.roof.y-.005f,"Roof "+probe.id);
                Check(solid.Raycast(new Ray(probe.wall+probe.normal*.25f,-probe.normal),out var hit,.26f)
                      && hit.distance<=.255f,"Wall "+probe.id);
                if (probe.id=="Q20-129176850") CheckBraces(solid);
                if (probe.id=="Q22-274846127") CheckBraces(null);
                if (probe.id=="Q03-274846233") Check69(true);
                if (probe.id=="K53-274846187")
                {
                    var gap=new Ray(new Vector3(-1190.833604f,36.665379f,-181.456370f),
                                    new Vector3(-.95174326f,0,-.30689538f));
                    Check(solid.Raycast(gap,out var post,.45f) && Mathf.Abs(post.distance-.185f)<.001f,"53 return slit");
                    Check(!Physics.Raycast(new Vector3(-1213.958253f,37,-182.87383f),Vector3.right,2),
                          "53 previous pole still active");
                }
                if (probe.id=="K65-274846224")
                {
                    void Post(Vector3 start,Vector3 end)
                    {
                        var delta=end-start;
                        Check(solid.Raycast(new Ray(start,delta),out var tip,delta.magnitude+.01f) &&
                              Vector3.Distance(tip.point,end)<.001f,"65 missing gate post");
                    }
                    Post(new Vector3(-1011.22955f,38.17901f,-123.40709f),new Vector3(-1010.10697f,38.17901f,-126.97831f));
                    Post(new Vector3(-1007.69983f,38.17901f,-122.29755f),new Vector3(-1006.57725f,38.17901f,-125.86878f));
                    Post(new Vector3(-1006.15820f,38.17901f,-121.81296f),new Vector3(-1005.03562f,38.17901f,-125.38418f));
                    Post(new Vector3(-1010.21833f,38.17901f,-123.08922f),new Vector3(-1009.08496f,38.17901f,-126.69478f));
                    Post(new Vector3(-1008.63473f,38.17901f,-122.59143f),new Vector3(-1007.50136f,38.17901f,-126.19699f));
                    Post(new Vector3(-1006.97480f,38.17901f,-122.06965f),new Vector3(-1005.84143f,38.17901f,-125.67521f));
                }
                if (probe.id=="P31-274846129") Gate31(true);
                if (probe.id=="Q02-274846201")
                {
                    Verge57(true);
                    Photo("House57");
                }
                else Photo(probe.id);
                if (s.AtLenina48)
                {
                    f.MoveTo(s.ShopView(false));
                    Photo("Lenina48");
                    TavdaWalk.ReviewShop(f, solid);
                    f.MoveTo(s.ShopView(true));
                    Photo("LeninaLanding");
                    Check(s.SelectedLot==lot && !f.FollowingGround && solid.enabled,"48 inspection retained");
                    f.MoveTo(point);
                }
                if (previous)
                {
                    bool kirova=probe.id.StartsWith("K53-") || probe.id.StartsWith("K61-") || probe.id.StartsWith("Q02-");
                    if (kirova) w.ShowKirova(false); else w.ShowNeighborhoods(false);
                    Check(!lot.activeInHierarchy && s.ActiveParcel<0 && previous.activeSelf,
                        "Comparison did not release "+probe.id);
                    s.InspectParcel(i);
                    Check(lot.activeInHierarchy && !previous.activeInHierarchy && solid.enabled &&
                          solid.Raycast(new Ray(probe.wall+probe.normal*.25f,-probe.normal),out _,.26f),
                        "Layer transition "+probe.id);
                }
                if (probe.id=="Q04-128848219")
                {
                    Check(w.EastDetailed && s.PartsMatch(i),"6 Proletarskaya inspection");
                    Check6(solid);
                    w.ShowEast(false);
                    Check(!lot.activeInHierarchy && s.ActiveParcel<0 && s.PartsMatch(i) &&
                          w.East.Previous.activeInHierarchy,"6 Proletarskaya previous");
                    w.ShowEast(true);
                    Check(!lot.activeSelf && s.PartsMatch(i) && w.East.Studies.activeInHierarchy,
                          "6 Proletarskaya rollback");
                    Check6();
                    s.InspectParcel(i);
                    w.ShowEast(false);
                    s.InspectParcel(i);
                    Check(w.EastDetailed && s.PartsMatch(i) && lot.activeInHierarchy &&
                          solid.Raycast(new Ray(probe.wall+probe.normal*.25f,-probe.normal),out _,.26f),
                          "6 Proletarskaya reinspection");
                    Check6(solid);
                    Check69(false);
                }
                if (probe.id.StartsWith("P3") || probe.id.StartsWith("Q01"))
                {
                    s.Select(true,2);
                    if (probe.id=="P31-274846129") Gate31(false);
                    Check(s.ActiveParcel<0 && s.PartsMatch(i) && !lot.activeSelf,"Gate frame reset "+probe.id);
                    s.Select(false,0);
                    Check(s.ActiveParcel<0 && s.PartsMatch(i) && !lot.activeSelf,"Legacy reset "+probe.id);
                    s.InspectParcel(i);
                    Check(s.PartsMatch(i) && lot.activeInHierarchy && solid.enabled,"Shared faces restored "+probe.id);
                }
                yield return null;
            }
            w.OpenKirova59(f);
            Check6();
            CheckBraces(null);
            Check69(false);
            for (int i=0;i<s.ParcelCount;i++)
                Check(s.PartsMatch(i) && !s.LotAt(i).activeInHierarchy,"Inspection left active "+s.ParcelId(i));
            Gate31(false);
            Verge57(true);
            Check(s.ActiveParcel<0 && !last.activeInHierarchy && (!previous || previous.activeInHierarchy)
                  && hist.gameObject.activeInHierarchy && !later.activeInHierarchy && SamePose(),"Parcel reset");
            foreach(var sample in new[]{(0,355),(0,760),(1,750),(2,757),(0,1250),(2,45)})
            {
                w.Daylight.Set(sample.Item1,sample.Item2);
                var p = w.Daylight.Position;
                var ray = new Vector3((float)p.X,(float)p.Y,(float)p.Z);
                var sun = RenderSettings.sun ? RenderSettings.sun : UnityEngine.Object.FindFirstObjectByType<Light>();
                Check(Vector3.Dot(-sun.transform.forward,ray)>.99999f && (ray-(Vector3)RenderSettings.skybox.GetVector("_SunDir")).sqrMagnitude<.0000001f &&
                      (p.Y>0 ? sun.intensity>0 : sun.intensity==0),"Sun direction or night intensity");
                if(sample.Item2==757) Photo("WinterLight");
            }
            w.Daylight.Restore();
            Photo("Restored");
            Check(!w.Daylight.Active && SamePose(),"Clock reset");
            Check(File.ReadAllBytes(Path.Combine(dir,"Opening.png"))
                .SequenceEqual(File.ReadAllBytes(Path.Combine(dir,"Restored.png"))),
                "Opening changed after daylight reset");
            Debug.Log("[Desktop] Opening and restored renders match byte for byte");
            Check(f.teleportPoints.Count(p=>p.Name.StartsWith("Kirova east · Pushkina "))==2 &&
                  f.teleportPoints.Count(p=>p.Name.StartsWith("Kirova east · Zavodskaya "))==1,"Q03 menu");
            Debug.Log($"[Desktop] {w.ActiveGroup.childCount} cells, {s.ParcelCount} property inspections, both dates, 6 solar samples and Q03 labels passed");
            for(int i=0;i<rooms.Views.Count;i++)
            {
                rooms.Visit(i);
                Check(rooms.Current==i && rooms.Walker.enabled && rooms.RoomCamera.isActiveAndEnabled &&
                      !c.enabled && !w.enabled && !f.enabled,"Interior isolation "+i);
                rooms.ResetView();
                if(i==0) Frame(rooms.RoomCamera,Path.Combine(dir,"Interior.png"));
                yield return null;
            }
            rooms.ReturnToCity();
            yield return null;
            Check(rooms.Current<0 && c.enabled && f.enabled && w.enabled && SamePose(),"Return to district");
            Debug.Log("[Desktop] 105 interior visits, resets and district return passed");
            var grove = w.ActiveTile.Find("q01_vegetation/plants-strip");
            var leaves = grove.Find("School-canopy");
            Check(leaves && !leaves.GetComponent<Collider>() && leaves.localPosition == Vector3.zero &&
                  leaves.GetComponent<MeshRenderer>().sharedMaterials.Length == 2, "School canopy layout");
            foreach (int frame in new[] {0, 2, 5, 1, 3, 4, 6, -1, 0})
            {
                w.SetStudy(frame >= 0, Mathf.Max(frame, 0));
                bool show = frame == 0 || frame == 5;
                Check(leaves.gameObject.activeSelf && grove.gameObject.activeSelf == show &&
                      leaves.GetComponent<MeshRenderer>().enabled &&
                      grove.GetComponent<MeshCollider>().enabled, "School canopy switch " + frame);
            }
            Shot("RearSchool",new Vector3(-1210,43,-375),new Vector3(-1217,42,-354),38);
            Shot("SchoolCars",new Vector3(-1209,51,-283),new Vector3(-1223,36,-309),42);
            Shot("Gate",new Vector3(-1228.13f,38.49f,-329.11f),new Vector3(-1227.30f,37.97f,-331.01f),36);
            View("Survey · улица Ленина · вход в ГПКиО");
            Check(f.FollowingGround && Mathf.Abs(c.transform.position.y - 21.78076f) < .001f, "Park entrance");
            Photo("ParkEntrance");
            View("Survey · ГПКиО · аллея");
            Check(f.FollowingGround && Mathf.Abs(c.transform.position.y - 20.15041f) < .001f, "Park seam");
            Photo("ParkAlley");
            // Both directions across the Q16/Q17 seam along way 142907021.
            var south = new Vector3(-613.04406f, 0, -801.04392f);
            var north = new Vector3(-609.95082f, 0, -811.31871f);
            Check(f.StepAlongGround(south) && f.StepAlongGround(north) && f.StepAlongGround(south),
                  "Park ground crossing");
            View("Survey · ГПКиО · вид сверху");
            Check(!f.FollowingGround && c.transform.position.y == 223f, "Park overview");
            Photo("ParkOverview");
            var park = w.ActiveGroup.Find("Q16/Park vegetation/Park-trees");
            Check(park && !park.GetComponent<Collider>() && park.GetComponent<MeshRenderer>().sharedMaterials.Length==3,
                  "Park render-only tree study");
            var hardware = w.ActiveGroup.Find("Q16/Park-entrance");
            Check(hardware && !hardware.GetComponent<Collider>() &&
                  hardware.GetComponent<MeshRenderer>().sharedMaterials.Length==5,
                  "Park visual entrance");
            Check(s.ParkKerb && s.ParkKerb.transform.parent==hardware &&
                  hardware.GetComponentsInChildren<Collider>().Length==1, "Kerb only");
            var crest = new Vector3(-638.38608f,0,-743.40876f);
            var flush = new Vector3(-631.78757f,0,-741.39143f);
            Check(f.PlaceOnGround(crest),"Ground over kerb");
            float onKerb = c.transform.position.y;
            w.showVegetation = false;
            yield return null;
            Check(!park.gameObject.activeInHierarchy && hardware.gameObject.activeInHierarchy,
                  "Park entrance persists without vegetation");
            w.showVegetation = true;
            yield return null;
            w.SetStudy(false,0);
            Check(!park.gameObject.activeInHierarchy && !hardware.gameObject.activeInHierarchy,"Park study hides");
            Check(f.PlaceOnGround(crest) && onKerb-c.transform.position.y > .13f && onKerb-c.transform.position.y < .16f,
                  "Kerb hides with surface");
            Check(f.PlaceOnGround(flush), "Crossing base");
            float onCrossing = c.transform.position.y;
            w.SetStudy(true,0);
            Check(park.gameObject.activeInHierarchy && hardware.gameObject.activeInHierarchy,"Park study restores");
            Check(f.PlaceOnGround(flush) && Mathf.Abs(c.transform.position.y-onCrossing)<.0001f,
                  "No invisible crossing step");
            TavdaWalk.ReviewParkKerb(f);
            var entranceDir = Directory.CreateDirectory(Path.Combine(Path.GetDirectoryName(dir),"Entrance"));
            void EntranceShot(string name, Vector3 position, Vector3 target, float angle)
            {
                f.MoveTo(new TavdaTeleportPoint {Name=name,Position=position,LookTarget=target,VerticalFieldOfView=angle});
                Frame(c,Path.Combine(entranceDir.FullName,name+".png"));
            }
            EntranceShot("Gate",new Vector3(-633.84f,22.66f,-734.60f),new Vector3(-626.62f,21.14f,-757.64f),31);
            EntranceShot("Crossing",new Vector3(-620.54f,22.69f,-735.82f),new Vector3(-634.85f,21.99f,-744.1f),53);
            EntranceShot("Iron",new Vector3(-628.16f,21.75f,-753.34f),new Vector3(-630.48f,21.66f,-759.02f),57);
            Debug.Log("[Desktop] Park entrance visibility and three detail views passed");
            var field = Directory.CreateDirectory(Path.Combine(Path.GetDirectoryName(dir),"Field"));
            void Detail(string name, Vector3 position, Vector3 target, float angle)
            {
                f.MoveTo(new TavdaTeleportPoint {Name=name,Position=position,LookTarget=target,VerticalFieldOfView=angle});
                Frame(c,Path.Combine(field.FullName,name+".png"));
            }
            Detail("RowWest",new Vector3(-649.900635f,22.329821f,-741.541077f),new Vector3(-646.138489f,24.536823f,-753.566589f),70);
            Detail("OpeningRear",new Vector3(-624.342346f,21.162855f,-765.206177f),new Vector3(-626.616028f,21.795935f,-757.640442f),44);
            Detail("PathEdge",new Vector3(-605.796265f,19.719084f,-823.013306f),new Vector3(-612.277344f,19.866343f,-800.815552f),49);
            Detail("KerbLow",new Vector3(-635.443726f,21.007435f,-739.967163f),new Vector3(-634.756653f,20.644615f,-742.214478f),44);
            Detail("Pale",new Vector3(-604.64f,21.08f,-730.24f),new Vector3(-599.3f,24.93f,-739.31f),73);
            Detail("Crotch",new Vector3(-611.12f,21.58f,-740.09f),new Vector3(-612.36f,22.96f,-743.23f),52);
            Detail("Roots",new Vector3(-636.8f,20.92f,-749.27f),new Vector3(-636.02f,20.26f,-750.5f),45);
            Detail("Frontage",new Vector3(-618.22f,21.95f,-728.77f),new Vector3(-610.9f,23.25f,-742.72f),49);
            Debug.Log("[Desktop] Eight park field views saved");
            View("Survey · улица Ленина · западнее ворот");
            Check(f.FollowingGround && Mathf.Abs(c.transform.position.y-22.89893f)<.001f,"Park west level");
            Photo("ParkWest");
            View("Survey · улица Ленина · к светлым стволам");
            Check(f.FollowingGround && Mathf.Abs(c.transform.position.y-22.20857f)<.001f,"Park east level");
            Photo("ParkEast");
            Debug.Log("[Desktop] Park vegetation toggle, street and shop views passed");
            Debug.Log("[Desktop] Park entrance, seam both ways and overview passed");
            View("Narodnaya · Downhill");
            var start = c.transform.position;
            Check(f.FollowingGround && f.StepAlongGround(start+c.transform.forward*50) &&
                  Math.Abs(c.transform.position.y-start.y)>.1f,"Ground following");
            // Both ends are supported, but the chord would cross unloaded Q13.
            var notch = new Vector3(-469.1f, 0, 93.95f);
            var diagonal = new Vector3(1, 0, 1).normalized;
            var across = notch + diagonal * .2f;
            Check(f.PlaceOnGround(across) && f.PlaceOnGround(notch), "Ground mode endpoints");
            var stopped = c.transform.position;
            Check(!f.StepAlongGround(across) && c.transform.position == stopped &&
                  f.StepAlongGround(notch - diagonal * .2f), "Ground mode corner and retreat");
            var grade = new Vector3(-490, 0, 90);
            Check(f.PlaceOnGround(grade + diagonal * 50) && f.PlaceOnGround(grade) &&
                  !f.GroundAlong(grade + diagonal * 50, out _), "Grade through Q13");
            grade.x = -440;
            Check(f.PlaceOnGround(grade) && f.GroundAlong(grade + diagonal * 50, out _) &&
                  f.StepAlongGround(grade + diagonal * 50), "Grade across Q33 to Q32");
            Debug.Log("[Desktop] G corner, retreat and 50 m grade passed");

            // FitDistrict reads the current aspect when the view is selected.
            // Fit and validate the same projection that Frame renders.
            c.aspect = CaptureAspect;
            try
            {
                View("Survey · Full district");
                Check(Mathf.Abs(c.fieldOfView - 62f) < .001f, "Survey capture field of view");
                var bounds = f.Ground.bounds;
                foreach (float x in new[] {bounds.min.x, bounds.max.x})
                    foreach (float z in new[] {bounds.min.z, bounds.max.z})
                        foreach (float y in new[] {bounds.min.y, bounds.max.y})
                        {
                            var screen = c.WorldToViewportPoint(new Vector3(x, y, z));
                            Check(screen.z > c.nearClipPlane && screen.z < c.farClipPlane &&
                                screen.x > 0 && screen.x < 1 && screen.y > 0 && screen.y < 1, "Survey clips terrain");
                        }
                Photo("District");
            }
            finally { c.ResetAspect(); }
            w.OpenKirova59(f);
            Check(SamePose(),"Final pose");
            foreach (var step in TavdaWalk.Review(f)) yield return step;
            yield return null;
        }
    }
}

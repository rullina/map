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
                camera.aspect = 16f/9;
                camera.Render();
                Graphics.Blit(rt,resolved);
                RenderTexture.active = resolved;
                tex.ReadPixels(new Rect(0,0,1600,900),0,0);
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
            Check(w.ActiveGroup.childCount == 24 && w.ActiveTile.childCount == 12 && f.DistrictLoaded,"District");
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
            Check(s.ParcelCount==6,"Property count");
            for(int i=0;i<s.ParcelCount;i++)
            {
                f.MoveTo(s.InspectParcel(i));
                Check(s.ActiveParcel==i,"Inspection "+i);
                if(i==5) Photo("House57");
                yield return null;
            }
            w.OpenKirova59(f);
            Check(s.ActiveParcel<0 && hist.gameObject.activeInHierarchy && !later.activeInHierarchy && SamePose(),"Parcel reset");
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
            Check(f.teleportPoints.Count(p=>p.Name.StartsWith("Kirova east · Pushkina "))==2 &&
                  f.teleportPoints.Count(p=>p.Name.StartsWith("Kirova east · Zavodskaya "))==1,"Q03 menu");
            Debug.Log("[Desktop] 24 cells, 6 property inspections, both dates, 6 solar samples and Q03 labels passed");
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
            w.SetStudy(true,0);
            Shot("RearSchool",new Vector3(-1210,43,-375),new Vector3(-1217,42,-354),38);
            Shot("SchoolCars",new Vector3(-1209,51,-283),new Vector3(-1223,36,-309),42);
            Shot("Gate",new Vector3(-1228.13f,38.49f,-329.11f),new Vector3(-1227.30f,37.97f,-331.01f),36);
            View("Narodnaya · Downhill");
            var start = c.transform.position;
            Check(f.FollowingGround && f.PlaceOnGround(start+c.transform.forward*50) &&
                  Math.Abs(c.transform.position.y-start.y)>.1f,"Ground following");
            View("Survey · Full district");
            Photo("District");
            w.OpenKirova59(f);
            Check(SamePose(),"Final pose");
            yield return null;
        }
    }
}

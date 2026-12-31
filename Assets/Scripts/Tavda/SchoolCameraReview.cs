using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace Tavda3D
{
    // Explicit native Player QA only. All frames come from Unity's backbuffer.
    internal static class SchoolCameraReview
    {
        [Serializable] public class Pose {
            public string key,home,era,light;
            public int Study => era=="gate" || (string.IsNullOrEmpty(era) &&
                key.StartsWith("u46-",StringComparison.Ordinal)) ? 2 : 0;
            public void ApplyLight(TavdaDaylight sun)
            {
                if (light=="summer") sun.Set(3,1078);
                else if (light=="winter") sun.Set(2,805);
                else if (string.IsNullOrEmpty(light) || light=="original" || light=="restore") sun?.Restore();
                else throw new InvalidDataException("Unsupported light "+light);
            }
            public int floor;
            public bool historical;
            public Vector3 p,t;
            public float fov;
        }
        [Serializable] public class Route { public string home; public Vector3[] goals; }
        [Serializable] public class Roll { public Pose[] views; public Route[] routes; }
        internal static bool Clean { get; private set; }
        static string dir;
        static string error;
        static int walks,steps;
        static float distance;
        static bool Flag(string s)=>Array.IndexOf(Environment.GetCommandLineArgs(),s)>=0;
        static void Check(bool ok,string msg){if(!ok)throw new InvalidDataException(msg);}
        static void Fault(string message,string trace,LogType t)
        {
            if(t==LogType.Exception||t==LogType.Assert||t==LogType.Error)
                error=error??(message+"\n"+trace);
        }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if(Application.isEditor||!SchoolLook.Active||Flag("-verifyTraction")||Flag("-driveTavda")||Flag("-tavdaDrive")||
                Flag("-checkEast")||Flag("-checkKirova")||Flag("-verifyTavda")||Flag("-perfTavda"))return;
            var world=UnityEngine.Object.FindFirstObjectByType<TavdaWorldBootstrap>();
            if(!world)return;
            bool qa=Flag("-school40Visit")||Flag("-school40Walk")||Flag("-school40Capture")||Flag("-school40Smoke")||Flag("-school40Routes");
            if(qa){
                Application.runInBackground=true;
                Application.targetFrameRate=48;
                dir=Path.GetDirectoryName(Application.consoleLogPath);
                Application.logMessageReceived+=Fault;
                world.StartCoroutine(Supervise(world));
            }
            else world.StartCoroutine(Entry(world));
        }
        static IEnumerator Entry(TavdaWorldBootstrap world)
        {
            yield return null;
            yield return null;
            var data=JsonUtility.FromJson<Roll>(File.ReadAllText(Path.Combine(Application.streamingAssetsPath,"school40","views.json")));
            SchoolVisit.Attach(world,data).Show(0);
        }
        static IEnumerator Supervise(TavdaWorldBootstrap world)
        {
            var turn=Exercise(world);
            while(error==null){
                try {if(!turn.MoveNext())break;}
                catch(Exception ex){error=ex.ToString();break;}
                yield return turn.Current;
            }
            Application.logMessageReceived-=Fault;
            Clean=false;
            string result=error??"PASS";
            File.WriteAllText(Path.Combine(dir,error==null?"passed.txt":"failed.txt"),result);
            Debug.Log("[School40] "+result);
            Application.Quit(error==null?0:4);
        }
        static void Enter(TavdaInteriors rooms,string key)
        {
            rooms.ReturnToCity();
            Check(rooms.Views.Count==105,"Lost original catalogue");
            rooms.ToggleCatalogue();
            Check(rooms.Views.Count==41,"Preview catalogue missing");
            int id=Array.FindIndex(rooms.Views.ToArray(),v=>v.id=="fiction-"+key);
            Check(id>=0 && !rooms.Views[id].pin,"Unknown preview");
            rooms.Visit(id);
            Check(rooms.RoomCamera && rooms.Walker && rooms.Current==id,"Failed to enter "+key);
        }
        static void Segment(TavdaInteriors rooms,Vector3 goal,BoxCollider plane)
        {
            var b=rooms.Walker;var a=b.transform.localPosition;
            int count=Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(a,goal)/.075f));
            for(int k=1;k<=count;k++){
                var target=Vector3.Lerp(a,goal,k/(float)count);
                var prev=b.transform.localPosition;
                rooms.Walk(target-prev);
                distance+=Vector3.Distance(prev,b.transform.localPosition);
                if(Vector3.Distance(b.transform.localPosition,target)>.005f)throw new InvalidOperationException("Path blocked at "+target.ToString("F3"));
                if(!plane.Raycast(new Ray(b.transform.position+Vector3.up*.20f,Vector3.down),out var h,.23f)||Mathf.Abs(h.distance-.2f)>.002f)
                    throw new InvalidOperationException("No support "+target);
                steps++;
            }
        }
        [Serializable] public class SurveyPoint {
            public string key,extraCollider;
            public float[] xz;
            public float groundY,supportY,liftM,toleranceM;
            public bool extraHit;
        }
        [Serializable] public class Survey { public SurveyPoint[] probes; }
        static void ProbeGround(TavdaWorldBootstrap w,TavdaFreeCameraController f)
        {
            var items=JsonUtility.FromJson<Survey>(File.ReadAllText(Path.Combine(Application.streamingAssetsPath,"school40","ground.json"))).probes;
            Check(items.Length==12 && f.Ground && f.Ground.gameObject.activeInHierarchy,"District walk mesh unavailable");
            Physics.SyncTransforms();
            foreach(var u in items){
                var start=new Vector3(u.xz[0],120f,u.xz[1]);
                Check(f.Ground.Raycast(new Ray(start,Vector3.down),out var hit,150f)&&hit.normal.y>=.707106f,"No walk surface "+u.key);
                float y=hit.point.y;
                Check(Mathf.Abs(y-u.groundY)<=u.toleranceM,"Ground "+u.key+" got "+y.ToString("F5"));
                float h=y;
                if(!string.IsNullOrEmpty(u.extraCollider)){
                    var obj=w.ActiveGroup.Find(u.extraCollider);
                    var surface=obj?obj.GetComponent<MeshCollider>():null;
                    Check(surface&&surface.enabled&&surface.gameObject.activeInHierarchy,"No collider "+u.extraCollider);
                    var ray=new Ray(new Vector3(start.x,y+.25f,start.z),Vector3.down);
                    bool extra=surface.Raycast(ray,out var piece,.25f);
                    Check(extra==u.extraHit,"Unexpected contact at "+u.key);
                    if(extra){
                        Check(piece.normal.y>.87f,"Bad support normal "+u.key);
                        h=Mathf.Max(h,piece.point.y);
                    }
                    if(surface==w.Studies.ParkKerb)Check(Mathf.Abs(w.Studies.SupportedHeight(start,y)-h)<u.toleranceM,"Support mismatch "+u.key);
                }
                Check(Mathf.Abs(h-u.supportY)<=u.toleranceM && Mathf.Abs(h-y-u.liftM)<=u.toleranceM,"Contact height "+u.key);
                Debug.Log($"[School40] Survey {u.key} {y:F5} m, support {h:F5} m, lift {h-y:F5} m");
            }
            w.SetStudy(false,0);
            Check(!w.Studies.ParkKerb.gameObject.activeInHierarchy,"Park still visible in off state");
            w.SetStudy(true,0);
            Physics.SyncTransforms();
            Check(w.Studies.ParkKerb.gameObject.activeInHierarchy,"Unable to restore park");
        }
        static IEnumerator Exercise(TavdaWorldBootstrap world)
        {
            yield return null;yield return null;
            Check(world.ActiveTile && world.ActiveTile.Find("q01_vegetation/School grove"),"Grove was not created");
            var f=Camera.main.GetComponent<TavdaFreeCameraController>();
            var city=Camera.main;
            var rooms=world.GetComponent<TavdaInteriors>();
            Check(rooms && rooms.Views.Count==105,"Missing originals");
            var data=JsonUtility.FromJson<Roll>(File.ReadAllText(Path.Combine(Application.streamingAssetsPath,"school40","views.json")));
            world.SetStudy(true,0);
            Check(world.Studies!=null && world.Studies.Enabled && world.Studies.ParkKerb && world.Studies.ParkKerb.gameObject.activeInHierarchy,"Missing detailed park");
            if(Flag("-school40Routes")){
                ProbeGround(world,f);
                TavdaWalk.ReviewParkKerb(f);
                Debug.Log("[School40] Park kerb walk passed");
                foreach(var row in data.routes){
                    Enter(rooms,row.home);
                    var b=rooms.Walker;Physics.SyncTransforms();
                    var plane=b.transform.parent.Find("floor").GetComponent<BoxCollider>();
                    var start=b.transform.localPosition;
                    foreach(var end in row.goals){
                        var turn=new Vector3(end.x,0,start.z);
                        Segment(rooms,turn,plane);Segment(rooms,end,plane);Segment(rooms,turn,plane);Segment(rooms,start,plane);
                        walks++;
                    }
                    rooms.ReturnToCity();
                    Check(rooms.Views.Count==105 && city.enabled,"Failed restore "+row.home);
                    yield return null;
                }
                Debug.Log($"[School40] {walks} routes, {steps} increments, {distance:F2} m");
                Check(walks==225,"Wrong route count");
                yield break;
            }
            double deadline=Time.realtimeSinceStartupAsDouble+20;
            while(!UnityEngine.Rendering.SplashScreen.isFinished&&Time.realtimeSinceStartupAsDouble<deadline)yield return null;
            if (Flag("-r28"))
            {
                var poses = data.views.Where(p => string.IsNullOrEmpty(p.home)).Select(p =>
                    new TavdaTeleportPoint { Name=p.key, Position=p.p, LookTarget=p.t,
                        StudyFloor=p.floor, VerticalFieldOfView=p.fov }).ToArray();
                var probe = R28Probe.Run(world,poses);
                while (probe.MoveNext()) yield return probe.Current;
                yield break;
            }
            if(Flag("-school40Visit")){
                var tour=SchoolVisit.Attach(world,data);
                var targets=Enumerable.Range(0,SchoolVisit.Stops.Length).Concat(new[]{0}).ToArray();
                var school=world.ActiveTile;
                Check(school.GetComponentInChildren<SchoolFringe>(true),"Missing grass at white rail");
                var trims=UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include,FindObjectsSortMode.None)
                    .Where(m=>m.name=="School car trim").ToArray();
                var carShader=Resources.Load<Shader>("SchoolAutoFinish");
                Check(trims.Length==6 && carShader,"Expected six trim meshes");
                foreach(var mesh in trims){
                    var body=mesh.transform.parent.GetComponent<MeshRenderer>();
                    Check(!mesh.GetComponent<Collider>() && body && body.sharedMaterials.Take(2).All(m=>m.shader==carShader),"Missing car finish");
                    var lod=mesh.GetComponentInParent<LODGroup>(true);
                    Check(lod && lod.GetLODs()[0].renderers.Contains(mesh),"Detached trim");
                }
                void Parking(bool on){
                    var props=school.Find("q01_optional");
                    var clear=props.Find("parking-clear");
                    bool clean=on || (world.Studies.Enabled && world.Studies.Current==2);
                    Check(props.GetComponent<MeshRenderer>().enabled!=clean &&
                        props.GetComponent<MeshCollider>().enabled!=clean &&
                        props.Find("School car fittings").gameObject.activeInHierarchy!=clean &&
                        clear.gameObject.activeInHierarchy==clean &&
                        clear.GetComponent<MeshCollider>().enabled, "Parking reset changed legacy solids");

                    Check(trims.All(m=>m.gameObject.activeInHierarchy==on) &&
                        Mathf.Abs(Shader.GetGlobalFloat("_SchoolCourt")-(on?1f:0f))<.01f,"Car shade/visibility mismatch");
                }
                Parking(true);
                var stem=school.GetComponentInChildren<SchoolPollard>(true);
                Check(stem && !stem.gameObject.activeInHierarchy && !stem.GetComponent<Collider>(),"July tree leaked or missing");
                Check(school.GetComponentInChildren<SchoolRail>(true) && school.GetComponentInChildren<SchoolLatch>(true),"Missing gate hardware");
                Check(school.GetComponentInChildren<SchoolPatina>(true) && school.GetComponentInChildren<SchoolUtility>(true),"Missing supports or plaster");
                Check(school.GetComponentInChildren<SchoolTufts>(true) && world.GetComponentsInChildren<SchoolVerge>(true).Length==2,"Missing grass");
                world.SetStudy(true,2);
                Check(stem.gameObject.activeInHierarchy && stem.GetComponent<MeshRenderer>().sharedMaterial,"Unlit July variant");
                Parking(false);
                var angular=stem.transform.parent.GetComponent<MeshRenderer>();
                var refined=school.Find("q01_vegetation/School grove");
                Check(angular && angular.forceRenderingOff && refined.gameObject.activeInHierarchy,"No July crown switch");
                Check(angular.GetComponent<MeshCollider>().enabled,"Original July collider disabled");
                world.showVegetation=false;
                yield return null;yield return null;
                Check(!stem.gameObject.activeInHierarchy,"Stem remained after hiding vegetation");
                world.showVegetation=true;
                yield return null;yield return null;
                Check(stem.gameObject.activeInHierarchy,"Cannot restore July vegetation");
                world.SetStudy(false,2);
                Check(!stem.gameObject.activeInHierarchy,"A dated tree leaked to base");
                Parking(false);
                world.SetStudy(true,5);
                Parking(true);
                Debug.Log("[School40] Six V01 cars, trim, glass and date-specific contact passed");
                world.SetStudy(true,0);
                Check(!stem.gameObject.activeInHierarchy && !angular.forceRenderingOff && refined.gameObject.activeInHierarchy,"A dated tree leaked to main study");
                Debug.Log("[School40] July 293 anchor mask and original collider restored to 380 anchors");
                Debug.Log("[School40] Six details, two verges and July-only gate visibility passed");
                foreach(int index in targets){
                    tour.Show(index);
                    yield return null;yield return null;
                    yield return new WaitForEndOfFrame();
                    Check(city.enabled && city.transform.position==data.views.First(v=>v.key==SchoolVisit.Stops[index].Split('|')[0]).p,"Tour pose mismatch");
                    var snap=ScreenCapture.CaptureScreenshotAsTexture();
                    try{File.WriteAllBytes(Path.Combine(dir,$"tour-{index:00}.png"),snap.EncodeToPNG());}
                    finally{UnityEngine.Object.Destroy(snap);}
                }
                Debug.Log($"[School40] All {SchoolVisit.Stops.Length} stops and return passed");
                var eyeBefore=city.transform.position;
                var poseBefore=city.transform.rotation;
                var fovBefore=city.fieldOfView;
                world.SetStudy(true,1);
                tour.Room();yield return null;yield return new WaitForEndOfFrame();
                Check(rooms.Current>=0 && rooms.Views.Count==41 && rooms.Views[rooms.Current].id=="fiction-H08","F4 room open");
                var roomshot=ScreenCapture.CaptureScreenshotAsTexture();
                try{File.WriteAllBytes(Path.Combine(dir,"tour-house.png"),roomshot.EncodeToPNG());}
                finally{UnityEngine.Object.Destroy(roomshot);}
                rooms.ReturnToCity();yield return null;
                Check(city.enabled && f.enabled && world.enabled && rooms.Current==-1 && !rooms.MenuOpen &&
                    rooms.Views.Count==105 && !rooms.RoomCamera && !rooms.Walker,"Cannot return from guided room");
                Check(city.transform.position==eyeBefore && Quaternion.Angle(city.transform.rotation,poseBefore)<.05f &&
                    Mathf.Approximately(city.fieldOfView,fovBefore) && world.Studies.Current==1 &&
                    world.Studies.Enabled,"Visit changed city pose or study");
                world.SetStudy(true,0);
                if(Flag("-school40Reload")){
                    // Exercise the same rebuild paths as the M toggle, including stale groups.
                    world.loadDistrict=false;
                    world.Rebuild();
                    yield return null;yield return null;
                    Check(world.ActiveGroup.childCount==1 && world.ActiveTile.childCount==12,
                        "Unexpected school-only hierarchy");
                    Check(!GameObject.Find("School40 illustrative exteriors"),"Leaked city in school-only mode");
                    world.loadDistrict=true;
                    world.Rebuild();
                    tour.ResumeTour();
                    yield return null;yield return null;
                    var restored=GameObject.Find("School40 illustrative exteriors");
                    Check(world.ActiveGroup.childCount==25 && world.ActiveTile.childCount==12,
                        "Unexpected district hierarchy after reload");
                    Check(restored && restored.transform.parent &&
                        restored.transform.parent==world.ActiveGroup.Find("Q05") &&
                        restored.transform.childCount==72,"Incomplete district rebuild");
                    Check(city.enabled && f.enabled && world.Studies.Current==0 && world.Studies.Enabled,"Study restoration");
                    Check(city.transform.position==data.views.First(v=>v.key=="18-walk").p,"Tour did not return to school");
                    var again=world.ActiveTile.GetComponentInChildren<SchoolPollard>(true);
                    Check(again && !again.gameObject.activeInHierarchy,"Gate variant after M");
                    Debug.Log("[School40] Reload school-only and restored district 72/72");
                }
                yield break;
            }
            if(Flag("-school40Walk")){
                Clean=true;
                city.fieldOfView=54f;
                foreach(var key in TavdaWalk.Corridor(f,dir)){
                    yield return null;yield return null;
                    yield return new WaitForEndOfFrame();
                    var snap=ScreenCapture.CaptureScreenshotAsTexture();
                    try{
                        Check(snap&&snap.width>=1024,"Bad foot screenshot");
                        File.WriteAllBytes(Path.Combine(dir,key+".png"),snap.EncodeToPNG());
                        string entry=key+" position="+city.transform.position.ToString("F4")+" rotation="+city.transform.eulerAngles.ToString("F3")+" fov="+city.fieldOfView;
                        File.AppendAllText(Path.Combine(dir,"frames.txt"),entry+Environment.NewLine);
                    }finally{UnityEngine.Object.Destroy(snap);}
                }
                yield break;
            }
            var args=Environment.GetCommandLineArgs();int filter=Array.IndexOf(args,"-shots40");
            var wanted=filter<0?null:new HashSet<string>(args[filter+1].Split(','));
            int frames=0;
            foreach(var item in data.views){
                if(wanted!=null&&!wanted.Contains(item.key))continue;
                int study=item.Study;
                item.ApplyLight(world.Daylight);
                if(world.Studies.Enabled==item.historical || world.Studies.Current!=study)world.SetStudy(!item.historical,study);
                if(study==2)Check(world.ActiveTile.GetComponentInChildren<SchoolPollard>(),"Missing pollard in July");
                Clean=item.key!="01-gate-ui";
                if(rooms.Current>=0)rooms.ReturnToCity();
                Camera cam;
                if(string.IsNullOrEmpty(item.home)){
                    f.enabled=true;
                    f.MoveTo(new TavdaTeleportPoint{Name=item.key,Position=item.p,LookTarget=item.t,StudyFloor=item.floor,VerticalFieldOfView=item.fov});
                    cam=city;
                }else{
                    Enter(rooms,item.home);
                    var body=rooms.Walker;
                    var start=body.transform.localPosition;
                    var section=body.transform.parent.Find("floor").GetComponent<BoxCollider>();
                    Physics.SyncTransforms();
                    Segment(rooms,new Vector3(item.p.x,0,start.z),section);
                    Segment(rooms,new Vector3(item.p.x,0,item.p.z),section);
                    cam=rooms.RoomCamera;
                    cam.fieldOfView=item.fov;
                    cam.transform.localRotation=Quaternion.LookRotation(item.t-item.p);
                }
                yield return null;yield return null;yield return new WaitForEndOfFrame();
                Check(cam.isActiveAndEnabled,"Inactive camera");
                Check(world.Studies.Enabled!=item.historical && world.Studies.Current==study,"Wrong date "+item.key);
                Check((world.Daylight?.Active ?? false)==(item.light=="summer" || item.light=="winter"),"Wrong lighting "+item.key);
                var raw=ScreenCapture.CaptureScreenshotAsTexture();
                Check(raw && raw.width>=1024 && raw.height>=576,"Invalid player framebuffer");
                try{
                    File.WriteAllBytes(Path.Combine(dir,item.key+".png"),raw.EncodeToPNG());
                    var cp=cam.transform.position;
                    string info=string.Format(CultureInfo.InvariantCulture,"{0} {1}x{2} position={3} rotation={4} fov={5}",item.key,raw.width,raw.height,cp.ToString("F4"),cam.transform.eulerAngles.ToString("F3"),cam.fieldOfView);
                    File.AppendAllText(Path.Combine(dir,"frames.txt"),info+Environment.NewLine);
                    string record = string.Format(CultureInfo.InvariantCulture,
                        "{0},{1},{2},{3},{4},{5},{6},{7},{8},{9},{10:F3},{11:F3},{12},{13}",
                        item.key,raw.width,raw.height,cp.x,cp.y,cp.z,cam.fieldOfView,
                        world.Studies.Enabled ? study : -1, world.showIllustrativeDetails,world.showVegetation,
                        world.Daylight.Active ? world.Daylight.Position.AzimuthDegrees : -1.0,
                        world.Daylight.Active ? world.Daylight.Position.ElevationDegrees : -1.0,
                        item.light ?? "original",Shader.GetGlobalFloat("_SchoolCourt"));
                    File.AppendAllText(Path.Combine(dir,"conditions.csv"),record+Environment.NewLine);
                    Debug.Log("[School40] "+info);
                }
                finally{UnityEngine.Object.Destroy(raw);}
                frames++;
                if(Flag("-school40Smoke")&&frames>=4)break;
                yield return null;
            }
            if(rooms.Current>=0)rooms.ReturnToCity();
            world.SetStudy(true,0);
            world.Daylight?.Restore();
            Check(frames>0 && (wanted==null||frames==wanted.Count),"Missing screenshots");
            Check(rooms.Views.Count==105 && city.enabled,"Failed restoration");
        }
    }
}

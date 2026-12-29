// Compile with the actual TavdaWalk.cs outside Assets. Deterministic contract tests only.
// No Unity process or PhysX simulation. The separate managed build checks Unity API usage.
using System;
using UnityEngine;
using Tavda3D;
using static UnityEngine.KeyCode;

namespace UnityEngine
{
    public class Object
    {
        public static implicit operator bool(Object value) => value != null;
        public static void Destroy(GameObject root)
        {
            if (root.controller.enabled) throw new Exception("Destroy before disable");
            root.activeInHierarchy = false;
        }
    }
    public class Transform
    {
        public Vector3 position;
        public Vector3 InverseTransformPoint(Vector3 p) => p-position;
    }
    public class GameObject : Object
    {
        public bool activeInHierarchy = true;
        public Transform transform = new Transform();
        public CharacterController controller;
        public MeshCollider solid;
        public T GetComponentInChildren<T>() where T: class => solid as T;
        public GameObject(string name) {}
        public T AddComponent<T>() where T : CharacterController, new()
        {
            var c = new T {gameObject=this};
            controller = CharacterController.last = c;
            return c;
        }
    }
    public struct Vector3
    {
        public float x, y, z;
        public Vector3(float x,float y,float z) { this.x=x; this.y=y; this.z=z; }
        public static Vector3 up => new Vector3(0,1,0);
        public static Vector3 down => new Vector3(0,-1,0);
        public static Vector3 zero => default;
        public float sqrMagnitude => x*x+y*y+z*z;
        public Vector3 normalized => sqrMagnitude==0 ? zero : this*(1/MathF.Sqrt(sqrMagnitude));
        public static Vector3 operator +(Vector3 a,Vector3 b) => new Vector3(a.x+b.x,a.y+b.y,a.z+b.z);
        public static Vector3 operator -(Vector3 a,Vector3 b) => a+b*(-1);
        public static Vector3 operator *(Vector3 a,float t) => new Vector3(a.x*t,a.y*t,a.z*t);
        public static Vector3 ProjectOnPlane(Vector3 a, Vector3 up) => new Vector3(a.x,0,a.z);
    }
    public struct Quaternion
    {
        float yaw;
        public static Quaternion Euler(float x,float y,float z) => new Quaternion {yaw=y*MathF.PI/180};
        public static Vector3 operator *(Quaternion q,Vector3 v) =>
            new Vector3(v.x*MathF.Cos(q.yaw)+v.z*MathF.Sin(q.yaw),v.y,v.z*MathF.Cos(q.yaw)-v.x*MathF.Sin(q.yaw));
    }
    public static class Mathf
    {
        public static float Abs(float n) => MathF.Abs(n);
        public static float Min(float a,float b) => MathF.Min(a,b);
        public static float Max(float a,float b) => MathF.Max(a,b);
        public static int CeilToInt(float n) => (int)MathF.Ceiling(n);
    }
    public enum KeyCode { W,A,S,D,E,Q,P,G,I,F,F6,Tab,K,M,J,U,T,Y,B,V,LeftControl,LeftShift }
    public static class Input
    {
        public static KeyCode[] keys = Array.Empty<KeyCode>();
        public static bool mouse;
        public static bool GetMouseButton(int n) => n==1 && mouse;
        public static bool GetKey(KeyCode k) => Array.IndexOf(keys,k)>=0;
        public static bool GetKeyDown(KeyCode k) => GetKey(k);
    }
    public static class Application { public static bool isFocused = true; }
    public static class Time { public static float deltaTime=.05f, unscaledTime=1; }
    public static class Screen { public static float height=900, width=1600; }
    public struct Rect { public Rect(float x,float y,float w,float h) {} }
    public static class GUI { public static void Box(Rect rect,string label) {} }
    public enum QueryTriggerInteraction { Ignore }
    public struct Ray { public Vector3 origin; public Ray(Vector3 origin,Vector3 dir) { this.origin=origin; } }
    public struct RaycastHit { public Vector3 normal,point; }
    public class MeshCollider : Object
    {
        public GameObject gameObject = new GameObject("floor");
        public Transform transform => gameObject.transform;
        public bool enabled=true;
        public float slopeY=1, surface;
        public bool Raycast(Ray ray,out RaycastHit hit,float limit)
        {
            Vector3 p=ray.origin;
            hit=new RaycastHit {point=new Vector3(p.x,surface,p.z),normal=Vector3.up*slopeY};
            return MathF.Abs(p.x)<=10 && MathF.Abs(p.z)<=10 && p.y>=surface && p.y-surface<=limit;
        }
    }
    public static class Physics
    {
        public static Vector3 gravity=Vector3.down*9.81f;
        public const int AllLayers=-1;
        public static bool roof,solid;
        public static bool Raycast(Vector3 p,Vector3 d,float length,int mask,QueryTriggerInteraction q)
            => roof && p.y>=5 && p.y-length<5 && mask==AllLayers;
        public static bool CheckCapsule(Vector3 bottom,Vector3 top,float radius,int mask,QueryTriggerInteraction q)
            => solid && bottom.y-radius<=.02f && top.y+radius>=1.8f && mask==AllLayers;
        public static void SyncTransforms() {}
    }
    public class CharacterController : Object
    {
        public static CharacterController last;
        public GameObject gameObject;
        public Transform transform => gameObject.transform;
        public bool enabled=true,isGrounded;
        public float height,radius,skinWidth,stepOffset,slopeLimit,minMoveDistance;
        public Vector3 center;
        public static bool miss,wall,slide;
        public static float resolvedY, contactY;
        public void Move(Vector3 delta)
        {
            if (!enabled) throw new Exception("Disabled controller moved");
            var p=transform.position+delta;
            if (wall) p.z=transform.position.z;
            if (slide) p.x=9.9f;
            if (resolvedY!=0) p.y=resolvedY;
            isGrounded=!miss && p.y<=contactY;
            if (isGrounded) p.y=contactY;
            transform.position=p;
        }
    }
}
namespace Tavda3D
{
    public class TavdaInteriors : UnityEngine.Object
    {
        bool menu;
        internal bool MenuOpen => menu;
        public void Menu(bool open) => menu=open;
    }
    public class TavdaStudies
    {
        public int ActiveParcel=-1,Current;
        public bool Enabled,AtLenina48;
        public GameObject SelectedLot;
        public float kerb;
        public float SupportedHeight(Vector3 at,float floor) => floor+kerb;
    }
    public class TavdaWorldBootstrap : UnityEngine.Object
    {
        public bool isActiveAndEnabled=true,Detailed,EastDetailed,NeighborhoodDetail,showIllustrativeDetails,showVegetation;
        public TavdaStudies Studies=new TavdaStudies();
        public TavdaInteriors rooms=new TavdaInteriors();
        public T GetComponent<T>() where T:class => rooms as T;
    }
    public class TavdaFreeCameraController
    {
        public const float EyeHeight=1.72f;
        public TavdaWorldBootstrap Source=new TavdaWorldBootstrap();
        public MeshCollider Ground=new MeshCollider();
        public Transform transform=new Transform();
        public bool FollowingGround;
        public int placements;
        public void PlaceOnGround(Vector3 point) { placements++; FollowingGround=true; }
    }
}

static class WalkProbe
{
    static TavdaWalk walk;
    static TavdaFreeCameraController cam;
    static int checks;
    static bool menu;
    static int section;
    static float yaw;
    static Vector3 Eye => cam.transform.position;
    static void Check(bool ok,string name)
    {
        if (!ok) throw new Exception(name);
        checks++;
    }
    static void Reset(float x=0)
    {
        walk?.Stop();
        walk=new TavdaWalk();
        cam=new TavdaFreeCameraController();
        cam.transform.position=new Vector3(x,17,0);
        Input.mouse=menu=false;
        section=0;
        yaw=0;
        Time.deltaTime=.05f;
    }
    static bool Frame(params KeyCode[] keys)
    {
        Input.keys=keys;
        bool blocked=walk.ConsumeInput(cam,menu,section);
        if (!blocked && walk.Active) walk.Step(cam.transform,yaw);
        return blocked;
    }
    static void Start()
    {
        Reset();
        Check(Frame(P) && walk.Active && Eye.y==1.72f,"start at ground eye");
    }
    static void Refused(string why)
    {
        var before=Eye;
        Check(Frame(P) && !walk.Active && (Eye-before).sqrMagnitude==0,why);
    }
    static void CheckShop()
    {
        bool Accepted(bool active=true, bool visible=true, float normal=1, float x=-1.65f,
                      float z=8.05f, float surface=1.94f, float foot=1.97f)
        {
            Reset();
            var solid=new MeshCollider {surface=surface, slopeY=normal, enabled=visible};
            solid.transform.position=Quaternion.Euler(0,-16.9982f,0)*new Vector3(-x,0,-z);
            cam.Source.Studies.AtLenina48=active;
            cam.Source.Studies.SelectedLot=new GameObject("lot") {solid=solid};
            Check(Frame(P) && walk.Active,"start on street");
            CharacterController.resolvedY=foot;
            try { Frame(W); return Eye.y>2.27f; }
            finally { CharacterController.resolvedY=0; }
        }
        Check(Accepted(),"landing support");
        Check(Accepted(z:4.9f,surface:1.2888f,foot:1.32f),"fourth tread");
        Check(!Accepted(active:false),"other parcel");
        Check(!Accepted(visible:false),"hidden collider");
        Check(!Accepted(normal:.7f),"riser");
        Check(!Accepted(x:1) && !Accepted(z:11),"outside staircase");
        Check(!Accepted(surface:4.426f,foot:4.46f),"canopy");
        Check(!Accepted(foot:2.51f) && !Accepted(foot:1.79f),"unsupported height");
        cam.Source.Studies.ActiveParcel++;
        Check(Frame(W) && !walk.Active,"parcel change ends walk");
    }
    static void Main()
    {
        Reset();
        Check(!Frame(W) && !walk.Active && CharacterController.last==null,"default pass through");
        Check(!Frame(G),"legacy G");
        section=1; Refused("section");
        Reset(); cam.Source=null; Refused("missing world"); Check(!Frame(W),"no persistent lock");
        Reset(10.1f); Refused("void");
        Reset(9.8f); Refused("partial footprint");
        Reset(); cam.Ground.enabled=false; Refused("disabled floor");
        Reset(); cam.Ground.slopeY=.5f; Refused("steep");
        Reset(); Physics.roof=true; Refused("enclosed"); Physics.roof=false;
        Reset(); Physics.solid=true; Refused("solid"); Physics.solid=false;
        Reset(); CharacterController.miss=true; Refused("unsettled"); CharacterController.miss=false;
        Check(!CharacterController.last.enabled,"no leak on failure");
        Reset(); cam.Source.Studies.kerb=.14f;
        Refused("kerb support without physical contact");
        Reset(); cam.Source.Studies.kerb=CharacterController.contactY=.14f;
        Check(Frame(P) && walk.Active && MathF.Abs(Eye.y-1.86f)<1e-5f,"spawn on kerb");
        CharacterController.contactY=0;
        Start();
        var cc=CharacterController.last;
        Check(cc.height==1.8f && cc.radius==.32f && cc.center.y==.9f && cc.skinWidth==.03f &&
              cc.stepOffset==.25f && cc.slopeLimit==45 && cc.minMoveDistance==0,"probe dimensions");
        Frame(D); Check(Eye.x<0,"reflected D");
        Frame(A); Check(MathF.Abs(Eye.x)<1e-5f,"reflected A");
        Frame(W,D,E); Check(MathF.Abs(Eye.x+Eye.z)<1e-5f && Eye.y==1.72f &&
            MathF.Abs(Eye.z*MathF.Sqrt(2)-.0825f)<1e-5f,"diagonal speed, no ascent");
        yaw=90; float start=Eye.x; Time.deltaTime=1;
        Frame(W,LeftShift); Check(MathF.Abs(Eye.x-start-.165f)<1e-5f,"yaw, sprint, hitch cap");
        Check(Frame(P,W) && !walk.Active && !cc.enabled && !cc.gameObject.activeInHierarchy &&
            !cam.FollowingGround && Frame(W) && !Frame(),"return to flight, release");
        Start(); cam.FollowingGround=true;
        Check(Frame(P) && !walk.Active && cam.placements==1,"ground resample");
        Start(); Check(Frame(G) && !walk.Active && cam.FollowingGround,"G from walk");
        Start(); CharacterController.wall=true; Frame(W);
        Check(Eye.z==0,"use resolved position"); CharacterController.wall=false;
        CharacterController.slide=true; Frame(W);
        Check(Eye.x==0 && Eye.z==0,"rollback post-slide"); CharacterController.slide=false;
        CharacterController.last.transform.position=Vector3.up*.4f;
        CharacterController.last.isGrounded=false;
        Frame(); float first=Eye.y; Frame();
        Check(first<2.12f && first-Eye.y>2.12f-first,"gravity accelerates at rest");
        Start(); menu=true; Frame(Tab,W); Frame(W); menu=false; Frame(Tab,W);
        Input.mouse=true; Check(Frame() && Eye.z==0,"RMB release after Tab");
        Input.mouse=false; Frame(); Frame(W); Check(Eye.z>0,"fresh input");
        Start(); cam.Source.rooms.Menu(true); Frame(W); cam.Source.rooms.Menu(false);
        Check(Frame(W) && Eye.z==0,"clicked interiors menu");
        Frame(); Check(Frame(F6,W) && Frame(W) && Eye.z==0,"F6");
        Start(); walk.Stop();
        Check(Frame(Q) && Frame(E) && Frame(W) && !Frame(),"held keys across teleport or disable");
        Start(); cam.Source.Studies.ActiveParcel=4;
        Check(Frame(W) && !walk.Active && Frame(W),"parcel invalidation");
        Start(); cam.Source.Detailed=false; cam.Source.EastDetailed=true;
        Check(Frame(W) && !walk.Active,"programmatic layer change");
        Start(); cam.Source.Studies.Current++;
        Check(Frame(W) && !walk.Active,"programmatic study change");
        Start(); cam.Ground=new MeshCollider();
        Check(Frame(W) && !walk.Active,"ground replacement");
        Start(); Application.isFocused=false;
        Check(Frame(W) && Frame() && !walk.Active,"background");
        Application.isFocused=true; Check(Frame(W) && !Frame(),"refocus");
        Start(); Frame(F);
        Check(walk.Active && Frame(W) && !Frame(),"F with no nearby study pauses but keeps walk");
        Frame(F); walk.Stop();
        Check(Frame(W) && !Frame(),"F visit then exit with a key held inside");
        foreach (var key in new[]{K,M,J,U,T,Y,B,V,I})
        {
            Start();
            Check(Frame(key,W) && !walk.Active && Eye.z==0 && Frame(W) && !Frame(),"swap "+key);
        }
        CheckShop();
        Console.WriteLine("PASS "+checks+" offline assertions with test doubles");
    }
}

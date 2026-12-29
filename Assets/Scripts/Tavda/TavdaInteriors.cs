using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Tavda3D
{
    // Unregistered views are kept far below the district. Never cut holes in a surveyed exterior.
    public sealed class TavdaInteriors : MonoBehaviour
    {
        [Serializable] public class Part
        {
            public string label, color, shape, finish;
            public Vector3 center, size;
            public float yaw, proxy;
            public bool solid;
        }
        [Serializable] public class View
        {
            public string id, venue, address, room;
            public string cell;
            public bool pin;
            public float east, south;
            public float left, right, near, far;
            public Vector3 eye;
            public float yaw, pitch, fov;
            public Part[] parts;
        }
        [Serializable] class Catalogue { public View[] views; }
        public IReadOnlyList<View> Views => views;
        public int Current { get; private set; } = -1;
        public CharacterController Walker { get; private set; }
        public Camera RoomCamera { get; private set; }
        View[] views = Array.Empty<View>();
        GameObject room;
        Camera city;
        TavdaFreeCameraController flight;
        TavdaWorldBootstrap district;
        bool menu, wasMoving, wasUpdating;
        internal bool MenuOpen => menu;
        Vector2 scroll, mouse;
        float yaw, pitch;
        float edgeUntil;
        readonly Dictionary<string, Material> finishes = new Dictionary<string, Material>();
        static readonly Vector3 Origin = new Vector3(0, -400, 0);

        // District 20 uses half-open cell bounds. Q13 remains outside the walk mesh.
        static bool InsideDistrict(float x, float z) =>
            x >= -1969 && x < -169 && z >= -1106 && (z < 94 || (x >= -469 && z < 394));

        // Offer the local study near a registered address. A centroid is never a door position.
        public int NearAddress(Vector3 position)
        {
            if (!district || !district.loadDistrict || !flight || !flight.DistrictLoaded) return -1;
            if (!InsideDistrict(position.x, position.z)) return -1;
            int nearest = -1;
            float limit = 45 * 45;
            for (int i=0; i<views.Length; i++)
            {
                var v = views[i];
                if (!v.pin || !InsideDistrict(v.east, v.south)) continue;
                float x = position.x-v.east, z = position.z-v.south;
                float d = x*x + z*z;
                if (d < limit) { limit = d; nearest = i; }
            }
            return nearest;
        }

        void Start()
        {
            string file = Path.Combine(Application.streamingAssetsPath, "interiors.json");
            if (!File.Exists(file)) return;
            views = JsonUtility.FromJson<Catalogue>(File.ReadAllText(file)).views;
            district = GetComponent<TavdaWorldBootstrap>();
            city = Camera.main;
            flight = city.GetComponent<TavdaFreeCameraController>();
        }

        Material Finish(Part part)
        {
            string id = part.color + part.finish;
            if (finishes.TryGetValue(id, out var material)) return material;
            material = new Material(Resources.Load<Material>("Q01_Lit").shader) {name = id};
            if (!ColorUtility.TryParseHtmlString(part.color, out var color)) throw new InvalidDataException(id);
            if (part.finish=="clear")
            {
                color.a=.16f;
                material.SetOverrideTag("RenderType","Transparent");
                material.SetFloat("_Surface",1);
                material.SetFloat("_SrcBlend",(float)UnityEngine.Rendering.BlendMode.SrcAlpha);
                material.SetFloat("_DstBlend",(float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                material.SetFloat("_ZWrite",0);
                material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                material.renderQueue=(int)UnityEngine.Rendering.RenderQueue.Transparent;
                material.SetShaderPassEnabled("ShadowCaster",false);
            }
            material.SetColor("_BaseColor", color);
            material.SetFloat("_Smoothness",part.finish=="metal" ? .55f : (part.finish=="glass" || part.finish=="clear") ? .68f : .22f);
            if (part.finish=="metal") material.SetFloat("_Metallic",.42f);
            if (part.finish=="light")
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor",color*.68f);
            }
            finishes.Add(id, material);
            return material;
        }

        void ClearRoom()
        {
            if (room) { room.SetActive(false); Destroy(room); }
            room = null;
            Walker = null;
            RoomCamera = null;
            Current = -1;
        }

        public void Visit(int index)
        {
            if (index < 0 || index >= views.Length) throw new ArgumentOutOfRangeException(nameof(index));
            if (Current < 0)
            {
                wasMoving = flight.enabled;
                wasUpdating = district.enabled;
            }
            ClearRoom();
            var view = views[index];
            room = new GameObject("Study " + view.id);
            room.transform.position = Origin;
            room.SetActive(false);
            try
            {
                foreach (var p in view.parts)
                {
                    bool round = p.shape=="cylinder";
                    var obj = GameObject.CreatePrimitive(round ? PrimitiveType.Cylinder : PrimitiveType.Cube);
                    obj.name = p.label;
                    var tr = obj.transform;
                    tr.SetParent(room.transform, false);
                    tr.localPosition = p.center;
                    tr.localRotation = Quaternion.Euler(0,p.yaw,0);
                    tr.localScale = new Vector3(p.size.x, round ? p.size.y*.5f : p.size.y, p.size.z);
                    obj.GetComponent<Renderer>().sharedMaterial = Finish(p);
                    // The built-in capsule collider overhangs thin cylinders.
                    var collider = obj.GetComponent<Collider>();
                    collider.enabled = p.solid && !round;
                    if (round && p.solid)
                    {
                        var box = obj.AddComponent<BoxCollider>();
                        box.size = new Vector3(p.proxy, 2, p.proxy);
                    }
                }
                var body = new GameObject("Visitor");
                body.transform.SetParent(room.transform,false);
                Walker = body.AddComponent<CharacterController>();
                Walker.height = Mathf.Clamp(view.eye.y + .08f, 1.1f, 1.85f);
                Walker.radius = .19f;
                Walker.skinWidth = .012f;
                Walker.center = new Vector3(0,Walker.height/2+.025f,0);
                Walker.stepOffset = .01f;
                var cameraObject = new GameObject("Interior view");
                RoomCamera = cameraObject.AddComponent<Camera>();
                RoomCamera.transform.SetParent(body.transform, false);
                RoomCamera.nearClipPlane = .025f;
                RoomCamera.farClipPlane = 140;
                RoomCamera.fieldOfView = view.fov;
                RoomCamera.clearFlags = CameraClearFlags.SolidColor;
                RoomCamera.backgroundColor = new Color(.22f,.26f,.29f);
                // A soft inspection light follows the viewer, independent of venue fixtures.
                var fill = cameraObject.AddComponent<Light>();
                fill.type = LightType.Point;
                fill.range = 14;
                fill.intensity = 2.1f;
                fill.shadows = LightShadows.None;
                Current = index;
                ResetView();
                district.enabled = false;
                flight.enabled = false;
                city.enabled = false;
                room.SetActive(true);
                Physics.SyncTransforms();
                menu = false;
            }
            catch
            {
                ClearRoom();
                city.enabled = true;
                flight.enabled = wasMoving;
                district.enabled = wasUpdating;
                throw;
            }
        }

        public void ResetView()
        {
            if (Current < 0) return;
            edgeUntil=0;
            var v = views[Current];
            Walker.enabled = false;
            Walker.transform.localPosition = new Vector3(v.eye.x,0,v.eye.z);
            RoomCamera.transform.localPosition = Vector3.up*v.eye.y;
            Walker.enabled = true;
            yaw = v.yaw;
            pitch = v.pitch;
            RoomCamera.transform.localRotation = Quaternion.Euler(pitch,yaw,0);
            mouse = Input.mousePosition;
        }

        public void ReturnToCity()
        {
            menu = false;
            if (Current < 0) return;
            ClearRoom();
            if (city) city.enabled = true;
            if (flight) flight.enabled = wasMoving;
            if (district) district.enabled = wasUpdating;
            Physics.SyncTransforms();
        }

        void Update()
        {
            if (views.Length==0 || !city || !flight) return;
            if (Input.GetKeyDown(KeyCode.Escape)) { ReturnToCity(); return; }
            if (Input.GetKeyDown(KeyCode.F6)) { menu = !menu; mouse=Input.mousePosition; }
            if (!menu && Current<0 && Input.GetKeyDown(KeyCode.F))
            {
                int local = NearAddress(city.transform.position);
                if (local >= 0) Visit(local);
                return;
            }
            if (menu || Current<0) return;
            if (Input.GetKeyDown(KeyCode.Home)) ResetView();
            if (Input.GetKeyDown(KeyCode.PageDown)) Visit((Current+1)%views.Length);
            if (Input.GetKeyDown(KeyCode.PageUp)) Visit((Current+views.Length-1)%views.Length);
            Vector2 now = Input.mousePosition;
            if (Input.GetMouseButton(1) && !Input.GetMouseButtonDown(1))
            {
                yaw += (now.x-mouse.x)*.18f;
                pitch = Mathf.Clamp(pitch-(now.y-mouse.y)*.18f,-85,85);
                RoomCamera.transform.localRotation = Quaternion.Euler(pitch,yaw,0);
            }
            mouse = now;
            Vector3 step = Vector3.zero;
            if (Input.GetKey(KeyCode.W)) step.z++;
            if (Input.GetKey(KeyCode.S)) step.z--;
            if (Input.GetKey(KeyCode.D)) step.x++;
            if (Input.GetKey(KeyCode.A)) step.x--;
            if (step.sqrMagnitude>0) Walk(Quaternion.Euler(0,yaw,0)*step.normalized*(Mathf.Min(Time.deltaTime,.05f)*1.85f));
        }

        public void Walk(Vector3 delta)
        {
            if (Current<0) return;
            var v=views[Current];
            var p=Walker.transform.localPosition;
            var target=p+delta;
            var clipped=new Vector3(Mathf.Clamp(target.x,v.left,v.right),0,Mathf.Clamp(target.z,v.near,v.far));
            if ((target-clipped).sqrMagnitude>.0000001f) edgeUntil=Time.unscaledTime+.65f;
            Walker.Move(clipped-p);
            // Capsule sliding must not carry the viewer outside the study rectangle.
            var moved=Walker.transform.localPosition;
            if (moved.x<v.left || moved.x>v.right || moved.z<v.near || moved.z>v.far)
            {
                Walker.enabled=false;
                Walker.transform.localPosition=p;
                Walker.enabled=true;
                edgeUntil=Time.unscaledTime+.65f;
            }
        }

        void OnGUI()
        {
            if (views.Length==0 || !flight) return;
            if (!menu)
            {
                if (Current>=0)
                {
                    var v = views[Current];
                    if (Time.unscaledTime<edgeUntil) GUI.Box(new Rect(14,75,280,28),"Study boundary · Unverified edges");
                    GUI.Box(new Rect(14,14,Mathf.Min(780,Screen.width-28),54),
                        $"{v.venue}  ·  {v.room}  ·  Estimated geometry\nRMB look     WASD walk     Home reset     PgUp / PgDn     F6 list     Esc city");
                }
                else
                {
                    if (GUI.Button(new Rect(Screen.width-147,14,133,32),"Interiors   F6")) menu = true;
                    int local=NearAddress(city.transform.position);
                    if (local>=0 && GUI.Button(new Rect(Screen.width-349,52,335,44),
                        $"F   Nearby study   /   {views[local].venue}\n{views[local].address}  ·  Candidate address")) Visit(local);
                }
                return;
            }
            GUILayout.BeginArea(new Rect(18,18,Mathf.Min(600,Screen.width-36),Screen.height-36), "Tavda interiors   |   F6",GUI.skin.window);
            GUILayout.Label("Photo studies in local metres. Open edges mark missing views.");
            if (GUILayout.Button("Return to city   Esc")) { ReturnToCity(); GUILayout.EndArea(); return; }
            scroll = GUILayout.BeginScrollView(scroll);
            for (int i=0;i<views.Length;i++)
            {
                var v = views[i];
                if (GUILayout.Button($"{v.venue}   /   {v.room}\n{v.address}")) Visit(i);
            }
            GUILayout.EndScrollView();
            GUILayout.EndArea();
        }

        void OnDestroy()
        {
            ReturnToCity();
            foreach (var m in finishes.Values) if (m) Destroy(m);
        }
    }
}

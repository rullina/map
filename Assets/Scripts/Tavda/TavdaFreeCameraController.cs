using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    [System.Serializable]
    public struct TavdaTeleportPoint
    {
        public string Name;
        public int StudyFloor;
        public bool FollowGround;
        public bool FitDistrict;
        public Vector3 Position;
        public Vector3 LookTarget;
        public float VerticalFieldOfView;
    }

    /// <summary>
    /// Smooth free-fly camera with scrollable teleport menu for the Q01 viewpoints.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class TavdaFreeCameraController : MonoBehaviour
    {
        public float moveSpeed = 35f;
        public float fastMultiplier = 4f;
        public float lookSensitivity = 2.2f;
        public List<TavdaTeleportPoint> teleportPoints = new List<TavdaTeleportPoint>();

        public System.Action<int> DisplaySection;
        private Camera _camera;
        private float _defaultFieldOfView;
        private int _section;
        private Vector3 _mouse;
        private float _yaw;
        private float _pitch;
        private bool _showMenu;
        internal bool VisitMenu=>_showMenu;
        internal void CloseVisitMenu() => _showMenu = false;
        private Vector2 _scroll;
        private int _viewGroup;
        private bool _browseProperties;
        private Vector2 _propertyScroll;

        // Sample only the continuous walk surface, ignoring tree crowns and roofs.
        public TavdaWorldBootstrap Source { get; set; }
        public bool DistrictLoaded { get; set; }
        public MeshCollider Ground { get; set; }
        private readonly TavdaWalk _walk = new TavdaWalk();
        internal bool SchoolFloor => _section!=0;
        internal bool CanDrive => enabled && DistrictLoaded && !_showMenu && _section == 0 && !_walk.Active;
        private bool _followGround;
        public bool FollowingGround { get => _followGround && !_walk.Active; private set => _followGround = value; }
        internal const float EyeHeight = 1.72f;

        bool GroundAt(Vector3 position, out float y)
        {
            position.y = 120f;
            if (Ground && Ground.Raycast(new Ray(position, Vector3.down), out var hit, 150f))
            {
                y = Source && Source.Studies != null
                    ? Source.Studies.SupportedHeight(hit.point, hit.point.y) : hit.point.y;
                return true;
            }
            y = 0;
            return false;
        }

        public bool PlaceOnGround(Vector3 position)
        {
            if (_section != 0 || !GroundAt(position, out float y)) return false;
            _walk.Stop();
            position.y = y + EyeHeight;
            transform.position = position;
            FollowingGround = true;
            return true;
        }

        // Direct placement may jump between cells. G movement and the grade
        // readout must also have continuous ground along the segment.
        internal bool GroundAlong(Vector3 target, out float y) =>
            GroundAt(target, out y) && TavdaWalk.GroundBetween(Ground, transform.position, target);

        internal bool StepAlongGround(Vector3 target)
        {
            if (!FollowingGround || !GroundAlong(target, out float y)) return false;
            target.y = y + EyeHeight;
            transform.position = target;
            return true;
        }

        void DrawTerrainReadout()
        {
            if (Event.current.type != EventType.Repaint) return;
            // Two short horizontal marks indicate eye level without covering the road.
            float horizon = Screen.height * .5f * (1f - Mathf.Tan(_pitch * Mathf.Deg2Rad)
                / Mathf.Tan(_camera.fieldOfView * .5f * Mathf.Deg2Rad));
            if (horizon > 0 && horizon < Screen.height)
            {
                var previous = GUI.color;
                GUI.color = new Color(0, 0, 0, .65f);
                GUI.DrawTexture(new Rect(20, horizon - 1, 56, 4), Texture2D.whiteTexture);
                GUI.DrawTexture(new Rect(Screen.width - 76, horizon - 1, 56, 4), Texture2D.whiteTexture);
                GUI.color = Color.white;
                GUI.DrawTexture(new Rect(20, horizon, 56, 2), Texture2D.whiteTexture);
                GUI.DrawTexture(new Rect(Screen.width - 76, horizon, 56, 2), Texture2D.whiteTexture);
                GUI.color = previous;
            }
            Vector3 p = transform.position;
            Vector3 forward = Vector3.ProjectOnPlane(transform.forward, Vector3.up).normalized;
            float y = p.y - EyeHeight;
            string drop = "Map edge within 50 m";
            if (GroundAlong(p + forward * 50f, out float ahead))
            {
                float diff = ahead - y;
                drop = $"50 m ahead  {diff:+0.00;-0.00;0.00} m   ({diff * 2:+0.0;-0.0;0.0}%)";
            }
            GUI.Box(new Rect(14, Screen.height - 54, 470, 37),
                $"G   Ground   ·   Model H  {44 + y:F2} m   ·   {drop}");
        }

        private void Awake()
        {
            _camera = GetComponent<Camera>();
            _defaultFieldOfView = _camera.fieldOfView;
            if (SchoolLook.Active && !GetComponent<SchoolAir>()) gameObject.AddComponent<SchoolAir>();
        }

        public void MoveTo(TavdaTeleportPoint tp)
        {
            _walk.Stop();
            _section=tp.StudyFloor;
            DisplaySection?.Invoke(_section);
            FollowingGround = false;
            transform.position = tp.Position;
            if (tp.FollowGround && !PlaceOnGround(tp.Position))
                throw new System.InvalidOperationException("Terrain view is outside the ground collider.");
            var target = tp.LookTarget;
            // Keep the horizon level at the start so aiming down the grade cannot hide it.
            if (tp.FollowGround) target.y = transform.position.y;
            transform.LookAt(target);
            _camera.fieldOfView = tp.VerticalFieldOfView > 0 ? tp.VerticalFieldOfView : _defaultFieldOfView;
            if (tp.FitDistrict)
                _camera.fieldOfView = Mathf.Max(_camera.fieldOfView,
                    Camera.HorizontalToVerticalFieldOfView(81f, _camera.aspect));
            SyncRotation();
        }

        private void Start() => SyncRotation();
        private void OnEnable() => _mouse = Input.mousePosition;

        private void OnDisable()
        {
            _walk.Stop();
            if (SchoolLook.Active) _walk.WaitForNeutral();
        }
        private void OnApplicationFocus(bool focused)
        {
            if (!focused) _walk.Stop();
            _mouse = Input.mousePosition;
        }

        private void SyncRotation()
        {
            var e = transform.eulerAngles;
            _yaw = e.y;
            _pitch = Mathf.DeltaAngle(0f, e.x);
        }

        private void Update()
        {
            if (TavdaInteriors.BlocksCity(Source))
            {
                _walk.WaitForNeutral();
                _walk.ConsumeInput(this,true,_section);
                _mouse=Input.mousePosition;
                return;
            }
            if (Input.GetKeyDown(KeyCode.I) && teleportPoints.Count>=6)
            {
                if (Source && Source.Studies!=null && Source.Studies.ActiveParcel>=0) Source.SetStudy(true,0);
                MoveTo(teleportPoints[_section==0 ? 4 : _section==1 ? 5 : 0]);
            }
            if (Input.GetKeyDown(KeyCode.Tab)) _showMenu = !_showMenu;

            if (_walk.ConsumeInput(this, _showMenu, _section))
            {
                _mouse = Input.mousePosition;
                return;
            }
            Vector3 mouse = Input.mousePosition;
            Vector3 delta = mouse - _mouse;
            _mouse = mouse;
            if (Input.GetMouseButton(1) && !Input.GetMouseButtonDown(1))
            {
                _yaw -= delta.x * .10f * lookSensitivity;
                _pitch = Mathf.Clamp(_pitch - delta.y * .10f * lookSensitivity, -85f, 85f);
                transform.eulerAngles = new Vector3(_pitch, _yaw, 0f);
            }

            if (_walk.Active)
            {
                _walk.Step(transform, _yaw);
                return;
            }
            float spd = (Input.GetKey(KeyCode.LeftControl) ? 1.65f : moveSpeed) * (Input.GetKey(KeyCode.LeftShift) ? fastMultiplier : 1f) * Time.deltaTime;
            Vector3 move = Vector3.zero;
            if (Input.GetKey(KeyCode.W)) move += transform.forward;
            if (Input.GetKey(KeyCode.S)) move -= transform.forward;
            // The map view pass reflects the camera image across its vertical centerline.
            if (Input.GetKey(KeyCode.D)) move -= transform.right;
            if (Input.GetKey(KeyCode.A)) move += transform.right;
            if (Input.GetKey(KeyCode.E)) move += Vector3.up;
            if (Input.GetKey(KeyCode.Q)) move -= Vector3.up;
            if (Input.GetKeyDown(KeyCode.G))
            {
                if (FollowingGround) FollowingGround = false;
                else PlaceOnGround(transform.position);
            }
            if (FollowingGround)
            {
                move.y = 0;
                if (move.sqrMagnitude > 0)
                    StepAlongGround(transform.position + move.normalized * spd);
            }
            else transform.position += move * spd;
        }

        internal static bool RussianUI => Application.systemLanguage == SystemLanguage.Russian;

        private void OnGUI()
        {
            if(SchoolCameraReview.Clean)return;
            if(SchoolVisit.HideStandard && !_showMenu){
                _walk.Draw();
                if(FollowingGround)DrawTerrainReadout();
                return;
            }
            bool hasKirova = Source && Source.Kirova;
            if (hasKirova && !_showMenu && _section==0 && transform.position.z > -222 && transform.position.x < -1069 && transform.position.x >= -1369)
                GUI.Box(new Rect(14,14,375,30),Source.Detailed
                    ? "Kirova  ·  Mixed dates     K  Compare     Tab  Views"
                    : "Kirova  ·  Previous street     K  Compare     Tab  Views");
            if (Source && Source.East!=null && !_showMenu && transform.position.x>=-1069 &&
                transform.position.x< -769 && transform.position.z>=-506 && transform.position.z< -206)
                GUI.Box(new Rect(14,14,375,30),Source.EastDetailed
                    ? "East block  ·  Study     U  Compare     Tab  Views"
                    : "East block  ·  Earlier model     U  Compare     Tab  Views");
            if (_section==0 && Source && Source.Studies!=null && !_showMenu && !FollowingGround)
                GUI.Box(new Rect(14,Screen.height-42,Mathf.Min(584,Screen.width-28),28),
                    "T  Compare    Y  Cycle    |    "+Source.Studies.Caption);
            if (!_showMenu) _walk.Draw();
            if (FollowingGround && !_showMenu) DrawTerrainReadout();
            if (_section>0 && !_showMenu)
                GUI.Box(new Rect(12,12,354,30), RussianUI ? $"Этаж {_section} · условная планировка · I сменить · Tab меню" : $"Floor {_section} · Sketch · I change · Tab menu");
            if (!_showMenu || teleportPoints == null || teleportPoints.Count == 0) return;
            if (Source) Source.Daylight?.Draw();
            GUILayout.BeginArea(new Rect(14, 14, 434, Mathf.Min(540,Screen.height-24)), DistrictLoaded ? "Tavda · District preview   [Tab]" : RussianUI ? $"Тавда · Q01 · Школа № 1   [Tab]" : "Tavda · Q01 · School No. 1   [Tab]", GUI.skin.window);
            GUILayout.Label(RussianUI ? "ПКМ + WASD/QE · V зелень · B детали · I этаж" : "RMB + WASD/QE · V plants · B details · I floor");
            GUILayout.Label("P  Walk / return     G  Follow terrain / fly     F7  Drive trial");
            GUILayout.Label("M  Switch school / district");
            if (hasKirova) GUILayout.Label("K  Compare Kirova    /    U  Compare east block");
            if (DistrictLoaded) GUILayout.Label("J  Compare Kirova east and north");
            if (Source && Source.Studies!=null)
            {
                GUILayout.Label("T  Original / study    Y  Cycle observation");
                GUILayout.Label(Source.Studies.Caption);
                if (hasKirova && GUILayout.Button("59 Kirova  ·  June 2019  /  Fire damage"))
                {
                    Source.OpenKirova59(this);
                    _showMenu=false;
                }
                if (Source.Studies.AtLenina48)
                {
                    foreach (bool landing in new[]{false,true})
                    {
                        var shop = Source.Studies.ShopView(landing);
                        if (GUILayout.Button(shop.Name)) { MoveTo(shop); _showMenu=false; }
                    }
                }
                if (Source.Studies.ActiveParcel>=0 && GUILayout.Button("Return to district at this position"))
                    Source.SetStudy(true,0);
                if (Source.Studies.ParcelCount>0)
                {
                    if (GUILayout.Button(_browseProperties ? "Back to district views" :
                        $"Inspect properties  ({Source.Studies.ParcelCount})"))
                        _browseProperties=!_browseProperties;
                    if (_browseProperties)
                    {
                        _propertyScroll=GUILayout.BeginScrollView(_propertyScroll);
                        for (int i=0;i<Source.Studies.ParcelCount;i++)
                        {
                            if (!GUILayout.Button(Source.Studies.ParcelName(i))) continue;
                            MoveTo(Source.Studies.InspectParcel(i));
                            _showMenu=false;
                        }
                        GUILayout.EndScrollView();
                        GUILayout.EndArea();
                        return;
                    }
                }
            }
            int first=0;
            if (DistrictLoaded)
            {
                int chosen=GUILayout.SelectionGrid(_viewGroup,new[]{"Survey","East","Yards","Kirova","School","Routes","Kirova east","North"},4);
                if (_viewGroup!=chosen) { _viewGroup=chosen; _scroll=Vector2.zero; }
                string prefix=new[]{"Survey ·","East ·","Yards ·","Kirova · 57 and 59","","District ·","Kirova east ·","North ·"}[_viewGroup];
                first=teleportPoints.FindIndex(p=>p.Name.StartsWith(prefix));
            }
            _scroll = GUILayout.BeginScrollView(_scroll);
            for (int row = 0; row < teleportPoints.Count; row++)
            {
                // Rotate the menu while keeping keyboard shortcut indices stable.
                int index = (row + Mathf.Max(0, first)) % teleportPoints.Count;
                var tp = teleportPoints[index];
                if (GUILayout.Button(tp.Name))
                {
                    if (Source && Source.Studies!=null)
                    {
                        if (Source.Studies.ActiveParcel>=0) Source.SetStudy(true,0);
                        if (tp.Name=="Survey · School trees · July 2020") Source.SetStudy(true,2);
                        if (tp.Name=="Survey · 57 Kirova · June 2019" || tp.Name=="Kirova · 59 · June 2019" ||
                            tp.Name=="Kirova · 57 and 59" || tp.Name=="Kirova · 59")
                            Source.SetStudy(true,1);
                        if (tp.Name=="Kirova · 59 · June 2024") Source.SetStudy(true,3);
                        if (tp.Name=="Survey · School parking")
                            Source.SetStudy(true,0);
                    }
                    MoveTo(tp);
                    _showMenu = false;
                }
            }
            GUILayout.EndScrollView();
            GUILayout.EndArea();
        }
    }
}

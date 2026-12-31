using UnityEngine;

namespace Tavda3D
{
    // The city camera keeps its reflected view and RMB look. Only the foot root collides.
    internal sealed partial class TavdaWalk
    {
        const float Radius = .32f, Height = 1.8f, Lift = .12f;
        const float Speed = 1.65f;
        CharacterController body;
        MeshCollider ground;
        MeshCollider shop;
        float vertical, warningUntil;
        bool waitForRelease, paused;

        TavdaInteriors rooms;

        (int parcel, int study, bool enabled, bool kirova, bool east, bool north, bool details, bool plants) scene;
        static (int, int, bool, bool, bool, bool, bool, bool) Scene(TavdaWorldBootstrap w) =>
            (w.Studies?.ActiveParcel ?? -1, w.Studies?.Current ?? -1, w.Studies?.Enabled ?? false,
             w.Detailed, w.EastDetailed, w.NeighborhoodDetail, w.showIllustrativeDetails, w.showVegetation);

        public bool Active => body;
        internal void WaitForNeutral() => waitForRelease=true;
        public void Stop()
        {
            warningUntil = 0;
            if (!body) return;
            body.enabled = false;
            Object.Destroy(body.gameObject);
            body = null;
            ground = null;
            shop = null;
            vertical = 0;
            paused = false;
            waitForRelease = true;
        }

        static bool Held() => Input.GetMouseButton(1) || Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.S)
            || Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.Q) || Input.GetKey(KeyCode.E);

        // WorldBootstrap also handles input in Update. Never move during a swap,
        // regardless of which component runs first.
        static bool Changing() => Input.GetKeyDown(KeyCode.K) || Input.GetKeyDown(KeyCode.M)
            || Input.GetKeyDown(KeyCode.J) || Input.GetKeyDown(KeyCode.U) || Input.GetKeyDown(KeyCode.T)
            || Input.GetKeyDown(KeyCode.Y) || Input.GetKeyDown(KeyCode.B) || Input.GetKeyDown(KeyCode.V)
            || Input.GetKeyDown(KeyCode.I);

        public bool ConsumeInput(TavdaFreeCameraController camera, bool menu, int section)
        {
            bool toggle = Input.GetKeyDown(KeyCode.P);
            if (!Active && !toggle && !waitForRelease) return false;
            var world = camera.Source;
            if (!Application.isFocused)
            {
                Stop();
                waitForRelease = true;
                return true;
            }
            if (!world || !world.isActiveAndEnabled || section != 0 || Changing() ||
                (Active && (ground != camera.Ground || !Usable(ground) || scene != Scene(world))))
            {
                Stop();
                waitForRelease = Held();
                return true;
            }

            if (!rooms) rooms = world.GetComponent<TavdaInteriors>();
            bool roomMenu = rooms && rooms.MenuOpen;
            // F only visits near a known address. A real visit disables the camera.
            if (menu || roomMenu || Input.GetKeyDown(KeyCode.F) ||
                Input.GetKeyDown(KeyCode.F6) || Input.GetKeyDown(KeyCode.Tab))
            {
                paused = true;
                vertical = 0;
                waitForRelease = true;
                return true;
            }
            paused = false;
            if (Active && (toggle || Input.GetKeyDown(KeyCode.G)))
            {
                Stop();
                if (camera.FollowingGround || Input.GetKeyDown(KeyCode.G))
                    camera.PlaceOnGround(camera.transform.position);
                return true;
            }
            if (waitForRelease)
            {
                waitForRelease = Held();
                if (waitForRelease) return true;
            }
            if (!toggle) return false;
            if (Input.GetKeyDown(KeyCode.G)) return false;
            waitForRelease = Held();
            if (!Start(camera)) warningUntil = Time.unscaledTime + 2.5f;
            return true;
        }

        static bool Usable(MeshCollider floor) => floor && floor.enabled && floor.gameObject.activeInHierarchy;

        static bool Sample(MeshCollider floor, Vector3 p, out RaycastHit hit)
        {
            p.y = 120;
            return floor.Raycast(new Ray(p, Vector3.down), out hit, 150) && hit.normal.y >= .707107f;
        }

        // A footprint narrower than a map cell needs only its corners for coverage.
        // Between two supported poses, a corner can still clip an unloaded cell
        // by crossing two adjacent grid lines in one resolved substep.
        internal static bool GroundBetween(MeshCollider floor, Vector3 a, Vector3 b)
        {
            const double size = 300, originX = -469, originZ = 94; // map/cells.csv, world XZ
            double dx = (double)b.x - a.x, dz = (double)b.z - a.z;
            if (System.Math.Abs(dx) >= size || System.Math.Abs(dz) >= size) return false;
            if (dx == 0 || dz == 0) return true;

            double Grid(double low, double origin) =>
                origin + size * System.Math.Ceiling((low - origin) / size);
            double x = Grid(Mathf.Min(a.x, b.x), originX);
            double z = Grid(Mathf.Min(a.z, b.z), originZ);
            double tx = (x - a.x) / dx, tz = (z - a.z) / dz;
            if (tx < 0 || tx > 1 || tz < 0 || tz > 1 || tx == tz) return true;

            // The first crossing enters the intermediate cell. Probe its interior
            // for membership only. A distant slope must not block this step.
            float sx = (dx > 0) == (tx < tz) ? 1 : -1;
            float sz = (dz > 0) == (tz < tx) ? 1 : -1;
            var inside = new Vector3((float)x + sx, 120, (float)z + sz);
            return floor.Raycast(new Ray(inside, Vector3.down), out _, 150);
        }

        static bool Supported(MeshCollider floor, Vector3 p, out RaycastHit hit, Vector3? from = null)
        {
            if (!Sample(floor, p, out hit)) return false;
            for (int x = -1; x <= 1; x += 2)
                for (int z = -1; z <= 1; z += 2)
                {
                    var offset = new Vector3(x * Radius, 0, z * Radius);
                    var corner = p + offset;
                    if (!Sample(floor, corner, out _) ||
                        (from.HasValue && !GroundBetween(floor, from.Value + offset, corner))) return false;
                }
            return true;
        }

        bool Start(TavdaFreeCameraController camera)
        {
            var floor = camera.Ground;
            if (!Usable(floor)) return false;
            Physics.SyncTransforms();
            if (!Supported(floor, camera.transform.position, out var hit)) return false;
            var foot = hit.point;
            var studies = camera.Source.Studies;
            if (studies != null) foot.y = studies.SupportedHeight(foot,foot.y);
            // An overlap alone misses a capsule entirely inside a hollow mesh.
            // Reject covered locations too. Never use a roof or canopy as the floor.
            if (Physics.Raycast(new Vector3(foot.x, 120, foot.z), Vector3.down, 120 - foot.y - .01f,
                    Physics.AllLayers, QueryTriggerInteraction.Ignore) ||
                Physics.CheckCapsule(foot + Vector3.up * (Radius + .01f),
                    foot + Vector3.up * (Height - Radius + Lift), Radius,
                    Physics.AllLayers, QueryTriggerInteraction.Ignore)) return false;

            var root = new GameObject("Tavda walk");
            root.transform.position = foot + Vector3.up * Lift;
            body = root.AddComponent<CharacterController>();
            body.enabled = false;
            body.height = Height;
            body.radius = Radius;
            body.center = Vector3.up * (Height * .5f);
            body.skinWidth = .03f;
            body.stepOffset = .25f;
            body.slopeLimit = 45;
            body.minMoveDistance = 0;
            body.enabled = true;
            Physics.SyncTransforms();
            body.Move(Vector3.down * .25f);
            var settled = root.transform.position;
            if (!body.isGrounded || Mathf.Abs(settled.y - foot.y) > Lift ||
                Vector3.ProjectOnPlane(settled - foot, Vector3.up).sqrMagnitude > .001f ||
                !Supported(floor, settled, out _, foot))
            {
                Stop();
                return false;
            }
            ground = floor;
            shop = studies != null && studies.AtLenina48
                ? studies.SelectedLot.GetComponentInChildren<MeshCollider>() : (SchoolLook.Active && studies!=null && studies.CorridorShop ? studies.CorridorShop.GetComponentInChildren<MeshCollider>() : null);
            scene = Scene(camera.Source);
            camera.transform.position = settled + Vector3.up * TavdaFreeCameraController.EyeHeight;
            warningUntil = 0;
            return true;
        }

        public void Step(Transform camera, float yaw)
        {
            // Display X is reflected. Pitch must not slow W or skew diagonals.
            Vector3 input = Vector3.zero;
            if (Input.GetKey(KeyCode.W)) input.z++;
            if (Input.GetKey(KeyCode.S)) input.z--;
            if (Input.GetKey(KeyCode.D)) input.x--;
            if (Input.GetKey(KeyCode.A)) input.x++;
            float speed = Input.GetKey(KeyCode.LeftControl) ? Speed * .5f :
                Input.GetKey(KeyCode.LeftShift) ? Speed * 2 : Speed;
            Advance(camera, yaw, input, speed, Time.deltaTime);
        }

        // Only the selected entry at 48, улица Ленина can raise the support
        // reference. PhysX still resolves every riser and the closed door.
        bool OnShopStairs(Vector3 foot)
        {
            if (!Usable(shop)) return false;
            const float below = .55f;
            var ray = new Ray(foot + Vector3.up * Lift, Vector3.down);
            if (!shop.Raycast(ray, out var step, below + Lift) || step.normal.y < .999f) return false;

            // Q16 layout axes. Restrict hits to the eight treads and landing.
            var local = Quaternion.Euler(0, 16.9982f, 0) * shop.transform.InverseTransformPoint(step.point);
            return local.x >= -3.20f && local.x <= 0 && local.z >= 3.52f && local.z <= 9.40f &&
                local.y >= .79f && local.y <= 1.95f;
        }

        void Advance(Transform camera, float yaw, Vector3 input, float speed, float deltaTime)
        {
            Vector3 velocity = Quaternion.Euler(0, yaw, 0) * input.normalized * speed;
            float dt = Mathf.Min(deltaTime, .05f);
            int steps = Mathf.CeilToInt(dt * speed / .05f);
            for (int i = 0; i < steps; i++)
            {
                float t = dt / steps;
                var before = body.transform.position;
                if (body.isGrounded) vertical = -2;
                vertical = Mathf.Max(-12, vertical + Physics.gravity.y * t);
                body.Move((velocity + Vector3.up * vertical) * t);
                var p = body.transform.position;
                if (!Supported(ground, p, out var hit, before) || p.y < hit.point.y - Lift ||
                    (p.y > hit.point.y + .55f && !OnShopStairs(p)))
                {
                    body.enabled = false;
                    body.transform.position = before;
                    body.enabled = true;
                    vertical = 0;
                    break;
                }
            }
            camera.position = body.transform.position + Vector3.up * TavdaFreeCameraController.EyeHeight;
        }

        public void Draw()
        {
            if (paused || (!Active && Time.unscaledTime >= warningUntil)) return;
            GUI.Box(new Rect(14, Screen.height - 90, Mathf.Min(490, Screen.width - 28), 28),
                !Active ? "Здесь нельзя встать. Выберите открытое место на земле." :
                waitForRelease ? "Пауза   ·   Отпустите клавиши движения и правую кнопку мыши" :
                "Пешком   ·   WASD — шаг    ПКМ — обзор    P — выход    G — по рельефу");
        }
    }
}

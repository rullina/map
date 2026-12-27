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
        float vertical, warningUntil;
        bool waitForRelease, paused;

        TavdaInteriors rooms;

        (int parcel, int study, bool enabled, bool kirova, bool east, bool north, bool details, bool plants) scene;
        static (int, int, bool, bool, bool, bool, bool, bool) Scene(TavdaWorldBootstrap w) =>
            (w.Studies?.ActiveParcel ?? -1, w.Studies?.Current ?? -1, w.Studies?.Enabled ?? false,
             w.Detailed, w.EastDetailed, w.NeighborhoodDetail, w.showIllustrativeDetails, w.showVegetation);

        public bool Active => body;
        public void Stop()
        {
            warningUntil = 0;
            if (!body) return;
            body.enabled = false;
            Object.Destroy(body.gameObject);
            body = null;
            ground = null;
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

        // The joined district and Q01 are rectangular. Require the full footprint,
        // including after PhysX slides the body sideways along an obstacle.
        static bool Supported(MeshCollider floor, Vector3 p, out RaycastHit hit)
        {
            if (!Sample(floor, p, out hit)) return false;
            for (int x = -1; x <= 1; x += 2)
                for (int z = -1; z <= 1; z += 2)
                    if (!Sample(floor, p + new Vector3(x * Radius, 0, z * Radius), out _)) return false;
            return true;
        }

        bool Start(TavdaFreeCameraController camera)
        {
            var floor = camera.Ground;
            if (!Usable(floor)) return false;
            Physics.SyncTransforms();
            if (!Supported(floor, camera.transform.position, out var hit)) return false;
            var foot = hit.point;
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
                !Supported(floor, settled, out _))
            {
                Stop();
                return false;
            }
            ground = floor;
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
                if (!Supported(ground, p, out var hit) || p.y < hit.point.y - Lift || p.y > hit.point.y + .55f)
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
                !Active ? "Walk unavailable here. Try open ground away from the edge." :
                waitForRelease ? "Walk paused   ·   Release movement keys and RMB" :
                "Walk   ·   WASD move    RMB look    P return    G follow terrain");
        }
    }
}

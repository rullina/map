using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Tavda3D
{
    // Installed only on the short-lived review controller. Ray hits alone do not
    // establish which collider stopped CharacterController.Move.
    public sealed class TavdaWalkProbe : MonoBehaviour
    {
        internal Collider target;
        internal bool touched;
        void OnControllerColliderHit(ControllerColliderHit hit)
        {
            if (hit.collider == target) touched = true;
        }
    }

    internal sealed partial class TavdaWalk
    {
        static void Require(bool ok, string reason)
        {
            if (!ok) throw new InvalidOperationException("[Walk] " + reason);
        }

        // Explicit Desktop review only. Use an isolated walk instance so the
        // camera's keyboard state and release latch remain untouched.
        internal static IEnumerable Review(TavdaFreeCameraController camera)
        {
            yield return new WaitForFixedUpdate();
            yield return new WaitForFixedUpdate();
            // Resume in the normal frame loop before testing deferred destruction.
            yield return null;
            var floor = camera.Ground;
            var world = camera.Source;
            var view = camera.transform;
            var lens = camera.GetComponent<Camera>();
            Require(camera.isActiveAndEnabled && camera.DistrictLoaded && world.loadDistrict &&
                world.ActiveGroup.childCount == 25 && !camera.FollowingGround && Usable(floor) &&
                floor.sharedMesh.name == "School District walk surface" && !GameObject.Find("Tavda walk"),
                "Expected joined district, exterior flight and no live controller");
            var position = view.position;
            var rotation = view.rotation;
            float fov = lens.fieldOfView;
            var walk = new TavdaWalk();
            var retired = new List<CharacterController>();
            void Restored() => Require(!walk.Active && camera.Ground == floor && !camera.FollowingGround &&
                Vector3.Distance(view.position, position) < .001f && Quaternion.Angle(view.rotation, rotation) < .05f &&
                Mathf.Abs(lens.fieldOfView - fov) < .001f, "Camera or walk state changed");
            try
            {
                Physics.SyncTransforms();
                walk.ReviewGround(camera, retired);
                walk.ReviewWall(camera, retired);
                walk.ReviewEdge(camera, retired);
            }
            finally
            {
                walk.Stop();
                view.SetPositionAndRotation(position, rotation);
                lens.fieldOfView = fov;
            }
            Restored();
            yield return null;
            Restored();
            Require(retired.Count == 8 && retired.TrueForAll(c => !c), "Controller survived frame end");
            Debug.Log("[Walk] PASS joined terrain, school contacts, unsafe starts, cleanup and camera restoration");
        }

        internal static void ReviewShop(TavdaFreeCameraController camera, MeshCollider solid)
        {
            const float yaw = -16.9982f;
            var axis = Quaternion.Euler(0, yaw, 0);
            var turn = new Vector3(-618.77403f, 23.94f, -676.05756f);
            var view = camera.transform;
            var start = view.position;
            var walk = new TavdaWalk();
            try
            {
                Require(walk.Start(camera) && walk.shop == solid, "48 street start");
                var body = walk.body;
                var sensor = body.gameObject.AddComponent<TavdaWalkProbe>();
                sensor.target = solid;
                var curb = body.transform.position;
                void Approach(Vector3 goal, Vector3 direction)
                {
                    for (int i = 0; i < 720; i++)
                    {
                        if (Vector3.Dot(goal - body.transform.position, axis * direction) < .015f) return;
                        walk.Advance(view, yaw, direction, Speed, 1f / 60);
                    }
                    throw new InvalidOperationException("[Walk] Blocked at 48 " + body.transform.position);
                }

                Approach(turn, Vector3.forward);
                var landing = body.transform.position;
                Require(sensor.touched && body.isGrounded && Vector3.Distance(landing, turn) < .12f &&
                    walk.OnShopStairs(landing) && !walk.OnShopStairs(curb), "48 landing support");
                sensor.touched = false;
                for (int i = 0; i < 80; i++) walk.Advance(view, yaw, Vector3.right, Speed, 1f / 60);
                float offset = Vector3.Dot(body.transform.position - landing, axis * Vector3.right);
                Require(sensor.touched && (body.collisionFlags & CollisionFlags.Sides) != 0 &&
                    offset > 1.1f && offset < 1.65f, "48 closed door");
                Approach(landing, Vector3.left);
                Approach(curb, Vector3.back);
                Require(body.isGrounded && Vector3.Distance(body.transform.position, curb) < .12f, "48 descent");
                Debug.Log("[Walk] 48 street, eight steps, landing, closed door and descent passed");
            }
            finally
            {
                walk.Stop();
                view.position = start;
            }
        }

        void FinishLeg(List<CharacterController> retired)
        {
            var old = body;
            Stop();
            Require(!Active && !ground && vertical == 0 && !paused && waitForRelease && !old.enabled,
                "Stop did not disable and reset the controller");
            retired.Add(old);
            waitForRelease = false; // Each scripted leg starts with controls released.
        }

        void CheckPosition(Transform view)
        {
            var p = body.transform.position;
            Require(body.enabled && body.isGrounded && Sample(ground, p, out var hit) &&
                Mathf.Abs(hit.point.y - p.y) < .12f &&
                Vector3.Distance(view.position, p + Vector3.up * 1.72f) < .002f,
                "Lost terrain contact or camera attachment at " + p);
        }

        void ReviewGround(TavdaFreeCameraController camera, List<CharacterController> retired)
        {
            string path = Path.Combine(Application.streamingAssetsPath, "quarters", "district.json");
            var data = (Dictionary<string, object>)TavdaMiniJson.Deserialize(File.ReadAllText(path));
            var exits = (List<object>)data["exits"];
            Require(exits.Count == 171, "District exit count changed");
            int legs = 0;
            foreach (List<object> row in exits)
            {
                var center = new Vector3(Convert.ToSingle(row[3]), 0, Convert.ToSingle(row[4]));
                float a = Convert.ToSingle(row[5]) * Mathf.Deg2Rad;
                var dir = new Vector3(Mathf.Sin(a), 0, -Mathf.Cos(a));
                // Footprint checks only. TavdaDistrictCheck owns the full 342-leg traversal.
                for (int i = -1; i <= 1; i++)
                    Require(Supported(camera.Ground, center + dir * (6 * i), out _),
                        $"Unsupported exit {row[0]}/{row[1]} way {row[2]} at {6 * i} m");
                if ((string)row[0] != "Q01" || (string)row[1] != "Q06" || (string)row[2] != "93323493") continue;
                foreach (int sign in new[] { 1, -1 })
                {
                    var delta = dir * sign;
                    var view = camera.transform;
                    view.position = center - delta * 6;
                    Require(Start(camera), "Q01/Q06 start " + sign);
                    var sensor = body.gameObject.AddComponent<TavdaWalkProbe>();
                    sensor.target = camera.Ground;
                    float initialY = body.transform.position.y;
                    float yaw = Mathf.Atan2(delta.x, delta.z) * Mathf.Rad2Deg;
                    for (int j = 0; j < 300; j++)
                    {
                        Advance(view, yaw, Vector3.forward, Speed, .04f / Speed);
                        CheckPosition(view);
                    }
                    float miss = Vector3.ProjectOnPlane(view.position - center - delta * 6, Vector3.up).magnitude;
                    float drop = initialY - body.transform.position.y;
                    Require(sensor.touched && miss < .1f && drop * sign > .4f,
                        $"Q01/Q06 dir {sign}, floor {sensor.touched}, miss {miss:F4}, drop {drop:F4} m");
                    Debug.Log($"[Walk] Q01/Q06 way 93323493 dir {sign}, miss {miss:F4}, drop {drop:F4} m");
                    FinishLeg(retired);
                    legs++;
                }
            }
            Require(legs == 2, "Missing or duplicate Q01/Q06 route");
            Debug.Log("[Walk] 171 exits, 513 supported footprints, 2 physical legs");
        }

        // Q33 south now joins Q32. Q13 remains outside the loaded floor.
        void ReviewEdge(TavdaFreeCameraController camera, List<CharacterController> retired)
        {
            var view = camera.transform;
            var floor = camera.Ground;
            var a = new Vector3(-468.70f, 40, 93.672f);
            var b = new Vector3(-468.672f, 40, 93.700f);
            Require(Supported(floor, a, out _) && Supported(floor, b, out _) &&
                    !Supported(floor, b, out _, a) && !Supported(floor, a, out _, b),
                    "Diagonal footprint cut through Q13");
            Require(Supported(floor, new Vector3(-298.314948f, 40, 93.710966f), out _) &&
                    Supported(floor, new Vector3(-296.113115f, 40, 94.375744f), out _),
                    "Former Q33 rim still closed");
            foreach (var test in new[] {
                (p:new Vector3(-319, 40, 393.71f), covered:true),
                (p:new Vector3(-319, 40, 394.38f), covered:false),
                (p:new Vector3(-468.71f, 40, 95), covered:true),
                (p:new Vector3(-469.38f, 40, 95), covered:false),
                (p:new Vector3(-468.8f, 40, 93.8f), covered:true) })
            {
                view.position = test.p;
                Require(Sample(floor, test.p, out _) == test.covered &&
                        !Start(camera) && !Active && view.position == test.p, "Open-edge start " + test.p);
            }
            foreach (var route in new[] {
                (start:new Vector3(-392.5991f,40,393), yaw:0f, normal:Vector3.forward, edge:394f),
                (start:new Vector3(-226.20f,40,393.421933f), yaw:73.199885f, normal:Vector3.forward, edge:394f),
                (start:new Vector3(-468,40,108.35977f), yaw:-90f, normal:Vector3.left, edge:469f),
                (start:new Vector3(-470,40,93), yaw:0f, normal:Vector3.forward, edge:94f) })
            {
                float Gap() => route.edge - Vector3.Dot(route.normal, view.position);
                view.position = route.start;
                Require(Start(camera), "Rim approach " + route.start);
                for (int i=0;i<65;i++)
                {
                    Advance(view, route.yaw, Vector3.forward, Speed, 1f/60);
                    Require(Active && Supported(ground, view.position, out _) &&
                            Gap() >= Radius-.001f, "Walk left the district");
                }
                var rim = view.position;
                float gap = Gap();
                Require(gap < Radius+.06f, "Stopped short of edge " + rim);
                for (int i=0;i<8;i++) Advance(view, route.yaw, Vector3.forward, Speed, 1f/60);
                Require(Vector3.Distance(rim,view.position)<.002f,"Edge drift while holding forward");
                for (int i=0;i<18;i++) Advance(view, route.yaw, Vector3.back, Speed, 1f/60);
                CheckPosition(view);
                Require(Gap() > gap+.1f, "Cannot leave edge");
                Debug.Log($"[Walk] Rim {rim}, yaw {route.yaw:F2}, gap {gap:F5} m, retreat clear");
                FinishLeg(retired);
            }
        }

        void ReviewWall(TavdaFreeCameraController camera, List<CharacterController> retired)
        {
            // U01's school fixture, exercised with the district and its study layer still loaded.
            var view = camera.transform;
            var eye = new Vector3(-1181.56885f, 36.71947f, -380.45398f);
            var dir = new Vector3(-.270214596f, 0, .962800121f);
            var school = camera.Source.ActiveTile.Find("q01_g1_school1").GetComponent<MeshCollider>();
            Require(school && !school.attachedRigidbody && !school.isTrigger &&
                Physics.Raycast(eye, dir, out var face, 6, Physics.AllLayers, QueryTriggerInteraction.Ignore) &&
                face.collider == school && Mathf.Abs(face.distance - 5) < .03f, "School facade changed");
            foreach (float distance in new[] { 4.70f, 11f })
            {
                var start = eye + dir * distance;
                view.position = start;
                Require(Supported(camera.Ground, start, out var hit), "Missing unsafe fixture floor");
                var foot = hit.point;
                bool roof = Physics.Raycast(new Vector3(foot.x, 120, foot.z), Vector3.down, out var above,
                    120 - foot.y - .01f, Physics.AllLayers, QueryTriggerInteraction.Ignore);
                bool overlap = Physics.CheckCapsule(foot + Vector3.up * .33f, foot + Vector3.up * 1.60f,
                    .32f, Physics.AllLayers, QueryTriggerInteraction.Ignore);
                Require(roof == (distance > 5) && (!roof || above.collider == school) && overlap == !roof,
                    $"Unsafe fixture at {distance} m, roof {roof}, overlap {overlap}");
                Require(!Start(camera) && !Active && view.position == start, "Unsafe activation at " + distance);
            }
            float yaw = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
            float Travel() => Vector3.Dot(view.position - eye, dir);
            foreach (float dt in new[] { 1f / 60, .1f })
            {
                view.position = eye;
                Require(Start(camera), "School approach start");
                var sensor = body.gameObject.AddComponent<TavdaWalkProbe>();
                sensor.target = school;
                int contacts = 0;
                for (int i = 0; i < 120 && contacts < 6; i++)
                {
                    sensor.touched = false;
                    Advance(view, yaw, Vector3.forward, Speed * 2, dt);
                    CheckPosition(view);
                    float travel = Travel();
                    Require(travel <= 4.75f && Mathf.Abs(Vector3.Dot(view.position - eye,
                        Vector3.Cross(Vector3.up, dir))) < .06f, "Penetration or lateral drift at " + travel);
                    if (i == 0) Require(Mathf.Abs(travel - Mathf.Min(dt, .05f) * 3.3f) < .003f,
                        "Unexpected sprint speed or time cap");
                    contacts = sensor.touched && (body.collisionFlags & CollisionFlags.Sides) != 0 &&
                        travel >= 4.58f ? contacts + 1 : 0;
                }
                float stop = Travel();
                Require(contacts == 6, $"No sustained school contact at dt {dt}, travel {stop:F4} m");
                for (int i = 0; i < 24; i++)
                {
                    Advance(view, yaw, Vector3.back, Speed, dt);
                    CheckPosition(view);
                }
                Require(stop - Travel() > .5f, "Retreat blocked");
                Debug.Log($"[Walk] {school.name}, dt {dt:F4} s, 6 contacts, clearance {5-stop:F4} m, retreat {stop-Travel():F4} m");
                FinishLeg(retired);
            }
        }
    }
}

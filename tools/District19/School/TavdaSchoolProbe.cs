using System;
using UnityEngine;

namespace Tavda3D
{
    // Copy into an isolated Editor folder for a manual Play Mode check. No startup hooks.
    public static class TavdaSchoolProbe
    {
        const string Prefix = "[School S01] ";
        const string Shell = "q01_g1_school1";
        const float Radius = .32f;
        static readonly Vector3 Out = new Vector3(-.27064483f, 0, .96267927f);

        readonly struct Mark
        {
            public readonly string Name;
            public readonly Vector3 Point;
            public readonly bool Porch;
            public Mark(string name, float x, float y, float z, bool porch = false)
            {
                Name = name;
                Point = new Vector3(x, y, z);
                Porch = porch;
            }
        }

        // Unity world metres. The offline verifier reads these same records.
        static readonly Mark[] Approach = {
            new Mark("Pushkina", -1234.49673f, 35.88111f, -299.69887f),
            new Mark("Path", -1230.87f, 35.99924f, -312.61f),
            new Mark("Gate", -1229.50f, 35.99924f, -316.46f),
            new Mark("Apron", -1226.59790f, 35.99924f, -326.35794f),
            new Mark("Tread1", -1226.39356f, 36.08924f, -327.08477f, true),
            new Mark("Tread2", -1226.29884f, 36.20424f, -327.42170f, true),
            new Mark("Tread3", -1226.20411f, 36.31924f, -327.75864f, true),
            new Mark("Tread4", -1226.10939f, 36.43424f, -328.09558f, true),
            new Mark("Landing", -1225.94835f, 36.56424f, -328.66837f, true),
            new Mark("Porch", -1225.65064f, 36.56424f, -329.72732f, true)
        };

        static readonly Mark[] Grade = {
            Approach[0],
            new Mark("Crest", -1289.96340f, 35.99924f, -315.27940f),
            new Mark("Descent", -1308.45220f, 35.23234f, -320.47300f),
            new Mark("Rabochaya", -1345.43f, 34.40806f, -330.86f)
        };

        static void Require(bool ok, string detail)
        {
            if (!ok) throw new InvalidOperationException(Prefix + "FAIL " + detail);
        }

        static MeshCollider ActiveMesh(Transform tile, string name)
        {
            var part = tile.Find(name);
            var mesh = part ? part.GetComponent<MeshCollider>() : null;
            Require(mesh && mesh.enabled && mesh.gameObject.activeInHierarchy && mesh.sharedMesh &&
                    !mesh.isTrigger && !mesh.convex, "missing active exterior mesh " + name);
            return mesh;
        }

#if UNITY_EDITOR
        [UnityEditor.MenuItem("Tavda 3D/School - Probe gate, porch and Pushkina")]
#endif
        public static void Run()
        {
            Require(Application.isPlaying, "Enter Play Mode in TavdaMain first.");
            var root = UnityEngine.Object.FindFirstObjectByType<TavdaWorldBootstrap>();
            Require(root && root.ActiveGroup && root.ActiveTile && root.ActiveTile.name == "Q01" &&
                    root.ActiveTile.parent == root.ActiveGroup && root.Studies != null, "Q01 not loaded");
            var tile = root.ActiveTile;
            Require(!tile.Find("q01_floor_1").gameObject.activeInHierarchy &&
                    !tile.Find("q01_floor_2").gameObject.activeInHierarchy, "select the exterior");
            var ground = ActiveMesh(tile, "q01_ground");
            var shell = ActiveMesh(tile, Shell);
            Physics.SyncTransforms();
            Debug.Log(Prefix + $"Unity {Application.unityVersion} group={root.ActiveGroup.name} " +
                      $"studies={root.Studies.Enabled}/{root.Studies.Current} vegetation={root.showVegetation} " +
                      $"details={root.showIllustrativeDetails} floor={ground.sharedMesh.name} shell={shell.sharedMesh.name}");
            var probe = new GameObject("S01 temporary controller");
            try
            {
                var cc = probe.AddComponent<CharacterController>();
                cc.height = 1.8f;
                cc.radius = Radius;
                cc.center = Vector3.up * .9f;
                cc.skinWidth = .03f;
                cc.stepOffset = .25f;
                cc.slopeLimit = 45f;
                cc.minMoveDistance = 0;
                new Walk(cc, ground, shell).Test();
            }
            finally
            {
                probe.SetActive(false);
                if (Application.isEditor) UnityEngine.Object.DestroyImmediate(probe);
                else UnityEngine.Object.Destroy(probe);
            }
        }

        sealed class Walk
        {
            readonly CharacterController cc;
            readonly MeshCollider ground, shell;
            Vector3 Feet => cc.transform.position;
            int steps, settles, witnesses, blocks;
            float maxMiss, maxGap, maxJump, distance;

            public Walk(CharacterController cc, MeshCollider ground, MeshCollider shell)
            {
                this.cc = cc;
                this.ground = ground;
                this.shell = shell;
            }

            // Cast only against the actual floor and shell, below the canopy and above the landing.
            RaycastHit Support(Vector3 p)
            {
                var ray = new Ray(new Vector3(p.x, 50f, p.z), Vector3.down);
                if (!ground.Raycast(ray, out var floor, 30f))
                    throw new InvalidOperationException(Prefix + "FAIL missing terrain at " + p.ToString("F4"));
                var low = new Ray(floor.point + .85f * Vector3.up, Vector3.down);
                return shell.Raycast(low, out var top, .85f) && top.point.y > floor.point.y ? top : floor;
            }

            void Spawn(Vector3 start)
            {
                cc.enabled = false;
                cc.transform.position = Support(start).point + Vector3.up * .12f;
                cc.enabled = true;
                Physics.SyncTransforms();
                cc.Move(Vector3.down * .25f);
                Require(cc.isGrounded && Vector3.Distance(Feet, Support(start).point) <= .065f,
                        "bad start " + Feet.ToString("F4"));
            }

            void CheckMark(Mark mark)
            {
                var hit = Support(mark.Point);
                Require(hit.collider == (mark.Porch ? shell : ground) && hit.normal.y > .98f &&
                        Mathf.Abs(hit.point.y - mark.Point.y) <= .005f,
                        $"{mark.Name} expected {mark.Point:F4}, hit {hit.collider.name} at {hit.point:F4}");
                float gap = Feet.y - hit.point.y;
                // At the top tread the capsule can touch the landing lip 0.14 m ahead.
                // sqrt((radius + skin)^2 - 0.14^2) - radius + 0.13 = 0.131 m.
                bool tread = mark.Porch && mark.Point.y < Approach[8].Point.y;
                Require(cc.isGrounded && gap >= -.04f && gap <= (tread ? .14f : .065f),
                        $"{mark.Name} foot gap {gap:F4} m at {Feet:F4}");
                Debug.Log(Prefix + $"{mark.Name} feet={Feet:F4} support={hit.point.y:F4} " +
                          $"{hit.collider.name} triangle={hit.triangleIndex} gap={gap:F4}");
            }

            void Leg(Mark from, Mark to)
            {
                Vector3 delta = to.Point - from.Point;
                delta.y = 0f;
                int n = Mathf.CeilToInt(delta.magnitude / .04f);
                bool stairs = from.Porch || to.Porch;
                for (int i = 1; i <= n; i++)
                {
                    Vector3 target = from.Point + delta * ((float)i / n);
                    var before = Feet;
                    Vector3 command = target - before;
                    command.y = 0;
                    var flags = cc.Move(Vector3.ClampMagnitude(command, .05f) + Vector3.down * .06f);
                    // A descending tread can require a second, strictly vertical contact move.
                    if (!cc.isGrounded && stairs)
                    {
                        flags |= cc.Move(Vector3.down * .15f);
                        settles++;
                    }
                    Vector3 p = Feet;
                    var hit = Support(p);
                    var offset = p - target;
                    offset.y = 0;
                    float miss = offset.magnitude, gap = p.y - hit.point.y, jump = Mathf.Abs(p.y - before.y);
                    if (!cc.isGrounded || (flags & CollisionFlags.Above) != 0 || hit.normal.y < .95f ||
                        (!stairs && hit.collider != ground) || miss > .035f || gap < -.04f ||
                        gap > (stairs ? .18f : .065f) || jump > (stairs ? .21f : .065f))
                        throw new InvalidOperationException(Prefix + $"FAIL {from.Name}->{to.Name} {i}/{n} " +
                            $"feet={p:F4} XZ miss={miss:F4} gap={gap:F4} jump={jump:F4} flags={flags} " +
                            $"grounded={cc.isGrounded} support={hit.collider.name}/{hit.triangleIndex} y={hit.point.y:F4}");
                    maxMiss = Mathf.Max(maxMiss, miss);
                    maxGap = Mathf.Max(maxGap, Mathf.Abs(gap));
                    maxJump = Mathf.Max(maxJump, jump);
                    steps++;
                }
                distance += delta.magnitude;
                CheckMark(to);
            }

            void RoundTrip(Mark[] route)
            {
                for (int i = 1; i < route.Length; i++) Leg(route[i - 1], route[i]);
                for (int i = route.Length - 1; i > 0; i--) Leg(route[i], route[i - 1]);
            }

            // The witness names and positions are also checked against per-material Q01M triangles offline.
            void Face(string name, float x, float y, float z, bool block = false)
            {
                var surface = new Vector3(x, y, z);
                var ray = new Ray(surface + Out * .65f, -Out);
                if (!shell.Raycast(ray, out var hit, .71f) || Mathf.Abs(hit.distance - .65f) > .006f ||
                    Vector3.Dot(hit.normal, Out) < .95f)
                    throw new InvalidOperationException(Prefix + $"FAIL {name} face expected {surface:F4} hit={hit.point:F4}");
                witnesses++;
                Debug.Log(Prefix + $"{name} hit={hit.point:F4} triangle={hit.triangleIndex}");
                if (!block) return;

                // Separate negative controls. Demand progress, then side contact short of the face.
                Spawn(surface + Out * 1.10f);
                bool side = false;
                for (int i = 0; i < 30; i++)
                {
                    var flags = cc.Move(-Out * .04f + Vector3.down * .06f);
                    side |= (flags & CollisionFlags.Sides) != 0;
                }
                var separation = Vector3.Dot(Feet - surface, Out);
                Require(side && cc.isGrounded && separation >= .24f && separation <= .44f,
                        $"{name} block failed at {Feet:F4} separation={separation:F4} side={side}");
                blocks++;
                Debug.Log(Prefix + $"{name} blocked at {separation:F4} m");
            }

            public void Test()
            {
                var gate = Approach[2].Point;
                gate.y = 37.92f;
                var across = Vector3.Cross(Vector3.up, Out);
                foreach (int sign in new[] { -1, 1 })
                {
                    if (!shell.Raycast(new Ray(gate, sign * across), out var post, 2.20f) ||
                        Mathf.Abs(post.distance - 2.15f) > .006f)
                        throw new InvalidOperationException(Prefix + $"FAIL gate side {sign} at {post.distance:F4} m");
                    Debug.Log(Prefix + $"Gate side {sign} clear to {post.distance:F4} m");
                }

                Spawn(Approach[0].Point);
                CheckMark(Approach[0]);
                RoundTrip(Approach);
                RoundTrip(Grade);
                Vector3 returned = Feet;

                Face("WestPost", -1231.68076f, 37.92f, -316.97961f, true);
                Face("EastPost", -1227.36796f, 37.92f, -315.76712f, true);
                Face("FenceHigh", -1226.18747f, 37.57f, -315.49534f, true);
                Face("FenceLow", -1226.57222f, 36.27f, -315.60473f);
                Face("PorchRail", -1224.12002f, 37.23f, -327.78197f);
                Face("Wall", -1229.23072f, 37.39f, -331.77258f);
                Face("Sign", -1227.30037f, 37.94f, -331.02733f);
                Face("Door", -1225.43413f, 37.40f, -330.49747f, true);
                Debug.Log(Prefix + $"PASS {distance:F2} m XZ, {steps} advances, {settles} stair settles, " +
                          $"{witnesses} faces, {blocks} blocks, max XZ miss={maxMiss:F4} m " +
                          $"max support gap={maxGap:F4} m max vertical step={maxJump:F4} m return={returned:F4}");
            }
        }
    }
}

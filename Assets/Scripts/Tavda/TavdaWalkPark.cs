using UnityEngine;

namespace Tavda3D
{
    internal sealed partial class TavdaWalk
    {
        // Desktop review only, with the district study visible. The two routes
        // are independent of the kerb mesh and the camera's live walk instance.
        internal static void ReviewParkKerb(TavdaFreeCameraController camera)
        {
            var floor = camera.Ground;
            var node = camera.Source.ActiveGroup.Find("Q16/Park-entrance/Kerb");
            var kerb = node ? node.GetComponent<MeshCollider>() : null;
            Require(Usable(floor) && Usable(kerb) && kerb.sharedMesh && !kerb.convex &&
                !kerb.attachedRigidbody && !kerb.isTrigger, "Missing static park kerb");

            // tools/Park/entrance.py verge(), way 172869995 from vertex 2 to 1.
            var origin = new Vector3(-631.811251f, 0, -741.313972f);
            var west = new Vector3(-.956306225f, 0, -.292366899f);
            var inward = Vector3.Cross(west, Vector3.up);
            float yaw = Mathf.Atan2(inward.x, inward.z) * Mathf.Rad2Deg;
            var view = camera.transform;
            var saved = view.position;
            bool following = camera.FollowingGround;

            void Traverse(float station, float turn, bool raised)
            {
                var axis = origin + west * station;
                var walk = new TavdaWalk();
                try
                {
                    view.position = axis - inward * 1.2f;
                    Require(walk.Start(camera), $"Park W{station} road start");
                    var body = walk.body;
                    var probe = body.gameObject.AddComponent<TavdaWalkProbe>();
                    probe.target = kerb;
                    var start = body.transform.position;
                    Require(Sample(floor, start, out var initial), "Park road surface");
                    float rest = start.y - initial.point.y;

                    void Cross(int sign, float goal)
                    {
                        float peak = 0;
                        int contacts = 0;
                        for (int i = 0; i < 120; i++)
                        {
                            probe.touched = false;
                            walk.Advance(view, yaw, Vector3.forward * sign, Speed, 1f / 60);
                            var p = body.transform.position;
                            float d = Vector3.Dot(p - axis, inward);
                            Require(Sample(floor, p, out var terrain), "Missing park terrain at " + p);
                            float lift = p.y - terrain.point.y - rest;
                            peak = Mathf.Max(peak, lift);
                            Require(Mathf.Abs(Vector3.Dot(p - axis, west)) < .1f &&
                                Vector3.Distance(view.position, p + Vector3.up * TavdaFreeCameraController.EyeHeight) < .002f,
                                "Park drift or detached camera at " + p);
                            if (raised)
                            {
                                // Keep the entire capsule clear of the rail at +0.72 m.
                                Require(d + body.radius + body.skinWidth < .68f && lift < .20f,
                                    $"Park W{station} rail clearance or excess lift at {p}");
                                if (d > .035f && d < .125f)
                                {
                                    Require(Sample(kerb, p, out var top), "Missing park kerb crest at " + p);
                                    float rise = top.point.y - terrain.point.y;
                                    Require(Mathf.Abs(rise - .14f) < .01f, $"Park kerb height {rise:F4} m");
                                    if (probe.touched && body.isGrounded && Mathf.Abs(lift - rise) < .04f)
                                        contacts++;
                                }
                            }
                            else
                                Require(!probe.touched && !Sample(kerb, p, out _) && Mathf.Abs(lift) < .04f,
                                    $"Park gap obstructed at {p}, lift {lift:F4} m");
                            if (sign * (d - goal) < 0) continue;
                            Require(!raised || contacts > 0,
                                $"Park W{station} dir {sign} no grounded crest contact, peak {peak:F4} m");
                            if (!raised || sign < 0)
                            {
                                walk.CheckPosition(view);
                                Require(Mathf.Abs(lift) < .04f, "Park return above terrain at " + p);
                            }
                            Debug.Log($"[Walk] Park W{station} dir {sign}, crest contacts {contacts}, " +
                                $"peak {peak:F4} m, end lift {lift:F4} m, offset {d:F4} m");
                            return;
                        }
                        Require(false, $"Park W{station} dir {sign} blocked at {body.transform.position}");
                    }

                    Cross(1, turn);
                    Cross(-1, -1.2f);
                    Require(Vector3.Distance(body.transform.position, start) < .1f, "Park road return");
                }
                finally
                {
                    walk.Stop();
                    view.position = saved;
                }
            }

            // Verify both bevels on the west ramp and on the full-height run.
            foreach (float station in new[] { 2.9625f, 6.9f })
            {
                var axis = origin + west * station;
                Require(Sample(kerb,axis + inward * .081f,out var crest), "Missing park crest");
                foreach (float offset in new[] { .0115f, .1505f })
                {
                    var point = axis + inward * offset;
                    Require(Sample(floor,point,out var terrain), "Missing floor under park bevel");
                    float h = camera.Source.Studies.SupportedHeight(point,terrain.point.y);
                    Require(Mathf.Abs(crest.point.y - h - .0034f * 4 / 7) < .0005f,
                        $"Park W{station} bevel support at {offset}: {h:F5}");
                }
            }
            Traverse(6.9f, .28f, true);
            Traverse(0, 1.2f, false);
            Require(camera.Ground == floor && camera.FollowingGround == following && view.position == saved,
                "Park changed camera or ground state");
        }
    }
}

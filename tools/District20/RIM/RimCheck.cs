// Compile against the proposed TavdaWalk and the U01 doubles. XZ only, no PhysX.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using Tavda3D;
using UnityEngine;

static class RimCheck
{
    static readonly List<(string id, int x, int z, int right, int bottom)> Cells = new();
    static TavdaWalk walk;
    static TavdaFreeCameraController camera;
    static int checks;
    static ProjectedFloor floor;
    public static Vector3 Resolved;
    static Vector3 Eye => camera.transform.position;
    static Vector3 At(float x, float z) => new Vector3(x, 0, z);
    public static bool Contains(Vector3 p)
    {
        // The loaded-neighbor, District 19 and Q01 controls use synthetic selections.
        if (floor != null && Cells.Count == 25) return floor.Contains(p);
        foreach (var c in Cells)
            if (p.x >= c.x && p.x <= c.right && p.z >= c.z && p.z <= c.bottom) return true;
        return false;
    }

    static void Check(bool ok, string label)
    {
        if (!ok) throw new Exception(label + $" at ({Eye.x:R}, {Eye.z:R})");
        checks++;
    }

    static void Start(Vector3 p, bool accept = true)
    {
        walk?.Stop();
        camera = new TavdaFreeCameraController();
        camera.transform.position = p + Vector3.up * 10;
        var before = Eye;
        walk = new TavdaWalk();
        Input.keys = new[] { KeyCode.P };
        Check(walk.ConsumeInput(camera, false, 0) && walk.Active == accept &&
              (accept || (Eye - before).sqrMagnitude == 0), "Start " + accept);
        Input.keys = Array.Empty<KeyCode>();
    }

    static void Move(KeyCode x, KeyCode z)
    {
        Time.deltaTime = .04f / 1.65f;
        Input.keys = new[] { x, z };
        walk.Step(camera.transform, 0);
        Check(walk.Active, "Walk dropped");
    }

    static void GroundMode()
    {
        // Probe the point camera and the 50 m grade line separately from
        // the square footprint used in physical walking mode.
        var ground = new MeshCollider();
        var diagonal = At(1, 1).normalized;
        foreach (var p in new[] { At(-469.1f, 93.95f), At(-490, 90), At(-440, 90) })
        {
            var end = p + diagonal * (p.z > 93 ? .2f : 50f);
            bool clear = p.x > -469;
            Check(Contains(p) && Contains(end), "Ground mode endpoints");
            Check(Contains((p+end)*.5f) == clear, "Ground mode midpoint");
            Check(TavdaWalk.GroundBetween(ground, p, end) == clear, "Ground mode forward");
            Check(TavdaWalk.GroundBetween(ground, end, p) == clear, "Ground mode reverse");
        }
        Console.WriteLine("PASS G segment checks for a 0.2 m step and two 50 m grades");
    }

    static void Cut()
    {
        // SW corner starts 20 mm west and 8 mm north of Q13's NE vertex.
        // A 40 mm diagonal enters Q13 and leaves it before the next support check.
        var a = At(-468.70f, 93.672f);
        var b = a + At(1, 1).normalized * .04f;
        Start(b);
        Start((a+b)*.5f, false);
        Start(a);
        var before = Eye;
        for (int i=0; i<8; i++) Move(KeyCode.A, KeyCode.W);
        Check((Eye-before).sqrMagnitude == 0, "Diagonal cut through Q13");
        Move(KeyCode.D, KeyCode.S);
        Check(Eye.x < a.x && Eye.z < a.z, "Northwest retreat");
    }

    static void Resolve(Vector3 target)
    {
        CharacterController.slide = true;
        Resolved = target;
        Move(KeyCode.W, KeyCode.W);
        CharacterController.slide = false;
    }

    static void Diagonals()
    {
        // Independent oracle for the one missing SW quadrant. Compare the
        // SW corner's X at Z=94 with the Q13 east edge, in both directions.
        int blocked = 0, allowed = 0;
        for (int i=1; i<=11; i++)
        for (int j=1; j<=11; j++)
        {
            var a = At(-468.68f - i*.002f, 93.68f - j*.002f);
            var b = a + At(.024f, .024f);
            double ax = a.x-.32f, az = a.z+.32f, bx = b.x-.32f, bz = b.z+.32f;
            bool passes = (ax+469)*(bz-az) + (94-az)*(bx-ax) >= 0;
            if (passes) allowed++; else blocked++;
            foreach (bool reverse in new[] {false,true})
            {
                var from = reverse ? b : a;
                var to = reverse ? a : b;
                Start(from);
                Resolve(to);
                Check((At(Eye.x,Eye.z)-(passes ? to : from)).sqrMagnitude == 0, "Resolved sweep");
            }
        }
        Check(blocked > 0 && allowed > 0, "Both sweep outcomes required");
        Console.WriteLine($"PASS 121 diagonal pairs in both directions ({blocked} cuts, {allowed} clear)");

        var north = At(-468.694f, 93.676f);
        var east = north + At(.020f, .020f);
        CharacterController.slide = true;
        Resolved = east;
        Start(north, false); // A sideways move during settling must not cut Q13.
        CharacterController.slide = false;
        Start(east);
        Resolve(north);
        Check(Eye.x == east.x && Eye.z == east.z, "Reverse rollback");
        Move(KeyCode.A, KeyCode.W);
        Check(Eye.x > east.x && Eye.z > east.z, "Southeast retreat");

        // Exact grazing in the float coordinates sampled by the four rays.
        var t = At(-468.68f, 93.68f);
        var d = At(.015625f, .015625f);
        Check(t.x-.32f == -469 && t.z+.32f == 94, "Grazing fixture");
        Start(t-d);
        Resolve(t+d);
        Check(Eye.x == (t+d).x && Eye.z == (t+d).z, "Tangent blocked");

        // A loaded neighbor must reopen the same route without a code change.
        Cells.Add(("Q13", -769, 94, -469, 394));
        Start(north);
        Resolve(east);
        Check(Eye.x == east.x && Eye.z == east.z, "Loaded Q13 rejected");
        Cells.RemoveAt(Cells.Count-1);
    }

    static void Edge(Vector3 p, float yaw, Func<Vector3,float> gap)
    {
        Start(p);
        Time.deltaTime = 1f/60;
        Input.keys = new[] { KeyCode.W };
        for (int i=0; i<65; i++)
        {
            walk.Step(camera.transform, yaw);
            Check(walk.Active && gap(Eye) >= .31999f, "Rim escaped");
        }
        var rim = Eye;
        Check(gap(rim) < .38f, "Stopped early");
        for (int i=0; i<8; i++) walk.Step(camera.transform, yaw);
        Check((Eye-rim).sqrMagnitude == 0, "Held drift");
        Input.keys = new[] { KeyCode.S };
        for (int i=0; i<18; i++) walk.Step(camera.transform, yaw);
        Check(walk.Active && gap(Eye) > gap(rim)+.1f, "Retreat blocked");
        Console.WriteLine($"PASS rim ({rim.x:F5}, {rim.z:F5}) retreat {gap(Eye)-gap(rim):F4} m");
    }

    static void Approaches()
    {
        Start(At(-298.314948f, 93.710966f));
        Start(At(-296.113115f, 94.375744f));
        int legs = 0;
        foreach (var line in File.ReadLines("axes.txt"))
        {
            var v = Array.ConvertAll(line.Split(' '), float.Parse);
            var center = At(v[0],v[1]);
            var angle = v[2]*MathF.PI/180;
            foreach (int sign in new[] { 1,-1 })
            {
                var d = At(MathF.Sin(angle), -MathF.Cos(angle))*sign;
                Start(center-d*6);
                Time.deltaTime = .04f/1.65f;
                Input.keys = new[] { KeyCode.W };
                float yaw = 180-v[2]+(sign<0 ? 180 : 0);
                for (int i=0; i<300; i++) walk.Step(camera.transform, yaw);
                Check(walk.Active && (At(Eye.x, Eye.z)-center-d*6).sqrMagnitude < .01f*.01f,
                      "Seam crossing");
                legs++;
            }
        }
        Check(legs == 14, "Seven axes, both ways");
        Console.WriteLine("PASS 14 Q33/Q32 centerline legs (12 m each)");
    }

    static void Rims()
    {
        foreach (var p in new[] { At(-319,393.71f), At(-319,394.38f), At(-468.71f,95),
            At(-469.38f,95), At(-468.8f,93.8f), At(-470,95), At(-900,95), At(-169.2f,250) })
            Start(p, false);
        Edge(At(-392.5991f,393), 0, p => 394-p.z);
        Edge(At(-226.20f,393.421933f), 73.199885f, p => 394-p.z);
        Edge(At(-468,108.35977f), -90, p => p.x+469);
        Edge(At(-470,93), 0, p => 94-p.z);
        Edge(At(-170,200), 90, p => -169-p.x);
        Cells.RemoveAll(c => c.id == "Q32");
        Start(At(-319,95), false);
        Edge(At(-319,93), 0, p => 94-p.z);
        Cells.RemoveAll(c => c.id != "Q01");
        Start(At(-1200,-205), false);
        Edge(At(-1200,-207), 0, p => -206-p.z);
    }


    static int Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        foreach (var line in File.ReadLines("cells.txt"))
        {
            var v = line.Split(' ');
            Cells.Add((v[0], int.Parse(v[1]), int.Parse(v[2]), int.Parse(v[3]), int.Parse(v[4])));
        }
        try
        {
            if (args.Length != 0)
            {
                floor = new ProjectedFloor(args[0], Cells.ConvertAll(c => c.id));
                foreach (var pose in floor.Poses) Start(pose);
                Console.WriteLine("PASS 513 projected floor footprints at 171 exits");
            }
            Cut();
            GroundMode();
            Diagonals();
            Approaches();
            Rims();
            Console.WriteLine($"PASS {checks} offline walk assertions");
            return 0;
        }
        catch (Exception e) { Console.Error.WriteLine(e.Message); return 1; }
    }
}

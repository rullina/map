using System;
using System.Collections;
using System.IO;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Tavda3D
{
    public sealed partial class TavdaDriveTrial
    {
        // Explicit Win64 regression mode. All input passes through Advance,
        // exactly as in the desktop loop. The check never writes a pose during a run.
        IEnumerator Review()
        {
            Application.runInBackground = true;
            Application.wantsToQuit += AllowReviewExit;
            Application.quitting += ReportReviewExit;
            string dir = Path.Combine(Path.GetDirectoryName(Application.consoleLogPath), "Traction");
            Directory.CreateDirectory(dir);
            var steps = Exercise(dir);
            string fault = null;
            void Watch(string message, string trace, LogType type)
            {
                if (type == LogType.Exception || type == LogType.Error || type == LogType.Assert)
                    fault ??= message;
            }
            Application.logMessageReceived += Watch;
            try
            {
                while (fault == null)
                {
                    try { if (!steps.MoveNext()) break; }
                    catch (Exception e) { fault = e.ToString(); break; }
                    yield return steps.Current;
                }
            }
            finally
            {
                Application.logMessageReceived -= Watch;
                (steps as IDisposable)?.Dispose();
            }
            File.WriteAllText(Path.Combine(dir, "result.txt"), fault ?? "PASS");
            Debug.Log("[Drive] " + (fault ?? "PASS"));
            Debug.Log("[Drive] Requesting process exit");
            Application.Quit(fault == null ? 0 : 25);
        }

        static bool AllowReviewExit()
        {
            Debug.Log("[Drive] wantsToQuit");
            return true;
        }

        static void ReportReviewExit()
        {
            Debug.Log("[Drive] quitting");
        }

        static void Frame(string path)
        {
            var image = ScreenCapture.CaptureScreenshotAsTexture();
            try
            {
                if (!image || image.width != Screen.width || image.height != Screen.height)
                    throw new InvalidOperationException("Missing drive framebuffer");
                File.WriteAllBytes(path + ".png", image.EncodeToPNG());
            }
            finally { if (image) Destroy(image); }
        }

        IEnumerator Exercise(string dir)
        {
            double deadline = Time.realtimeSinceStartupAsDouble + 40;
            while (!UnityEngine.Rendering.SplashScreen.isFinished)
            {
                if (Time.realtimeSinceStartupAsDouble > deadline)
                    throw new TimeoutException("Drive splash");
                yield return null;
            }
            yield return null;
            if (physics == Physics.defaultPhysicsScene || scene != car.gameObject.scene ||
                surface.Floor.sharedMesh != surface.Floor.GetComponent<MeshFilter>().sharedMesh)
                throw new InvalidOperationException("Drive surface isolation");
            var failures = new System.Collections.Generic.List<string>();
            using (var log = new StreamWriter(Path.Combine(dir,"drive.csv")))
            {
                log.WriteLine("route,step,x,y,z,speed_mps,front_N,drop_m,slip_mps,support,stuck");
                // Run the trap twice, separated by a real reset and bypass.
                foreach (int trial in new[] {0,1,2,3,2})
                {
                    bool repeat = trial == 2 && File.Exists(Path.Combine(dir,"Trench.png"));
                    Restart(trial);
                    bool touched = false, stuck = false;
                    float maxDrop = 0, contactZ = 0, lipDrop = 0, lipRise = 0;
                    for (int tick = 1; tick <= (trial == 2 ? 920 : 620); ++tick)
                    {
                        car.Advance(physics,1);
                        if (car.Supported && !touched) contactZ = Local.z;
                        touched |= car.Supported;
                        stuck |= car.Stuck;
                        maxDrop = Mathf.Max(maxDrop, car.AxleDrop);
                        // Ignore initial acceleration and measure the front axle only at the bowl.
                        if (Mathf.Abs(Local.z + 1.275f) <= .6f)
                        {
                            lipDrop = Mathf.Max(lipDrop, car.AxleDrop);
                            lipRise = Mathf.Max(lipRise, -car.AxleDrop);
                        }
                        if (tick % 5 == 0)
                            log.WriteLine(FormattableString.Invariant(
                                $"{trial},{tick},{Local.x:F5},{Local.y:F5},{Local.z:F5},{car.Speed:F5},{car.FrontLoad:F2},{car.AxleDrop:F5},{car.SpinSlip:F3},{car.Supported},{car.Stuck}"));
                        if ((trial == 1 && tick == 312) || (trial == 2 && tick == 130 && !repeat))
                        {
                            pose = trial == 1 ? 2 : 3;
                            Aim();
                            yield return null;
                            yield return new WaitForEndOfFrame();
                            Frame(Path.Combine(dir,trial == 1 ? "Hole" : "Plan"));
                        }
                        if ((tick & 127) == 0) yield return null;
                    }
                    Debug.Log(FormattableString.Invariant(
                        $"[Drive] route={trial} z={Local.z:F3} v={car.Speed:F3} load={car.FrontLoad:F0} maxDrop={maxDrop:F4} lipDrop={lipDrop:F4} lipRise={lipRise:F4} peakRise={car.PeakRise:F4} contact={touched} at={contactZ:F3} stuck={car.Stuck}"));
                    if (car.PeakRise > .09f) failures.Add("Wheel clearance " + trial);
                    if (trial == 2)
                    {
                        if (!touched || !car.Stuck || car.TravelWhileHeld > .08f || Math.Abs(Local.z + 1.275f) > .85f)
                            failures.Add("No sustained high centre");
                        if (!repeat)
                        {
                            string[] names = {"Trench","Body","Wheel","Overview"};
                            for (pose = 0; pose < 4; ++pose)
                            {
                                Aim();
                                yield return null;
                                yield return new WaitForEndOfFrame();
                                Frame(Path.Combine(dir,names[pose]));
                            }
                        }
                        car.Advance(physics,-1);
                        if (car.Stuck) failures.Add("Reverse keeps stuck flag");
                    }
                    else
                    {
                        if (stuck || touched || Local.z < 3 || Local.z > 8 || car.Speed < 1 ||
                            (trial == 1 && (lipDrop < .006f || lipRise < .006f)) ||
                            (trial != 1 && (lipDrop > .001f || lipRise > .001f))) failures.Add("Travel " + trial);
                        if (trial == 3)
                        {
                            pose = 1;
                            Aim();
                            yield return null;
                            yield return new WaitForEndOfFrame();
                            Frame(Path.Combine(dir,"Bypass"));
                        }
                    }
                }
            }
            // Stop from low-gear cruise in both directions. From z=-7 a 1.7 s
            // reverse run would cross the normal reset boundary and put the rear
            // axle on the taper. Check every step, including the stopping distance.
            foreach (int direction in new[] { -1, 1 })
            {
                Restart(0);
                bool escaped = false;
                int ticks = direction < 0 ? 100 : 170;
                for (int n = 0; n < ticks; ++n)
                {
                    car.Advance(physics,direction);
                    escaped |= OutsideLane;
                }
                float start = Local.z, speed = car.Speed;
                if ((start + 7) * direction <= 1 || speed < 2 || car.Stuck)
                    failures.Add("Brake approach " + direction);
                float peakTravel = 0;
                for (int n = 0; n < 110; ++n)
                {
                    car.Advance(physics,0,0,true);
                    escaped |= OutsideLane;
                    peakTravel = Mathf.Max(peakTravel, Mathf.Abs(Local.z - start));
                }
                Debug.Log(FormattableString.Invariant(
                    $"[Drive] brake={direction} z0={start:F3} z1={Local.z:F3} v0={speed:F4} v1={car.Speed:F4} distance={peakTravel:F4} outside={escaped}"));
                if (escaped || car.Speed > .05f || peakTravel > .55f)
                    failures.Add("Brake " + direction);
            }
            Restart(0);
            for (int n = 0; n < 140; ++n) car.Advance(physics,1,.4f);
            if (Local.x < TavdaDriveSurface.Track + .045f) failures.Add("Steering");
            Leave();
            if (!flight.enabled || !world.enabled || !rooms.enabled || view.transform.position != oldEye ||
                view.transform.rotation != oldLook || view.fieldOfView != oldFov ||
                world.Studies.Enabled != wasStudy || car.gameObject.activeSelf ||
                surface.Floor.gameObject.activeSelf) failures.Add("Restore");
            // Complete the independent physics world's lifetime while the
            // main loop is still advancing. Normal F7 returns reuse the lane.
            var release = SceneManager.UnloadSceneAsync(scene);
            if (release == null) throw new InvalidOperationException("Cannot unload drive scene");
            yield return release;
            if (scene.IsValid() && scene.isLoaded)
                throw new InvalidOperationException("Drive scene still loaded");
            Debug.Log("[Drive] Test scene unloaded");
            yield return null;
            if (failures.Count > 0) throw new InvalidOperationException(string.Join(" / ",failures));
        }
    }
}

#if UNITY_STANDALONE_WIN && !UNITY_EDITOR
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.Profiling;
using UnityEngine.Rendering;
using Stopwatch = System.Diagnostics.Stopwatch;

namespace Tavda3D
{
    // Separate Player process. No scene component, camera renders, screenshots or pacing changes.
    public static class TavdaPerformanceReview
    {
        const int First = 8, Warmup = 60, Steady = 300;

        internal static bool Requested(string[] args)
        {
            return Array.IndexOf(args, "-perfTavda") >= 0 &&
                   Array.IndexOf(args, "-verifyTavda") < 0 &&
                   Array.IndexOf(args, "-checkKirova") < 0 &&
                   Array.IndexOf(args, "-checkEast") < 0;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void OnLoad()
        {
            if (IntPtr.Size != 8 || !Requested(Environment.GetCommandLineArgs())) return;
            var world = UnityEngine.Object.FindFirstObjectByType<TavdaWorldBootstrap>();
            if (world && world.isActiveAndEnabled && !Application.isBatchMode &&
                SystemInfo.graphicsDeviceType != GraphicsDeviceType.Null)
                world.StartCoroutine(Run(world));
            else Fail("Requires TavdaMain in a visible Win64 Player");
        }

        static void Fail(string reason)
        {
            Debug.LogError("[Performance] FAIL " + reason);
            Application.Quit(1);
        }

        static void Require(bool ok, string reason)
        {
            if (!ok) throw new InvalidOperationException(reason);
        }

        [Serializable]
        sealed class Report
        {
            public string schema = "tavda-perf-v1", utc = DateTime.UtcNow.ToString("O");
            public string unity = Application.unityVersion, build = Application.buildGUID;
            public string os = SystemInfo.operatingSystem, cpu = SystemInfo.processorType;
            public int threads = SystemInfo.processorCount, ramMB = SystemInfo.systemMemorySize;
            public string gpu = SystemInfo.graphicsDeviceName, driver = SystemInfo.graphicsDeviceVersion;
            public int vramMB = SystemInfo.graphicsMemorySize;
            public string api = SystemInfo.graphicsDeviceType.ToString(), mode = Screen.fullScreenMode.ToString();
            public int width = Screen.width, height = Screen.height;
            public int quality = QualitySettings.GetQualityLevel(), vSync = QualitySettings.vSyncCount;
            public int targetFps = Application.targetFrameRate, cells;
            public bool development = Debug.isDebugBuild, frameTiming = FrameTimingManager.IsFeatureEnabled();
            public int first = First, warmup = Warmup, steady = Steady;
            public View[] views;
        }

        [Serializable]
        internal sealed class View
        {
            public string id;
            public int study, parcel = -1;
            public Vector3 position, forward;
            public float fov;
            public double[] wallMs = new double[First + Warmup + Steady];
            public List<double> cpuMs = new List<double>(Steady), gpuMs = new List<double>(Steady);
            public long allocatedBytes, reservedBytes, drawCalls, batches, triangles;

            [NonSerialized] public TavdaTeleportPoint point;

            public View(string id, int study, TavdaTeleportPoint point)
            {
                this.id = id;
                this.study = study;
                this.point = point;
            }
        }

        static View[] Route(TavdaFreeCameraController flight, TavdaStudies studies)
        {
            TavdaTeleportPoint Named(string name) => flight.teleportPoints.Single(p => p.Name == name);
            TavdaTeleportPoint Shot(Vector3 eye, Vector3 at, float fov) => new TavdaTeleportPoint {
                Position = eye, LookTarget = at, VerticalFieldOfView = fov
            };
            var route=new List<View> {
                new View("Later", 3, Named("Kirova · 59 · June 2024")),
                new View("Opening", 1, Named("Kirova · 59 · June 2019"))
            };
            for (int i=0;i<studies.ParcelCount;i++)
                route.Add(new View(studies.ParcelId(i),studies.ParcelFrame(i),default) { parcel=i });
            route.Add(new View("RearSchool", 0, Shot(new Vector3(-1210,43,-375), new Vector3(-1217,42,-354), 38)));
            route.Add(new View("SchoolCars", 0, Named("Survey · School parking")));
            route.Add(new View("Gate", 0, Shot(new Vector3(-1228.13f,38.49f,-329.11f), new Vector3(-1227.30f,37.97f,-331.01f), 36)));
            route.Add(new View("District", 0, Named("Survey · Full district")));
            return route.ToArray();
        }

        static IEnumerator Run(TavdaWorldBootstrap world)
        {
            string fault = null;
            void Watch(string message, string stack, LogType kind)
            {
                if (kind == LogType.Exception || kind == LogType.Error || kind == LogType.Assert)
                    fault ??= message;
            }
            Application.logMessageReceived += Watch;
            try
            {
                using var steps = Sample(world);
                while (fault == null)
                {
                    try { if (!steps.MoveNext()) break; }
                    catch (Exception e) { fault = e.ToString(); break; }
                    yield return steps.Current;
                }
            }
            finally { Application.logMessageReceived -= Watch; }
            if (fault != null) Fail(fault);
            else
            {
                Debug.Log("[Performance] COMPLETE");
                Application.Quit(0);
            }
        }

        // A missing or inactive counter has no measurement. Never report it as zero.
        static ProfilerRecorder Counter(string name)
        {
            try { return ProfilerRecorder.StartNew(ProfilerCategory.Render, name, 1); }
            catch (ArgumentException) { return default; }
            catch (InvalidOperationException) { return default; }
            catch (NotSupportedException) { return default; }
        }

        static long Last(ProfilerRecorder counter) =>
            counter.Valid && counter.IsRunning && counter.Count > 0 ? Positive(counter.LastValue) : -1;

        static long Positive(long value) => value > 0 ? value : -1;

        // Read asynchronous results as independent steady-window observations.
        // Ignore repeated/backwards timestamps and drain eight fresh results after warmup.
        internal sealed class Timings
        {
            readonly FrameTiming[] buffer = new FrameTiming[1];
            ulong latest;
            int advances;

            public void BeginView() => advances = 0;

            public void Poll(View view, int index)
            {
                FrameTimingManager.CaptureFrameTimings();
                if (FrameTimingManager.GetLatestTimings(1, buffer) > 0) Observe(view, index, buffer[0]);
            }

            internal void Observe(View view, int index, FrameTiming value)
            {
                if (value.frameStartTimestamp <= latest) return;
                latest = value.frameStartTimestamp;
                if (index < First + Warmup || ++advances <= 8) return;
                Add(view.cpuMs, value.cpuFrameTime);
                Add(view.gpuMs, value.gpuFrameTime);
            }

            static void Add(List<double> values, double ms)
            {
                if (ms > 0 && !double.IsInfinity(ms)) values.Add(ms);
            }
        }

        static IEnumerator<object> Sample(TavdaWorldBootstrap world)
        {
            string dir = Path.GetDirectoryName(Application.consoleLogPath);
            Require(!string.IsNullOrEmpty(dir), "Supply an absolute -logFile path");
            string file = Path.Combine(dir, "TavdaPerformance.json");
            Require(!File.Exists(file), "Use a fresh log directory");
            yield return null;
            double deadline = Time.realtimeSinceStartupAsDouble + 30;
            while (!SplashScreen.isFinished || !Application.isFocused)
            {
                Require(Time.realtimeSinceStartupAsDouble < deadline, "Splash or focus timeout");
                yield return null;
            }
            yield return null;
            var camera = Camera.main;
            var flight = camera.GetComponent<TavdaFreeCameraController>();
            Require(flight.DistrictLoaded && world.ActiveGroup && world.Kirova && world.Studies.Current == 1 &&
                    world.Studies.Enabled && world.Detailed && world.EastDetailed && world.NeighborhoodDetail &&
                    world.showVegetation && world.showIllustrativeDetails && world.Studies.ActiveParcel < 0, "Expected default district opening");

            var report = new Report { cells = world.ActiveGroup.childCount, views = Route(flight, world.Studies) };
            var mode = Screen.fullScreenMode;
            var timings = new Timings();
            using var draws = Counter("Draw Calls Count");
            using var batches = Counter("Batches Count");
            using var triangles = Counter("Triangles Count");
            Require(OnDemandRendering.renderFrameInterval == 1, "Expected every frame to render");
            yield return null;
            foreach (var view in report.views)
            {
                Require(Application.isFocused && !Input.anyKey && !Input.anyKeyDown, "Focus lost or input detected");
                timings.BeginView();
                int frame = Time.frameCount;
                long previous = Stopwatch.GetTimestamp();
                if (view.parcel >= 0)
                    flight.MoveTo(world.Studies.InspectParcel(view.parcel));
                else
                {
                    world.SetStudy(true, view.study);
                    flight.MoveTo(view.point);
                }
                view.position = camera.transform.position;
                view.forward = camera.transform.forward;
                view.fov = camera.fieldOfView;
                for (int i = 0; i < view.wallMs.Length; i++)
                {
                    if (report.frameTiming) timings.Poll(view, i);
                    yield return null;
                    long now = Stopwatch.GetTimestamp();
                    frame++;
                    Require(now > previous && Time.frameCount == frame, "Invalid frame interval");
                    view.wallMs[i] = (now - previous) * 1000.0 / Stopwatch.Frequency;
                    previous = now;
                    Require(Application.isFocused && !Input.anyKey && !Input.anyKeyDown &&
                            Screen.width == report.width && Screen.height == report.height &&
                            Screen.fullScreenMode == mode, "Focus, input or display changed");
                    Require(camera.isActiveAndEnabled && flight.isActiveAndEnabled && world.isActiveAndEnabled &&
                            camera.transform.position == view.position && camera.transform.forward == view.forward &&
                            camera.fieldOfView == view.fov && world.Studies.Current == view.study &&
                            world.Studies.ActiveParcel == view.parcel && world.Studies.Enabled && !world.Daylight.Active, "View changed");
                }
                view.allocatedBytes = Positive(Profiler.GetTotalAllocatedMemoryLong());
                view.reservedBytes = Positive(Profiler.GetTotalReservedMemoryLong());
                view.drawCalls = Last(draws);
                view.batches = Last(batches);
                view.triangles = Last(triangles);
                yield return null;
            }
            string pending = file + ".partial";
            using (var stream = new FileStream(pending, FileMode.CreateNew, FileAccess.Write))
            using (var writer = new StreamWriter(stream)) writer.Write(JsonUtility.ToJson(report));
            File.Move(pending, file);
        }
    }
}
#endif

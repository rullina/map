using System;
using UnityEngine;
using static Tavda3D.TavdaPerformanceReview;

// Pure methods only. Compile alongside the Win64 sources, outside Assets.
static class PerformanceChecks
{
    static void Check(bool ok, string reason)
    {
        if (!ok) throw new Exception(reason);
    }

    static void Main()
    {
        const string flag = "-perfTavda";
        Check(Requested(new[] { "Tavda.exe", flag }), "opt-in");
        Check(!Requested(Array.Empty<string>()) && !Requested(new[] { "-perfTavdaX" }), "default off");
        foreach (string other in new[] { "-verifyTavda", "-checkEast", "-checkKirova" })
            Check(!Requested(new[] { other }) && !Requested(new[] { flag, other }) &&
                  !Requested(new[] { other, flag }), other);

        var view = new View("sample", 0, default);
        var timings = new Timings();
        void Add(int index, ulong stamp, double gpu, double cpu = 6)
        {
            timings.Observe(view, index, new FrameTiming {
                frameStartTimestamp = stamp, cpuFrameTime = cpu, gpuFrameTime = gpu
            });
        }
        for (int i = 0; i < 76; i++) Add(i, (ulong)i + 1, 1);
        Check(view.wallMs.Length == 368 && view.cpuMs.Count == 0 && view.gpuMs.Count == 0, "windows");
        Add(76, 77, 0);
        Add(77, 78, -1);
        Add(78, 79, double.NaN);
        Add(79, 80, double.PositiveInfinity);
        Add(80, 80, 5);
        Add(81, 79, 6);
        Add(82, 0, 7);
        Check(view.gpuMs.Count == 0 && view.cpuMs.Count == 4, "invalid or stale GPU");
        Add(83, 81, 4.5, 0);
        Check(view.gpuMs.Count == 1 && view.gpuMs[0] == 4.5 && view.cpuMs.Count == 4, "independent counts");
        timings.BeginView();
        for (int i = 0; i < 9; i++) Add(68 + i, 81 + (ulong)i, 9);
        Check(view.gpuMs.Count == 1, "view boundary and old timestamp");
        Add(77, 90, 8);
        Check(view.gpuMs.Count == 2 && view.gpuMs[1] == 8, "new window");
        Console.WriteLine("PASS flags, boundaries, sample validity, deduplication and view change");
    }
}
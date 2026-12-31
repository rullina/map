#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using Tavda3D;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// Explicit batch entry point. Never schedule tests when an owner opens the project.
[InitializeOnLoad]
public static class MapReviewRunner
{
    const string Key = "Tavda.MapReviewRunner";
    enum Phase { Idle, Starting, Entering, Desktop, Release, Sweep, Exiting }
    static Phase State
    {
        get => (Phase)SessionState.GetInt(Key, 0);
        set => SessionState.SetInt(Key, (int)value);
    }
    static double start;
    static int lastFrame;
    static AsyncOperation sweep;
    static IEnumerator<int> stages;
    static string Output => Path.Combine(Path.GetDirectoryName(Application.consoleLogPath), "Review");

    static MapReviewRunner()
    {
        if (Application.isBatchMode && Array.IndexOf(Environment.GetCommandLineArgs(), "MapReviewRunner.Run") >= 0)
            EditorApplication.update += Poll;
    }

    public static void Run()
    {
        if (!Application.isBatchMode || EditorApplication.isPlayingOrWillChangePlaymode)
            throw new InvalidOperationException("Start in batch mode outside Play.");
        if (Directory.Exists(Output)) throw new InvalidOperationException("Use an empty log directory.");
        // Keep the full district review from competing with idle import processes.
        AssetDatabase.DesiredWorkerCount = 1;
        AssetDatabase.ForceToDesiredWorkerCount();
        start = EditorApplication.timeSinceStartup;
        State = Phase.Starting;
    }

    static void Stop(int code)
    {
        SessionState.SetInt(Key + ".exit", code);
        State = Phase.Exiting;
        try { stages?.Dispose(); }
        finally
        {
            stages = null;
            if (EditorApplication.isPlayingOrWillChangePlaymode) EditorApplication.ExitPlaymode();
        }
    }

    static void Poll()
    {
        if (State == Phase.Idle || EditorApplication.isCompiling) return;
        if (State == Phase.Exiting)
        {
            if (!EditorApplication.isPlayingOrWillChangePlaymode && !EditorApplication.isPlaying)
            {
                State = Phase.Idle;
                EditorApplication.Exit(SessionState.GetInt(Key + ".exit", 1));
            }
            return;
        }
        try
        {
            if (State == Phase.Starting)
            {
                // Finish pending import and Editor search initialization before entering Play.
                if (EditorApplication.isUpdating || EditorApplication.timeSinceStartup - start < 3) return;
                EditorSceneManager.OpenScene("Assets/Scenes/TavdaMain.unity");
                State = Phase.Entering;
                EditorApplication.EnterPlaymode();
                return;
            }
            if (!EditorApplication.isPlaying || !Application.isPlaying || Time.frameCount < 4) return;
            if (State == Phase.Entering)
            {
                Application.runInBackground = true;
                start = EditorApplication.timeSinceStartup;
                State = Phase.Desktop;
                Debug.Log("[MapReviewRunner] Begin desktop");
                TavdaDesktopReview.Begin();
                return;
            }
            if (EditorApplication.timeSinceStartup - start > 1500) throw new TimeoutException("District review");
            if (State == Phase.Desktop)
            {
                string verdict = Path.Combine(Output, "result.txt");
                if (!File.Exists(verdict)) return;
                if (File.ReadAllText(verdict).Trim() != "PASS") { Stop(2); return; }
                stages = TavdaDistrictCheck.Stages().GetEnumerator();
                State = Phase.Release;
                lastFrame = Time.frameCount;
                return;
            }
            if (State == Phase.Release)
            {
                // Destroy() takes effect after the current frame, before the next render.
                if (Time.frameCount <= lastFrame + 1) return;
                GC.Collect();
                sweep = Resources.UnloadUnusedAssets();
                State = Phase.Sweep;
                return;
            }
            if (State != Phase.Sweep || !sweep.isDone) return;
            GC.Collect();
            if (stages.MoveNext())
            {
                Debug.Log($"[MapReviewRunner] Rebuild stage {stages.Current} completed");
                lastFrame = Time.frameCount;
                State = Phase.Release;
                return;
            }
            File.WriteAllText(Path.Combine(Output, "district.txt"), "PASS");
            Debug.Log("[MapReviewRunner] Desktop and district passed");
            Stop(0);
        }
        catch (Exception error)
        {
            Debug.LogException(error);
            Stop(3);
        }
    }
}
#endif

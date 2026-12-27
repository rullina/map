# Run in a fresh PowerShell 7 process. Compile pure C# branches in memory.
param([Parameter(Mandatory)][string]$Map)
$ErrorActionPreference = 'Stop'
$source = Get-Content -LiteralPath "$Map/Assets/Scripts/Tavda/TavdaPerformanceReview.cs" -Raw
function Get-ReviewSnippet([string]$Start, [string]$End) {
    $i = $source.IndexOf($Start, [StringComparison]::Ordinal)
    $j = $source.IndexOf($End, $i, [StringComparison]::Ordinal)
    if ($i -lt 0 -or $j -le $i) { throw "Cannot locate $Start" }
    return $source.Substring($i, $j-$i)
}
$request = Get-ReviewSnippet 'internal static bool Requested' '[RuntimeInitializeOnLoadMethod'
$constants = Get-ReviewSnippet 'const int First' 'internal static bool Requested'
$state = Get-ReviewSnippet 'ulong latest;' 'public void Poll'
$observe = Get-ReviewSnippet 'internal void Observe' 'static IEnumerator<object> Sample'
# Only the data fields touched by Observe are needed. The final brace in $observe closes Timings.
Add-Type -TypeDefinition @"
using System;
using System.Collections.Generic;
public static class OfflineChecks {
    $constants
    $request
    internal class View {
        public List<double> cpuMs = new List<double>(), gpuMs = new List<double>();
    }
    internal struct FrameTiming {
        public ulong frameStartTimestamp;
        public double cpuFrameTime, gpuFrameTime;
    }
    internal class Timings {
        $state
        $observe

    static void Require(bool ok, string why) { if (!ok) throw new Exception(why); }
    public static string Test() {
        const string perf = "-perfTavda";
        Require(!Requested(new string[0]) && !Requested(new[]{perf+"X"}) && Requested(new[]{perf}), "opt-in");
        foreach (var flag in new[]{"-verifyTavda","-checkKirova","-checkEast"})
            Require(!Requested(new[]{perf,flag}) && !Requested(new[]{flag,perf}), flag);
        var v = new View();
        var t = new Timings();
        void Send(int i, ulong stamp, double cpu=.125, double gpu=.0625) {
            t.Observe(v,i,new FrameTiming{ frameStartTimestamp=stamp, cpuFrameTime=cpu, gpuFrameTime=gpu });
        }
        t.BeginView();
        for (int i=0; i<First+Warmup+Steady; ++i) Send(i, (ulong)i+1);
        Require(v.cpuMs.Count==292 && v.gpuMs.Count==292 && v.cpuMs[0]==.125 && v.gpuMs[291]==.0625, "steady");
        t.BeginView();
        v = new View();
        Send(68,368);
        Send(69,0);
        for (int i=0;i<8;++i) Send(70+i,369+(ulong)i);
        Require(v.cpuMs.Count==0 && v.gpuMs.Count==0, "drain after stale records");
        Send(78,377,.125,0);
        Send(79,377,.125,.0625);
        Send(80,376);
        Require(v.cpuMs.Count==1 && v.gpuMs.Count==0,"late GPU or duplicate");
        Send(81,378,double.NaN,.03125);
        Send(82,379,double.PositiveInfinity,-1);
        Send(83,380,0,double.NaN);
        Send(84,381,-.5,double.PositiveInfinity);
        Require(v.cpuMs.Count==1 && v.gpuMs.Count==1 && v.gpuMs[0]==.03125,"per-channel validity");
        return "PASS exact flags, 292 fresh pairs, cross-view watermark, drain, duplicate and late GPU, short and invalid values";
    }
}
"@
[OfflineChecks]::Test()
$desktop = Get-Content "$Map/Assets/Scripts/Tavda/TavdaDesktopReview.cs" -Raw
$probes = [regex]::Matches($desktop, '\("([A-Z0-9]+-\d+)",\d+,new Vector3') | ForEach-Object { $_.Groups[1].Value }
$ids = (Get-Content "$Map/Assets/StreamingAssets/Details/parcels.json" -Raw | ConvertFrom-Json).objects.id
if (Compare-Object $probes $ids) { throw "Desktop probe IDs differ from catalogue" }
Write-Output "PASS $($ids.Count) desktop probe IDs match catalogue"
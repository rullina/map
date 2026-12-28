# Compile offline in a fresh scratch directory. The Player and Editor remain closed.
param(
    [Parameter(Mandatory)] [string]$Data,
    [Parameter(Mandatory)] [string]$Scratch,
    [string]$Base = "$PSScriptRoot/../../.."
)
$ErrorActionPreference = "Stop"
$data = (Resolve-Path -LiteralPath $Data).Path
$base = (Resolve-Path -LiteralPath $Base).Path
$out = (New-Item -ItemType Directory -Path $Scratch).FullName
$env:DOTNET_CLI_HOME = $out
$env:DOTNET_CLI_TELEMETRY_OPTOUT = "1"
$env:DOTNET_PROCESSOR_COUNT = "1"
$env:TEMP = $out
$env:TMP = $out
$mono="$data/MonoBleedingEdge/lib/mono/unityjit-win32"
$managed="$data/PlaybackEngines/WindowsStandaloneSupport/Variations/win64_player_nondevelopment_mono/Data/Managed"
$refs=@("$mono/mscorlib.dll","$mono/System.dll","$mono/System.Core.dll","$mono/System.IO.Compression.dll","$mono/System.IO.Compression.FileSystem.dll","$mono/Facades/netstandard.dll") + (Get-ChildItem "$managed/UnityEngine*.dll").FullName
$files = (Get-ChildItem "$base/Assets/Scripts/Tavda/*.cs" -Exclude TavdaMapView.cs,TavdaPerformanceReview.cs).FullName
$files += (Resolve-Path "$PSScriptRoot/../../../Assets/Scripts/Tavda/TavdaPerformanceReview.cs").Path
$opts=@('/nologo','/preferreduilang:en-US','/target:library','/nostdlib+','/langversion:9','/utf8output','/nowarn:0649','/warnaserror+','/parallel-') + ($refs | ForEach-Object { "/r:$_" })
& "$data/NetCoreRuntime/dotnet.exe" "$data/DotNetSdkRoslyn/csc.dll" @opts /define:UNITY_STANDALONE_WIN "/out:$out/Player.dll" @files
if ($LASTEXITCODE) {throw 'Win64 source preflight failed'}
& "$data/NetCoreRuntime/dotnet.exe" "$data/DotNetSdkRoslyn/csc.dll" @opts '/define:UNITY_STANDALONE_WIN,UNITY_EDITOR' "/out:$out/Excluded.dll" @files
if ($LASTEXITCODE) {throw 'Editor exclusion preflight failed'}
Write-Output "PASS Win64 compilation and editor exclusion compile"
$tests=$opts | Where-Object {$_ -ne '/target:library'}
& "$data/NetCoreRuntime/dotnet.exe" "$data/DotNetSdkRoslyn/csc.dll" @tests /define:UNITY_STANDALONE_WIN /target:exe "/out:$out/Checks.exe" @files "$PSScriptRoot/PerformanceChecks.cs"
if ($LASTEXITCODE) {throw 'Pure test compile failed'}
$env:MONO_PATH=$managed
& "$data/MonoBleedingEdge/bin/mono.exe" "$out/Checks.exe"
if ($LASTEXITCODE) {throw 'Pure test failed'}

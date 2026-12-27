# Offline. Pass -Base for a staged overlay or omit for the integrated project.
param(
    [string]$Base,
    [string]$Data='D:/Unity/Editors/6000.3.30f1/Editor/Data',
    [Parameter(Mandatory)][string]$Work
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath "$PSScriptRoot/../../..").Path
$stage="$root/Assets/Scripts/Tavda"
$compare=[bool]$Base
if (!$Base) { $Base=$root }
$Base=(Resolve-Path -LiteralPath $Base).Path
$src="$Base/Assets/Scripts/Tavda"
$Work=(New-Item -Force -ItemType Directory -Path $Work).FullName
$dotnet="$Data/NetCoreRuntime/dotnet.exe"
$csc="$Data/DotNetSdkRoslyn/csc.dll"
$env:DOTNET_PROCESSOR_COUNT='1'
$opts=@('/noconfig','/nologo','/nostdlib','/langversion:9','/preferreduilang:en-US')
$refs=@("$Data/NetStandard/ref/2.1.0/netstandard.dll") + (Get-ChildItem "$Data/Managed/UnityEngine/UnityEngine.*Module.dll").FullName
# TavdaMapView alone needs the URP package. Compile the other runtime files as one assembly.
function Build-TavdaRuntime([string]$label,[string[]]$files) {
    $log=@(& $dotnet $csc @opts /target:library "/out:$Work/$label.dll" ($refs | ForEach-Object {"/reference:$_"}) $files)
    $code=$LASTEXITCODE
    $log | Set-Content -LiteralPath "$Work/$label.log"
    if ($code -ne 0) { throw ($log -join [Environment]::NewLine) }
    Write-Host "$label compiled, $($log.Count) diagnostics"
    return $log
}
$original=(Get-ChildItem "$src/*.cs" -Exclude TavdaMapView.cs).FullName
$combined=@($original | Where-Object {$_ -notmatch '[\\/]Tavda(FreeCameraController|Walk)\.cs$'}) +
    @("$stage/TavdaFreeCameraController.cs","$stage/TavdaWalk.cs")
$changes=@(Build-TavdaRuntime 'Walking' $combined)
if ($compare) {
    $before=@(Build-TavdaRuntime 'Baseline' $original)
    if (Compare-Object @($before | Sort-Object) @($changes | Sort-Object)) { throw 'Changed diagnostics' }
    Write-Host 'PASS matching baseline diagnostics'
}
if ($changes -match 'Tavda(Walk|FreeCameraController)\.cs') { throw 'Camera or walk diagnostic' }
$camera=Get-Content -Raw -LiteralPath "$stage/TavdaFreeCameraController.cs"
foreach ($hook in @('MoveTo\(TavdaTeleportPoint tp\)\s*\{\s*_walk.Stop\(\)',
    'PlaceOnGround\(Vector3 position\)[^}]+_walk.Stop\(\)', 'OnDisable\(\) => _walk.Stop\(\)',
    'if \(!focused\) _walk.Stop\(\)', '_walk.ConsumeInput\(.+?_yaw -= delta\.x.+?_walk.Step\(transform, _yaw\).+?float spd =')) {
    if ($camera -cnotmatch "(?s)$hook") { throw "Review camera hook $hook" }
}
Write-Host 'PASS camera cancellation and reflected input order'
$key=Get-ChildItem "$Base/Assets" -Recurse -Filter *.cs | Where-Object Name -ne 'TavdaWalk.cs' |
    Select-String -Pattern 'KeyCode\.P\b|GetKey(Down|Up)?\(\s*"p"'
if ($key) { throw "Duplicate P binding $key" }
if (!(Select-String -LiteralPath "$src/TavdaInteriors.cs" -Pattern '\bbool MenuOpen\b')) { throw 'Review room menu field' }
$guid=(Select-String -Path "$stage/TavdaWalk.cs.meta" -Pattern '^guid: ([0-9a-f]{32})$').Matches[0].Groups[1].Value
$matchesInBase=Get-ChildItem "$Base/Assets" -Recurse -Filter *.meta | Where-Object FullName -ne "$stage/TavdaWalk.cs.meta".Replace('/','\') |
    Select-String -SimpleMatch "guid: $guid"
if ($matchesInBase) { throw "Duplicate GUID $matchesInBase" }
Write-Host "PASS P binding, menu field and GUID $guid"
$netRefs=@("$Data/NetStandard/ref/2.1.0/netstandard.dll")
& $dotnet $csc @opts /target:exe "/out:$Work/WalkProbe.dll" ($netRefs | ForEach-Object {"/reference:$_"}) "$stage/TavdaWalk.cs" "$PSScriptRoot/WalkProbe.cs"
if ($LASTEXITCODE) { throw 'WalkProbe compilation failed' }
& $dotnet exec --runtimeconfig "$Data/DotNetSdkRoslyn/csc.runtimeconfig.json" "$Work/WalkProbe.dll"
if ($LASTEXITCODE) { throw 'WalkProbe failed' }

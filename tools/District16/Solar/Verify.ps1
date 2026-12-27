#requires -Version 7.0
param([string]$Source = (Join-Path $PSScriptRoot '../../../Assets/Scripts/Tavda/TavdaSolarPosition.cs'))
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Add-Type -Path (Resolve-Path -LiteralPath $Source).Path
$solar = [Tavda3D.TavdaSolarPosition]
$culture = [cultureinfo]::InvariantCulture
$rad = [math]::PI / 180
$cases = Import-Csv -LiteralPath (Join-Path $PSScriptRoot 'Horizons.csv')
if ($cases.Count -ne 24 -or $solar::TavdaOffset -ne [timespan]::FromHours(5)) {
    throw 'Check reference count and modern Tavda offset.'
}

$maxAz = $maxEl = $maxVector = 0.0
foreach ($case in $cases) {
    $local = [datetimeoffset]::Parse($case.Local, $culture)
    $utc = [datetimeoffset]::Parse($case.UTC, $culture)
    $p = $solar::Evaluate($local)
    if ($local.Offset -ne $solar::TavdaOffset -or $local -ne $utc -or
        !$p.Equals($solar::Evaluate($utc)) -or
        !$p.Equals($solar::Evaluate($utc.ToOffset([timespan]::FromMinutes(-210))))) {
        throw "Offset or UTC rollover mismatch at $local"
    }

    $az = [double]::Parse($case.AzimuthDegrees, $culture)
    $el = [double]::Parse($case.ElevationDegrees, $culture)
    $azError = [math]::Abs((($p.AzimuthDegrees - $az + 540) % 360) - 180)
    $elError = [math]::Abs($p.ElevationDegrees - $el)
    $dx = $p.X - [math]::Cos($el * $rad) * [math]::Sin($az * $rad)
    $dy = $p.Y - [math]::Sin($el * $rad)
    $dz = $p.Z + [math]::Cos($el * $rad) * [math]::Cos($az * $rad)
    $vectorError = [math]::Sqrt($dx*$dx + $dy*$dy + $dz*$dz)
    $unitError = [math]::Abs($p.X*$p.X + $p.Y*$p.Y + $p.Z*$p.Z - 1)
    if (!($p.AzimuthDegrees -ge 0 -and $p.AzimuthDegrees -lt 360 -and
          $azError -le 0.03 -and $elError -le 0.03 -and
          $unitError -le 1e-12 -and $vectorError -le 0.0006)) {
        throw "Mismatch at $local in degrees ($azError, $elError), direction ($vectorError) or length ($unitError)"
    }
    $maxAz = [math]::Max($maxAz, $azError)
    $maxEl = [math]::Max($maxEl, $elError)
    $maxVector = [math]::Max($maxVector, $vectorError)
    [string]::Format($culture, '{0}   az {1,10:F6}   el {2,10:F6}', $case.Local, $p.AzimuthDegrees, $p.ElevationDegrees)
}

# Independent June transit bracket from the two JPL rows on either side of due south.
$left = [datetimeoffset]::new(2026, 6, 21, 12, 40, 0, $solar::TavdaOffset)
$right = $left.AddMinutes(1)
if ($solar::Evaluate($left).X -le 0 -or $solar::Evaluate($right).X -ge 0) {
    throw 'June solar noon must fall between 12:40 and 12:41 local.'
}
[string]::Format($culture, 'PASS 24 JPL cases. Maximum absolute error in az {0:F7} deg, el {1:F7} deg, vector {2:F8}.', $maxAz, $maxEl, $maxVector)

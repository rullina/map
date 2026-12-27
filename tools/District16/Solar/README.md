# Tavda solar direction

The live evaluator is [TavdaSolarPosition.cs](../../../Assets/Scripts/Tavda/TavdaSolarPosition.cs). The runtime needs only `System`. Run the offline checks from this folder in a fresh PowerShell 7 process with `pwsh -NoProfile -File ./Verify.ps1`. Use `-Source <path>` after the script name to check an integrated copy.

```csharp
var local = new DateTimeOffset(2024, 9, 20, 12, 0, 0, TavdaSolarPosition.TavdaOffset);
var p = TavdaSolarPosition.Evaluate(local);
```

In namespace `Tavda3D`, `p.X, p.Y, p.Z` point toward the Sun in east, up, south order. Use this vector for the sky and its negative for directional light travel. Elevation is signed. Below the horizon, suppress direct sunlight independently. Map origin 58.043420° N, 65.274283° E follows `docs/WORKFLOW.md` line 30 at `169e02075bb565d114f188b59d79eef49b82f7f9`. The entire district shares this position.

The caller supplies an instant with an explicit offset. The local helper uses modern UTC+05, the rule for Sverdlovsk Oblast since October 2014 in [IANA Asia/Yekaterinburg](https://data.iana.org/time-zones/tzdb/europe). Historical civil time changes require a caller-supplied offset.

This original implementation uses the US Naval Observatory's [solar coordinates and equation of time](https://aa.usno.navy.mil/faq/sun_approx) and [horizon conversion](https://aa.usno.navy.mil/faq/alt_az). It approximates Earth rotation with UTC and omits parallax, local terrain, atmospheric refraction and solar disk radius. It models the center of the Sun for lighting. Observed sunrise times can differ.

## Independent checks

All 24 [NASA JPL Horizons reference positions](https://ssd.jpl.nasa.gov/api/horizons.api?format=text&COMMAND=10&OBJ_DATA=NO&EPHEM_TYPE=OBSERVER&CENTER=coord%40399&COORD_TYPE=GEODETIC&SITE_COORD=%2765.274283%2C58.043420%2C0.044%27&APPARENT=AIRLESS&TIME_TYPE=UT&TIME_DIGITS=SECONDS&QUANTITIES=4&EXTRA_PREC=YES&CSV_FORMAT=YES&TLIST_TYPE=CAL&TLIST=%272024-02-29%2007%3A00%3A00%27%20%272024-09-20%2003%3A00%3A00%27%20%272024-09-20%2007%3A00%3A00%27%20%272024-09-20%2007%3A32%3A00%27%20%272024-09-20%2012%3A00%3A00%27%20%272024-09-20%2014%3A00%3A00%27%20%272024-12-31%2018%3A59%3A59%27%20%272024-12-31%2019%3A00%3A00%27%20%272026-06-20%2019%3A00%3A00%27%20%272026-06-21%2001%3A00%3A00%27%20%272026-06-21%2007%3A00%3A00%27%20%272026-06-21%2007%3A40%3A00%27%20%272026-06-21%2007%3A41%3A00%27%20%272026-06-21%2013%3A00%3A00%27%20%272026-06-21%2018%3A59%3A59%27%20%272026-06-21%2019%3A00%3A00%27%20%272026-06-21%2019%3A40%3A00%27%20%272026-06-21%2019%3A41%3A00%27%20%272026-09-20%2007%3A00%3A00%27%20%272026-09-22%2007%3A00%3A00%27%20%272026-12-21%2004%3A00%3A00%27%20%272026-12-21%2007%3A00%3A00%27%20%272026-12-21%2007%3A37%3A00%27%20%272026-12-21%2013%3A00%3A00%27) passed in PowerShell 7.7.0. The [observer API](https://ssd-api.jpl.nasa.gov/doc/horizons.html) returned DE441 positions on 2026-12-26 using EOP file `eop.261225.p270323`, Sun 10, Earth 399, map origin, nominal height 0.044 km, quantity 4, AIRLESS. `Horizons.csv` preserves the UTC rows and adds matching Tavda times. The map's vertical datum is unknown.

| Local time UTC+05 | JPL azimuth / elevation (°) | Evaluator azimuth / elevation (°) |
|---|---:|---:|
| 2024-09-20 12:00 | 170.44327 / 32.46983 | 170.44097 / 32.47124 |
| 2025-01-01 00:00 | 343.25662 / −54.15778 | 343.25397 / −54.15320 |
| 2026-06-21 12:00 | 163.74933 / 54.63093 | 163.74603 / 54.62955 |
| 2026-06-21 12:40 | 179.72531 / 55.39294 | 179.72123 / 55.39187 |
| 2026-06-21 12:41 | 180.12913 / 55.39311 | 180.12503 / 55.39205 |
| 2026-12-21 12:00 | 171.46262 / 8.15498 | 171.46337 / 8.15948 |

Maximum absolute errors across this sample were 0.0057870° azimuth, 0.0062717° elevation and 0.00013505 vector distance. Test limits are 0.03° per angle, 0.0006 vector distance and 1e-12 squared-length error. UTC, UTC+05 and UTC−03:30 representations matched exactly. Cases include a leap day, two local midnight transitions, New Year, true north wrap, three seasons and negative elevations. The June solstice sample crosses due south between 12:40 and 12:41 local. These checks cover the standalone calculation only.

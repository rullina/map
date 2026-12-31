# School41 district in Map

A normal checkout contains the Unity project and the game data. No adjacent personal folder, third-party photo archive, Git LFS setup, Python preprocessing or local Unity cache is needed to play. Open the repository root with Unity 6000.3.30f1, resolve the manifest and load `Assets/Scenes/TavdaMain.unity`. The desktop tour starts in a Windows player. In the Editor the map detail layers load, while the automatic tour startup is player-only.

## Source checks

From the checkout root with Python 3.12 run

```text
python -B tools/school41/check_release.py
python -B tools/school41/check_seams.py
python -B map/build.py --check
```

The first two checks use the standard library. The release check validates the fictional catalogue, route and camera counts, Unity metadata pairing, game data digests and every record in the vegetation stream. The seam test includes exact metric and angular boundary cases. The [full district suite](../verify.py) includes both checks in `--final` mode. Run it in a disposable checkout because it regenerates assets.

The file name `school40` is part of the runtime contract. The near vegetation stream spans four consecutive files. The first contains the unmodified table. All 358 stems retain their original absolute offsets. A record and both of its mesh batches always lie in a single part. The loader maps the offsets once, seeks directly into the required part and keeps at most one of those files open per swap. Legacy single-file data remains readable. No data is unpacked into the user's project.

## Windows verification

Use the Editor with `-batchmode -nographics -quit -projectPath <absolute root> -buildTarget Win64 -buildWindows64Player <new output>/Tavda.exe -logFile <build log>`. Use a new log directory for each test. Launch the player windowed with `-screen-fullscreen 0 -screen-width 1600 -screen-height 900 -force-d3d11 -job-worker-count 2 -logFile <new directory>/native.log` and one of the following argument sets.

| Arguments | Check |
| --- | --- |
| `-school40Visit -school40Reload` | Normal startup marker, 49 stops, room and district restore |
| `-school40Capture -r28` | Vegetation, parking, dates, optional details and collision guards |
| `-school40Capture -r28 -r28all` | Extended checks for the additional detail cameras |
| `-school40Capture` | 257 original 1600 × 900 player captures |
| `-school40Routes -batchmode` | Room routes, ground samples and park kerb |
| `-school40Walk` | Character controller walk both ways |
| `-verifyTavda` | District regression pass. Read `Review/result.txt` |
| `-verifyTraction` | Separate vehicle test scene. Read `Traction/result.txt` |

Expect exit code zero and a PASS marker. School checks write `passed.txt`. Confirm the near vegetation log reports 358 plants in four files. Review rendered frames, not only process exits. `-mapBase` disables the School41 presentation layer, retaining the current exported geometry. Experimental exposure `-school41R26` stays opt-in.

[Review and limitations](../../docs/Q01/SCHOOL41.md) · [Asset attribution](../../docs/Q01/SCHOOL41_SOURCES.md)

## Original review snapshot

`verify_preview.py` and `sources.json` preserve the pre-publication comparison with the original single-file build. Use those historical checks only in a checkout of `eb083ddf50c2c25afac0a682ec1ae59a2898772d` alongside the original private review files. Current checkouts use `check_release.py` instead.

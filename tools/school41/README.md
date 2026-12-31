# School41 private Windows preview

Parent revision `ea55667ce9788703cc3e03d08f2e7d652878b6b7`. The sources in this branch belong to the isolated review project. The Unity project, embedded packages, geometry, local asset bytes, game and evidence are kept separately. A checkout alone cannot reproduce this build.

## Verify the review

Use Python 3.11 or newer. The default layout places the review checkout in `School41/Map` beside `Unity`, `Win64`, `Frames` and `00-HQ`.

```text
python -B tools/school41/verify_preview.py --evidence
python -B tools/school41/check_seams.py
python -B map/build.py --check
```

Pass the private School41 folder as a positional argument for another layout. Code checks canonicalize line endings, final newlines and trailing spaces in metadata. Private resources, recorded game files and verification images use byte-exact digests. Keep the inventory and receipts paired. Check Q32 in both the project and the player. The CSV tests cover input format and seam rules, including exact decimal tolerances.

## Reproduce in an isolated copy

Use Unity 6000.3.30f1 on the prepared private project. Use a separate Windows build folder and a fresh log per process. The command patterns in [School40](../school40/README.md) still apply. Use the original display size for each mode. Never overwrite a verified player or open a second editor on the same project.

- `-school40Visit -school40Reload` uses the normal launch marker. It tests 49 stops and restores the district.
- Use `-tavda-house-preview -school40` before each subsequent mode. Keep `-school40Routes -batchmode`, `-school40Walk` and `-verifyTraction` as separate runs.
- `-school40Capture -r28` tests the visibility combinations. `-school40Capture` alone captures the 257-view roll at 1600 × 900.
- The comparison run uses 1320 × 855 and `-school40Capture -school41ShadowAudit -shots40` followed by the comma-separated camera keys in its local command receipt. Check both directions, each study date and the original light after restoration.
- Validate each process exit and marker, then inspect the actual frames. Optional exposure experiment `-school41R26` remains opt-in. See the [review record](../../docs/Q01/SCHOOL41.md) for uncertainty and delivery scope.

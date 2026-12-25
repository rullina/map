# Check source attribution

Check the separate citywide registry for missing values, duplicate IDs, invalid links and dates. Only a local CSV is required.

## First run

From the root, test the [synthetic CSV](examples/source-attribution.synthetic.csv).

```sh
python3 tools/check_source_attribution.py docs/examples/source-attribution.synthetic.csv
```

Expect “Заполненность атрибуции проверена; условия источников не проверялись.” and exit `0`. The two fictional sources use inactive `example.invalid` URLs. No network required.

## Check another registry

Substitute the file path. Start the UTF-8 CSV with this header.

```csv
source_id,provider,terms_url,checked_on,credit
```

- `source_id` must be unique ignoring case. Start with a Latin letter or digit. Also allow dots, underscores and hyphens thereafter.
- `provider` names the source provider.
- `terms_url` requires HTTPS, valid hostname and optional valid port. Exclude credentials.
- `checked_on` records manual terms review as `YYYY-MM-DD`.
- `credit` gives attribution. Quote values containing commas.

The checker never opens links, establishes rights or checks inventory completeness against the map. Errors show row and issue type only. Output remains UTF-8 when redirected. Exit `0` means pass, `1` a field or header error and `2` a read, CSV format or invocation error.

## Recorded verification

```sh
python3 tools/test_source_attribution.py -v
```

In a clean temporary directory the example passed and a copy with empty credit failed on row 2.

All 12 tests (37 CLI calls) passed, covering Cyrillic, quotes, commas, duplicates, blanks, invalid dates and HTTPS links, Unicode control characters, read failures and output privacy. With `PYTHONIOENCODING=cp1252` output stayed UTF-8 and exit codes `0`, `1` and `2` were unchanged. This check created no real registry and changed no map, build or CI.

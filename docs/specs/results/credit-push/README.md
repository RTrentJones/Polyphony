# Credit push analysis outputs (2026-12-10)

The three analyses SPEC-99 registered under "The credit push" and its extension, kept here so the reading does not
depend on Actions artifacts, which expire. Each file is the `--json` output of
`python -m evals.chapters.analyze <compare reports> --old <sha> --new <sha>`, run once on 2026-12-10 after every
compare run had finished, unchanged (the outputs name judges by provider only).

| File | Compare runs read | Registered as |
|---|---|---|
| `aa-350a49a-56a9549.json` | 48438868558, 48451749264, 48461811142 | A/A |
| `writer-9c8a91a-56a9549.json` | 48464316000, 48467262922, 48470082056 | Writer |
| `writer2-9c8a91a-350a49a.json` | 48488293191, 48496584105, 48502393135 | Writer, second draw |

The three shas hold the same application code and serve as labels for which run wrote the chapters (SPEC-99). The
`label` and `decision` fields are the analyzer's fixed text from an earlier wave and are disregarded, as registered.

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
| `aa-rejudged-1.json` | 48565145619, 48567994385, 48570906859 | A/A re-judged, first (second extension) |
| `aa-rejudged-2.json` | 48572997477, 48575953363, 48578576098 | A/A re-judged, second |
| `aa3-350a49a-9c8a91a.json` | 48560269573 | Third A/A, Dracula: the new draw (as `new`) against A1 |
| `aa3-56a9549-9c8a91a.json` | 48562974871 | Third A/A, Dracula: the new draw (as `new`) against A2 |
| `aa3f-350a49a-9c8a91a.json` | 48677787173 | Third A/A, Frankenstein (third extension): the new draw against A1 |
| `aa3f-56a9549-9c8a91a.json` | 48679489408 | Third A/A, Frankenstein: the new draw against A2 |

The three shas hold the same application code and serve as labels for which run wrote the chapters (SPEC-99). The
`label` and `decision` fields are the analyzer's fixed text from an earlier wave and are disregarded, as registered.

The second extension's four files were produced the same way on 2026-12-10 after its compare runs had finished. The
re-judgings read the first A/A's chapters again; their `P(new>old)` is not the registered A/A statistic, which stands
as first recorded. Per-pair outcomes across the three judgings are tabulated in SPEC-99, "Result: the second
extension", from each report's `judges.sonnet.outcome` field (a sha when the answer held in both orders, `tie` when
it flipped).

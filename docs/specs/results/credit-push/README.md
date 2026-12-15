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

## Fourth extension (2026-12-14)

Fifteen files, produced the same way on 2026-12-14 after the last of the fourth extension's runs had finished, one
analyzer call per comparison per judging. `j1` is the first judging and carries the registered statistics; `j2` and
`j3` judge the same chapters again and are descriptive. The labels: 350a49a is S1, 56a9549 is S2 (both shipped),
9c8a91a is V (`no_voices`), 546053a is N (`no_excerpts`); the application tree is identical at all four.

| File (`ext4-jN-<old>-<new>.json`) | First judging runs | Second judging runs | Third judging runs |
|---|---|---|---|
| `350a49a-56a9549` (null) | 49079109073, 49109583016, 49126436726 | 49134249834, 49142745010, 49158753715 | 49174297332, 49190786367, 49199739097 |
| `350a49a-9c8a91a` | 49080595159, 49110867689, 49127831320 | 49135664792, 49144569159, 49160290549 | 49175550970, 49192808900, 49201559418 |
| `56a9549-9c8a91a` | 49096055676, 49112236271, 49129528667 | 49137248359, 49146194786, 49162106090 | 49177271299, 49194797625, 49202969901 |
| `350a49a-546053a` | 49097378850, 49113947451, 49131004560 | 49139193636, 49147907150, 49163608465 | 49178744581, 49196149924, 49205005743 |
| `56a9549-546053a` | 49098488932, 49115479239, 49132845367 | 49140599630, 49149294963, 49165371193 | 49180495851, 49198235119, 49206516355 |

Runs in each cell are Frankenstein, Wuthering, Dracula. The chapters were written by runs 49072223124,
49073891744, 49075591505, 49077311905 (Frankenstein S1, S2, V, N), 49099988902, 49102391483, 49104759228,
49107193516 (Wuthering) and 49116815873, 49119264607, 49121686072, 49124000149 (Dracula). The null failed its
registered test, so the lever files are kept and not read (SPEC-99, "Result: the fourth extension").

## Fifth extension (2026-12-15)

Three files, produced the same way after the fifth extension's last run had finished. S3 is the third shipped-code
draw of Wuthering, written at deb0511 (identical application tree) by run 49439713405.

| File | Compare runs read | Registered as |
|---|---|---|
| `ext5-350a49a-deb0511.json` | 49447408732 | S1 with S3 (Wuthering) |
| `ext5-56a9549-deb0511.json` | 49450224810 | S2 with S3 (Wuthering) |
| `ext5-j4-350a49a-56a9549.json` | 49453263904, 49455447178, 49457227368 | S1 with S2, fourth judging (descriptive) |

The registered held-pairs sign test is computed from the per-pair `judges.sonnet.outcome` fields of these reports
and of the fourth extension's first-judging S1-with-S2 reports, and tabulated in SPEC-99.

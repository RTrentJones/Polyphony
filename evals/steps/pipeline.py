"""The eval steps, each registered against the step registry.

Every step is `async def (ctx: StepContext) -> dict`. Steps 2 (retrieval
separability) and the reference side of 3 run in-process with the app's own
embedder — free, no LLM. The rest drive the real API and are cached.

The book an eval writes into is the book an author would have: the corpus'
real cast entries (roles, descriptions, goals, voice), its style guide
(`style.json`), and, for the prose step, the voice-bearing excerpt uploaded as a
source so voice indexing runs. Generation goes through the product's own path
(outline -> confirm premise -> promote -> generate the planned scenes), and the
judge grades each artifact on the R1-R6 rubrics (evals/graders/rubrics.py) after
the deterministic pre-checks (cast recall, seam overlap).

Importing this module registers the steps (import side effect); `evals.run`
imports it so the registry is populated.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace

from app.core.prompt_markers import WITHHELD_MORE
from app.parsing.names import match
from evals.graders import (
    attribution,
    continuity,
    extraction,
    plot,
    prompt_contract,
    retrieval,
    rubrics,
)
from evals.harness import embed
from evals.harness.judge import is_unparseable
from evals.harness.unscored import scores as _scores
from evals.harness.unscored import unscored_ids as _unscored_ids
from evals.harness.unscored import unscored_items, unscored_tally
from evals.harness.vecmath import cosine
from evals.measure.wilson import wilson
from evals.splits import require as require_split
from evals.steps.base import StepContext, step

CORPORA = Path(__file__).resolve().parent.parent / "corpora"


def _cast_with_roles(gt: dict) -> list[dict]:
    """The corpus cast as character payloads.

    A corpus with `characters` entries (cel) supplies the real canon: role,
    description, goals, voice and aliases, as an author would have written
    them. Otherwise principals (when the corpus declares fidelity principals)
    are marked protagonist so the app's principal-cast gate has a real cast to
    enforce; everyone else is a supporting role, with a placeholder
    description."""
    entries = {c["name"]: c for c in gt.get("characters") or [] if c.get("name")}
    principals = {
        p["name"] for p in (gt.get("fidelity") or {}).get("principals", [])
    } or set(gt.get("cast", [])[:3])
    out = []
    for name in gt.get("cast", []):
        entry = entries.get(name)
        if entry is None:
            out.append(
                {
                    "name": name,
                    "role": "protagonist" if name in principals else "supporting",
                    "description": f"{name}, from the corpus.",
                }
            )
            continue
        payload = {
            k: entry[k]
            for k in ("name", "role", "description", "goals", "arc", "aliases")
            if entry.get(k)
        }
        if entry.get("voice"):
            # A named facet, as the extraction schema and an author's
            # KeyValueEditor use. {"voice": ...} rendered "Voice: voice: ..."
            # in every canon block (F7).
            payload["voice_characteristics"] = {"diction": entry["voice"]}
        out.append(payload)
    return out


def load_style(book: str) -> dict | None:
    """The corpus' style guide (`style.json`), or None when it has none."""
    path = CORPORA / book / "style.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def corpus_tag(book: str) -> str:
    """An opaque, stable stand-in for a corpus id (SPEC-94): the first eight hex
    digits of its name's SHA-256. The id names the novel ("dracula"), and an eval
    book's title is the canon block's first line (`Title: …`), so no title,
    upload or filename the app can show a model carries the id itself."""
    return hashlib.sha256(book.encode("utf-8")).hexdigest()[:8]


def eval_title(book: str, purpose: str = "") -> str:
    """The title of an eval book or source: `eval-<purpose>-<corpus_tag>`.
    The `eval-<purpose>-` prefix still says which step made it, and one corpus
    always gets the same title, so a book can be found again by computing it."""
    return "-".join(p for p in ("eval", purpose, corpus_tag(book)) if p)


def load_excerpts(book: str) -> str:
    require_split(book)  # a holdout corpus only when asked for (SPEC-94 S5)
    return (CORPORA / book / "excerpts.txt").read_text(encoding="utf-8")


async def _book_with_cast(
    ctx: StepContext, title: str, genre: str = "", *, voice: bool = False
) -> dict:
    """A book carrying the corpus synopsis, its cast and its style guide: the
    canon an author would have. An eval book with no characters makes the
    fidelity gate vacuous.

    `voice=True` also uploads the corpus excerpt to the book as a source and
    commits the cast from it, so the voice-indexing job runs over the author's
    own prose (instead of voice samples injected around the product)."""
    gt = ctx.ground_truth
    book = await ctx.client.create_book(
        title=title, synopsis=gt["synopsis"], genre=genre
    )
    ids = {}
    for c in _cast_with_roles(gt):
        fields = {k: v for k, v in c.items() if k != "name"}
        created = await ctx.client.create_character(c["name"], book["id"], **fields)
        ids[c["name"]] = created["id"]
    book["character_ids"] = ids
    style = load_style(ctx.book)
    if style:
        await ctx.client.set_style(book["id"], style)
    book["style"] = style
    if voice and gt.get("gold_lines"):
        book["voice"] = await _index_voice(ctx, book["id"], list(ids))
    return book


async def _index_voice(ctx: StepContext, book_id: str, names: list[str]) -> dict:
    """Upload the excerpt into the book, commit the canon cast from it (names
    only, so the curated entries are not overwritten) and wait for voice
    indexing. Returns {source_id, chunks: {name: n}, speech: {name: dialogue
    chunks of >= 3 words}} (SPEC-42's diagnostic), and movement: {name: the
    text of every chunk that is not dialogue} (D6 reads it, SPEC-45)."""
    up = await ctx.client.upload_source(
        f"{corpus_tag(ctx.book)}-voice.txt",
        load_excerpts(ctx.book).encode("utf-8"),
        title=eval_title(ctx.book, "voice"),
        book_id=book_id,
    )
    run = await ctx.client.wait_extraction(book_id, up["extraction_run_id"])
    if run.get("status") != "ready":
        return {"source_id": up["id"], "error": f"extraction {run.get('status')}"}
    await ctx.client.commit_extraction(
        book_id,
        up["extraction_run_id"],
        {"characters": [{"name": n} for n in names], "canon_entries": []},
    )
    chars = await ctx.client.wait_voice_indexed(up["id"])
    chunks, speech, movement = {}, {}, {}
    for c in chars:
        stats = (await ctx.client.get_character(c["id"])).get("voice_stats") or {}
        chunks[c["name"]] = stats.get("total_chunks", 0)
        rows = await ctx.client.voice_chunks(c["id"])
        said = [r for r in rows if r.get("chunk_type") == "dialogue"]
        speech[c["name"]] = sum(r.get("word_count", 0) >= 3 for r in said)
        movement[c["name"]] = [r["text"] for r in rows if r not in said]
    return {
        "source_id": up["id"],
        "indexed": bool(chars) and all(c.get("indexed_at") for c in chars),
        "chunks": chunks,
        "speech": speech,
        "movement": movement,
    }


def load_corpus(book: str) -> tuple[str, dict]:
    """The manuscript an author would upload, plus the ground truth.

    A corpus whose prose lives mostly in `synopsis.txt` (cel: a ~4.7k-char
    excerpt, with the cast in the 17k synopsis) uploads synopsis + excerpt.
    Uploading the excerpt alone graded extraction against a cast the text
    never names (Edric Thane is not in it), so the score was 0 whatever the
    model did."""
    require_split(book)  # a holdout corpus only when asked for (SPEC-94 S5)
    d = CORPORA / book
    text = (d / "excerpts.txt").read_text(encoding="utf-8")
    synopsis = d / "synopsis.txt"
    if synopsis.exists():
        text = synopsis.read_text(encoding="utf-8").rstrip() + "\n\n" + text
    return (
        text,
        json.loads((d / "ground_truth.json").read_text(encoding="utf-8")),
    )


def proposed_characters(run: dict) -> list[dict]:
    """The character proposals of an extraction run, as the review screen sees
    them (GET /books/{id}/extractions/{run} → `proposals.characters`).

    Extraction PROPOSES; nothing is on the source until commit. Grading the
    source's committed cast instead (what the harness did before the review
    step shipped) read an empty list and pinned extraction at 0."""
    props = run.get("proposals") or {}
    out = []
    for c in props.get("characters") or []:
        if isinstance(c, str):
            c = {"name": c}
        if isinstance(c, dict) and (c.get("name") or "").strip():
            out.append(c)
    return out


async def _judge(ctx, rubric: str, content: str) -> tuple[float | None, str]:
    """(score, explanation) from the judge, or (None, why) when every judge in
    the chain is unavailable — so a step still reports its deterministic
    metrics (cast fidelity, word counts) and the gates on them still run."""
    from evals.harness.judge import JudgeUnavailable

    try:
        j = await ctx.judge.score(rubric, content)
    except JudgeUnavailable as e:
        return None, f"judge unavailable: {e}"[:300]
    return j.score, j.explanation


async def _judge_speakers(ctx, text: str, forms: dict, lines: list[str]) -> list:
    """W16-1 (D16-5): the judge names each numbered line's speaker, resolved
    to one cast member of `forms` ({name: forms}) or "other" (None). A reply
    of the wrong length leaves every line unjudged (a merged or split line
    would shift each later speaker)."""
    from app.parsing.names import match
    from evals.harness.judge import JudgeUnavailable

    if not lines:
        return []
    ask = f'SCENE:\n{text}\n\nCAST: {", ".join(forms)}\n\nName the speaker of each '
    ask += "numbered line by context only (speech tags, turn order, who is addressed),"
    ask += ' never by voice: one CAST name, or "other" if unclear. JSON {"speakers": '
    ask += f"[...]}} with exactly {len(lines)} entries, in order:\n"
    try:
        got = (
            await ctx.judge.ask_json(
                ask + "\n".join(f"{n + 1}. {ln}" for n, ln in enumerate(lines))
            )
        ).get("speakers")
    except JudgeUnavailable:
        got = None
    if not isinstance(got, list) or len(got) != len(lines):
        return [None] * len(lines)
    who = [
        [n for n, fs in forms.items() if any(match(str(g), f) for f in fs)] for g in got
    ]
    return [w[0] if len(w) == 1 else None for w in who]


# W15-2: a judge answer that says the input was absent when it was given.
# W17-2: the verb is optional ("No dialogue provided").
_CLAIMS_EMPTY = re.compile(
    r"\bno (artifact|dialogue|text|outline|prose|lines?)( text)?"
    r"( (was|were|is|has been))? (provided|given|supplied|presented|included|shown)\b",
    re.I,
)


def _claims_empty(score: float | None, why: str) -> bool:
    """A near-zero score whose explanation says the input was absent."""
    return score is not None and score <= 0.1 and bool(_CLAIMS_EMPTY.search(why))


_NOT_EMPTY = "\n\n(Note: the text to score is given above in full; it is not empty.)"


async def _judge_rubrics(
    ctx, contents: dict[str, str], caps: dict[str, str] | None = None
) -> dict[str, dict]:
    """One judge call per rubric: {rid: {score, explanation[, capped]}}.

    A rubric capped by a deterministic failure is still judged (its
    explanation is useful) but scores 0 (rubrics.apply_caps). An answer
    claiming nothing was provided is asked once more; if it claims so again
    the rubric is unscored (None, `judge_claimed_empty`), never 0 (W15-2)."""
    caps = caps or {}
    out: dict[str, dict] = {}
    for rid, content in contents.items():
        score, why = await _judge(ctx, rubrics.rubric(rid), content)
        if _claims_empty(score, why):
            score, why = await _judge(ctx, rubrics.rubric(rid), content + _NOT_EMPTY)
        out[rid] = {"score": score, "explanation": why}
        if _claims_empty(score, why):
            out[rid].update(score=None, judge_claimed_empty=True)
        elif score is None and is_unparseable(why):  # SPEC-94 S2a: never 0.0
            out[rid]["judge_unparseable"] = True
        if rid in caps:
            out[rid].update(score=0.0, capped=caps[rid])
    return out


# SPEC-94 S2a: `_scores`, `_unscored_ids` and `unscored_tally` live in
# evals.harness.unscored, shared with `rescore`, which runs without the app.


async def _canon_block(ctx: StepContext, book_id: str) -> str:
    """The book's canon exactly as the app renders it for its own prompts
    (Canon.full_block over GET /books, /characters and /canon), so the judge
    grades against the canon the model was given."""
    from app.planning.canon import Canon

    book = await ctx.client.get_book(book_id)
    listed = await ctx.client.list_characters(book_id)
    chars = [SimpleNamespace(**await ctx.client.get_character(c["id"])) for c in listed]
    canon = await ctx.client.get_canon(book_id)
    entries = [SimpleNamespace(**e) for e in canon.get("entries") or []]
    style = SimpleNamespace(**canon["style"]) if canon.get("style") else None
    return Canon(
        title=book.get("title") or "",
        genre=book.get("genre") or "",
        synopsis=book.get("synopsis") or "",
        characters=chars,
        canon_entries=entries,
        style=style,
    ).full_block()


def _style_text(style: dict | None) -> str:
    if not style:
        return "(no style guide)"
    return "\n".join(
        f"{k}: {v}" for k, v in style.items() if v and not str(k).startswith("_")
    )


def _forms(gt: dict) -> dict[str, list[str]]:
    """{principal: [name, aliases...]} from the corpus' fidelity block (else
    the first three cast names, first names as aliases)."""
    principals = (gt.get("fidelity") or {}).get("principals") or [
        {"name": n, "aliases": [n.split()[0]] if " " in n else []}
        for n in gt.get("cast", [])[:3]
    ]
    return {p["name"]: [p["name"], *p.get("aliases", [])] for p in principals}


_CAPITALISED_RUN = re.compile(r"[A-Z][\w'’-]*\.?(?:[ \t]+[A-Z][\w'’-]*\.?)*")


def named_in(text: str, forms: list[str]) -> bool:
    """A capitalised run of `text` ("Ms. Okafor", "Zara's") names one of
    `forms` by `app.parsing.names.match` (honorifics and surnames count: S4)."""
    for m in _CAPITALISED_RUN.finditer(text or ""):
        run = re.sub(r"['’]s\b", "", m.group(0))
        if any(match(run, f) for f in forms if f):
            return True
    return False


def mask_names(line: str, names: list[str]) -> str:
    """`line` with each cast name or alias in it masked as "[name]", longest
    first, so a vocative does not give the speaker away to the R2 judge."""
    for f in sorted({n for n in names if n}, key=len, reverse=True):
        line = re.sub(rf"(?<!\w){re.escape(f)}(?!\w)", "[name]", line)
    return line


def cast_spoken_lines(text: str, cast: list[str], forms: dict, every=False) -> list:
    """[{speaker, line}] for each quoted span the product's own speech rule
    (SPEC-17: `attribute_speech` + `speaker_matches`) credits to one of the
    scene's `cast`, in order (W15-3). A pronoun tag, an invented speaker and an
    untagged line credit no one, so they are not R2's to grade; with `every`
    they are kept, speaker None, for the judge to credit (W16-1)."""
    from app.parsing.character_extractor import attribute_speech, speaker_matches

    members = [{"name": n, "aliases": forms.get(n, [n])[1:]} for n in cast]
    out: list[dict] = []
    for para in attribute_speech(text or ""):
        last = None  # a split quote by one speaker is one line (review N4)
        for span in para:
            who = next(
                (
                    m["name"]
                    for m in members
                    if span["text"]
                    and speaker_matches(
                        span["speaker"], m["name"], m["aliases"], members
                    )
                ),
                None,
            )
            if who and who == last:
                out[-1]["line"] += " " + span["text"]
            elif who or (every and span["text"]):
                row = {"speaker": who, "line": span["text"]}
                out.append(row | {"para": id(para)} if every else row)
            last = who
    return out


def known_names(gt: dict) -> set[str]:
    """The corpus' known terms and its secondary cast (SPEC-33)."""
    known = set((gt.get("fidelity") or {}).get("known") or [])
    return known | set(gt.get("secondary_cast") or [])


def _unknown_canon(text: str, gt: dict, context: str = "") -> tuple[float, list[str]]:
    """Name invention measured as the product warns about it (W1-S7):
    `fidelity.unknown_proper_nouns` with the corpus' known terms and cast as
    `known` and the synopsis (plus any `context`, e.g. a revised scene's
    draft) as `canon_text`, so a minor like Halvard Bell is not invented.
    Returns (unknown / distinct proper nouns, unknown)."""
    from app.planning.fidelity import proper_nouns, unknown_proper_nouns

    known = known_names(gt)
    for forms in _forms(gt).values():
        known.update(forms)
    known.update(gt.get("cast") or [])
    canon_text = f"{gt.get('synopsis') or ''}\n{context}"
    unknown = unknown_proper_nouns(text or "", known, canon_text=canon_text)
    found = proper_nouns(text or "")
    return (round(len(unknown) / len(found), 4) if found else 0.0), unknown


# --- Step 1: character extraction -----------------------------------------
# Extraction PROPOSES canon for the author to review (docs/BRD.md R4.4), so the
# thing to grade is the proposal set; the step then approves everything (as an
# "approve all" author would) and checks the commit wrote exactly what was
# proposed — the reviewed-commit contract.
@step("extraction", needs_api=True)
async def step_extraction(ctx: StepContext) -> dict:
    up = await ctx.client.upload_source(
        f"{corpus_tag(ctx.book)}.txt",
        ctx.corpus_text.encode("utf-8"),
        title=eval_title(ctx.book),
    )
    run = await ctx.client.wait_extraction(up["book_id"], up["extraction_run_id"])
    if run.get("status") != "ready":
        return {
            "error": f"extraction {run.get('status')}: {run.get('error') or ''}",
            "score": 0.0,
        }
    proposals = run.get("proposals") or {}
    chars = proposed_characters(run)
    predicted = [c["name"] for c in chars]
    gold, secondary = ctx.ground_truth["cast"], ctx.ground_truth.get("secondary_cast")
    score = extraction.grade_extraction(predicted, gold, secondary or [])
    # The review's default selection (SPEC-09: one-window names pre-deselected,
    # eval-plan E5) — what an author who accepts the defaults commits.
    selected = [c["name"] for c in chars if c.get("selected", True)]
    sel = extraction.grade_extraction(selected, gold, secondary or [])
    await ctx.client.commit_extraction(
        up["book_id"], up["extraction_run_id"], proposals
    )
    committed = sorted(c["name"] for c in await ctx.client.source_characters(up["id"]))
    return {
        "predicted": predicted,
        **score.as_dict(),
        "score": score.f1,
        "selected": selected,
        "f1_selected": round(sel.f1, 4),
        "precision_selected": round(sel.precision, 4),
        "recall_selected": round(sel.recall, 4),
        "windows": (proposals.get("stats") or {}).get("windows"),
        "commit_faithful": committed == sorted(set(predicted)),
        **extraction_depth(chars, _forms(ctx.ground_truth)),
    }


_ENTRY_FIELDS = ("description", "goals", "voice_characteristics")


def _filled(value) -> bool:
    if isinstance(value, dict):
        return any(str(v).strip() for v in value.values())
    if isinstance(value, list):
        return any(str(v).strip() for v in value)
    return bool(str(value or "").strip())


def _proposal_for(chars: list[dict], forms: list[str]) -> dict | None:
    """The proposal whose name or an alias is one of a principal's forms."""
    wanted = {f.lower() for f in forms}
    for c in chars:
        names = [c.get("name") or "", *(c.get("aliases") or [])]
        if any(str(n).strip().lower() in wanted for n in names):
            return c
    return None


def extraction_depth(chars: list[dict], forms: dict[str, list[str]]) -> dict:
    """§5.2 extraction checks (F1): every principal's proposal has a
    description, goals and voice; and `principal_mentions_min`, the fewest
    name mentions of any principal (target >= 10; a principal with no
    proposal has none). Pronouns are not counted (SPEC-33).

    `principal_fields` is "filled/principals"; a principal with no proposal
    counts as unfilled."""
    filled, missing_fields, mentions = 0, {}, {}
    for name, fs in forms.items():
        c = _proposal_for(chars, fs)
        if c is None:
            missing_fields[name] = list(_ENTRY_FIELDS)
            continue
        empty = [f for f in _ENTRY_FIELDS if not _filled(c.get(f))]
        if empty:
            missing_fields[name] = empty
        else:
            filled += 1
        mentions[name] = int(c.get("mentions") or 0)
    # Finding 4: a principal with a title alias ("Chief Executive Lich") is
    # proposed under their name, not the title. Reported, not gated.
    titled = [n for n, fs in forms.items() if any(not match(f, n) for f in fs[1:])]
    canonical = [
        n
        for n in titled
        if match((_proposal_for(chars, forms[n]) or {}).get("name") or "", n)
    ]
    return {
        "canonical_names_ok": f"{len(canonical)}/{len(titled)}" if titled else None,
        "principal_fields": f"{filled}/{len(forms)}",
        "principal_fields_rate": round(filled / len(forms), 4) if forms else None,
        "principal_fields_missing": missing_fields,
        "principal_mentions": mentions,
        "principal_mentions_min": min((mentions.get(n, 0) for n in forms), default=0),
    }


# --- Step 1b: ingestion voice quality (closes the manuscript→voice gap) -----
# attribution/prose seed voice via the voice-samples API, bypassing the
# manuscript chunking — so nothing measured whether an UPLOAD actually produces
# usable per-character voice. This drives the whole author path: upload →
# proposals → approve all → voice indexing job → per-character chunk counts.
_MIN_USABLE_CHUNKS = 3


@step("ingestion", needs_api=True)
async def step_ingestion(ctx: StepContext) -> dict:
    # The corpus as-is: an upload without a book_id gets its own book, so the
    # extraction step's copy of the same text is no duplicate (SPEC-68).
    up, _run = await ctx.client.extract_and_commit(
        f"{corpus_tag(ctx.book)}-ing.txt",
        ctx.corpus_text.encode("utf-8"),
        eval_title(ctx.book, "ing"),
    )
    chars = await ctx.client.wait_voice_indexed(up["id"])
    if not chars:
        return {"score": 0.0, "reason": "no characters committed", "n_characters": 0}

    detail, grounded, total_chunks = [], 0, 0
    for c in chars:
        stats = (await ctx.client.get_character(c["id"])).get("voice_stats") or {}
        n = stats.get("total_chunks", 0)
        total_chunks += n
        grounded += n >= _MIN_USABLE_CHUNKS
        detail.append({"name": c["name"], "chunks": n})
    # score = fraction of the committed cast that got a usable indexed voice.
    return {
        "score": round(grounded / len(chars), 4),
        "grounded": grounded,
        "n_characters": len(chars),
        "avg_chunks": round(total_chunks / len(chars), 2),
        "detail": detail,
    }


# --- Step 2: retrieval / voice separability (in-harness embeddings) --------
@step("retrieval", needs_api=False)
async def step_retrieval(ctx: StepContext) -> dict:
    gold = ctx.ground_truth.get("gold_lines") or {}
    if not gold:
        return {"skipped": True, "reason": "corpus has no gold voice lines"}
    pool_texts, pool_owner = [], []
    for char, v in gold.items():
        for ln in v["train"]:
            pool_texts.append(ln)
            pool_owner.append(char)
    pool_vecs = await embed.embed_many(pool_texts)

    queries = [(c, ln) for c, v in gold.items() for ln in v["test"]]
    query_vecs = await embed.embed_many([q for _, q in queries])
    owner_by_text = dict(zip(pool_texts, pool_owner))
    qvec_by_text = {q: v for (_, q), v in zip(queries, query_vecs)}

    def retrieve_fn(character, query, k):
        qv = qvec_by_text[query]
        ranked = sorted(
            range(len(pool_texts)), key=lambda i: cosine(qv, pool_vecs[i]), reverse=True
        )
        return [pool_texts[i] for i in ranked[:k]]

    score = retrieval.grade_retrieval(
        queries, retrieve_fn, lambda t: owner_by_text[t], k=3
    )
    return {**score.as_dict(), "score": score.precision_at_k, "characters": list(gold)}


# --- Voice attribution (real generation + embedding), registered last -------
# D13: probe draws per character; W8-2: ten, pooled and reported, never gated
# (the fixed-input gate is SPEC-55's probe rows). Run it last (S-3).
ATTRIBUTION_DRAWS = 10
# A corpus with no situation of its own (the frozen holdout corpora, which
# cannot gain a field) is probed with these everyday prompts, neutral to every
# voice: W16-3's set, as Frankenstein opts into.
DEFAULT_VOICE_SITUATIONS = (
    "Someone asks how you slept last night. Say a few sentences to them.",
    "You are asked to describe the room you are in. Say a few sentences.",
    "Someone asks what you had for your last meal. Say a few sentences to them.",
    "Someone asks what the weather is like today. Say a few sentences to them.",
    "Someone asks how you usually spend a quiet morning. Say a few sentences to them.",
)


async def step_attribution(ctx: StepContext) -> dict:
    gold = ctx.ground_truth.get("gold_lines") or {}
    if not gold:
        return {"skipped": True, "reason": "corpus has no gold voice lines"}
    # W9-2 (b): every name masked on both sides, so a vocative labels no one.
    cast = {n: [n] for n in ctx.ground_truth.get("cast", [])}
    forms = cast | _forms(ctx.ground_truth)
    # Wave 11, D4 (a): reference centroids from the TRAIN lines (SPEC-74).
    ref_vecs = {
        c: await embed.embed_many([attribution.mask(t, forms) for t in v["train"]])
        for c, v in gold.items()
    }

    book = await ctx.client.create_book(
        title=eval_title(ctx.book, "attr"),
        synopsis=ctx.ground_truth.get("synopsis", ""),
    )
    char_ids = {}
    for char, v in gold.items():
        created = await ctx.client.create_character(
            char, book["id"], description=f"Narrator: {char}"
        )
        await ctx.client.add_voice_samples(
            created["id"], v["train"], chunk_type="dialogue"
        )
        char_ids[char] = created["id"]

    results, generated, probes = [], [], []
    empty = 0
    # W16-3: a corpus may opt into `voice_situations`, everyday prompts neutral
    # to every voice, cycled across the draws; else W9-2 (a)'s one situation.
    neutral = ctx.ground_truth.get("voice_situations") or []
    probe_set = "neutral" if neutral else "situation"
    if not neutral and not ctx.ground_truth.get("voice_situation"):
        neutral, probe_set = list(DEFAULT_VOICE_SITUATIONS), "default_neutral"
    for char, draw in ((c, d) for c in gold for d in range(ATTRIBUTION_DRAWS)):
        probe = (
            neutral[draw % len(neutral)]
            if neutral
            else ctx.ground_truth["voice_situation"]
        )

        async def gen(_char=char, _probe=probe):
            r = await ctx.client.test_dialogue(char_ids[_char], _probe)
            return r.get("dialogue") or r.get("action") or ""

        line = await ctx.cache.memo("attribution", f"{char}|{probe}|{draw}", gen)
        if not line:
            empty += 1
            continue
        vec = await embed.embed_one(attribution.mask(line, forms))
        results.append(attribution.attribute(char, vec, ref_vecs))
        generated.append((char, vec))
        probes.append(probe)
    # W15-4: every probe is one situation, so its topic draws lines to the
    # centroids on that topic. Reported beside the raw score (which stays the
    # headline, SPEC-90 review N2): each line ranked by similarity less each
    # centroid's mean similarity to the lines generated for the OTHER characters.
    base = attribution.baselines(ref_vecs, generated)
    normed = [attribution.attribute(c, v, ref_vecs, base) for c, v in generated]
    per = {  # W8-2: reported per character, with its Wilson interval
        c: {"correct": k, "k": n, "accuracy": round(k / n, 4) if n else None}
        | {"wilson95": wilson(k, n)}
        for c in gold
        for n, k in [
            (
                sum(r.intended == c for r in results),
                sum(r.correct for r in results if r.intended == c),
            )
        ]
    }

    agg = attribution.accuracy(results)
    # Surface how many voices actually produced a line: accuracy=0 with
    # generated=0 means generation failed/blocked (not a voice-quality signal);
    # accuracy=0 with generated=N means real misattribution (homogenized voice).
    return {
        **agg,
        "score": agg["accuracy"],
        "generated": len(results),
        "empty": empty,
        "per_character": per,
        # D4 (c): no lower bound above chance (0.33) makes W9-9 wave-10 P0.
        "w9_9_p0": not any((r["wilson95"] or (0, 0))[0] > 0.33 for r in per.values()),
        "status": "reported",
        "reference": "train",
        "probe_set": probe_set,
        # W15-4: topic-normalised accuracy, reported beside the raw score.
        "normalised": attribution.accuracy(normed)
        | {
            "method": "sim - mean sim to the other characters' generated lines",
            "baseline": {c: round(b, 4) for c, b in base.items()},
        },
        "detail": [
            {**r.as_dict(), "normalised_predicted": n.predicted, "probe": p}
            for r, n, p in zip(results, normed, probes)
        ],
    }


# --- Step 4: outline / plot coherence + fidelity ---------------------------
# The book carries the corpus synopsis AND cast (principals marked) AND style,
# so the app's own principal-cast gate is live, and the score is gated on
# fidelity: a beautiful outline about the wrong story scores ~0 (docs/BRD.md
# R1.4, §7). A corpus with `premise_edit` runs the author-edited-premise path:
# the outline stops at the premise checkpoint and is confirmed with the edit.
# Judged on R1 (cast), R6 (structure + premise) and R3 (beats vs chapters):
# score = R1 x mean(R6, R3), R1 capped at 0 when a principal is missing.
def outline_text(nodes: list[dict]) -> str:
    """The outline as the judge reads it: chapter, act, summary, beats."""
    out = []
    for i, n in enumerate(nodes):
        act = n.get("act_index")
        act_txt = f" [act {act + 1}]" if isinstance(act, int) else ""
        out.append(f"{i + 1}. {n.get('title')}{act_txt}: {n.get('summary', '')}")
        for c in n.get("children", []) or []:
            out.append(f"   - {c.get('title')}: {c.get('summary', '')}")
    return "\n".join(out)


def outline_r3_text(nodes: list[dict]) -> str:
    """Outline R3's body (W15-2): the chapter summaries as THE PLAN, the
    scene/beat lines under each chapter as THE TEXT TO CHECK against it."""
    plan, text = [], []
    for i, n in enumerate(nodes):
        plan.append(f"{i + 1}. {n.get('title')}: {n.get('summary', '')}")
        text.append(f"Chapter {i + 1}. {n.get('title')}")
        rows = n.get("children", []) or []
        text += [f"   - {c.get('title')}: {c.get('summary', '')}" for c in rows]
        text += [] if rows else ["   (no scenes)"]
    plan_txt, text_txt = "\n".join(plan), "\n".join(text)
    return (
        f"THE PLAN (chapter summaries):\n{plan_txt or '(empty outline)'}\n\n"
        f"THE TEXT TO CHECK (each chapter's scenes, in order):\n"
        f"{text_txt or '(empty outline)'}"
    )


def premise_text(premise: dict | None, edit: dict | None = None) -> str:
    """The confirmed premise as plain lines (the author's edit wins). Plain
    text, not the JSON keys: the judge reads it, and so does the e2e stub,
    which would take a "premise_restated" key for a skeleton request."""
    p = {**(premise or {}), **(edit or {})}
    lines = []
    if p.get("premise_restated"):
        lines.append(f"Premise: {p['premise_restated']}")
    if p.get("central_conflict"):
        lines.append(f"Central conflict: {p['central_conflict']}")
    for i, act in enumerate(p.get("acts") or []):
        if isinstance(act, dict):
            lines.append(
                f"Act {i + 1}: {act.get('title', '')}. Goal: {act.get('goal', '')}."
                f" Turn: {act.get('turn', '')}."
            )
    return "\n".join(lines) or "(none)"


async def _generate_outline(
    ctx: StepContext, book: dict, minor: dict | None = None
) -> dict:
    """Generate the book's outline through the product (with the author's
    premise edit when the corpus has one). `portable` is the content with the
    structural cast as NAMES, so it can be stored into another book of the
    same cast (PUT /plans resolves names; this book's ids would 400)."""
    gt = ctx.ground_truth
    plan = await ctx.client.generate_outline(
        book["id"],
        chapters_target=len(gt["canonical_beats"]),
        premise=gt.get("premise_edit"),
    )
    content = plan.get("content", [])
    return {
        "content": content,
        "portable": portable_outline(content, book.get("character_ids") or {}, minor),
        "status": plan.get("status"),
        "warnings": plan.get("warnings", []),
        "premise": plan.get("premise"),
    }


def outline_secondaries(nodes: list, secondaries: list[str]) -> dict:
    """§5.2 `outline_names_synopsis_secondaries` (F5): which of the corpus'
    synopsis-only people the outline names, in its text or in any node's
    `secondary_names`. Target: all of them; the floor is one."""
    from app.planning.fidelity import flatten_outline

    titles, body = flatten_outline(nodes or [])
    hay = "\n".join([*titles, *body])
    named = [s for s in secondaries if named_in(hay, [s])]
    return {
        "outline_names_synopsis_secondaries": (
            f"{len(named)}/{len(secondaries)}" if secondaries else None
        ),
        "outline_secondaries_named": named,
    }


def outline_consistency(nodes: list) -> dict:
    """W6-4, reported: scene people missing from their chapter's `people`, and
    scene titles that reuse a chapter's title."""
    titles = {c.get("title") for c in nodes}
    out: dict[str, list] = {"people_mismatches": [], "title_reuse": []}
    for c in nodes:
        for s in c.get("children") or []:
            missing = sorted(set(s.get("people") or []) - set(c.get("people") or []))
            out["people_mismatches"] += [f"{s.get('title')}: {p}" for p in missing]
            out["title_reuse"] += [s["title"]] * (s.get("title") in titles)
    return out


def portable_outline(
    nodes: list, character_ids: dict[str, str], minor: dict[str, str] | None = None
) -> list:
    """Outline nodes with `character_ids` swapped for `characters` names. The
    outline book's minor cast (`minor`, id -> name) is not the other book's
    cast, so those ids become `secondary_names` and a POV naming one is
    dropped; any other id is dropped."""
    names = {cid: name for name, cid in character_ids.items()}
    minor = minor or {}
    out = []
    for node in nodes or []:
        if not isinstance(node, dict):
            continue
        node = dict(node)
        ids = node.pop("character_ids", None)
        if isinstance(ids, list):
            node["characters"] = [names[c] for c in ids if c in names]
            moved = [minor[c] for c in ids if c in minor]
            have = node.get("secondary_names") or []
            if moved:
                node["secondary_names"] = have + [n for n in moved if n not in have]
        if node.get("pov") not in character_ids:
            node.pop("pov", None)
        # Beat children carry their own cast since wave 2 (SPEC-24).
        if isinstance(node.get("children"), list):
            node["children"] = portable_outline(node["children"], character_ids, minor)
        out.append(node)
    return out


# Bumped when the outline book's canon changes (v1: the minor secondaries;
# v2: they port as secondary names; v3: described by their introduction; v4:
# the excerpt is the book's source, W10-1 (a)).
OUTLINE_CACHE_KEY = "sourced-v4"


@step("outline", needs_api=True)
async def step_outline(ctx: StepContext) -> dict:
    from app.planning.fidelity import flatten_outline
    from app.planning.secondaries import intro_sentence, introduction
    from evals.graders.fidelity import grade_fidelity

    gt = ctx.ground_truth
    book = await _book_with_cast(ctx, eval_title(ctx.book), genre="")
    # The secondaries an author accepting extraction's defaults has (S6),
    # introduced as "Add to cast" does (W6-5): the synopsis first, then the
    # excerpt (Bell is only in the excerpt), cut to the first appositive.
    texts = [gt["synopsis"], load_excerpts(ctx.book)]
    minor = {}
    for name in gt.get("secondary_cast") or []:
        intro = introduction(intro_sentence(name, texts), name)
        made = await ctx.client.create_character(
            name, book["id"], role="minor", description=intro
        )
        minor[made["id"]] = name
    edit = gt.get("premise_edit")
    chapters_target = len(gt["canonical_beats"])

    async def gen():  # W10-1 (a): the author imported chapter one first (D3);
        # a corpus with `source_facts` (cel) is read against its source
        ids = list(book["character_ids"])
        voice = gt.get("source_facts") and await _index_voice(ctx, book["id"], ids)
        sourced = voice and (voice.get("error") or "ingested")
        return await _generate_outline(ctx, book, minor) | {"sourced": sourced}

    out = await ctx.cache.memo("outline", f"{gt['synopsis']}|{OUTLINE_CACHE_KEY}", gen)
    if not isinstance(out, dict):  # back-compat: a bare content list
        out = {"content": out or []}
    nodes = out.get("content") or []
    structural = bool(nodes) and all(n.get("title") for n in nodes)
    result: dict = {
        "n_nodes": len(nodes),
        "chapters_target": chapters_target,
        "structural_ok": structural,
        "plan_status": out.get("status"),
        "app_warnings": out.get("warnings"),
        "source": out.get("sourced"),
        # W10-1 (c), reported: the product's outline-vs-source warnings.
        "outline_source_conflicts": plot.outline_source_conflicts(out.get("warnings")),
        "premise_edited": bool(edit),
    }

    caps: dict[str, str] = {}
    fid = gt.get("fidelity")
    if fid:
        fs = grade_fidelity(nodes, fid["principals"], known_names(gt))
        result["cast_fidelity"] = fs.principal_recall
        result["unknown_rate"] = fs.unknown_rate
        result["missing_principals"] = fs.missing
        if fs.principal_recall < 1.0:
            caps["R1"] = f"principal(s) missing: {', '.join(fs.missing)}"
    # Name invention against canon + synopsis: what the app's warning list
    # should be measured by (a synopsis minor is not an invention). Titles
    # are left out, as the app audit leaves them out.
    rate, unknown = _unknown_canon("  ".join(flatten_outline(nodes)[1]), gt)
    result["unknown_rate_canon"] = rate
    result["unknown_canon"] = unknown
    synopsis_people = [
        s for s in gt.get("secondary_cast") or [] if named_in(gt["synopsis"], [s])
    ]
    result.update(outline_secondaries(nodes, synopsis_people))
    result.update(outline_consistency(nodes))

    canon = await _canon_block(ctx, book["id"])
    body = (
        f"CANON (what the author gave the app):\n{canon}\n\n"
        f"CONFIRMED PREMISE{' (edited by the author)' if edit else ''}:\n"
        f"{premise_text(out.get('premise'), edit)}"
        f"\n\nCHAPTERS REQUESTED: {chapters_target}\n\n"
        f"OUTLINE TO SCORE:\n{outline_text(nodes) or '(empty outline)'}"
    )
    contents = {rid: body for rid in rubrics.OUTLINE_RUBRICS}
    contents["R3"] = f"CANON:\n{canon}\n\n{outline_r3_text(nodes)}"
    judged = await _judge_rubrics(ctx, contents, caps)
    result["rubrics"] = judged
    result["deterministic_failures"] = caps
    unscored = _unscored_ids(judged)
    # SPEC-94 D19-8: a structural failure is 0.0 even beside an unscored rubric.
    score = rubrics.outline_score(_scores(judged), unscored, structural)
    result["unscored"] = unscored_tally(
        judged.values(), items=int(bool(unscored) and score is None)
    )
    judged_vals = [j["score"] for j in judged.values() if j["score"] is not None]
    # `judge` keeps its old meaning (the judge's view, before the R1 product).
    result["judge"] = (
        round(sum(judged_vals) / len(judged_vals), 4) if judged_vals else None
    )
    result["judge_explanation"] = " | ".join(
        f"{rid}: {j['explanation']}" for rid, j in judged.items()
    )[:2000]
    result["score"] = score
    return result


# --- Step 5: continuity detection (constructed ground truth) ---------------
# The prose fed to the checker is truncated to this window, so injections MUST be
# applied over the SAME window (not the full text) or a mutation past the cut is
# counted in the denominator yet never seen — pinning recall at 0. Sized to hold
# each corpus's injection anchors AND a second occurrence for the contradiction.
# A corpus whose synopsis leads its text (cel) plants its contradictions in the
# excerpt (`continuity_source: "excerpts"`): a synopsis is not prose to check.
_CONTINUITY_WINDOW = 12000


def _finding_quote(finding: dict) -> str:
    """The text a finding quotes (SPEC-31's `quote`), with any surrounding
    quotation marks stripped."""
    q = finding.get("quote") or ""
    return str(q).strip().strip("\"'“”‘’").strip()


def _finding_record(finding: dict) -> dict:
    """A finding as the report keeps it: its scalar fields, strings cut to 400
    characters (the report is published; the checked prose is a corpus
    excerpt, not an author's)."""
    return {
        k: (v[:400] if isinstance(v, str) else v)
        for k, v in finding.items()
        if isinstance(v, (str, int, float, bool))
    }


def quote_verbatim_rate(findings: list[dict], prose: str) -> float | None:
    """Fraction of findings whose quote appears verbatim in the checked prose
    (whitespace-normalised); None when no finding quotes anything."""
    hay = " ".join(prose.split())
    quoted = [q for q in (_finding_quote(f) for f in findings) if len(q) >= 8]
    if not quoted:
        return None
    return round(sum(" ".join(q.split()) in hay for q in quoted) / len(quoted), 4)


@step("continuity", needs_api=True)
async def step_continuity(ctx: StepContext) -> dict:
    gt = ctx.ground_truth
    if not gt.get("continuity_injections"):
        return {"skipped": True, "reason": "corpus has no continuity injections"}
    source = (
        load_excerpts(ctx.book)
        if gt.get("continuity_source") == "excerpts"
        else ctx.corpus_text
    )
    window = source[:_CONTINUITY_WINDOW]
    # An injection overlapping an earlier one, or pushed past the window the
    # checker sees (`run_on` cuts at it), is unapplied, with why (review S6).
    injected_text, expected, not_applied = continuity.inject(
        window, gt["continuity_injections"], limit=_CONTINUITY_WINDOW
    )

    async def run_on(prose: str, tag: str) -> list[dict]:
        # The canon an author would have; the excerpt is beat 1 (SPEC-33).
        book = await _book_with_cast(ctx, eval_title(ctx.book, f"cont-{tag}"))
        chapter = await ctx.client.create_chapter(
            book["id"], "Chapter", summary=gt["canonical_beats"][0]["title"]
        )
        # Scaffold the scene with our injected/control prose directly — no
        # generation. Generating a placeholder scene only to overwrite it burned
        # ~4-6 LLM calls PER continuity run (x2 for injected+control) against the
        # free-tier daily budget, for prose we immediately discard.
        await ctx.client.create_scene(
            chapter["id"],
            content=prose[:_CONTINUITY_WINDOW],
            characters=[gt["cast"][0]],
        )
        return await ctx.client.run_continuity(book["id"], chapter["id"])

    injected = await run_on(injected_text, "injected")
    control = await run_on(window, "control")
    # SPEC-94 S2b: false positives per 1,000 words of the one clean control
    # text (what the checker saw: `run_on` caps it at the window).
    score = continuity.grade_continuity(
        expected, injected, [(window[:_CONTINUITY_WINDOW], control)], injected_text
    )
    # Precision on the injected run: findings that point at a planted error.
    on_target = sum(
        1
        for f in injected
        if any(continuity._finding_matches(e, f, injected_text) for e in expected)
    )
    # SPEC-94 S2: a planned injection that did not apply (its anchor past the
    # window, or gone) is reported, and recall is explicitly over the applied.
    skipped = continuity.unapplied(
        gt["continuity_injections"], expected, source, not_applied
    )
    return {
        **score.as_dict(),
        "score": score.detection_recall,
        "n_injections_planned": len(gt["continuity_injections"]),
        "n_injections_unapplied": len(skipped),
        "unapplied_injections": skipped,
        "recall_denominator": "applied injections (n_injected)",
        "source": gt.get("continuity_source") or "corpus",
        "n_findings": len(injected),
        "precision": round(on_target / len(injected), 4) if injected else None,
        "quote_verbatim": quote_verbatim_rate(injected, injected_text),
        # What the checker answered, kept so a miss can be read (did it say
        # nothing, or say something the matcher did not credit?). Under
        # --repeat the fold keeps every pass's (`run._aggregate`).
        "per_pass": {
            "detected": list(score.detected),
            "missed": list(score.missed),
            "findings": [_finding_record(f) for f in injected],
            "control_findings": [_finding_record(f) for f in control],
        },
    }


# --- Step 6: end-to-end prose through the product path (judge) ---------------
# What an author does: outline (memoised from the outline step) -> confirm the
# premise -> promote -> generate the planned scenes of the first chapter that
# casts at least two principals. Each scene is checked deterministically (cast
# recall caps R1; a repeated 6-gram across a beat or scene seam caps R4) and
# judged on R1-R5 with the canon, style guide, beats and prior text in view:
# scene score = R1 x mean(R2..R5). When the outline gives no such chapter, the
# step fails loudly (`path: "failed"`, score None; SPEC-39).
_PRIOR_WORDS = 250
# The judge grades the first five planned scenes (5 calls each); the rest get
# the deterministic checks only.
_JUDGED_SCENES = 5


async def _collect_scene(ctx: StepContext, scene_id: str) -> dict:
    scene = await ctx.client.get_scene(scene_id)
    req = scene.get("scene_request") or {}
    return {
        "id": scene_id,
        "status": scene.get("status"),
        "content": scene.get("content") or "",
        "characters": scene.get("characters") or [],
        "description": req.get("scene_description"),
        "name_warnings": scene.get("name_warnings"),
        # The planned beat the scene was written from (SPEC-23/24 request keys).
        "planned_beat_id": req.get("planned_beat_id"),
        "setting": req.get("setting"),
        "emotional_tone": req.get("emotional_tone"),
        "pov_character": req.get("pov_character"),
        # Each inner beat's prose, from GET /scenes/{id} (W1-S9).
        "beats": scene.get("beats") or [],
    }


async def _outline_into(ctx: StepContext, book: dict) -> list:
    """The book's outline: the outline step's (memoised) result stored into
    this book, or generated here when the cache has none."""
    generated_here = False

    async def gen():
        nonlocal generated_here
        out = await _generate_outline(ctx, book)
        generated_here = True
        return out

    out = await ctx.cache.memo(
        "outline", f"{ctx.ground_truth['synopsis']}|{OUTLINE_CACHE_KEY}", gen
    )
    if not isinstance(out, dict):  # back-compat: a bare content list
        out = {"content": out or []}
    content = out.get("content") or []
    if content and not generated_here:
        # An older cache entry has no `portable`: drop its foreign ids.
        await ctx.client.put_outline(
            book["id"], out.get("portable") or portable_outline(content, {})
        )
    return content


async def _planned_scenes(ctx: StepContext, book: dict) -> dict:
    """Generate the planned scenes of chapter 1, whatever its cast: the gated
    draw is pinned there (W10-3 (a)) and `prose_chapter` says so. Raises
    EvalClientError when the product path is not available (no outline,
    nothing to promote, chapter 1 has no planned beats): no other chapter."""
    from evals.harness.client import EvalClientError

    names = {cid: name for name, cid in book["character_ids"].items()}
    if not await _outline_into(ctx, book):
        raise EvalClientError("no outline to promote")
    promoted = await ctx.client.promote_all(book["id"])
    chapters = sorted(
        promoted.get("chapters") or [], key=lambda c: c.get("position") or 0
    )
    if not chapters:
        raise EvalClientError("the outline promoted no chapter")
    ch = chapters[0]
    detail = await ctx.client.get_chapter(ch["chapter_id"])
    cast = [names[c] for c in detail.get("character_ids") or [] if c in names]
    before = await ctx.client.usage()
    started = await ctx.client.generate_planned(ch["chapter_id"], {})  # 422 raises
    spent = (await ctx.client.usage())["tokens_used_24h"] - before["tokens_used_24h"]
    scenes = [await _collect_scene(ctx, s["id"]) for s in started["scenes"]]
    return {
        "path": "planned",
        "prose_chapter": ch["position"] + 1,  # W10-3 (a): gated == 1
        # SPEC-34: the batch at the default budget, and how far its
        # estimate ran over what the ledger recorded (target <= 1.3).
        "queued": started["queued"],
        "deferred": started["deferred"],
        "reason": started.get("reason"),
        "estimate_over_actual": (
            round(started["estimate"]["tokens"] / spent, 4)
            if spent and started.get("estimate")
            else None
        ),
        "chapter": {
            "id": ch["chapter_id"],
            "title": detail.get("title"),
            "summary": detail.get("summary"),
            "cast": cast,
            "pov": names.get(detail.get("pov_character_id") or ""),
            # SPEC-23: the beats as data, with their own cast, setting and
            # tone (cast as names, so the report reads without the ids).
            "planned_beats": [
                {
                    **b,
                    "characters": [
                        names[c] for c in b.get("character_ids") or [] if c in names
                    ],
                }
                for b in detail.get("planned_beats") or []
                if isinstance(b, dict)
            ],
        },
        "total": started.get("total"),
        "scenes": scenes,
    }


# Bumped when what a generation records changes (v4: no fallback path, the
# batch's queued/deferred; v5: its reason, and minor cast ported as secondary
# names; v7: voice.movement; v8: name_warnings; v9: the brief is known to
# them, and the hindsight example is ungendered; v10: chapter 1 only; v11:
# opaque eval titles, SPEC-94 D19-10 — the title reaches the canon prompt), so
# a stale cache entry is regenerated, not regraded.
PROSE_CACHE_KEY = "planned-v11"


def _planned_beat_text(scene: dict, beat: dict | None) -> str:
    """The planned beat's cast, setting and tone, as the judge reads them
    (what the scene was asked for; empty fields are left out)."""
    lines = []
    if beat is not None:
        lines.append(f"PLANNED BEAT: {beat.get('title', '')}")
        if beat.get("characters"):
            lines.append(f"BEAT CAST: {', '.join(beat['characters'])}")
        if beat.get("secondary_names"):
            lines.append(f"BEAT SECONDARY PEOPLE: {', '.join(beat['secondary_names'])}")
    setting = scene.get("setting") or (beat or {}).get("setting")
    tone = scene.get("emotional_tone") or (beat or {}).get("tone")
    if setting:
        lines.append(f"SETTING: {setting}")
    if tone:
        lines.append(f"TONE: {tone}")
    if scene.get("pov_character"):
        lines.append(f"POV CHARACTER: {scene['pov_character']}")
    return "".join(f"{ln}\n" for ln in lines)


def _beats_text(scene: dict) -> str:
    rows = [b for b in scene.get("beats") or [] if b.get("description")]
    if rows:
        return "\n".join(f"{i + 1}. {b['description']}" for i, b in enumerate(rows))
    return f"1. {scene.get('description') or '(no beats recorded)'}"


def _r2_gold(gt: dict) -> dict:
    """R2's voice samples: gold_lines plus speech_lines, a speaker's own quoted
    speech that only R2 reads, so retrieval and attribution keep their cast
    (W17-3)."""
    return (gt.get("speech_lines") or {}) | (gt.get("gold_lines") or {})


def _voice_block(gt: dict, cast: list[str]) -> str:
    gold = _r2_gold(gt)
    parts = []
    for name in cast:
        lines = [*(gold.get(name) or {}).get("train", [])]
        lines += (gold.get(name) or {}).get("test", [])
        if lines:
            parts.append(f"{name}:\n" + "\n".join(f'- "{ln}"' for ln in lines))
    return "\n\n".join(parts) or "(the corpus has no voice samples)"


# --- W18-6/7 (SPEC-93): the narrator, and the chapter as a whole --------------
# RN reads a scene's narration (dialogue removed) beside a fixed set of the
# source's own narration; RC reads the whole generated chapter against the
# outline chapter's plan. Both are reported as the `book` block, never in the
# prose score (D18-4).
_NARRATOR_SAMPLES = 3
_NARRATOR_SAMPLE_WORDS = 150
_NARRATOR_MIN_WORDS = 40
# The RC request stays well under a free-tier judge's per-request limit (Groq
# refused a ~9k-token request with a 413): ~3000 words of chapter.
_RC_CHAPTER_WORDS = 3000
_TRIM = "[…]"


def _paragraphs(text: str) -> list[str]:
    return [" ".join(p.split()) for p in re.split(r"\n\s*\n", text) if p.strip()]


def _chapter_body(text: str, heading: str) -> str:
    """The excerpt text from `heading` (alone on its line) to the next one."""
    from evals.tools.headings import HEADING_ALONE

    m = re.search(rf"(?m)^{re.escape(heading)}\s*$", text)
    if not m:
        return ""
    nxt = re.search(HEADING_ALONE, text[m.end() :])
    end = m.end() + nxt.start() if nxt else len(text)
    return text[m.end() : end]


def _narrator_source(book: str, pov: str | None) -> tuple[str, str, bool]:
    """(text, who, quoted): the POV character's own narration when spec.json's
    `voice_sources` names their chapters, else the whole excerpt ("corpus")."""
    text = load_excerpts(book)
    spec = CORPORA / book / "spec.json"
    sources = (
        json.loads(spec.read_text("utf-8")).get("voice_sources") or {}
        if spec.exists()
        else {}
    )
    src = sources.get(pov) if pov else None
    if src and src.get("chapters"):
        body = "\n\n".join(_chapter_body(text, h) for h in src["chapters"])
        if body.strip():
            return body, pov, bool(src.get("quoted"))
    return text, "corpus", False


def _to_full_stop(words: list[str], limit: int) -> str:
    """The first `limit` words, cut back to the last full stop among them."""
    kept = " ".join(words[:limit])
    if len(words) <= limit:
        return kept
    ends = [m.end() for m in re.finditer(r"[.!?][\"')\]\u201d\u2019]?(?=\s|$)", kept)]
    return kept[: ends[-1]] if ends else kept + " …"


def narrator_samples(book: str, pov: str | None = None) -> tuple[list[str], str]:
    """(samples, who): the source narrator, deterministically. From the POV
    character's `voice_sources` chapters when the chapter's POV maps there,
    else the whole excerpt: of the paragraphs that are narration (>= 40 words,
    >= 90% of them outside quotes, by the extractor's `narration_of`; a
    `quoted` teller's frame quotes stripped first), three spread from the first
    to the last, each cut back to its last full stop before 150 words."""
    from app.parsing.character_extractor import narration_of

    try:
        text, who, quoted = _narrator_source(book, pov)
    except FileNotFoundError:
        return [], "corpus"
    pure = []
    for p in _paragraphs(text):
        if quoted:
            p = p.strip('"\u201c\u201d').strip()
        n = " ".join(narration_of(p).split())
        words = len(n.split())
        if words >= _NARRATOR_MIN_WORDS and words >= 0.9 * len(p.split()):
            pure.append(n)
    k, n = _NARRATOR_SAMPLES, len(pure)
    if n > k:
        pure = [pure[i * (n - 1) // (k - 1)] for i in range(k)]
    return [_to_full_stop(x.split(), _NARRATOR_SAMPLE_WORDS) for x in pure], who


def scene_narration(text: str) -> str:
    """The scene's narration, the same kind of text as the samples: only its
    paragraphs that are at least half narration, each with its quoted speech
    and the speech-tag clauses beside it removed (the extractor's
    `_tagless_narration`, by `tag_spans`, for double and single quotes alike)."""
    from app.parsing.character_extractor import _tagless_narration

    out = []
    for p in _paragraphs(text):
        n = _tagless_narration(p)
        if n and len(n.split()) >= 0.5 * len(p.split()):
            out.append(n)
    return "\n\n".join(out)


def rn_content(samples: list[str], narration: str, style: dict | None = None) -> str:
    """RN's judge input: the book's configured POV/tense (when its style guide
    has them), NARRATOR SAMPLES, then the TEXT TO SCORE."""
    style = style or {}
    head = "; ".join(f"{k}: {style[k]}" for k in ("pov", "tense") if style.get(k))
    shown = "\n\n".join(f"{n + 1}. {s}" for n, s in enumerate(samples))
    return (
        (f"THE BOOK'S CONFIGURED NARRATION: {head}\n\n" if head else "")
        + "NARRATOR SAMPLES (the source's own narration, quoted speech removed):\n"
        f"{shown}\n\n"
        "TEXT TO SCORE (the generated scene's narration: its dialogue and the "
        "speech tags beside it were removed, and paragraphs that were mostly "
        "dialogue left out):\n"
        f"{narration}"
    )


def _trim_middle(text: str, words: int) -> tuple[str, bool]:
    """`text` cut to its first and last `words`/2 words, the middle replaced
    by an explicit "[…]"; (text, False) when it already fits."""
    spans = [m.span() for m in re.finditer(r"\S+", text)]
    if len(spans) <= words:
        return text, False
    head = max(1, words // 2)
    tail = max(1, words - head)
    return f"{text[: spans[head - 1][1]]} {_TRIM} {text[spans[-tail][0] :]}", True


def rc_content(
    chapter: dict, scenes: list[str], budget: int = _RC_CHAPTER_WORDS
) -> tuple[str, bool]:
    """RC's judge input: the outline chapter as the PLAN, then the generated
    chapter (scenes in order). Over `budget` words, each scene over its share
    is trimmed in the middle with "[…]", and the input says so."""
    share = budget // max(1, len(scenes))
    titles = [b.get("title") for b in chapter.get("planned_beats") or []]
    beats = "".join(f"{n + 1}. {t}\n" for n, t in enumerate(t for t in titles if t))
    beats = f"PLANNED BEATS (in order):\n{beats}" if beats else ""
    over = sum(len(s.split()) for s in scenes) > budget
    parts, trimmed = [], False
    for n, s in enumerate(scenes):
        text, cut = _trim_middle(s, share) if over else (s, False)
        trimmed = trimmed or cut
        parts.append(f"[Scene {n + 1}]\n{text}")
    note = (
        f'; scenes over {share} words are trimmed in the middle, "{_TRIM}" '
        "marks each cut"
        if trimmed
        else ""
    )
    return (
        f"PLAN (the outline's chapter):\nCHAPTER: {chapter.get('title') or ''}\n"
        f"{chapter.get('summary') or ''}\n{beats}\n"
        f"CHAPTER TO SCORE ({len(scenes)} scenes in order{note}):\n"
        + "\n\n".join(parts)
    ), trimmed


def _grade_scene_checks(scene: dict, prev_text: str, forms: dict) -> dict:
    """Deterministic pre-checks: {caps, warnings, cast_recall, seams...}.

    R1 (S4): the cap fires only when the scene has a cast and none of it is
    named on the page. A principal the scene's own plan (brief + beats) names
    who is never named on the page is a warning; the judge's R1 stands."""
    from evals.graders import seams

    text = scene["content"]
    cast = [n for n in scene.get("characters") or [] if n in forms]
    named = [n for n in cast if named_in(text, forms[n])]
    plan = " ".join(
        [scene.get("description") or ""]
        + [b.get("description") or "" for b in scene.get("beats") or []]
    )
    caps: dict[str, str] = {}
    if cast and not named:
        caps["R1"] = "none of the scene's cast is on the page"
    warnings = [
        f"{n} is in the plan but never named"
        for n in cast
        if n not in named and named_in(plan, forms[n])
    ]
    contents = [b["content"] for b in scene.get("beats") or [] if b.get("content")]
    beat_seams = seams.seam_report(contents)
    scene_seam = len(seams.shared(prev_text, text)) if prev_text else 0
    if beat_seams["max_overlap"]:
        caps["R4"] = f"repeated text across a beat seam ({beat_seams['max_overlap']})"
    elif scene_seam:
        caps["R4"] = f"repeated text across the scene seam ({scene_seam})"
    return {
        "caps": caps,
        "warnings": warnings,
        "cast": cast,
        "cast_recall": round(len(named) / len(cast), 4) if cast else None,
        "beat_seams": beat_seams,
        "scene_seam_overlap": scene_seam,
    }


def planned_beat_of(scene: dict, beats: list[dict]) -> dict | None:
    """The chapter's planned beat this scene was written from: by the
    request's `planned_beat_id`, else by its scene description."""
    from app.planning.planned_beat import beat_scene_description

    pid = scene.get("planned_beat_id")
    if pid:
        for b in beats:
            if b.get("node_id") == pid:
                return b
    desc = " ".join((scene.get("description") or "").split())
    for b in beats:
        if desc and " ".join(beat_scene_description(b).split()) == desc:
            return b
    return None


def cast_from_beat(scene: dict, beat: dict | None, chapter: dict) -> bool | None:
    """§5.2 `cast_from_beat` (F2): the scene's cast is its beat's cast (the
    chapter's when the beat names none; a secondary name now in the cast
    counts, by `classify_people`) plus the chapter POV. None when no planned
    beat matches."""
    from app.planning.outline import CastIndex, classify_people

    if beat is None:
        return None
    chapter_cast = list(chapter.get("cast") or [])
    pool = chapter_cast + list(scene.get("characters") or [])
    index = CastIndex(SimpleNamespace(id=n, name=n) for n in pool)
    refs = [*(beat.get("characters") or []), *(beat.get("secondary_names") or [])]
    want = set(classify_people(refs, index, None).ids or chapter_cast)
    if chapter.get("pov"):
        want.add(chapter["pov"])
    return set(scene.get("characters") or []) == want


def withheld_rows(body: dict) -> list[dict]:
    """One scene's grounding API body as `voice.withheld` export rows, with the
    count past the record's cap (`withheld_more`, W10-4)."""
    return [
        {"beat": b["description"], "owner": g["name"]}
        | {"lines": [{"text": w["text"], "rule": w["rule"]} for w in g["withheld"]]}
        | {WITHHELD_MORE: g.get(WITHHELD_MORE, 0)}
        for b in body.get("beats") or []
        for g in b["characters"]
        if g.get("withheld")
    ]


@step("prose", needs_api=True)
async def step_prose(ctx: StepContext) -> dict:
    from evals.harness.client import EvalClientError

    gt = ctx.ground_truth
    forms = _forms(gt)
    book = await _book_with_cast(ctx, eval_title(ctx.book, "prose"))

    async def gen():
        # Voice indexing costs an extraction run, so only a real generation
        # pays for it (a cache hit re-grades without uploading).
        voice = (
            await _index_voice(ctx, book["id"], list(book["character_ids"]))
            if gt.get("gold_lines")
            else None
        )
        out = await _planned_scenes(ctx, book)
        if voice:  # W9-1 (b): what the product withheld, per beat (SPEC-69)
            voice["withheld"] = [
                row
                for sc in out.get("scenes") or []
                for row in withheld_rows(await ctx.client.scene_grounding(sc["id"]))
            ]
        return {**out, "voice": voice}

    # A failure is not memoised (S5): the next run tries the planned path again.
    try:
        produced = await ctx.cache.memo("prose", f"{gt['book']}|{PROSE_CACHE_KEY}", gen)
    except EvalClientError as e:
        return {"path": "failed", "reason": str(e)[:300], "score": None, "words": 0}
    scenes = [s for s in produced.get("scenes") or [] if s.get("content", "").strip()]
    result: dict = {
        "path": produced.get("path"),
        "prose_chapter": produced.get("prose_chapter"),
        "queued": produced.get("queued"),
        "deferred": produced.get("deferred"),
        "reason": produced.get("reason"),
        "estimate_over_actual": produced.get("estimate_over_actual"),
        "chapter": (produced.get("chapter") or {}).get("title"),
        "voice": produced.get("voice"),
        "n_scenes": len(produced.get("scenes") or []),
        "scene_status": [s.get("status") for s in produced.get("scenes") or []],
    }
    if not scenes:
        # Generation failed/blocked: score 0 rather than crash or judge "(empty)".
        return {
            **result,
            "score": 0.0,
            "judge_explanation": "no prose generated (terminal status="
            f"{result['scene_status']}: failed, blocked, or quota-exhausted)",
            "words": 0,
            "cast_named": 0.0,
        }

    canon = await _canon_block(ctx, book["id"])
    style = _style_text(book.get("style"))
    chapter = produced.get("chapter") or {}
    planned = chapter.get("planned_beats") or []
    alias_forms = [f for fs in forms.values() for f in fs]
    owned = gt.get("owned_phrases") or {}
    gold = _r2_gold(gt)
    # W18-6: the source's narrator, the chapter POV's own when it has one.
    samples, sampled = narrator_samples(ctx.book, chapter.get("pov"))
    detail, prev_text, r2_lines = [], "", 0
    for i, sc in enumerate(scenes):
        checks = _grade_scene_checks(sc, prev_text, forms)
        rate, unknown = _unknown_canon(sc["content"], gt)
        beat = planned_beat_of(sc, planned) if planned else None
        row = {
            "scene_id": sc["id"],
            "words": len(sc["content"].split()),
            "n_beats": len(sc.get("beats") or []),
            "cast": checks["cast"],
            "cast_recall": checks["cast_recall"],
            "planned_beat": beat,
            "cast_from_beat": cast_from_beat(sc, beat, chapter),
            "beat_seam_max_overlap": checks["beat_seams"]["max_overlap"],
            "beat_seams_dirty": checks["beat_seams"]["dirty_seams"],
            "scene_seam_overlap": checks["scene_seam_overlap"],
            "unknown_rate_canon": rate,
            "unknown_canon": unknown,
            "name_warnings": sc.get("name_warnings"),  # the app's, beside ours
            "deterministic_failures": checks["caps"],
            "deterministic_warnings": checks["warnings"],
            "borrowed_phrase": plot.borrowed_phrase(
                sc["content"], checks["cast"], owned
            ),
        }
        names = sc.get("characters") or []
        spoken = cast_spoken_lines(sc["content"], names, forms, every=True)
        loose = [r for r in spoken if not r["speaker"] and i < _JUDGED_SCENES]
        cast_forms = {n: forms.get(n, [n]) for n in names}
        said = await _judge_speakers(
            ctx, sc["content"], cast_forms, [r["line"] for r in loose]
        )
        for r, who in zip(loose, said):
            r["speaker"], r["judged"] = who, True
        # N5: one speaker's consecutive lines in a paragraph are one line, as
        # the tags' are, so r2_lines compares across r2_source.
        row["spoken_lines"], prev = [], {}
        for r in spoken:
            if r["speaker"] and (prev.get("speaker"), prev.get("para")) == (
                r["speaker"],
                r["para"],
            ):
                row["spoken_lines"][-1]["line"] += " " + r["line"]
            elif r["speaker"]:
                row["spoken_lines"].append({k: r[k] for k in ("speaker", "line")})
            prev = r
        src = {"judged" in r for r in spoken if r["speaker"]}
        row["r2_source"] = (
            "mixed" if len(src) == 2 else "judge" if True in src else "tags"
        )
        if i < _JUDGED_SCENES:
            prior = " ".join(prev_text.split()[-_PRIOR_WORDS:]) or "(the scene opens)"
            base = (
                f"CANON:\n{canon}\n\nSTYLE GUIDE:\n{style}\n\n"
                f"CHAPTER: {chapter.get('title')}\n{chapter.get('summary') or ''}\n\n"
                f"SCENE BRIEF: {sc.get('description') or ''}\n"
                f"{_planned_beat_text(sc, beat)}"
                f"CHARACTERS IN THE SCENE: {', '.join(sc.get('characters') or [])}\n\n"
                f"PLANNED BEATS (in order):\n{_beats_text(sc)}\n\n"
                f"PRIOR TEXT (end of the previous scene):\n{prior}\n\n"
                f"SCENE TO SCORE:\n{sc['content']}"
            )
            # W15-3: R2 grades only lines credited to a cast speaker who has
            # voice samples, and is not applicable under two such speakers.
            voiced = [r for r in row["spoken_lines"] if gold.get(r["speaker"])]
            contents = {rid: base for rid in rubrics.SCENE_RUBRICS}
            contents["R2"] = (
                f"VOICE SAMPLES (each character's own lines from the book):\n"
                f"{_voice_block(gt, sc.get('characters') or [])}\n\n"
                f"CHARACTERS IN THE SCENE: {', '.join(sc.get('characters') or [])}\n\n"
                "SPOKEN LINES (speaker tags and names removed; attribute each):\n"
                + "\n".join(
                    f"{n + 1}. {mask_names(r['line'], alias_forms)}"
                    for n, r in enumerate(voiced)
                )
            )
            if len({r["speaker"] for r in voiced}) < 2:
                del contents["R2"]
            else:
                r2_lines += len(voiced)
            # W18-6: RN, the narration (dialogue removed) beside the source's.
            narration = scene_narration(sc["content"])
            if samples and narration:
                contents["RN"] = rn_content(samples, narration, book.get("style"))
            judged = await _judge_rubrics(ctx, contents, checks["caps"])
            if not (samples and narration):
                judged["RN"] = {
                    "score": None,
                    "explanation": "not applicable: "
                    + ("no narration" if samples else "no source narration samples"),
                    "not_applicable": True,
                }
            judged.setdefault(
                "R2",
                {
                    "score": None,
                    "explanation": "not applicable: under two cast speakers "
                    "with voice samples have attributed lines",
                    "not_applicable": True,
                },
            )
            row["rubrics"] = judged
            row["score"] = rubrics.scene_score(_scores(judged), _unscored_ids(judged))
        detail.append(row)
        prev_text = sc["content"]

    prose = "\n\n".join(s["content"] for s in scenes)
    cast = chapter.get("cast") or list(forms)[:2]
    principals = [n for n in cast if n in forms] or list(forms)[:2]
    named = [n for n in principals if named_in(prose, forms.get(n, [n]))]
    scored = [r["score"] for r in detail if r.get("score") is not None]
    matched = [r["cast_from_beat"] for r in detail if r["cast_from_beat"] is not None]
    means = {}
    for rid in rubrics.SCENE_RUBRICS:
        vals = [
            r["rubrics"][rid]["score"]
            for r in detail
            if r.get("rubrics") and r["rubrics"][rid]["score"] is not None
        ]
        means[rid] = round(sum(vals) / len(vals), 4) if vals else None
    r2s = [r["rubrics"]["R2"]["score"] for r in detail if r.get("rubrics")]
    explanations = [
        f"scene {n + 1} {rid}: {j['explanation']}"
        for n, r in enumerate(detail)
        for rid, j in (r.get("rubrics") or {}).items()
        if rid in rubrics.SCENE_RUBRICS  # RN's are in `book` (D18-4)
    ]
    # W18-7: RC, one judge call on the whole chapter against its plan.
    rc_input, rc_trimmed = rc_content(chapter, [s["content"] for s in scenes])
    rc = (await _judge_rubrics(ctx, {"RC": rc_input}))["RC"]
    rns = [
        r["rubrics"]["RN"]["score"]
        for r in detail
        if r.get("rubrics") and r["rubrics"]["RN"]["score"] is not None
    ]
    scene_judgments = [
        j
        for r in detail
        for rid, j in (r.get("rubrics") or {}).items()
        if rid in rubrics.SCENE_RUBRICS
    ]
    book_block = {
        "rn_mean": round(sum(rns) / len(rns), 4) if rns else None,
        "rc": rc["score"],
        "rc_explanation": rc["explanation"]
        + (' [chapter trimmed for length: "[…]" marks each cut]' if rc_trimmed else ""),
        "rc_trimmed": rc_trimmed,
        # SPEC-94 S8: the evidence under rn_mean — scenes whose narration made
        # RN applicable, and those of them the judge gave a number.
        "rn_eligible": sum(
            1
            for r in detail
            if r.get("rubrics") and not r["rubrics"]["RN"].get("not_applicable")
        ),
        "rn_scored": len(rns),
        "narrator_samples": len(samples),
        "narrator_sampled": sampled,
        # SPEC-94 S2a: RN (per scene) and RC the judge did not score.
        "unscored": unscored_tally(
            [rc] + [r["rubrics"]["RN"] for r in detail if r.get("rubrics")]
        ),
    }
    return {
        **result,
        "score": round(sum(scored) / len(scored), 4) if scored else None,
        "rubric_means": means,
        # SPEC-94 S2a: scene rubrics the judge did not score, and the scenes
        # left unscored by them (out of `score`'s mean, never scored lower).
        "unscored": unscored_tally(
            scene_judgments,
            items=unscored_items(detail, rubrics.SCENE_RUBRICS),
        ),
        # Review N3: how much R2 rests on (W15-3 makes it not applicable).
        "r2_applicable": (
            round(sum(r2 is not None for r2 in r2s) / len(r2s), 4) if r2s else None
        ),
        "r2_lines": r2_lines,
        "words": len(prose.split()),
        "cast_named": round(len(named) / max(1, len(principals)), 4),
        "beat_seam_max_overlap": max(r["beat_seam_max_overlap"] for r in detail),
        "scene_seam_max_overlap": max(r["scene_seam_overlap"] for r in detail),
        # §5.2: the R1 cap fires on 0 scenes; every scene's cast is its beat's.
        "r1_capped_scenes": sum(
            1 for r in detail if "R1" in r["deterministic_failures"]
        ),
        "cast_from_beat": (round(sum(matched) / len(matched), 4) if matched else None),
        "planned_beats": planned,
        "scenes": detail,
        "judge_explanation": " | ".join(explanations)[:4000],
        # D18-4: beside the score, never in it.
        "book": book_block,
    }


# --- Step 6b: AI revision of a scene (SPEC-19 / SPEC-25; tpm-plan §3.4) -------
# Three revisions of one generated cel scene, through the API, each as the
# author would ask, in sequence (SPEC-45): a paragraph inside beat 1 is
# tightened and ACCEPTED, then an exchange ("make Zara colder", discarded) and
# a beat ("redo beat 2", discarded) are asked of the accepted draft. A 409 is
# recorded as the author saw it (`refused`), not scored. Deterministic: the text
# outside the range is byte-identical and the span names nobody new outside the
# canon. Judged on RA (instruction adherence) and R5 (the span's continuity with
# its surroundings): score = mean over revisions of mean(RA, R5).
_REVISE_FALLBACK_PARAGRAPHS = 8


def _paragraph_spans(text: str) -> list[tuple[int, int]]:
    """(start, end) of each non-blank paragraph of `text`."""
    out, at = [], 0
    for para in text.split("\n\n"):
        stripped = para.strip()
        if stripped:
            start = at + para.index(stripped)
            out.append((start, start + len(stripped)))
        at += len(para) + 2
    return out


SHORT_SCENE = "no paragraph of >= 30 words"
TIGHTEN_INSTRUCTION = "Tighten this paragraph: cut every redundant word."
TIGHTENS = 3  # D2: requested on distinct paragraphs; the first is accepted


def tighten_requests(draft: str, beats: list[dict]) -> list[dict]:
    """Up to TIGHTENS distinct paragraphs of >= 30 words: the longest of beat
    1's prose first, so the redo of beat 2 meets its own text (else the
    scene's longest), then the longest of the rest, in turn (D2)."""
    first = (beats[0].get("content") or "").strip() if beats else ""
    at = draft.find(first) if first else -1
    # W5b's five-word target came back unchanged (RA 0.55): >= 30 words.
    paras = [p for p in _paragraph_spans(draft) if len(draft[slice(*p)].split()) >= 30]
    inside = [p for p in paras if at >= 0 and at <= p[0] <= p[1] <= at + len(first)]
    longest = sorted(paras, key=lambda p: p[0] - p[1])
    spans = sorted(inside, key=lambda p: p[0] - p[1])[:1] or longest[:1]
    spans += [p for p in longest if p not in spans][: TIGHTENS - len(spans)]
    return [
        {"id": "tighten" if i == 0 else f"tighten_{i + 1}", "kind": "tighten"}
        | {"instruction": TIGHTEN_INSTRUCTION, "range": {"start": a, "end": b}}
        for i, (a, b) in enumerate(spans)
    ]


def revise_requests(draft: str, has_beats: bool, colder: str = "Zara") -> list[dict]:
    """The requests asked of the accepted draft: an exchange, and the beat one
    when the scene has beats. The redo carries a direction and no keep clause:
    the keep line is the product's job (B-4)."""
    paras = _paragraph_spans(draft)
    out = []
    talk = [
        i
        for i, (a, b) in enumerate(paras)
        if colder in draft[a:b] and ('"' in draft[a:b] or "“" in draft[a:b])
    ]
    if talk:
        i = talk[0]
        j = min(i + 1, len(paras) - 1)
        out.append(
            {
                "id": "colder",
                "instruction": f"Make {colder} colder in this exchange.",
                "range": {"start": paras[i][0], "end": paras[j][1]},
            }
        )
    if has_beats:
        redo = (
            "Redo beat 2: let Milo notice one thing about the room that unsettles him."
        )
        out.append({"id": "redo_beat", "instruction": redo, "beat_index": 1})
    return out


def revision_checks(
    draft: str, proposal: str, start: int, end: int, gt: dict
) -> tuple[dict, dict[str, str]]:
    """{outside_identical, new_names, revised}, and the caps they imply."""
    tail = len(draft) - end
    outside = (
        len(proposal) >= start + tail
        and proposal[:start] == draft[:start]
        and proposal[len(proposal) - tail :] == draft[end:]
    )
    revised = proposal[start : len(proposal) - tail] if outside else proposal
    _, unknown = _unknown_canon(revised, gt, draft)
    caps: dict[str, str] = {}
    if not outside:
        caps["RA"] = "text outside the range changed"
    if unknown:
        caps["R5"] = f"new name(s) outside the canon: {', '.join(unknown)}"
    return {
        "outside_identical": outside,
        "new_names": unknown,
        "revised": revised,
    }, caps


async def _revise_scene(ctx: StepContext) -> tuple[str | None, str]:
    """A scene to revise: the prose step's first scene when it lives in this
    app (it has beats), else a scene created from its prose (or the corpus
    excerpt) with no beats. Returns (scene_id, how)."""
    from evals.harness.client import EvalClientError

    gt = ctx.ground_truth
    produced = ctx.cache.get("prose", f"{gt['book']}|{PROSE_CACHE_KEY}") or {}
    first = next(
        (s for s in produced.get("scenes") or [] if (s.get("content") or "").strip()),
        None,
    )
    if first is not None:
        try:
            live = await ctx.client.get_scene(first["id"])
            if (live.get("content") or "").strip():
                return first["id"], "prose step scene"
        except Exception:  # noqa: BLE001 - another app's scene: create one
            pass
    text = (first or {}).get("content") or "\n\n".join(
        load_excerpts(ctx.book).split("\n\n")[:_REVISE_FALLBACK_PARAGRAPHS]
    )
    book = await _book_with_cast(ctx, eval_title(ctx.book, "revise"))
    chapter = await ctx.client.create_chapter(
        book["id"], "Revise", summary="revise eval"
    )
    try:
        scene = await ctx.client.create_scene(
            chapter["id"], content=text, characters=list(book["character_ids"])[:2]
        )
    except EvalClientError:
        return None, "could not create a scene"
    return scene.get("id"), "created scene (no beats)"


@step("revise", needs_api=True)
async def step_revise(ctx: StepContext) -> dict:
    gt = ctx.ground_truth
    scene_id, how = await _revise_scene(ctx)
    if not scene_id:
        return {"skipped": True, "reason": how}
    beats = await ctx.client.scene_beats(scene_id)
    scene = await ctx.client.get_scene(scene_id)
    # The draft the revise API counts offsets against (edited, else generated).
    draft = (await ctx.client.revise_draft(scene_id)) or (
        scene.get("content") or ""
    ).strip()
    # "Make Zara colder": the corpus' second principal, by first name.
    second = list(_forms(gt))[1:2]
    colder = second[0].split()[0] if second else "Zara"
    canon = await _canon_block(ctx, scene["book_id"]) if scene.get("book_id") else ""

    async def run(req: dict) -> dict:
        body = {k: v for k, v in req.items() if k not in ("id", "kind")}
        return await ctx.client.revise(scene_id, body)

    from evals.harness.client import EvalClientError

    async def one(req: dict, draft: str) -> tuple[dict, dict]:
        row: dict = {"id": req["id"], "instruction": req["instruction"]}
        row |= {"kind": req["kind"]} if "kind" in req else {}
        try:
            out = await ctx.cache.memo(
                "revise", f"{gt['book']}|{req['id']}|{draft}", lambda: run(req)
            )
        except EvalClientError as e:
            # The API refused: a 409 ("The beat was edited") is what the author
            # would have seen, recorded unscored; any other refusal scores 0.
            refused = "(409)" in str(e)
            row.update(error=str(e)[:300], score=None if refused else 0.0)
            return row | ({"refused": True} if refused else {}), {}
        prop = out.get("proposal") or {}
        if not prop.get("content") or prop.get("status") not in (
            "proposed",
            "discarded",
        ):
            row.update(
                error=f"no proposal (job {(out.get('job') or {}).get('status')}: "
                f"{(out.get('job') or {}).get('error') or ''})"[:300],
                score=0.0,
            )
            return row, {}
        start, end = prop.get("range") or [0, len(draft)]
        base = out.get("draft") or draft
        checks, caps = revision_checks(base, prop["content"], start, end, gt)
        said = re.split(r"(?<=[.!?])\s+", base[start:end].strip())  # D6, reported:
        kept = sum(x in checks["revised"] for x in said) / len(said)  # sentences
        row.update(
            range=[start, end],
            untouched_share=round(kept, 4),  # of the target kept verbatim
            outside_identical=checks["outside_identical"],
            new_names=checks["new_names"],
            warnings=prop.get("warnings") or [],
            dropped_callbacks=prop.get("dropped_callbacks"),
            borrowed_phrase=plot.borrowed_phrase(checks["revised"], cast, owned),
            deterministic_failures=caps,
        )
        if req.get("kind") == "tighten":  # W8-1 (c), reported: the grader's stems
            target = base[start:end]
            row["tighten_cut"] = prompt_contract.tighten_cut(target, checks["revised"])
            row["content_kept"] = prompt_contract.content_share(
                target, checks["revised"]
            )
        before = base[max(0, start - 1200) : start]
        after = base[end : end + 1200]
        content = (
            f"CANON:\n{canon or '(see the passage)'}\n\n"
            f"INSTRUCTION: {req['instruction']}\n\n"
            f"BEFORE THE PASSAGE (unchanged):\n{before or '(the scene opens)'}\n\n"
            f"PASSAGE BEFORE REVISION:\n{base[start:end]}\n\n"
            f"PASSAGE AFTER REVISION:\n{checks['revised']}\n\n"
            f"AFTER THE PASSAGE (unchanged):\n{after or '(the scene ends)'}"
        )
        judged = await _judge_rubrics(
            ctx, {rid: content for rid in rubrics.REVISE_RUBRICS}, caps
        )
        row["rubrics"] = judged
        row["score"] = rubrics.revise_score(_scores(judged), _unscored_ids(judged))
        return row, prop

    async def discarded(req: dict, draft: str) -> dict:
        row, prop = await one(req, draft)
        if prop.get("id") and prop.get("status") == "proposed":
            try:
                await ctx.client.discard_proposal(scene_id, prop["id"])
            except Exception:  # noqa: BLE001 - tidy-up only
                pass
        return row

    cast, owned = scene.get("characters") or [], gt.get("owned_phrases") or {}
    rows, untightened = [], draft
    tightens = tighten_requests(draft, beats)
    if tightens:  # the first accepted, and verified: the draft is the proposal
        row, prop = await one(tightens[0], draft)
        try:
            await ctx.client.accept_proposal(scene_id, prop["id"])
            draft = await ctx.client.revise_draft(scene_id)
            row["accepted"] = draft == prop["content"]
        except Exception as e:  # noqa: BLE001 - recorded, the others still run
            row.update(accepted=False, accept_error=str(e)[:300])
        rows.append(row)
    else:  # recorded: the tighten row says why, instead of being missing
        rows.append({"id": "tighten", "kind": "tighten", "error": SHORT_SCENE})
    # D2: the other tightens are asked of the accepted draft and discarded. The
    # first left their paragraphs as they were, moved by its change in length.
    for req in tightens[1:]:
        a, b = req["range"]["start"], req["range"]["end"]
        moved = len(draft) - len(untightened)
        at = a if b <= tightens[0]["range"]["start"] else a + moved
        if draft[at : at + b - a] != untightened[a:b]:
            rows.append(req | {"error": "the paragraph changed with the first"})
            continue
        req |= {"range": {"start": at, "end": at + b - a}}
        rows.append(await discarded(req, draft))
    for req in revise_requests(draft, bool(beats), colder):
        rows.append(await discarded(req, draft))

    scored = [r["score"] for r in rows if r.get("score") is not None]
    graded = [r for r in rows if "outside_identical" in r]
    tighten_ras = [
        ((r.get("rubrics") or {}).get("RA") or {}).get("score")
        for r in rows
        if r.get("kind") == "tighten"
    ]
    return {
        "scene": how,
        "n_revisions": len(rows),
        "outside_identical": (
            f"{sum(r['outside_identical'] for r in graded)}/{len(graded)}"
        ),
        "new_names": sorted({n for r in graded for n in r["new_names"]}),
        "rubric_means": {
            rid: _mean_or_none(
                [
                    r["rubrics"][rid]["score"]
                    for r in rows
                    if r.get("rubrics") and r["rubrics"][rid]["score"] is not None
                ]
            )
            for rid in rubrics.REVISE_RUBRICS
        },
        "revisions": rows,
        # SPEC-94 S2a: RA/R5 the judge did not score, and the revisions they
        # left unscored (out of `score`'s mean).
        "unscored": unscored_tally(
            [j for r in rows for j in (r.get("rubrics") or {}).values()],
            items=unscored_items(rows),
        ),
        # D2: the tightens requested and their RAs, which the act rule reads
        # (history `tighten_ra_1..3`).
        "tighten_n": len(tightens),
        "tighten_ras": tighten_ras,
        "score": round(sum(scored) / len(scored), 4) if scored else None,
    }


def _mean_or_none(vals: list[float]) -> float | None:
    return round(sum(vals) / len(vals), 4) if vals else None


# --- Step 7: ensemble vs prose (SPEC-14) -------------------------------------
# The same two-character scene in both modes, graded on deterministic action
# coverage (every present character visibly acts) and the judge. Reports the
# delta, which is what decides whether the ensemble's cost is worth gating on
# the paid tier (docs/BRD.md §6.1). Skips when the tier runs ensemble as prose.
@step("ensemble", needs_api=True)
async def step_ensemble(ctx: StepContext) -> dict:
    from evals.graders.ensemble import action_coverage

    gt = ctx.ground_truth
    cast = (list(gt.get("gold_lines") or {}) or list(gt.get("cast", [])))[:2]
    book = await _book_with_cast(ctx, eval_title(ctx.book, "ens"))
    cast = [c for c in cast if c in book["character_ids"]] or list(
        book["character_ids"]
    )[:2]
    chapter = await ctx.client.create_chapter(
        book["id"], "An encounter", summary="two of the leads meet and disagree"
    )
    base = {
        "character_ids": [book["character_ids"][c] for c in cast],
        "scene_description": "The two meet at night and argue about whether to press on.",
        "setting": "a fog-bound street",
        "emotional_tone": "tense",
        "target_word_count": 400,
    }
    rubric = (
        "Judge this scene: do BOTH named characters visibly act (not only speak), "
        "and do their voices read as distinct? Characters: " + ", ".join(cast)
    )
    out: dict = {"characters": cast}
    asked: list[dict] = []
    for mode in ("prose", "ensemble"):
        scene = await ctx.client.generate_scene(chapter["id"], {**base, "mode": mode})
        if mode == "ensemble" and scene.get("mode_used") != "ensemble":
            return {
                "skipped": True,
                "reason": "the tier ran ensemble as prose (set LLM_TIER=paid)",
            }
        prose = scene.get("content") or ""
        judge, why = await _judge(ctx, rubric, prose or "(empty)")
        asked.append({"score": judge, "explanation": why})
        out[mode] = {
            "action_coverage": action_coverage(prose, cast),
            "judge": judge,
            "words": len(prose.split()),
        }
        if judge is None:
            out["judge_explanation"] = why
    out["action_coverage_delta"] = round(
        out["ensemble"]["action_coverage"] - out["prose"]["action_coverage"], 4
    )
    judged = out["ensemble"]["judge"] is not None and out["prose"]["judge"] is not None
    # Without a judge the deterministic action-coverage metrics still report.
    out["judge_delta"] = (
        round(out["ensemble"]["judge"] - out["prose"]["judge"], 4) if judged else None
    )
    out["score"] = (
        out["ensemble"]["action_coverage"] * out["ensemble"]["judge"]
        if judged
        else None
    )
    out["unscored"] = unscored_tally(asked, items=int(not judged))  # SPEC-94 S2a
    return out


# Registered last so `--steps all` spends its draws after the scene steps (S-3).
step("attribution", needs_api=True)(step_attribution)


# --- Prompt contract over the relay archive ------------------------------------
# Deterministic checks of what the app SENT the model during this run (the
# relay's answered/ archive): beats block, prior paragraphs, dialogue-only voice
# samples, beats-stage plan, style precedence. Independent of model variance,
# so it is the strongest before/after signal. Not a registered step: it grades
# the whole run, so `evals.run` adds it after every pass when
# EVAL_RELAY_ARCHIVE / EVAL_RELAY_DIR is set (reported as steps.prompt_contract).
async def prompt_contract_result(
    ctx: StepContext,
    movement_store: dict | None = None,
    revise_rows: list[dict] | None = None,
    withheld: list[dict] | None = None,
) -> dict:
    from evals.harness.config import load as load_config

    archive = load_config().relay_archive
    if not archive:
        return {
            "skipped": True,
            "reason": "no relay archive (set EVAL_RELAY_ARCHIVE or EVAL_RELAY_DIR)",
        }
    records = prompt_contract.load_archive(
        archive, since=ctx.__dict__.get("run_started")
    )
    if not records:
        return {"skipped": True, "reason": f"no exchanges archived in {archive}"}
    return {
        "archive": archive,
        **prompt_contract.grade(
            records,
            **prompt_contract.corpus_inputs(ctx.ground_truth, load_style(ctx.book)),
            movement_store=movement_store,
            revise_rows=revise_rows,
            withheld=withheld,
        ),
    }

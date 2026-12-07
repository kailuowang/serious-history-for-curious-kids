#!/usr/bin/env python3
"""Telemetry & style linter for podcast scripts (podcasts/chXX-script.md).

Usage:
    python3 .agents/skills/produce-podcast/scripts/check_script.py ch01
    python3 .agents/skills/produce-podcast/scripts/check_script.py ch01-p1
    python3 .agents/skills/produce-podcast/scripts/check_script.py podcasts/ch01-p1-script.md
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]

BANNED_CORNY_PHRASES = [
    r"\bmind blown\b",
    r"\bpop quiz\b",
    r"\bcan you imagine\b",
    r"\bbuckle up\b",
    r"\blet'?s dive in\b",
    r"\bthat'?s wild\b",
    r"\bwait[—\-, ]+what\b",
    r"\bhaha\b",
    r"\blove that\b",
    r"\bfurthermore\b",
    r"\bmoreover\b",
    r"\bcrucially\b",
    r"\ba testament to\b",
    r"\btapestry\b",
    r"\bdelve\b",
    r"\bmonumental feat\b",
    r"\bbustling\b",
]

WRITTEN_PROSE_TICS = [
    r"\bgiv(?:ing|es) us\b",
    r"\bfirst,\s+note\b",
    r"\bhowever\b",
    r"\btherefore\b",
    r"\bthus\b",
    r"\bhence\b",
    r"\bwhereas\b",
    r"\bnotably\b",
    r"\bnevertheless\b",
    r"\bnonetheless\b",
    r"\bthereby\b",
    r"\bin order to\b",
    r"\bapiece\b",
    r"\bawaits?\b",
    r"\bnot permitted\b",
    r"(?:,|—|\.)\s+yet\b|^yet\b",
]

UNCONTRACTED_RE = re.compile(
    r"\b(?:would not|will not|could not|should not|did not|does not|do not|"
    r"was not|were not|had not|has not|have not|it is|cannot)\b",
    re.IGNORECASE,
)

LITERARY_INVERSION_RE = re.compile(
    r"^(?:Inside|Outside|Behind|Beneath|Beside|Above|Below|On top of|Across|Beyond)\b"
    r"[^.?!]{0,30}\b(?:sits?|sat|stands?|stood|lies?|lay|waits?|waited|awaits?|hung|hangs?|rests?|rested)\b"
)

FRONTED_PARTICIPLE_RE = re.compile(
    r"^(?:Working|Leading|Rewinding|Using|Turning|Looking|Combining|Comparing|Carrying|Holding|"
    r"Standing|Sitting|Leaving|Drawing|Weighing|Taking|Running|Moving|Building|Hammered|Cooled|"
    r"Baked|Carved|Sealed|Loaded|Forced|Built|Written|Found|Based)\b"
    r"[^.?!]{4,60},\s+(?:[A-Z]|he|she|they|it|we|a|an|the)\b"
)

COMMA_WEDGED_PAREN_RE = re.compile(
    r"^(?!On |In |At |By |From |For |Every |Next |Then |After |Before |Between |During |Outside |Inside |Combined|Exactly|Still|Right|Instead|Meanwhile|Eventually)"
    r"[^,.?!]{8,48},\s+(?:which|who|where|called|made|named|early|roughly|meaning|charged|one of|built|led|known|from|around|including)[^,.?!]{28,},\s+(?!(?:and|or|but|so|then|yet|while|because|though|as|if)\b)[a-z]"
)
HEAVY_IS_CALLED_RE = re.compile(r"^[^.?!]{85,}\bis called\b", re.IGNORECASE)
QUOTE_RE = re.compile(r'"[^"]*"')
SENT_SPLIT_RE = re.compile(r'(?:(?<=[.!?])|(?<=[.!?]"))\s+(?=[A-Z"\'])')
WORD_TOKEN_RE = re.compile(r"[A-Za-z0-9'’-]+")

UNANCHORED_ERA_LABELS = [
    r"\bUr III\b",
    r"\bOld Babylonian\b",
    r"\bUruk III\b",
    r"\bLate Uruk\b",
    r"\bEarly Dynastic\b",
    r"\bMiddle Kingdom\b",
    r"\bOld Kingdom\b",
    r"\bLate Antiquity\b",
]

VALID_VOCAL_TAGS = {
    "soft laugh",
    "sighs",
    "short pause",
    "warmly",
    "thoughtfully",
    "gently",
    "cheerfully",
}

TURN_RE = re.compile(r"^\*\*(Amy|Sam):\*\*\s*(.+)$")
ACT_RE = re.compile(r"^##\s+(.+)$")
TAG_RE = re.compile(r"\[([^\]]+)\]")
CONCEPTS_META_RE = re.compile(r"^<!--\s*concepts:\s*(.+?)\s*-->$", re.IGNORECASE)


def strip_tags(text: str) -> str:
    return re.sub(r"\s+", " ", TAG_RE.sub("", text)).strip()


def strip_quotes(text: str) -> str:
    return re.sub(r"\s+", " ", QUOTE_RE.sub(" ", text)).strip()


def has_long_quote(sentence: str, min_words: int = 10) -> bool:
    for q in QUOTE_RE.findall(sentence):
        if len(WORD_TOKEN_RE.findall(q)) >= min_words:
            return True
    return False


def resolve_script_path(arg: str) -> tuple[Path, str | None]:
    p = Path(arg)
    if p.exists():
        m = re.search(r"(ch\d+)", p.name)
        return p, (m.group(1) if m else None)
    candidate = REPO_ROOT / "podcasts" / f"{arg}-script.md"
    if candidate.exists():
        m = re.search(r"(ch\d+)", candidate.name)
        return candidate, (m.group(1) if m else None)
    raise FileNotFoundError(f"Could not find script at '{arg}' or '{candidate}'")


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: check_script.py <chXX | chXX-p1 | path/to/script.md>")
        return 2

    script_path, chapter_id = resolve_script_path(sys.argv[1])
    lines = script_path.read_text(encoding="utf-8").splitlines()

    acts: list[dict] = []
    current_act: dict | None = None
    turns: list[dict] = []
    unknown_tags: list[tuple[int, str]] = []
    exclamations: list[tuple[int, str]] = []
    banned_hits: list[tuple[int, str, str]] = []
    era_hits: list[tuple[int, str, str]] = []
    semicolons: list[tuple[int, str]] = []
    colons: list[tuple[int, str]] = []
    written_tics: list[tuple[int, str, str]] = []
    long_emdash_parens: list[tuple[int, str]] = []
    long_sentences: list[tuple[int, str, int, str]] = []
    uncontracted_hits: list[tuple[int, str, str]] = []
    literary_inversions: list[tuple[int, str]] = []
    fronted_participles: list[tuple[int, str]] = []
    comma_wedged_parens: list[tuple[int, str]] = []
    heavy_flashcard_defs: list[tuple[int, str]] = []
    historians_call_lines: list[tuple[int, str]] = []
    speaker_sent_lens: dict[str, list[int]] = {"Amy": [], "Sam": []}
    speaker_ge25: dict[str, int] = {"Amy": 0, "Sam": 0}
    declared_concepts: list[str] | None = None
    total_emdashes = 0

    for lineno, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line:
            continue
        meta_m = CONCEPTS_META_RE.match(line)
        if meta_m:
            declared_concepts = [
                c.strip() for c in meta_m.group(1).split(",") if c.strip()
            ]
            continue
        act_m = ACT_RE.match(line)
        if act_m:
            current_act = {"title": act_m.group(1).strip(), "turns": [], "words": 0}
            acts.append(current_act)
            continue

        turn_m = TURN_RE.match(line)
        if turn_m:
            speaker, body = turn_m.group(1), turn_m.group(2).strip()
            for tag in TAG_RE.findall(body):
                if tag.lower() not in VALID_VOCAL_TAGS:
                    unknown_tags.append((lineno, tag))
            spoken = strip_tags(body)
            words = len(spoken.split())
            turn = {
                "line": lineno,
                "speaker": speaker,
                "words": words,
                "text": spoken,
                "tags": TAG_RE.findall(body),
            }
            turns.append(turn)
            if current_act is not None:
                current_act["turns"].append(turn)
                current_act["words"] += words

            if "!" in spoken:
                exclamations.append((lineno, spoken[:100]))
            if ";" in spoken:
                semicolons.append((lineno, spoken[:100]))
            unquoted_turn = strip_quotes(spoken)
            if re.search(r":(?!\d)", unquoted_turn):
                colons.append((lineno, spoken[:100]))
            total_emdashes += spoken.count("—")
            if re.search(r"—[^—.?!]{60,}—", spoken):
                long_emdash_parens.append((lineno, spoken[:100]))
            for pat in WRITTEN_PROSE_TICS:
                if re.search(pat, unquoted_turn, re.IGNORECASE):
                    written_tics.append((lineno, pat, spoken[:100]))
            for m_uc in UNCONTRACTED_RE.finditer(unquoted_turn):
                uncontracted_hits.append((lineno, m_uc.group(0), spoken[:100]))
            if re.search(r"\bhistorians call\b", unquoted_turn, re.IGNORECASE):
                historians_call_lines.append((lineno, spoken[:100]))

            for sent in SENT_SPLIT_RE.split(spoken):
                s = sent.strip()
                if not s:
                    continue
                s_unquoted = strip_quotes(s)
                if not has_long_quote(s):
                    wc = len(WORD_TOKEN_RE.findall(s))
                    speaker_sent_lens[speaker].append(wc)
                    if wc >= 25:
                        speaker_ge25[speaker] += 1
                    if wc >= 28:
                        long_sentences.append((lineno, speaker, wc, s[:110]))
                if LITERARY_INVERSION_RE.search(s_unquoted):
                    literary_inversions.append((lineno, s[:100]))
                if FRONTED_PARTICIPLE_RE.search(s_unquoted):
                    fronted_participles.append((lineno, s[:100]))
                if COMMA_WEDGED_PAREN_RE.search(s_unquoted):
                    comma_wedged_parens.append((lineno, s[:100]))
                if HEAVY_IS_CALLED_RE.search(s_unquoted):
                    heavy_flashcard_defs.append((lineno, s[:100]))
            for pat in BANNED_CORNY_PHRASES:
                if re.search(pat, spoken, re.IGNORECASE):
                    banned_hits.append((lineno, pat, spoken[:100]))
            for pat in UNANCHORED_ERA_LABELS:
                if re.search(pat, spoken):
                    era_hits.append((lineno, pat, spoken[:100]))

    if not turns:
        print(f"ERROR: No '**Amy:**' or '**Sam:**' turns found in {script_path}")
        return 1

    total_words = sum(t["words"] for t in turns)
    amy_words = sum(t["words"] for t in turns if t["speaker"] == "Amy")
    sam_words = sum(t["words"] for t in turns if t["speaker"] == "Sam")
    est_minutes = total_words / 150.0
    turn_lengths = [t["words"] for t in turns]
    avg_turn = statistics.mean(turn_lengths)
    stdev_turn = statistics.stdev(turn_lengths) if len(turn_lengths) > 1 else 0.0
    total_tags = sum(len(t["tags"]) for t in turns)
    emdash_rate = total_emdashes / max(len(turns), 1)
    amy_pct = (amy_words / total_words) * 100
    sam_pct = (sam_words / total_words) * 100

    try:
        display_path = str(script_path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        display_path = str(script_path)
    print(f"=== Podcast Script Telemetry: {display_path} ===")
    print(f"Acts:            {len(acts)}")
    print(f"Total turns:     {len(turns)}")
    print(f"Total words:     {total_words} (target: 1,800–2,250)")
    print(f"Est. runtime:    {est_minutes:.1f} min @ 150 wpm (target: 12.0–15.0 min)")
    print(f"Speaker share:   Amy {amy_pct:.1f}% ({amy_words}w) | Sam {sam_pct:.1f}% ({sam_words}w)")
    print(f"Turn length:     avg {avg_turn:.1f} words, stdev {stdev_turn:.1f} (min {min(turn_lengths)}, max {max(turn_lengths)})")
    print(f"Vocal tags:      {total_tags} ({total_tags / max(len(turns), 1):.2f}/turn; target ~0.10–0.18)")
    amy_s = speaker_sent_lens["Amy"]
    sam_s = speaker_sent_lens["Sam"]
    amy_avg_s = statistics.mean(amy_s) if amy_s else 0.0
    sam_avg_s = statistics.mean(sam_s) if sam_s else 0.0
    amy_max_s = max(amy_s) if amy_s else 0
    sam_max_s = max(sam_s) if sam_s else 0
    amy_ge25_pct = (speaker_ge25["Amy"] / max(len(amy_s), 1)) * 100.0
    sam_ge25_pct = (speaker_ge25["Sam"] / max(len(sam_s), 1)) * 100.0

    print(f"Spoken syntax:   {total_emdashes} em-dashes ({emdash_rate:.2f}/turn; target <= 0.30), {len(semicolons)} semicolons, {len(colons)} colons, {len(written_tics)} written-prose tics")
    print(f"Sentence stats:  Amy avg {amy_avg_s:.1f}w (max {amy_max_s}w, >=25w: {speaker_ge25['Amy']}/{len(amy_s)} = {amy_ge25_pct:.1f}%) | Sam avg {sam_avg_s:.1f}w (max {sam_max_s}w, >=25w: {speaker_ge25['Sam']}/{len(sam_s)} = {sam_ge25_pct:.1f}%)")

    print("\n--- Per-Act Breakdown (target 250–500 words/act for clean Gemini TTS chunks) ---")
    warnings = 0
    for idx, act in enumerate(acts):
        flag = ""
        if act["words"] > 560:
            flag = "  [WARN: long act — consider splitting for steady TTS room tone]"
            warnings += 1
        print(f"  Act {idx}: {act['title']} — {act['words']}w ({len(act['turns'])} turns){flag}")

    # Concept coverage check
    concepts_path = REPO_ROOT / "ledger" / "concepts.json"
    missing_concepts: list[str] = []
    unknown_declared: list[str] = []
    if chapter_id and concepts_path.exists():
        ledger = json.loads(concepts_path.read_text(encoding="utf-8"))
        full_text = " ".join(t["text"] for t in turns).lower()
        ch_concepts = [
            c["term"]
            for c in ledger.get("introduced_concepts", [])
            if c.get("chapter") == chapter_id
        ]
        ch_lookup = {c.lower(): c for c in ch_concepts}
        if declared_concepts is not None:
            required_concepts = []
            for term in declared_concepts:
                if term.lower() in ch_lookup:
                    required_concepts.append(ch_lookup[term.lower()])
                else:
                    unknown_declared.append(term)
            scope_label = f"{chapter_id} — episode subset"
        else:
            required_concepts = ch_concepts
            scope_label = chapter_id

        for term in required_concepts:
            if not re.search(rf"\b{re.escape(term.lower())}(?:s|es)?\b", full_text):
                missing_concepts.append(term)
        print(f"\n--- Chapter Concepts ({scope_label}) ---")
        print(f"  Required: {', '.join(required_concepts) or '(none listed)'}")
        if unknown_declared:
            print(f"  UNKNOWN:  {', '.join(unknown_declared)} (not registered under {chapter_id} in ledger/concepts.json)")
            warnings += len(unknown_declared)
        if missing_concepts:
            print(f"  MISSING:  {', '.join(missing_concepts)}")
            warnings += len(missing_concepts)
        elif not unknown_declared:
            print("  Status:   All concepts present.")

    # Rule checks
    print("\n--- Style & Audio Checks ---")
    if not (1650 <= total_words <= 2450):
        print(f"  [WARN] Total words ({total_words}) outside comfortable 1,800–2,250 window.")
        warnings += 1
    if sam_pct < 18.0 or sam_pct > 45.0:
        print(f"  [WARN] Speaker balance outside Historian/Inquirer target (Sam {sam_pct:.1f}%). Target Amy 60%–80% / Sam 20%–40%.")
        warnings += 1
    if stdev_turn < 6.0:
        print(f"  [WARN] Turn lengths look uniform (stdev {stdev_turn:.1f}); vary short pushbacks and fuller explanations.")
        warnings += 1
    if exclamations:
        print(f"  [WARN] Found {len(exclamations)} exclamation mark(s):")
        for ln, snippet in exclamations[:8]:
            print(f"         L{ln}: {snippet}")
        warnings += len(exclamations)
    if banned_hits:
        print(f"  [WARN] Banned corny/LLM phrases ({len(banned_hits)}):")
        for ln, pat, snippet in banned_hits[:10]:
            print(f"         L{ln} ({pat}): {snippet}")
        warnings += len(banned_hits)
    if era_hits:
        print(f"  [WARN] Unanchored era shorthand ({len(era_hits)}):")
        for ln, pat, snippet in era_hits[:10]:
            print(f"         L{ln} ({pat}): {snippet}")
        warnings += len(era_hits)
    if unknown_tags:
        print(f"  [WARN] Undocumented vocal tags ({len(unknown_tags)}):")
        for ln, tag in unknown_tags:
            print(f"         L{ln}: [{tag}]")
        warnings += len(unknown_tags)
    if semicolons:
        print(f"  [WARN] Semicolons sound like written prose ({len(semicolons)}):")
        for ln, snippet in semicolons[:8]:
            print(f"         L{ln}: {snippet}")
        warnings += len(semicolons)
    if colons:
        print(f"  [WARN] Spoken colons sound like written prose ({len(colons)}):")
        for ln, snippet in colons[:8]:
            print(f"         L{ln}: {snippet}")
        warnings += len(colons)
    if long_sentences:
        print(f"  [WARN] Non-quote sentences >= 28 words ({len(long_sentences)}):")
        for ln, spk, wc, snippet in long_sentences[:12]:
            print(f"         L{ln} ({spk}, {wc}w): {snippet}")
        warnings += len(long_sentences)
    if amy_ge25_pct > 5.0:
        print(f"  [WARN] Amy has {speaker_ge25['Amy']}/{len(amy_s)} ({amy_ge25_pct:.1f}% > 5.0%) non-quote sentences >= 25 words; split long sentences.")
        warnings += 1
    if sam_ge25_pct > 5.0:
        print(f"  [WARN] Sam has {speaker_ge25['Sam']}/{len(sam_s)} ({sam_ge25_pct:.1f}% > 5.0%) non-quote sentences >= 25 words; split long sentences.")
        warnings += 1
    if uncontracted_hits:
        print(f"  [WARN] Uncontracted formal verbs outside quotes ({len(uncontracted_hits)}):")
        for ln, phrase, snippet in uncontracted_hits[:10]:
            print(f"         L{ln} ('{phrase}'): {snippet}")
        warnings += len(uncontracted_hits)
    if literary_inversions:
        print(f"  [WARN] Literary subject-verb inversion(s) ({len(literary_inversions)}):")
        for ln, snippet in literary_inversions[:8]:
            print(f"         L{ln}: {snippet}")
        warnings += len(literary_inversions)
    if fronted_participles:
        print(f"  [WARN] Fronted participial opening(s) ({len(fronted_participles)}):")
        for ln, snippet in fronted_participles[:8]:
            print(f"         L{ln}: {snippet}")
        warnings += len(fronted_participles)
    if comma_wedged_parens:
        print(f"  [WARN] Long comma-wedged parenthetical(s) ({len(comma_wedged_parens)}):")
        for ln, snippet in comma_wedged_parens[:8]:
            print(f"         L{ln}: {snippet}")
        warnings += len(comma_wedged_parens)
    if heavy_flashcard_defs:
        print(f"  [WARN] Heavy glossary-style 'is called' subject ({len(heavy_flashcard_defs)}):")
        for ln, snippet in heavy_flashcard_defs[:8]:
            print(f"         L{ln}: {snippet}")
        warnings += len(heavy_flashcard_defs)
    if len(historians_call_lines) >= 3:
        print(f"  [WARN] Repetitive 'Historians call...' phrasing ({len(historians_call_lines)}x; vary concept naming):")
        for ln, snippet in historians_call_lines[:6]:
            print(f"         L{ln}: {snippet}")
        warnings += 1
    if written_tics:
        print(f"  [WARN] Written-prose transitions/tics ({len(written_tics)}):")
        for ln, pat, snippet in written_tics[:10]:
            print(f"         L{ln} ({pat}): {snippet}")
        warnings += len(written_tics)
    if emdash_rate > 0.30:
        print(f"  [WARN] High em-dash density ({total_emdashes} em-dashes, {emdash_rate:.2f}/turn > 0.30); break nested clauses into spoken sentences.")
        warnings += 1
    if long_emdash_parens:
        print(f"  [WARN] Long interrupting em-dash clause(s) ({len(long_emdash_parens)}):")
        for ln, snippet in long_emdash_parens[:8]:
            print(f"         L{ln}: {snippet}")
        warnings += len(long_emdash_parens)

    if warnings == 0:
        print("  PASS — Zero warnings.")
        return 0
    print(f"\nFinished with {warnings} warning(s).")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

---
name: produce-podcast
description: Produces a standalone, chill two-host (Amy lead Historian, Sam curious Inquirer) companion podcast episode for an audited chapter—spanning blueprint, conversational script, iterative Showrunner flow/engagingness + fact + scope-humility review, dedicated humor/warmth polish, Gemini TTS multi-speaker audio mastering, and audio QA.
---

# Skill: Produce Chapter Podcast (`/produce-podcast`)

When invoked with a chapter ID (e.g., `/produce-podcast ch01`):

## Prerequisites & Context Load
Read:
- `podcasts/show-config.json`
- `.agents/rules/podcast-style.md` and `.agents/rules/lexicon-style.md`
- `syllabus/style-anchor.md` and `syllabus/master-outline.md` (current chapter + next chapter's opening premise)
- `manuscript/<chapter_id>-*.md` (must already be audited via `/audit-chapter`)
- `research/<chapter_id>-fact-sheet.md`
- `ledger/concepts.json` (both prior mastered concepts and this chapter's newly earned concepts)

---

## Pass 0 — One-Time Cast & Theme Check
Inspect `podcasts/show-config.json`.
- If `"status": "pending_audition"`, run the audition script first before producing Episode 1:
  ```bash
  python3 .agents/skills/produce-podcast/scripts/audition_voices.py
  ```
  Present `podcasts/auditions/audition-player.html` (or publish it as a live HTML artifact when running inside Antigravity) so the user can listen to all 4 **Amy & Sam** voice pairs and 3 **Lyria** theme music candidates, pick their favorites, and update `podcasts/show-config.json` (`"status": "locked"`).

---

## Pass 1A — Chapter Split Plan (`chXX-p1` & `chXX-p2`) (**STOP — Approval Gate #1**)
Before drafting *anything*, divide the chapter cleanly into **two ~12–15 minute episodes** (`chXX-p1` and `chXX-p2`, ~`1,800–2,150` spoken words each, covering **only 2–3 core social institutions/mechanisms per episode** so every idea gets real breathing room and everyday analogies):
1. **Part 1 (`chXX-p1`) vs. Part 2 (`chXX-p2`) Boundary:** Show each part's self-contained opening question, its assigned subset of `ledger/concepts.json` concepts, its key historical scenes, and the natural physical cliffhanger handing Part 1 off to Part 2.
2. **Analogy & Elaboration Plan:** For every major concept or physical mechanism in both parts, specify the concrete everyday analogy or kid-accessible example Amy & Sam will use to unpack it slowly rather than skimming past it.
3. **One Episode at a Time:** Produce **Part 1 completely through Passes 1B–6** (including Audio QA and user listen sign-off) *before* drafting Part 2.

## Pass 1B — Single-Episode Blueprint (`chXX-p1` or `chXX-p2`)
For the **single episode** currently in production (~12–15 minutes target runtime, ~1,800–2,150 spoken words at ~150 wpm):
1. **Opening Civilizational Question:** The big serious human puzzle Amy & Sam open with conversationally (zero pop-quiz gimmicks; Part 2 includes a crisp 2-sentence standalone recap of Part 1).
2. **Sub-Mystery Ladder (2–3 rich acts of ~350–480 words + Cold Open + Bridge):** Matching the chapter's causal spine with generous room for analogies and concrete examples, map each act:
   - `Puzzle & Constraints Opened`
   - `Verified Historical Mechanism, Everyday Analogy & Evidence (plus a real intermediate step only when the chapter has one)`
   - `Exact Moment Assigned Concept Is Earned & Named`
   - `Causal Handoff to Next Puzzle`
3. **Prior Concept Callbacks:** Which earlier concepts from `ledger/concepts.json` (or Part 1) Amy & Sam build on naturally without re-teaching from scratch.
4. **Closing Cliffhanger / Next-Episode Bridge:** How Part 1 hands off to Part 2's puzzle, or how Part 2 uncovers the system's hidden trade-off and bridges to the next chapter.
5. **Visual-to-Audio Analogy Table:** For each diagram/physical mechanism in this episode, write the exact vivid spoken analogy/mental model that replaces the visual.
6. **Pronunciation & Time-Anchor Sheet:** Phonetic TTS spellings for tricky ancient/foreign names (preferring natural mixed-case syllables and probing short/ambiguous names on `gemini-3.8-flash-tts` before Pass 5) plus plain human-scale time anchors.

**STOP and wait for user approval on the Chapter Split Plan (Pass 1A) and active episode blueprint (Pass 1B) before drafting dialogue.**

---

## Pass 2 — Act-by-Act Conversational Drafting & Review Loop (`podcasts/<episode_id>-script.md`)
**Never draft all acts in one go.** Build `podcasts/<episode_id>-script.md` (e.g., `podcasts/ch01-p1-script.md` or `podcasts/ch01-p2-script.md`) strictly **one act at a time**, completing a full review-and-revise cycle on each act before drafting the next:

- Initialize `podcasts/<episode_id>-script.md` with `# <Episode Title>` and the episode's declared concept subset so `check_script.py` validates the exact concepts for this part:
  ```markdown
  <!-- concepts: surplus, politics, tax -->
  ```
- Format act headers (`## Act 0: Cold Open — <Title>`, `## Act 1: ...`, ..., `## Act N: ...`) and spoken turns strictly as `**Amy:** ...` or `**Sam:** ...` (keeping main acts roughly `250–480` words each so Gemini native 2-speaker synthesis maintains peak prosody and room tone).

For **each act in sequence** (`Act 0`, then `Act 1`, ..., through `Act N`):
1. **Draft Only the Current Act:** Follow `.agents/rules/podcast-style.md`—unhurried, analogy-rich spoken conversation (**4-beat unpacking**: paint the physical scene → hit the snag → unpack with a vivid, kid-relatable everyday analogy or concrete example → let it land), one idea per sentence, subject next to verb, zero semicolons, sparse em-dashes, natural Historian/Inquirer roles (Amy ~65%–75% carrying historical detail, Sam ~25%–35% driving transitions, physical catches, and curiosity—with zero machine/AI references and zero sweeping "operating kit" claims), and strict factual grounding against `research/<chapter_id>-fact-sheet.md`. Do **not** force jokes yet—save comedy polish for Pass 4.
2. **Immediate Act-Level Showrunner & Fact Review (Read-Only Subagent):** Have a read-only `podcast-showrunner` subagent (`research` subagent) audit **ONLY the newly drafted act** (alongside the previous act's closing handoff for continuity) against `.agents/rules/podcast-style.md` and `research/<chapter_id>-fact-sheet.md`:
   - **Density, Breathing Room & Analogy Check (Critical!):** Does every major mechanism or institution in this act get room to breathe with a vivid, kid-relatable analogy or concrete example? Flag ANY important detail skimmed in 1–2 sentences before a 9-year-old could picture it.
   - **Verbal vs. Written Prose Check:** Read every turn aloud mentally—flag condensed book prose, non-quote sentences ≥ 28 words (or > 5% at 25–27 words), colons inside spoken text, fronted or stacked participial modifiers, literary inversions (*"Inside sits..."*, *"Behind that math sat..."*), comma- or em-dash-wedged subject–verb splits, repetitive glossary-flashcard definitions, uncontracted everyday verbs outside quotes, or literary transitions (`", yet"`, `"giving us"`, `"however"`, `"apiece"`, `"await"`).
   - **Historian / Inquirer Chemistry & Anti-Cringe:** Confirm Amy carries the historical narrative (~65%–75%) while Sam asks sharp, natural questions (~25%–35%) without empty cheerleading (*"Whoa!"*, *"So you're saying..."*) or AI/machine self-references.
   - **Scope Humility, Blindfold Clarity & Fact Grounding:** Verify zero universal-formula overstatements, zero silent visual assumptions, one number at a time, human-scale time anchors, concept earned *before* named, and **every** number, date, quote, artifact, and scholarly caveat verified strictly against `research/<chapter_id>-fact-sheet.md`.
3. **Revise & Lock Current Act:** Rewrite that act to resolve every Showrunner and fact note, and re-verify with the Showrunner until that act earns a clean **PASS** (1–2 quick iterations). **Only then** advance to drafting the next act.

---

## Pass 3 — Whole-Episode Holistic Flow, Dedicated Transition Polish & Telemetry Review
Run this holistic pass **only after every act (`Act 0` through `Act N`) has been individually drafted, reviewed, and locked** (once the full episode has taken shape with all verified details):

1. **Step 3a — Fresh-Eyes Whole-Episode Showrunner Review (New Read-Only Subagent):**
   Launch a **fresh** read-only `podcast-showrunner` subagent (clean context—separate from the act-level reviewer) to read the complete `podcasts/<episode_id>-script.md` start-to-finish, specifically auditing:
   - **Macro Narrative Arc & Overall Flow:** Does the whole episode pull a sharp 9-year-old forward smoothly from cold open to closing cliffhanger? Flag any saggy stretches, uneven pacing across acts, or cumulative density overload.
   - **Cross-Act Repetition, Analogy Variety & Consistency:** Confirm analogies don't repeat across acts, Amy/Sam chemistry and scope humility stay steady throughout, and all dates, numbers, and time anchors stay arithmetically consistent from Act 0 through Act N.
   - **Part-to-Part / Next-Chapter Bridge:** Confirm Part 1 sets up Part 2 cleanly (or Part 2 caps the chapter's trade-off and hands off smoothly to the next chapter).

2. **Step 3b — Dedicated Conversational Seam & Transition Review (Focused Read-Only Subagent Pass):**
   Now that the full episode has all its scenes and details in place, launch a dedicated read-only **Transition & Seam Editor** (`research` subagent) whose **sole focus** is reading every topic shift, concept-landing beat, and act-to-act seam aloud to catch awkward or abrupt transitions:
   - **"Define → Slam the Brakes" Whiplash:** Enforce **`Land → Connect → Notice the Snag`** after every newly named concept—flag any turn that drops a definition and immediately yanks to *"Here's the catch, though"* without letting the payoff land first.
   - **Missing Causal Glue or Unintroduced Problems:** Flag any transition that jumps past an unintroduced physical step (e.g., asking about *"shoveling mud"* before explaining that river silt clogs canals).
   - **Index-Card Prompting:** Flag any turn where Sam pulls a future historical topic out of thin air instead of reacting naturally to what Amy *just* said (new historical snags belong in Amy's Lead Historian lane).
   - **Act-Boundary & Time-Jump Seams:** Flag double-barreled cliffhanger questions across an act boundary where the next act only answers half, or abrupt chronological leaps/rewinds between acts.

3. **Step 3c — Whole-Episode Telemetry Audit:**
   Run the telemetry linter:
   ```bash
   python3 .agents/skills/produce-podcast/scripts/check_script.py <episode_id>
   ```
   Confirm: ~1,800–2,250 words (~12–15 min), Historian/Inquirer speaking balance cleanly inside target (Amy ~60%–80%, Sam ~20%–40%), varied turn lengths, spoken syntax checks passing (zero semicolons, zero spoken colons, em-dashes `<= 0.30/turn`, zero non-quote sentences ≥ 28 words, `<= 5%` at 25–27 words per speaker, zero fronted/stacked essay participles, literary inversions, comma-wedged subject–verb splits, uncontracted everyday verbs outside quotes, or written-prose tics), zero banned corny filler/exclamation marks/unanchored era shorthand, and 100% of this part's declared concepts from `ledger/concepts.json` covered.

4. **Revise & Sign Off:** Polish every holistic flow, transition/seam, and telemetry note and re-verify until both the whole-episode Showrunner and the dedicated Transition & Seam Editor sign off **PASS** and `check_script.py` passes with zero warnings before moving to Pass 4.

---

## Pass 4 — Dedicated Humor, Warmth & Vocal-Tag Polish (**STOP — Approval Gate #2**)
Now that the causal spine, analogies, and facts are rock-solid:
1. Read through `podcasts/<episode_id>-script.md` specifically looking for **4–6 natural, dry-humor or warm conversational moments** (organic observations about human nature, relatable modern scale comparisons, or Sam's dry curiosity—zero corny puns, zero fake hype, and zero AI/machine self-references).
2. Add sparse, natural Gemini vocal tags (`[soft laugh]`, `[thoughtfully]`, `[warmly]`, `[sighs]`, `[short pause]`) only where vocal acting genuinely elevates the line (~1 tag per 6–10 turns).
3. Run a quick **Anti-Drift Re-Check**: confirm no added joke smuggled in an unverified historical fact, broke causal flow, or pushed `check_script.py` out of bounds.
4. Compile the structured cue sheet `podcasts/<episode_id>-script.json` (`python3 .agents/skills/produce-podcast/scripts/render_podcast.py <episode_id> --from-md --dry-run`).

**STOP and present the final polished script + a short summary of Pass 3–4 improvements for user sign-off before running Gemini TTS.**

---

## Pass 5 — Gemini Multi-Speaker Synthesis & Mastering (`podcasts/<episode_id>-episode.mp3`)
Run the renderer (e.g., `ch01-p1`, auto-loading `GEMINI_API_KEY` from env, `~/.gemini.env`, or `/home/antigravity/upload/*.env`):
```bash
python3 .agents/skills/produce-podcast/scripts/render_podcast.py <episode_id> --from-md
```
What the renderer does automatically:
- Calls **`gemini-3.8-flash-tts`** (per `podcasts/show-config.json`) via the Gemini **Interactions API** in **native 2-speaker mode**, one act per request (~250–480 words each), with per-turn `speech_metadata` annotations, automatic inline vocal-tag conversion (`<laugh>`, `<sigh>`, `<short pause>`), and disk caching in `podcasts/tmp/<episode_id>/` so partial re-renders only re-bill changed acts.
- Retries transient errors with exponential backoff and supports optional `gemini-3.8-flash-lite-tts` or legacy `gemini-3.1-flash-tts-preview` via `--model`.
- Joins sub-mystery acts with a clean natural pause (no transition chimes), mixes intro/outro themes (`podcasts/assets/theme-intro.mp3`, `theme-outro.mp3`) with gentle crossfades, normalizes final audio to podcast loudness standard (**-16 LUFS**, true peak ≤ -1.5 dBTP) via `ffmpeg`, and embeds ID3 metadata + chapter markers for each sub-mystery.
- Outputs `podcasts/<episode_id>-episode.mp3`.

---

## Pass 6 — Audio QA & Packaging
1. Inspect the automated QA report emitted by `render_podcast.py` (duration check, loudness LUFS/TP, unexpected dead-air silences > 2.5s, per-act runtime/WPM anomalies that could indicate skipped lines or leaked stage directions).
2. **Full-Episode Two-Listener Audio QA (before packaging):** Slice the mastered episode (`podcasts/<episode_id>-episode.mp3`) by chapter timestamps into per-act MP3 segments under `podcasts/tmp/<episode_id>/qa_slices/` using `ffmpeg` and launch two parallel read-only **Audio QA Listener** subagents (covering 100% of acts between them) to listen with `read_file` and inspect against `podcasts/<episode_id>-script.md` for mispronunciations, phoneme slurring/lip-pops, rushed clauses, sibilance, phantom bleed, or flat/robotic delivery.
3. For any flagged `High` or `Medium` defect, fix phonetic overrides in `podcasts/show-config.json` / `<episode_id>-script.json` (probing unfamiliar short names before re-rendering) and/or refine spoken phrasing in `<episode_id>-script.md`, then re-render **only** the affected act WAVs (`--only-act <N>` or surgical turn-level splice + cached remaster) and re-verify those slices with independent listeners before user sign-off.
4. Once approved:
   - Update `podcasts/feed.xml` (RSS enclosure metadata and `<itunes:duration>`).
   - Update the **Chapter Progress** table in `README.md` to add the direct raw download link for the podcast MP3 (`https://raw.githubusercontent.com/kailuowang/serious-history-for-curious-kids/main/podcasts/<episode_id>-episode.mp3`, including duration), keeping the `Downloads` column strictly Full Print PDF and Podcast MP3 links.
   - Run `python3 scripts/build_site.py --out _site` to verify that the episode's `<audio controls>` play widget, MP3 download link, and rendered HTML transcript (`_site/podcasts/<episode_id>-script.html`) appear cleanly on both `_site/index.html` and `_site/chapters/<chapter_id>.html` (`build_site.py` auto-injects the chapter header podcast bar even if `build/<chapter_id>-preview.html` was built before Stage 8; pushing to `main` automatically deploys to GitHub Pages via `.github/workflows/pages.yml`).
   - Move on to Part 2 (`chXX-p2`) if Part 1 just finished.

---
trigger: glob
globs: "podcasts/**/*.md"
description: Enforces chill, conversational, non-corny two-host podcast scripting (Amy lead Historian, Sam curious Inquirer) with unfolding-mystery rigor and strict factual grounding.
---

# Podcast Style & Dialogue Rules (*Serious History for Curious Kids*)

Before drafting or revising any file in `podcasts/`, read `syllabus/style-anchor.md`, `.agents/rules/lexicon-style.md`, and `podcasts/show-config.json`.

## 1. Cast & Dynamic: Lead Historian & Curious Inquirer
- **Amy (Lead Historian & Storyteller, ~65%–75% of spoken words):** Grounded, warm, sharp. Carries the primary historical storytelling—geography, archaeology, primary artifacts, verified numbers, physical mechanisms, and scholarly caveats from `research/chXX-fact-sheet.md`.
- **Sam (Inquirer & Conversational Guide, ~25%–35% of spoken words):** Curious, chill, quick-witted. Drives natural transitions, asks the sharp questions a clever listener is thinking, spots practical catches (free-riders, broken memory, trapped drainage), and chimes in with light dry comments. Never acts as an empty cheerleader (*"Whoa, cool!"*), and never artificially recites historian statistics just to split word count evenly.
- **No Fake Backstories, No Machine/AI Talk:** Keep the conversation grounded strictly in history and physical mechanics. Never invent fake human childhood anecdotes (*"my fourth-grade poster project"*), and **never mention the hosts being AIs, machines, or software**—that framing distracts listeners from the story.

## 2. Episode Spine: Two-Part Breathing Room → Big Question → Nested Sub-Mysteries
- **Two Episodes per Chapter by Default (`chXX-p1` & `chXX-p2`, Produced One at a Time):** Audio has no diagrams or eyeballs to pause and re-read. Never compress a ~3,000-word book chapter with 5–7 major mechanisms into a single dense 14-minute sprint. Split each chapter into **two ~12–15 minute episodes (~1,800–2,150 words each)**—covering **only 2–3 core social institutions or physical mechanisms per episode**—and produce Part 1 completely through Audio QA before drafting Part 2. Part 1 ends on a natural physical cliffhanger that Part 2 picks right back up.
- **Parallel Standalone Retelling (Book-Matched Scope):** Together, Part 1 and Part 2 cover the **exact same verified content, causal spine, and newly earned concepts** from the manuscript chapter (`ledger/concepts.json`)—without inventing side-detours beyond the book, and with each episode standing cleanly on its own (great before reading, after reading, or on a car ride).
- **Open on the Real Civilizational Question:** Never open with pop-quiz trivia gimmicks or quirky clickbait. Open conversationally on the episode's serious foundational mystery (e.g., Ch. 1, Part 1: *How did southern Mesopotamia go from tiny face-to-face villages to forty thousand strangers packed onto dry mud at Uruk?*).
- **Sub-Mystery Ladder (Examples, Not a Grand Framework):** Frame each episode's assigned concepts (`ledger/concepts.json`) as **concrete historical solutions / sample elements** from that specific time and place—never claim they represent *"the building blocks of all civilization"*, *"the universal operating kit"*, or laws that *"cities everywhere"* followed. Each puzzle follows a tight, unhurried causal spine:
  `Physical or Human Puzzle → Constraints → Everyday Analogy / Real Historical Mechanism (Evidence) → Concept Named as an Example → Next Puzzle Triggered`
  Include an intermediate clumsy or failed attempt only when history (and the chapter) genuinely had one (e.g., hollow clay *bullae* before flat tablets, or open tablets before sealed clay envelopes)—never force Sam to invent artificial strawman fixes.
- **Hidden Trade-Off & Cliffhanger:** Close Part 1 on the exact physical bottleneck that launches Part 2; close Part 2 by uncovering the system's unintended flaw (e.g., the Salt Trap) and handing the next chapter's opening question to the next episode.

## 3. Tone: Conversational, Chill, Zero Kids-Show Corniness
- **Target Register:** A sharp historian and a curious conversational partner unpacking a fascinating puzzle at a table—plain enough for an analytically sharp 9-year-old, dignified enough for a parent listening along.
- **Strict Anti-Cringe Ban List:**
  - Zero fake-excitement exclamation marks (`!` should be almost nonexistent; let phrasing and audio tags carry emphasis).
  - Zero patronizing kids-show or filler praise: *Mind blown, Wait—WHAT?!, That's wild!, Pop quiz!, Can you imagine?!, Haha totally!, Love that!, Buckle up!, Let's dive in!*.
  - Healthy Historian/Inquirer Balance: Aim for **Amy ~65%–75% / Sam ~25%–35%**. Keep Sam engaged with real questions, physical catches, transitions, and dry wit rather than empty cheering (*"Whoa, cool!"*, *"So you're saying..."*) or forced 50/50 lecture-swapping.
- **Separate Humor from Structure:** During Pass 2–3, prioritize clean causal flow, factual grounding, and relaxed conversational pacing—do **not** force jokes. Add organic, dry humor only in **Pass 4 (Humor, Warmth & Audio-Tag Polish)** once the causal spine is locked, keeping only 4–6 natural moments that arise directly from human nature and concrete historical reality.

## 4. Writing for the Ear ("Blindfold Test" & Analogy-First Breathing Room)
- **Breathing Room & Analogy-First Elaboration (Never Speed-Run):** Never mention an important mechanism, artifact, or institution in two quick sentences and move on. Give every core idea a calm **4-beat unpacking**: (1) **paint the physical scene**, (2) **hit the human or physical snag**, (3) **unpack it with a vivid, kid-relatable everyday analogy or concrete example** (e.g., a raised garden hose above a lawn, a recess pickup game vs. a 40,000-person league, thirty two-liter soda bottles on a kitchen counter, damp sandcastle sand), and (4) **let the payoff land** before moving to the next puzzle.
- **Natural Conversational Seams (`Land → Connect → Notice the Snag`):** Never jump straight from naming a concept (`"...is a surplus"`) into an abrupt `"Here's the catch, though"` pivot. First let the other host **land and digest the payoff**, then **connect** how that solved system creates or depends on the next challenge, and only then **notice the snag**. Never reference an unintroduced physical problem inside a transition (e.g., introduce *silt clogging canals* before asking why upstream farmers won't shovel silt), keep new historical catches in Amy's Lead Historian lane so Sam never sounds like he is reading ahead off an index card, and avoid double-barreled cliffhanger questions at an act boundary when the next act only answers one half first.
- **Zero Visual Leakage:** Never assume the listener can see a map, cutaway, or diagram. Translate every visual mechanic into a vivid spoken mental model.
- **Spoken Syntax, Not Read-Aloud Essay Prose:** Write how smart people actually talk, never compressed book paragraphs read out loud:
  - **One idea per breath (sentence-length ceiling):** Keep most spoken sentences ≤ 22 words, with **zero non-quote sentences ≥ 28 words** and ≤ 5% of each speaker's sentences at 25–27 words. Direct primary-source quotations in `"..."` are exempt.
  - **Zero semicolons (`;`) and zero colons (`:`) inside spoken dialogue** (split into two short sentences or conversational lead-ins like *"Here's the thing."* or *"like..."*), and keep em-dashes sparse (`<= 0.30/turn`).
  - **No essay participial syntax or literary inversions:** Avoid fronted participial openings (*"Leading forty boatmen, Merer loaded..."* → *"Merer led forty boatmen. They loaded..."*), dangling modifiers (*"Rewinding back..., it took..."*), chained trailing `-ing`/past-participle modifiers (*"weighing..., floated..."* → separate sentences), and literary inversions (*"Inside sits..."*, *"On top of the saddle sat..."*, *"Behind that math sat..."* → *"There's a..."*, *"They put..."*).
  - **Keep subject next to verb:** Never wedge 8+ words between who acted and the verb, whether in `—...—` em-dashes or commas.
  - **Conversational concept naming (no glossary flashcards):** Vary phrasing when naming concepts; avoid heavy gerund-subject definitions (*"Planning and moving X... is logistics"* → *"That's what logistics is. You're planning..."*) and avoid repeating *"Historians call that X, [dictionary clause]"* or *"[long noun phrase] is called X"* in a row.
  - **Everyday spoken connectors & contractions:** Use natural connectors (`"but"`, `"so"`, `"basically"`, `"here's the thing"`, `"think about it"`) and contract everyday verbs outside direct primary-source quotes (`won't`, `wouldn't`, `couldn't`, `can't`, `it's`, `don't`, `didn't`). Avoid literary diction (`", yet"`, `"however"`, `"therefore"`, `"thus"`, `"giving us"`, `"First, note..."`, `"apiece"`, `"await"`, `"it is not permitted"`, `"in order to"`, `"thereby"`, `"nonetheless"`).
  - Keep Amy's turns breathable (2–4 clear sentences at a time) so Sam can step in mid-thought with real reactions or follow-up questions.
- **Natural Spoken Rhythm:** Use contractions (`don't`, `they'd`, `here's`), crisp spoken clauses, and varied turn lengths (mix Sam's snappy questions/comments with Amy's vivid storytelling turns; avoid robotic ping-pong).
- **One Number at a Time:** Never stack four statistics in one breath. Anchor every key figure physically and anchor every historical era in human scale (*"five thousand years ago"*, *"a thousand years later"*)—never drop unanchored historian shorthand (`Ur III`, `Old Babylonian`, `Late Uruk`).
- **Strict Fact Grounding & Scope Humility:** Spoken ad-libs are a prime vector for both accidental hallucinations and sweeping claims. Every date, dimension, ration, place name, and historical claim must trace directly to `research/chXX-fact-sheet.md`, preserving scholarly uncertainty transparently (*"archaeologists estimate"*, *"historians weigh three ideas"*), and never inflating local Sumerian solutions into a universal formula for all civilizations.

## 5. Vocal-Tag Discipline (`gemini-3.8-flash-tts`)
- Use vocal tags **sparingly** (roughly 1 every 6–10 turns) so they sound lifelike rather than theatrical.
- Stick strictly to canonical tags in `podcasts/chXX-p1-script.md` / `chXX-p2-script.md` (which `_tts_core.py` compiles cleanly into `gemini-3.8-flash-tts` Interactions API `speech_metadata` annotations + inline vocal events):
  - `[soft laugh]` → `<laugh>`
  - `[sighs]` → `<sigh>`
  - `[short pause]` → `<short pause>`
  - `[warmly]`, `[thoughtfully]`, `[gently]`, `[cheerfully]` → lifted into `speech_metadata.style` (never spoken aloud!)
- **Optional overlapping backchannels (3.8 feature):** During Pass 4, you may sparingly wrap 1–2 word listener reactions in pipes inside the active speaker's line (e.g., `|mhm|`, `|right|`, `|wait|`) so the other host voices a natural soft reaction underneath without chopping the dialogue into tiny turns (max 2–3 per episode).
- Use commas between clauses and ellipses (`...`) or em-dashes (`—`) sparingly for natural breathing pauses—never chop sentences into artificial period-separated fragments.

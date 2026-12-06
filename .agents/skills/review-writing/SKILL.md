---
name: review-writing
description: Runs as Stage 3 after all 4 per-section draft-review-revise loops finish, using an independent Developmental Book Editor subagent focused on whole-chapter logic flow, coherence, and cross-section transitions before fact-locking.
---

# Skill: Review Writing Quality & Whole-Chapter Coherence (`/review-writing`)

When invoked with a chapter ID (e.g., `/review-writing ch03`) right after `/draft-chapter` (once all 4 sections have each passed their own per-section review-and-revise loop) and **before** `/audit-chapter`:

## Purpose: Whole-Chapter Logic Flow, Coherence & Transitions
Do **not** mix citation JSON generation or bibliography linting into this stage. Individual sections have already been reviewed and revised one-by-one during `/draft-chapter`. Stage 3 exists to step back and inspect the **entire assembled chapter as one unified story** (Will Durant's human and institutional sweep first, with light, concrete physical clarity rather than textbook engineering), catching cross-section seams, repetition, concept-order slips, and macro-arc sag that per-section passes cannot see.

## Workflow (Whole-Chapter Editorial Loop — Minimum 1 Full Revision Cycle)

1. **Define & Launch Independent `writing-reviewer` Subagent (Read-Only, `Model: "pro"`):**
   - Launch a fresh-eyes, read-only `writing-reviewer` subagent (via `define_subagent` with `EnableWriteTools: false`, invoked explicitly with **`Model: "pro"`**—never inheriting a weaker execution-tier model for the whole-chapter developmental gate) to read the **entire assembled** `manuscript/<chapter_id>-*.md` cold alongside `syllabus/style-anchor.md` and the closing paragraph of the previous chapter (if `<chapter_id>` > `ch01`).
   - Do **not** distract the reviewer with bibliography schemas or citation JSONs. Instruct it to evaluate purely as a **senior children's-nonfiction developmental editor + an analytically sharp 9-year-old reader**:
     1. **Whole-Chapter Logic Flow & Macro-Arc:** Do all four sections escalate as interlocking acts of **one unified unfolding mystery** from opening hook to closing hand-off without déjà vu, sag, or dropped threads?
     2. **Cross-Section Transitions, Spoiler-Free Cliffhangers & Scene Cuts:** Does every section seam (`Prev Ch. → Sec. 1`, `Sec. 1 → 2`, `Sec. 2 → 3`, `Sec. 3 → 4`, `Sec. 4 → Next Ch.`) click seamlessly without jarring topic jumps, mechanical essay signposts, or contradictory claims across sections? Ensure section closers tease tension *without* spoiling later twists, and never wedge a calm epilogue between a dramatic event and its immediate physical payoff.
     3. **Global Coherence, Concept Progression & Definition Cadence:** Is every newly earned bolded social institution (and every unfamiliar unit or material term) introduced strictly in order *before* later sections rely on it? Flag repetitive `"X-ing Y is **Z**."` flashcard chains (especially when multiple concepts appear in one section) so definition syntax varies naturally like `syllabus/style-anchor.md`.
     4. **Gazetteer & Cast Density, Quote Immersion & Voice Consistency:** Flag walls of one-off place or person names that belong on maps or in *Notes & Sources*, catch orphan characters introduced once and dropped, keep modern museum-collection mentions out of emotional quote lead-ins (leaving them on artifact plates and in *Notes & Sources*), and verify every quote lead-in matches what the quote actually says. Ensure all four sections stay balanced in energy, rhythm, and voice—concrete, crisp, respectful, lively, zero condescension, zero stiffness, zero essay-speak.
     5. **Human Story vs. Technical Engineering Balance:** Flag any section that bogs down in a construction, plumbing, or workshop manual (stacked specs, step-by-step tool recipes, mortar/alloy formulas, or long physics walkthroughs). Unless a technical detail directly drives a human coordination, cost, fairness, or legitimacy mystery, recommend trimming it or offloading it to a single visual plate.

2. **Rework the Whole Chapter for Coherence & Transitions:**
   - Apply structural, transition, and coherence edits across `manuscript/<chapter_id>-*.md` addressing every substantive note from `writing-reviewer` (smoothing cross-section seams, eliminating cross-section repetition, aligning concept/unit order, and sharpening macro momentum)—while staying strictly within verified facts in `research/<chapter_id>-fact-sheet.md`.

3. **Fresh-Eyes Sign-Off Pass:**
   - Send the revised manuscript back to `writing-reviewer` (via `send_message`) to confirm that whole-chapter logic flow, coherence, and cross-section transitions now read effortlessly from first sentence to last (`SIGN-OFF: APPROVED`).
   - Once `writing-reviewer` signs off, proceed to **Stage 4 (`/audit-chapter <chapter_id>`)** for rigorous factual grounding, lexicon/rhythm linting, phrase-keyed citations, and `ledger/concepts.json` lock.

---
name: draft-chapter
description: Plans a 3,000-word chapter blueprint for approval, then drafts one section at a time with an independent per-section quality review and revision loop before whole-chapter review.
---

# Skill: Draft Chapter

When invoked with a chapter ID (e.g., `/draft-chapter ch01`):

1. **Context Load:** Read `syllabus/style-anchor.md`, `ledger/concepts.json`, the chapter target in `syllabus/master-outline.md`, `.agents/rules/lexicon-style.md`, `.agents/rules/diagram-standards.md`, and `research/<chapter_id>-fact-sheet.md`.
2. **Scene, Mystery Chain & Visual Plan (Stop for Approval):** Propose a 4-section chapter blueprint (~750 words per section, ~3,000 words total):
   - Explicitly list **prior social institutions** reused from `ledger/concepts.json`, the **newly earned bolded social institutions** (durable economic, political, or organizational systems—never laws of physics or engineering forces) that the chapter's causal chain requires, and **~200–350 words (under one page)** of causally integrated, source-grounded cultural legends or human biographical narratives.
   - **Unfolding-Mystery Chain Map (Mandatory):** For every section and every major sub-beat, map out:
     `Mystery / Problem Opened → Exact Beat That Solves It → Next Mystery / Tension Handed Off`
     Verify before drafting that **zero** raised difficulties are skipped, deferred silently, or hand-waved away.
   - *Section 1:* A concrete physical problem in time and place (an artifact, a river flood, a quarry) that unfolds into a clear prize and a sharp coordination/engineering mystery handing off to Section 2.
   - *Section 2:* Directly solves Section 1's closing mystery via an economic or social mechanism, then exposes the next scaling bottleneck (memory, trust, scarcity).
   - *Section 3:* Solves the scaling/material/enforcement mystery through engineering, trade, or statecraft—showing who paid the cost.
   - *Section 4:* Uncovers the hidden trade-off or structural limit (e.g., soil salt, debt, bottlenecks), ties the chapter's specific tools and trade-offs together without inflating them into a universal framework, and plants the opening mystery of the next chapter.
   - **Visual Plate Plan (4–6 focused graphics, ~1 every 500–650 words):** Always assign **Figure X.1** (`diagrams/<chapter_id>-locator-map.svg`) as the **Page 1 Opening Geographic Locator Map** placed immediately before Section 1 (non-spoiler orientation with real coastlines, faint modern borders, globe inset, and previous-chapter continuity pins). Specify each subsequent plate (`Figure X.2` through `Figure X.N`, strictly in reading order) with its filename (`diagrams/<chapter_id>-<slug>.svg`), type (Regional/Trade Map, Engineering/Tool Cutaway, Artifact Field Plate, System Loop, Data Chart), exact prose insertion point (section + paragraph), and grounded facts it will visualize.
   **STOP and wait for user approval on the plan before drafting prose.**
3. **Sequential Section Draft–Review–Revise Loop (Mandatory — Never Draft All 4 Sections in One Pass):**
   Define a read-only `section-reviewer` subagent (`EnableWriteTools: false`) once, then complete **one full draft → independent review → revise cycle per section** for `k = 1, 2, 3, 4` sequentially:
   - **3a. Draft Section `k` Alone (~750 words):** Write *only* Section `k` into `manuscript/<chapter_id>-<slug>.md` (creating the file on Section 1; appending on Sections 2–4). Anchor its opening directly to the finalized closing hand-off of Section `k-1` (or the closing paragraph of the previous chapter for Section 1).
     - Strictly match the cadence, physical specificity, unfolding-mystery logic, and lexical level of `syllabus/style-anchor.md` and `.agents/rules/lexicon-style.md`.
     - Never pull unverified numbers, dates, or hypothetical counts into prose—every quantitative claim must trace to `research/<chapter_id>-fact-sheet.md`.
     - Keep chronological eras clearly anchored in plain dates and human scale (zero unexplained specialist period shorthand).
     - Reserve bold formatting strictly for the chapter's newly earned systemic concepts.
     - Maintain **Scope Humility**: present the chapter's mechanisms as concrete local examples rather than a grand universal formula or checklist for all civilizations.
     - Weave **~200–350 words** of verified historical narratives or cultural legends naturally across the chapter, keeping mechanics as ~85–90% of the text and clearly signposting myth vs. surviving evidence.
   - **3b. Independent Section Quality Review (`section-reviewer`):** Launch a **fresh** read-only `section-reviewer` subagent instance (keeping `Model: "inherit"` for fast per-section flow checks, reserving heavy `Model: "pro"` gates for Stages 3–4) to read *only* Section `k` cold alongside `syllabus/style-anchor.md`, `.agents/rules/lexicon-style.md`, `research/<chapter_id>-fact-sheet.md`, and the closing paragraph of Section `k-1` (or the previous chapter for Section 1). Instruct it to evaluate:
     1. **Opening Hook & Mystery Payoff:** Does Section `k` pick up and pay off the preceding section's closing mystery organically?
     2. **Internal Micro-Causal Chain & Local Sanity:** Are there any dropped threads, causal teleports, premature terms/units, arithmetic/unit jumps, unglossed specialist terms, anachronisms, or fact-dump paragraphs?
     3. **Vividness, Concreteness & Voice:** Does it read with concrete physical clarity and genuine respect for an analytically sharp 9-year-old (zero raw museum catalog codes, zero textbook stiffness, zero condescension)?
     4. **Local Rhythm & Closing Hand-Off:** Does sentence length stay crisp (14–18 words/sentence), and does the closing paragraph plant a sharp, earned curiosity hook for Section `k+1` (or the next chapter on Section 4)?
   - **3c. Revise Section `k` Immediately:** Apply every substantive edit from `section-reviewer` to Section `k` (staying strictly inside `research/<chapter_id>-fact-sheet.md`) **before** starting Section `k+1`.
4. **Post-Draft Rhythm & Lexicon Pre-Check:** After all 4 per-section loops are complete, run a quick Python check confirming ~3,000–3,600 words total, 14–18 words/sentence average (overall and per section), zero banned words/exclamation marks/unanchored era shorthand, and bolding restricted strictly to the chapter's newly earned concepts. Then proceed directly to **Stage 3 (`/review-writing <chapter_id>`)** for the whole-chapter logic flow, coherence, and transition review, followed by `/audit-chapter <chapter_id>` and `/illustrate-chapter <chapter_id>`.

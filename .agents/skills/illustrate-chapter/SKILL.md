---
name: illustrate-chapter
description: Orchestrates a parallel fleet of specialist diagram-illustrator subagents to craft and visually iterate (rsvg-convert + view_file) all 4–6 publication-grade visual plates for a chapter.
---

# Skill: Illustrate Chapter (Parallel Illustrator Fleet)

When invoked with a chapter ID (e.g., `/illustrate-chapter ch02`):

1. **Environment Check (`rsvg-convert` & Fonts):**
   - Check `which rsvg-convert`. If missing, install `librsvg2-bin fonts-liberation fonts-dejavu-core` via `sudo apt-get update -qq && sudo apt-get install -y -qq ...`.
   - Ensure a scratch directory exists for visual iteration renders (e.g., `<artifact_dir>/scratch/` or `/tmp/diagram-renders/<chapter_id>/`).
   - Read `research/<chapter_id>-fact-sheet.md`, the **audited** `manuscript/<chapter_id>-*.md` (post-`/audit-chapter`), and `.agents/rules/diagram-standards.md`.

2. **Define Specialist Subagent (`diagram-illustrator`):**
   - Define a reusable `diagram-illustrator` subagent with write tools enabled (`enable_write_tools: true`) whose system prompt enforces:
     - Strict source grounding in `research/<chapter_id>-fact-sheet.md` (zero invented numbers, zero exclamation marks, zero unexplained jargon).
     - Strict unique namespace scoping: root `<svg id="figXX-N">`, every `<defs>` ID prefixed `fXXN-`, every `<style>` selector prefixed `#figXX-N `, and strict XML entities only (literal `·` and `°`, never `&middot;` or `&deg;`).
     - **Mandatory Visual Render–Inspect–Refine Loop:**
       1. Draft or inspect baseline SVG → render `rsvg-convert -w 1920 <svg> -o <scratch>/<slug>-v0.png` (or `v1.png`) → visually inspect via `view_file`.
       2. Critique every millimeter for coarse shapes, flat primitives, text clipping, overlapping pills/leaders, weak visual depth, or misaligned proportions.
       3. Execute **at least 2 full visual refinement passes** (`v1` → `v2`, and `v3` if any flaw remains) until the rendered PNG meets National Geographic / David Macaulay / DK Eyewitness print standards.
       4. Validate XML with `python3 -c "import xml.etree.ElementTree as ET; ET.parse('<svg_path>')"`.

3. **Launch Parallel Fleet (1 Dedicated Subagent per Visual Plate):**
   - Always designate **Figure X.1** (`diagrams/<chapter_id>-locator-map.svg`) as the **Page 1 Opening Geographic Locator Map** (placed immediately before Section 1)—built from public-domain **Natural Earth 50m/110m** GeoJSON downloaded into `<scratch>` (never committed to git) with true coastlines, major rivers, faint modern borders, an orthographic "Where on Earth" globe inset, muted pins for earlier chapters, and non-spoiler focus hubs for the current chapter.
   - Invoke one `diagram-illustrator` subagent per planned figure concurrently in a single `invoke_subagent` call (zero file conflicts since each agent owns exactly one `diagrams/<chapter_id>-<slug>.svg` file; if a chapter includes a Mermaid system loop `.mmd`, generate/update that alongside its matching `.svg`).
   - Give each subagent tailored art direction matching the book's unified palette (`#FBF8F3` parchment, `#241D18` ink, `#5E5248` muted ink, era-appropriate accents) and its exact assigned **reading-order** figure number (`Figure X.1` through `Figure X.N`, strictly sequential) and namespace prefix (`figXX-N` / `fXXN-`).
   - Wait reactively for all fleet agents to finish (never poll in a loop).

4. **Lead Art-Director Hygiene Check & Mandatory Independent Visual Audit Gate (`visual-auditor`, `Model: "pro"`):**
   - **4a. Automated SVG Hygiene & Locator-Map Check:**
     - Run a cross-file Python check across ALL `diagrams/<chapter_id>-*.svg` confirming: (a) every SVG parses cleanly with `xml.etree.ElementTree.parse`, (b) zero duplicate `id="..."` values exist across all SVGs in the chapter, (c) every `<style>` selector is scoped to its own `#figXX-N`, (d) zero font sizes fall below `10.5px`, and (e) `Figure X.1` passes the **Mandatory Locator-Map Bug Audit** from `.agents/rules/diagram-standards.md` (continuous rivers/deltas, `shapely` point-in-polygon check, interior-only dashed borders, `< 2%` projection stretch, `≥ 10.5px` globe labels, and cross-figure route consistency).
   - **4b. Mandatory Independent Visual & Factual Plate Auditor (`visual-auditor`, `Model: "pro"`):**
     - **Never ship plates on self-review alone.** Render fresh 1920px PNGs for all final `diagrams/<chapter_id>-*.svg` plates, then define and launch a fresh read-only `visual-auditor` subagent (`EnableWriteTools: false`, invoked explicitly with **`Model: "pro"`**) to inspect every final PNG, every `.svg` text label, the audited `manuscript/<chapter_id>-*.md`, and `research/<chapter_id>-fact-sheet.md` cold against the 5-point Visual & Factual Plate Audit checklist in `.agents/rules/diagram-standards.md` (separating **Tier 1: Objective Bugs** from **Tier 2: Optional Stylistic Suggestions**).
     - Resolve every verified Tier 1 bug (sending targeted feedback to the relevant illustrator or editing directly), re-render each fixed plate at 1920px, visually verify the fixed PNG via `view_file`, and confirm every visible `Figure X.N` title matches its exact reading-order placement.
   - **4c. Citation Sync:** Populate the `diagrams` array in `research/<chapter_id>-citations.json` mapping every `Figure XX.N` to its verified `bibliography/sources.json` IDs, and validate JSON + ID references before Stage 7 typesetting.

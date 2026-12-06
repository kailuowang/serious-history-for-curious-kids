---
trigger: glob
globs: "diagrams/**/*"
description: Standards for maps, illustrated plates, engineering cutaways, data charts, and system loops, including mandatory visual render verification.
---

# Diagram & Visual Standards

Target a visual cadence of **one focused graphic every 500–650 words** (**4–6 visuals per 3,000-word chapter**) placed right beside the exact prose section that explains each concept.

## 1. Visual Benchmark & Cohesive Book Palette
Aim for **National Geographic cartography**, **David Macaulay 3/4 architectural cutaways**, **DK Eyewitness artifact field plates**, and **Economist-grade editorial infographics**—never coarse geometric placeholders.

Use a consistent warm print-book palette across all chapters (adapting secondary accents to the era's material culture):
- **Parchment / Page Canvas:** `#FBF8F3` (cards `#FFFFFF`, warm callout fills `#FBF3E4`, border strokes `#D8CFC2`)
- **Primary Ink & Muted Ink:** `#241D18` (headings/outlines), `#5E5248` (subtitles/secondary labels)
- **Functional Accents:** River/Water `#2D7DA3`, Grain/Gold `#D9A34A`, Terracotta/Brick `#B85D3B`, Trade/Craft Green `#1E6A52`, Warning/Limit Crimson `#A63D2F`

## 2. Visual Plate Types
- **Opening Geographic Locator Map (`Figure X.1`, `.svg` — Mandatory on Page 1):** A compact panoramic orientation map (`viewBox="0 0 960 ~475"`) placed immediately below the chapter header and **before Section 1**, built from public-domain **Natural Earth 50m/110m** real coastlines, major rivers, and faint modern country borders (raw GeoJSON stored only in scratch, never committed to git). Include a circular orthographic **"Where on Earth"** globe inset, muted reference pins for earlier chapters, highlighted non-spoiler focus hubs for the current chapter, compass rose, and calibrated scale bar.
  - **Mandatory Locator-Map Bug Audit:** Before sign-off, verify programmatically and visually that: (a) all local-language Natural Earth river segments, lake centerlines, deltas, and sea outlets are included (e.g., `Firat`/`Al Furat`/`Dicle`/`Shatt al Arab`, `Rosetta`/`Damietta` branches) so no river truncates mid-map; (b) every city pin and country label lands inside its true Natural Earth polygon (`shapely` point-in-polygon check); (c) land uses one unified parchment fill with solid coastlines from `unary_union` and interior-only dashed modern borders; (d) projection aspect distortion is `< 2%`; (e) every font size—including globe inset continent labels—is `≥ 10.5px` (no abbreviations like `EUR`); and (f) all overland corridors match later analytical maps (`Figure X.2–X.N`) and `research/chXX-fact-sheet.md` 100%.
- **Regional & Trade Maps (`.svg`):** Authentic coastlines, bathymetry contours, shaded-relief mountain chains, natural meandering rivers, lat/long graticule, calibrated scale bar, compass rose, rainfall/resource zones, and custom trade-item icons.
- **Engineering & Tool Cutaways (`.svg` or text-free `.png` + caption — Optional, Usually At Most 1 per Chapter):** Dimensional 3/4 architectural cutaways or cross-sections used to *offload* physical detail out of prose. Include human scale silhouettes and only the measurements, layers, and arrows needed for instant 9-year-old clarity—avoid cluttered blueprint schematics or stacking multiple dense technical cutaways in one chapter.
- **Artifact Field Plates (`.svg` or text-free `.png` + caption):** Tactile 3D-shaded archaeological objects (bowls, tablets, seals, coins, tools, contracts) with surface textures, soft grounded shadows, and step-by-step callouts showing how each object solved a real human problem.
- **System Loops & Data Charts (`.mmd` + `.svg`):** Color-coded exhibit cards with custom icon medallions, smooth rounded flow channels, concrete plain-language labels on every arrow, and grounded quantitative charts (never invent intermediate data points).

## 3. Mandatory Visual Render-Inspect-Refine Loop & Independent Audit Gate
Every SVG in `diagrams/` MUST pass visual inspection before completion:
1. Render to a 1920px-wide PNG via `rsvg-convert -w 1920 <svg> -o <scratch>/<name>-vN.png`.
2. Inspect the rendered PNG visually using `view_file` to diagnose coarse shapes, text clipping, overlapping labels/arrows, weak depth, or unbalanced margins.
3. Run **at least 2 full refinement passes** (`v0` → `v1` → `v2`, and `v3` if needed) until every detail is crisp, legible, and zero-overlap.
4. **Mandatory Independent Visual & Factual Audit Gate (`visual-auditor`, `Model: "pro"`):** After per-plate refinement finishes, launch a fresh read-only `visual-auditor` subagent (`EnableWriteTools: false`, pinned to `Model: "pro"`) to inspect every final 1920px PNG and SVG text cold against the audited `manuscript/chXX-*.md`, `research/chXX-fact-sheet.md`, and every other plate in the chapter using a 5-point checklist: (a) visual/layout/typography hygiene (`≥10.5px`, zero overlaps/clipping/broken lines), (b) factual/math/physics/compass accuracy, (c) cross-plate & manuscript consistency (routes, diacritics, terminology, sequential `Figure X.1`–`X.N`), (d) cartographic integrity on maps (continuous rivers/deltas, point-in-polygon containment, interior-only dashed borders, `<2%` stretch, calibrated scale bar), and (e) 9-year-old clarity & zero Page 1 spoilers. Resolve every verified objective bug and re-inspect fixed PNGs before Stage 7 typesetting.

## 4. Technical SVG Hygiene & Source Grounding
- **Strict Grounding & Plain Language:** Every date, ration, dimension, and number must trace directly to `research/chXX-fact-sheet.md`. Obey `.agents/rules/lexicon-style.md` (no unexplained jargon, no exclamation marks).
- **Zero-Collision Inline Namespacing:** Set a unique root `id="figXX-N"` (e.g., `fig02-1`), prefix EVERY `<defs>` ID (`linearGradient`, `radialGradient`, `pattern`, `marker`, `filter`, `clipPath`) with `fXXN-`, and scope EVERY `<style>` rule with `#figXX-N ` so all chapter SVGs can be inlined into one HTML page with zero CSS or ID collisions.
- **Valid Strict XML:** Use only XML-safe entities (`&amp;`, `&lt;`, `&gt;`, `&quot;`)—never HTML entities like `&middot;` or `&deg;` (write literal Unicode `·` and `°`). Validate every file with `xml.etree.ElementTree.parse`.
- **Strict Sequential Reading Order:** Visible figure numbers (`Figure X.1` → `Figure X.N`) must strictly match their exact order of appearance in the typeset chapter (never let `Figure X.2` appear before `Figure X.1`).
- **Typography Floor:** Use a `960px`-wide `viewBox` (height scaled cleanly to content) with minimum font size `10.5px` so labels remain effortless to read on an iPad and in 8.5×11 print.

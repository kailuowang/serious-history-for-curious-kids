---
name: typeset-preview
description: Compiles an audited chapter, synced concept callouts, and all inline-placed SVG plates into an offline iPad/print HTML reader (or Typst PDF) plus a live interactive Antigravity preview artifact.
---

# Skill: Typeset Chapter Preview

When invoked with a chapter ID (e.g., `/typeset-preview ch01`):

1. **Check Toolchain & Inputs:**
   - Read `manuscript/<chapter_id>-*.md`, `ledger/concepts.json` (filtering concepts for `<chapter_id>`), all `diagrams/<chapter_id>-*.svg` plates, `photos/<chapter_id>-credits.json` (plus local `photos/<chapter_id>-*.jpg` files, if curated), `research/<chapter_id>-citations.json`, and `bibliography/sources.json`.
   - Check if `typst` or `google-chrome` is installed (`which typst google-chrome`).

2. **Layout & Content Assembly Rules (Applies to Both PDF & HTML):**
   - **Inline Visual Placement & Opening Locator Map:** Place **Figure X.1** (`diagrams/<chapter_id>-locator-map.svg`, the Page 1 Opening Geographic Locator Map) at the **very beginning of `<div class="book-prose">` immediately before Section 1 (`<h2 id="sec-1">`)** so Page 1 frames the chapter header, orientation map, and Section 1 opening together. Embed all remaining SVG plates (`Figure X.2`–`Figure X.N`, strictly in sequential reading order) directly beside the exact prose paragraphs that introduce them (strip fixed root `width`/`height` so SVGs scale fluidly; preserve each figure's unique `#figXX-N` scope and `fXXN-` `<defs>` IDs).
   - **Automated Build Assertions (Mandatory):** Before rendering PDF, assert in Python on the compiled HTML that: (a) figure captions appear in strict sequential order (`['Figure X.1', 'Figure X.2', ..., 'Figure X.N']`), (b) zero duplicate `id="..."` attributes exist across the compiled HTML, (c) zero double-escaped `&amp;amp;` entities exist, and (d) Social Institution callouts match `ledger/concepts.json` order verbatim.
   - **Curated Real-World & Museum Photographs (Strict Aspect-Ratio Preservation & Portrait Layouts):** Embed verified local images from `photos/<chapter_id>-*.jpg` (base64-inlined in standalone HTML so offline iPad viewing never breaks) using orientation-matched layouts that preserve natural aspect ratios—**never** force a portrait museum artifact (`w/h < 0.90`) into a fixed-height landscape `object-fit: cover` crop box (default to `height: auto` or `object-fit: contain` on a subtle museum matte `#EFE9DD` so 0% of an artifact is sliced off; if `cover` is ever used on matching landscapes, keep `max(img_ar/box_ar, box_ar/img_ar) <= 1.25`):
     - **`.photo-strip`:** Compatible landscape/square 2-up pairs preserving natural ratio (`object-fit: contain` or `height: auto`).
     - **`.photo-strip-portrait`:** Portrait 2-up pairs in tall museum-matte frames (`object-fit: contain`) showing 100% of both vertical artifacts top to bottom.
     - **`.photo-portrait-float`:** Vertical text-wrap inset (`float: right` or `left`, `width: 31%–38%`, `img { width: 100%; height: auto; }`, `break-inside: avoid`) placed beside 2–3 paragraphs of prose (`before_paragraph`) and cleared cleanly before subsequent headings, figures, or `#toolkit`.
     - **`.photo-portrait-card` / `.photo-single` / `.photo-wide`:** Standalone cards preserving exact natural `height: auto` aspect ratio without top/bottom slicing.
   - **Synced Social Institution Callouts:** Automatically insert a **"Social Institution"** callout box immediately after the paragraph where each bolded social institution from `ledger/concepts.json` is first introduced, plus a **"Chapter Social Institutions"** summary card (`#toolkit`) at the end of the chapter.
   - **End-of-Chapter Phrase-Keyed Notes & Sources (`#notes`):** Keep the main chapter prose completely free of superscript footnote clutter. Immediately after `#toolkit`, render a crisp, book-styled **Notes & Sources** section compiled from `research/<chapter_id>-citations.json`, `bibliography/sources.json`, and `photos/<chapter_id>-credits.json`, containing:
     1. **Phrase-Keyed Notes** grouped by chapter section (bold anchor phrase from the prose + plain scholarly note & short author-year citations),
     2. **Figure & Data Sources** for every SVG plate,
     3. **Photograph & Museum Credits** (with creator names, museum accession numbers, and CC license links), and
     4. **Selected Bibliography** (alphabetized Chicago-style references for the chapter).
   - **Book Typography:** Generous margins, readable book serif prose (`Iowan Old Style` / `Palatino` / `Georgia`, 18px screen / 10.5–12pt print, ~1.5×–1.6× screen / 1.43× print line spacing), drop-cap opening paragraph per section, and `break-inside: avoid` on every callout box, photo strip, figure, and note item.

3. **Build Targets & Mandatory Photo-Layout Adjustment Pass:**
   - **Print PDF (`build/<chapter_id>-full.pdf`):** If `typst` is installed, compile via Typst; otherwise render via headless `google-chrome --headless=new --no-pdf-header-footer --print-to-pdf=...` with running headers and page numbers.
   - **Mandatory Page-Layout & Photo-Crop Adjustment Pass (Step 3b):** Rasterize ALL pages of `build/<chapter_id>-full.pdf` via `pdftoppm -png -r 140` and **visually inspect EVERY SINGLE page containing a photograph** (plus Page 1 and SVG plates) via `view_file`. Verify: (a) zero cropped heads, reliefs, or bottom bands; (b) every portrait photo stands vertically at its natural aspect ratio; and (c) clean text wrap and balanced page breaks around portrait floats. If any photo page has clipping, awkward whitespace, or float splitting, adjust `before_paragraph`/`after_paragraph`, float width, or layout mode (`portrait-float` vs `portrait-card` vs `portrait-strip`), re-render, and re-inspect until spotless.
   - **Offline Standalone HTML (`build/<chapter_id>-preview.html`):** Always build a 100% self-contained offline HTML reader (inline CSS + inline SVGs + base64-inlined photos, zero external CDN dependencies) with sticky section jump links (including `Toolkit` and `Notes`), `@page` print CSS, and a **Print / Save PDF** button.
   - **Live Antigravity Side-Pane Artifact:** When running inside Antigravity, also publish a user-facing standalone HTML artifact (`<artifact_dir>/<chapter_id>-preview.html` with `UserFacing: true`, `RequestFeedback: false`, Tailwind semantic theme variables, `A−`/`A+` co-reading font-size controls, section jump bar, and Print/PDF button) following the `generative_ui` skill.

4. **Update README & Verify GitHub Pages Site:**
   - Update the **Chapter Progress** table in `README.md` with only the direct raw download link for the print PDF (`https://raw.githubusercontent.com/kailuowang/serious-history-for-curious-kids/main/build/<chapter_id>-full.pdf`, including page count); keep the `Downloads` column strictly Full Print PDF and Podcast MP3 links (do not add HTML, manuscript, or script links there).
   - Optionally add `<chapter_id>` entries to `CURATED_CHAPTER_MEDIA` (preferred cover SVG plate + museum photo) and `CURATED_BIG_MYSTERIES` (one-sentence mystery hook) in `scripts/build_site.py`; if omitted, `build_site.py` automatically falls back to the chapter's first `diagrams/<chapter_id>-*.svg`, first `photos/<chapter_id>-*.jpg`, and `syllabus/master-outline.md` synopsis.
   - Run `python3 scripts/build_site.py --out _site` to confirm the GitHub Pages static book site compiles cleanly with the new chapter (`_site/` is git-ignored; pushing to `main` automatically deploys to GitHub Pages via `.github/workflows/pages.yml`).

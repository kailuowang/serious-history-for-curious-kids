#!/usr/bin/env python3
"""Build the static GitHub Pages book site for The Mechanics of Civilization.

Zero-dependency Python 3 builder that assembles:
- index.html: Book cover, published chapter cards, Social Institutions glossary,
  and the 6-part / 42-chapter roadmap from syllabus/master-outline.md.
- chapters/chXX.html: All compiled build/chXX-preview.html readers enhanced with
  book home navigation, previous/next chapter pagers, and HTML transcript links.
- podcasts/chXX-episode.mp3, podcasts/chXX-script.html, podcasts/feed.xml
- assets/site.css, 404.html, and .nojekyll
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

REPO_OWNER = "kailuowang"
REPO_NAME = "serious-history-for-curious-kids"
REPO_URL = f"https://github.com/{REPO_OWNER}/{REPO_NAME}"
RAW_BASE = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main"
SITE_BASE_PATH = f"/{REPO_NAME}/"


@dataclass
class OutlineChapter:
    number: int
    title: str
    subtitle: str
    synopsis: str
    part_label: str
    part_title: str


@dataclass
class OutlinePart:
    label: str
    title: str
    era: str
    chapters: list[OutlineChapter] = field(default_factory=list)


@dataclass
class PublishedChapter:
    number: int
    ch_id: str
    title: str
    part_kicker: str
    meta: str
    preview_path: Path
    pdf_pages: int | None
    pdf_url: str | None
    mp3_path: Path | None
    mp3_url: str | None
    mp3_duration: str | None
    script_path: Path | None
    concepts: list[dict[str, str]]
    outline: OutlineChapter | None


def strip_tags(raw_html: str) -> str:
    text = re.sub(r"<[^>]+>", "", raw_html)
    return html.unescape(re.sub(r"\s+", " ", text).strip())


def parse_master_outline(path: Path) -> list[OutlinePart]:
    parts: list[OutlinePart] = []
    current_part: OutlinePart | None = None
    part_re = re.compile(r"^##\s+(Part\s+[IVX]+):\s+(.+?)\s+\(([^)]+)\)\s*$")
    chapter_re = re.compile(r"^(\d+)\.\s+\*\*(.+?):\*\*\s+(.+?)\s*$")
    paren_re = re.compile(r"^(.+?)\s+\(([^)]+)\)$")

    for line in path.read_text(encoding="utf-8").splitlines():
        m_part = part_re.match(line)
        if m_part:
            current_part = OutlinePart(
                label=m_part.group(1),
                title=m_part.group(2),
                era=m_part.group(3),
            )
            parts.append(current_part)
            continue

        m_ch = chapter_re.match(line)
        if m_ch and current_part is not None:
            num = int(m_ch.group(1))
            bold_title = m_ch.group(2).strip()
            synopsis = m_ch.group(3).strip()
            m_paren = paren_re.match(bold_title)
            if m_paren:
                title = m_paren.group(1).strip()
                subtitle = m_paren.group(2).strip()
            else:
                title = bold_title
                subtitle = ""
            current_part.chapters.append(
                OutlineChapter(
                    number=num,
                    title=title,
                    subtitle=subtitle,
                    synopsis=synopsis,
                    part_label=current_part.label,
                    part_title=current_part.title,
                )
            )
    return parts


def parse_concepts(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data.get("introduced_concepts", []))


def parse_podcast_durations(feed_path: Path) -> dict[str, str]:
    durations: dict[str, str] = {}
    if not feed_path.exists():
        return durations
    tree = ET.parse(feed_path)
    root = tree.getroot()
    ns = {"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd"}
    for item in root.findall("./channel/item"):
        enclosure = item.find("enclosure")
        dur_el = item.find("itunes:duration", ns)
        if enclosure is not None and dur_el is not None and dur_el.text:
            url = enclosure.attrib.get("url", "")
            m = re.search(r"(ch\d{2})-episode\.mp3", url)
            if m:
                durations[m.group(1)] = dur_el.text.strip()
    return durations


def count_pdf_pages(pdf_path: Path) -> int | None:
    if not pdf_path.exists():
        return None
    data = pdf_path.read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page\b(?!s)", data))
    return pages if pages > 0 else None


def discover_published_chapters(
    repo: Path,
    outline_by_num: dict[int, OutlineChapter],
    concepts_by_ch: dict[str, list[dict[str, str]]],
    durations: dict[str, str],
) -> list[PublishedChapter]:
    published: list[PublishedChapter] = []
    for preview_path in sorted(repo.glob("build/ch[0-9][0-9]-preview.html")):
        m = re.match(r"ch(\d{2})-preview\.html$", preview_path.name)
        if not m:
            continue
        num = int(m.group(1))
        ch_id = f"ch{num:02d}"
        raw_html = preview_path.read_text(encoding="utf-8")

        header_match = re.search(r"<header>(.*?)</header>", raw_html, re.DOTALL)
        header_html = header_match.group(1) if header_match else ""

        kicker_m = re.search(r'<div class="part-kicker">(.*?)</div>', header_html, re.DOTALL)
        h1_m = re.search(r"<h1>(.*?)</h1>", header_html, re.DOTALL)
        meta_m = re.search(r'<div class="meta">(.*?)</div>', header_html, re.DOTALL)

        outline = outline_by_num.get(num)
        raw_title = strip_tags(h1_m.group(1)) if h1_m else (outline.title if outline else f"Chapter {num}")
        # Normalize leading "Chapter N: " so we can display cleanly without duplication
        clean_title = re.sub(rf"^Chapter\s+{num}:\s*", "", raw_title)

        pdf_path = repo / "build" / f"{ch_id}-full.pdf"
        pdf_pages = count_pdf_pages(pdf_path)
        pdf_url = f"{RAW_BASE}/build/{ch_id}-full.pdf" if pdf_path.exists() else None

        mp3_path = repo / "podcasts" / f"{ch_id}-episode.mp3"
        mp3_exists = mp3_path.exists()
        script_path = repo / "podcasts" / f"{ch_id}-script.md"
        script_exists = script_path.exists()

        published.append(
            PublishedChapter(
                number=num,
                ch_id=ch_id,
                title=clean_title,
                part_kicker=strip_tags(kicker_m.group(1)) if kicker_m else (f"{outline.part_label}: {outline.part_title}" if outline else ""),
                meta=strip_tags(meta_m.group(1)) if meta_m else "",
                preview_path=preview_path,
                pdf_pages=pdf_pages,
                pdf_url=pdf_url,
                mp3_path=mp3_path if mp3_exists else None,
                mp3_url=f"{RAW_BASE}/podcasts/{ch_id}-episode.mp3" if mp3_exists else None,
                mp3_duration=durations.get(ch_id),
                script_path=script_path if script_exists else None,
                concepts=concepts_by_ch.get(ch_id, []),
                outline=outline,
            )
        )
    return published


def render_inline_md(text: str) -> str:
    escaped = html.escape(text)
    # Links [label](url)
    escaped = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        r'<a href="\2" target="_blank" rel="noopener">\1</a>',
        escaped,
    )
    # Inline code
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    # Bold
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    # Italic
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    # Vocal / stage direction cues like [warmly], [soft laugh]
    escaped = re.sub(
        r"\[([a-zA-Z][^\]\n]{1,40})\]",
        r'<span class="stage-cue">[\1]</span>',
        escaped,
    )
    return escaped


def render_script_html(ch: PublishedChapter) -> str:
    assert ch.script_path is not None
    lines = ch.script_path.read_text(encoding="utf-8").splitlines()
    title = f"Episode {ch.number}: {ch.title}"
    body_parts: list[str] = []
    in_list = False
    speaker_re = re.compile(r"^\*\*([A-Za-z][A-Za-z0-9 &.-]{0,24}):\*\*\s*(.+)$")

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            body_parts.append("</ul>")
            in_list = False

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            close_list()
            continue
        if line.startswith("# "):
            close_list()
            title = line[2:].strip()
            continue
        if line.startswith("## "):
            close_list()
            body_parts.append(f"<h2>{render_inline_md(line[3:].strip())}</h2>")
            continue
        if line.startswith("### "):
            close_list()
            body_parts.append(f"<h3>{render_inline_md(line[4:].strip())}</h3>")
            continue
        if line == "---":
            close_list()
            body_parts.append("<hr>")
            continue
        if line.startswith("- "):
            if not in_list:
                body_parts.append("<ul>")
                in_list = True
            body_parts.append(f"<li>{render_inline_md(line[2:].strip())}</li>")
            continue

        close_list()
        m_speaker = speaker_re.match(line)
        if m_speaker:
            speaker = m_speaker.group(1).strip()
            utterance = m_speaker.group(2).strip()
            slug = re.sub(r"[^a-z0-9]+", "-", speaker.lower()).strip("-")
            body_parts.append(
                f'<p class="dialogue-turn">'
                f'<span class="speaker speaker-{slug}">{html.escape(speaker)}</span> '
                f'{render_inline_md(utterance)}'
                f"</p>"
            )
        else:
            body_parts.append(f"<p>{render_inline_md(line)}</p>")

    close_list()

    audio_block = ""
    if ch.mp3_path is not None:
        dur_label = f" ({html.escape(ch.mp3_duration)})" if ch.mp3_duration else ""
        dl_link = (
            f'<a class="btn-secondary" href="{html.escape(ch.mp3_url)}" download="{ch.ch_id}-episode.mp3">'
            f"Download Episode {ch.number} MP3{dur_label}</a>"
            if ch.mp3_url
            else ""
        )
        audio_block = f"""
      <div class="transcript-audio">
        <audio controls preload="metadata" src="{ch.ch_id}-episode.mp3" aria-label="Companion podcast {html.escape(title)}"></audio>
        {dl_link}
      </div>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} Transcript | The Mechanics of Civilization</title>
  <link rel="stylesheet" href="../assets/site.css">
</head>
<body>
  <a href="#main-content" class="skip-link visually-hidden">Skip to main content</a>
  <header class="site-header">
    <div class="header-inner">
      <a class="site-brand" href="../index.html">The Mechanics of Civilization</a>
      <nav aria-label="Primary">
        <ul class="nav-list">
          <li><a href="../index.html">All Chapters</a></li>
          <li><a href="../chapters/{ch.ch_id}.html">Read Chapter {ch.number}</a></li>
          <li><a href="feed.xml">Podcast RSS</a></li>
        </ul>
      </nav>
    </div>
  </header>
  <main class="page-shell">
    <article class="book-card transcript-sheet">
      <header class="transcript-header">
        <p class="kicker">Companion Podcast Transcript &middot; Amy &amp; Sam</p>
        <h1 id="main-content" tabindex="-1">{html.escape(title)}</h1>
        <p class="lead">Verbatim dialogue and vocal cues for Chapter {ch.number}. Read along while listening or jump back to the illustrated chapter.</p>{audio_block}
      </header>
      <div class="transcript-body">
        {"".join(body_parts)}
      </div>
      <nav class="transcript-footer-nav" aria-label="Transcript navigation">
        <a class="btn-primary" href="../chapters/{ch.ch_id}.html">&larr; Back to Chapter {ch.number}</a>
        <a class="btn-secondary" href="../index.html">Table of Contents</a>
      </nav>
    </article>
  </main>
  <footer class="site-footer">
    <div class="footer-inner">
      <p>Companion audio transcript for <em>The Mechanics of Civilization</em>. Theme music: J. S. Bach, BWV 1006a (Emilio Antonucci, CC BY-NC-SA 3.0).</p>
      <p><a href="{REPO_URL}" target="_blank" rel="noopener">View repository on GitHub</a></p>
    </div>
  </footer>
</body>
</html>
"""


def build_chapter_html(
    ch: PublishedChapter,
    prev_ch: PublishedChapter | None,
    next_ch: PublishedChapter | None,
) -> str:
    raw = ch.preview_path.read_text(encoding="utf-8")

    # 1. Inject compact site navigation CSS before </head>
    nav_style = """
  <style data-site-nav>
    .site-home-link {
      color: var(--primary, #8F531D);
      font-weight: 700;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      min-block-size: 28px;
      padding: 2px 6px;
      margin-inline-start: -6px;
      border-radius: 5px;
    }
    .site-home-link:hover {
      background: var(--card, #FFFFFF);
      text-decoration: underline;
    }
    .site-home-link:focus-visible,
    .toolbar-pdf-btn:focus-visible,
    .chapter-pager a:focus-visible {
      outline: 3px solid var(--primary, #8F531D);
      outline-offset: 2px;
    }
    .site-toolbar-actions {
      display: inline-flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }
    .toolbar-pdf-btn {
      display: inline-flex;
      align-items: center;
      min-block-size: 28px;
      padding: 5px 10px;
      background: var(--card, #FFFFFF);
      color: var(--primary, #8F531D);
      border: 1px solid var(--primary, #8F531D);
      border-radius: 6px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-size: 12.5px;
      font-weight: 600;
      text-decoration: none;
      white-space: nowrap;
    }
    .toolbar-pdf-btn:hover {
      background: var(--background, #FAF7F1);
      text-decoration: underline;
    }
    .podcast-bar {
      margin-top: 14px;
      padding: 10px 14px;
      background: var(--background, #FAF7F1);
      border: 1px solid var(--border, #E2D9C9);
      border-radius: 8px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
      font-size: 13px;
      color: var(--muted-foreground, #61564B);
    }
    .podcast-bar strong {
      color: var(--primary, #8F531D);
      font-weight: 700;
    }
    .podcast-bar audio {
      height: 34px;
      flex: 1 1 240px;
      min-width: 180px;
      max-width: 100%;
    }
    .podcast-bar a {
      color: var(--primary, #8F531D);
      font-weight: 600;
      text-decoration: none;
      white-space: nowrap;
    }
    .podcast-bar a:hover {
      text-decoration: underline;
    }
    .site-crumb {
      max-inline-size: 820px;
      margin: 14px auto 0;
      padding: 0 16px;
      font-size: 0.9rem;
    }
    .chapter-pager {
      max-inline-size: 820px;
      margin: 28px auto 0;
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      gap: 12px;
      align-items: stretch;
    }
    .chapter-pager .pager-slot-next {
      justify-self: end;
      text-align: end;
    }
    .chapter-pager .pager-center {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      align-items: center;
      gap: 8px;
    }
    .chapter-pager a {
      display: inline-flex;
      flex-direction: column;
      justify-content: center;
      min-block-size: 44px;
      padding: 10px 16px;
      background: var(--card, #FFFFFF);
      border: 1px solid var(--border, #E2D9C9);
      border-radius: 8px;
      color: var(--foreground, #221D18);
      text-decoration: none;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-size: 0.875rem;
      line-height: 1.35;
    }
    .chapter-pager a:hover {
      border-color: var(--primary, #8F531D);
      color: var(--primary, #8F531D);
    }
    .chapter-pager .pager-kicker {
      font-size: 0.72rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--primary, #8F531D);
    }
    .chapter-pager .pager-title {
      font-weight: 600;
    }
    .chapter-pager .pager-util {
      flex-direction: row;
      align-items: center;
      font-weight: 600;
      color: var(--primary, #8F531D);
    }
    @media (max-width: 700px) {
      .chapter-pager {
        grid-template-columns: 1fr;
      }
      .chapter-pager .pager-slot-next {
        justify-self: stretch;
        text-align: start;
      }
      .chapter-pager a {
        inline-size: 100%;
      }
      .chapter-pager .pager-center {
        justify-content: stretch;
      }
    }
    @media (forced-colors: active) {
      .toolbar-pdf-btn,
      .chapter-pager a {
        border: 1px solid CanvasText;
      }
      .site-home-link:focus-visible,
      .toolbar-pdf-btn:focus-visible,
      .chapter-pager a:focus-visible {
        outline: 3px solid Highlight;
      }
    }
    @media print {
      .site-nav-only {
        display: none !important;
      }
    }
  </style>
</head>"""
    if "</head>" in raw:
        raw = raw.replace("</head>", nav_style, 1)

    # 2. Turn toolbar title into a link back to Table of Contents
    brand_target = "<strong>The Mechanics of Civilization</strong>"
    brand_link = '<a class="site-home-link" href="../index.html">&larr; The Mechanics of Civilization</a>'
    if brand_target in raw:
        raw = raw.replace(brand_target, brand_link, 1)
    else:
        crumb = (
            '<body>\n'
            '  <nav class="site-crumb site-nav-only" aria-label="Book navigation">'
            '<a class="site-home-link" href="../index.html">&larr; All Chapters &mdash; The Mechanics of Civilization</a>'
            "</nav>"
        )
        raw = raw.replace("<body>", crumb, 1)

    # 2b. Add prominent Download PDF button beside Print / Save PDF in top toolbar
    if ch.pdf_url is not None:
        pp = f" ({ch.pdf_pages} pp.)" if ch.pdf_pages else ""
        pdf_toolbar_link = (
            f'<a class="toolbar-pdf-btn site-nav-only" href="{html.escape(ch.pdf_url)}" '
            f'download="{ch.ch_id}-full.pdf">Download PDF{pp}</a>'
        )
        raw, _ = re.subn(
            r'(<button class="print-btn"[^>]*>.*?</button>)',
            f'<span class="site-toolbar-actions">{pdf_toolbar_link}\\1</span>',
            raw,
            count=1,
            flags=re.DOTALL,
        )

    # 3. Rewrite relative podcast script .md link to rendered .html transcript,
    #    and ensure every chapter with an episode has a top-of-chapter play widget + MP3 download
    if ch.script_path is not None:
        raw = raw.replace(
            f"../podcasts/{ch.ch_id}-script.md",
            f"../podcasts/{ch.ch_id}-script.html",
        )

    if ch.mp3_path is not None:
        mp3_dl_link = (
            f'<a href="{html.escape(ch.mp3_url)}" download="{ch.ch_id}-episode.mp3">Download MP3</a>'
            if ch.mp3_url
            else ""
        )
        if 'class="podcast-bar' in raw:
            if mp3_dl_link and (ch.mp3_url not in raw):
                raw = re.sub(
                    r'(<div class="podcast-bar[^>]*>.*?)(</div>)',
                    lambda m: f"{m.group(1)}        {mp3_dl_link}\n      {m.group(2)}",
                    raw,
                    count=1,
                    flags=re.DOTALL,
                )
        elif "</header>" in raw:
            dur = f", {html.escape(ch.mp3_duration)}" if ch.mp3_duration else ""
            script_a = (
                f'<a href="../podcasts/{ch.ch_id}-script.html">Read Script</a>'
                if ch.script_path is not None
                else ""
            )
            podcast_bar_html = (
                f'      <div class="podcast-bar screen-only site-nav-only">\n'
                f'        <span><strong>Companion Podcast</strong> &middot; Episode {ch.number} (Amy &amp; Sam{dur})</span>\n'
                f'        <audio controls preload="metadata" src="../podcasts/{ch.ch_id}-episode.mp3" '
                f'aria-label="Companion podcast Episode {ch.number}: {html.escape(ch.title)}"></audio>\n'
                f'        {script_a}\n'
                f'        {mp3_dl_link}\n'
                f'      </div>\n'
                f'    </header>'
            )
            raw = raw.replace("</header>", podcast_bar_html, 1)

    # 4. Append bottom chapter pager right after </article>
    prev_html = '<div class="pager-slot-prev"></div>'
    if prev_ch is not None:
        prev_html = (
            '<div class="pager-slot-prev">'
            f'<a href="{prev_ch.ch_id}.html">'
            f'<span class="pager-kicker">&larr; Previous Chapter</span>'
            f'<span class="pager-title">Ch. {prev_ch.number}: {html.escape(prev_ch.title)}</span>'
            "</a></div>"
        )

    next_html = '<div class="pager-slot-next"></div>'
    if next_ch is not None:
        next_html = (
            '<div class="pager-slot-next">'
            f'<a href="{next_ch.ch_id}.html">'
            f'<span class="pager-kicker">Next Chapter &rarr;</span>'
            f'<span class="pager-title">Ch. {next_ch.number}: {html.escape(next_ch.title)}</span>'
            "</a></div>"
        )

    pdf_btn = ""
    if ch.pdf_url is not None:
        pp = f" ({ch.pdf_pages} pp.)" if ch.pdf_pages else ""
        pdf_btn = (
            f'<a class="pager-util" href="{html.escape(ch.pdf_url)}" download="{ch.ch_id}-full.pdf">'
            f"Download Ch. {ch.number} PDF{pp}</a>"
        )

    pager_html = f"""</article>
  <nav class="chapter-pager site-nav-only" aria-label="Chapter navigation">
    {prev_html}
    <div class="pager-center">
      <a class="pager-util" href="../index.html">All Chapters</a>
      {pdf_btn}
    </div>
    {next_html}
  </nav>"""

    if "</article>" in raw:
        raw = raw.replace("</article>", pager_html, 1)

    return raw


def build_site_css() -> str:
    return """@layer reset, base, components, utilities;

@layer reset {
  html, body, header, nav, main, article, section, aside, footer,
  figure, details, summary, div, ul, ol, dl, dt, dd, h1, h2, h3, p, a, button, audio {
    box-sizing: border-box;
  }

  body, h1, h2, h3, p, ul, ol, dl, dd, figure {
    margin: 0;
  }
}

:root {
  color-scheme: light dark;
  --bg: #FAF7F1;
  --surface: #FFFFFF;
  --surface-muted: #F4EFE6;
  --ink: #221D18;
  --ink-muted: #61564B;
  --accent: #8F531D;
  --accent-hover: #734014;
  --accent-ink: #FFFFFF;
  --border: #D9CEBC;
  --badge-bg: #F3E5D4;
  --badge-ink: #6B3A0E;
  --badge-muted-bg: #EFEAE1;
  --badge-muted-ink: #574D43;
  --shadow: 0 8px 28px rgba(34, 29, 24, 0.06);
  --font-serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
  --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #1A1612;
    --surface: #241F1A;
    --surface-muted: #2B251F;
    --ink: #F4EFE6;
    --ink-muted: #C4B7A6;
    --accent: #E09A58;
    --accent-hover: #EDAE72;
    --accent-ink: #1A1612;
    --border: #4A3F34;
    --badge-bg: #3C2C1D;
    --badge-ink: #F2BE8A;
    --badge-muted-bg: #312A23;
    --badge-muted-ink: #C9BCAE;
    --shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
  }
}

@layer base {
  html {
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-sans);
    line-height: 1.6;
    scroll-behavior: smooth;
  }

  @media (prefers-reduced-motion: reduce) {
    html {
      scroll-behavior: auto;
    }
  }

  body {
    min-block-size: 100dvh;
    background: var(--bg);
    color: var(--ink);
    text-align: start;
    overflow-wrap: break-word;
  }

  h1, h2, h3 {
    font-family: var(--font-serif);
    line-height: 1.2;
    text-wrap: balance;
    color: var(--ink);
  }

  h1 {
    font-size: clamp(1.9rem, 1.35rem + 2.2vw, 2.75rem);
  }

  h2 {
    font-size: clamp(1.35rem, 1.15rem + 0.9vw, 1.75rem);
  }

  h3 {
    font-size: clamp(1.1rem, 1.02rem + 0.4vw, 1.3rem);
  }

  p {
    text-wrap: pretty;
    max-inline-size: 65ch;
  }

  a {
    color: var(--accent);
    text-underline-offset: 0.18em;
  }

  a:hover {
    color: var(--accent-hover);
  }

  :where(a:any-link, button, summary):focus-visible {
    outline: 3px solid var(--accent);
    outline-offset: 3px;
    border-radius: 4px;
  }
}

@layer components {
  .skip-link:focus-visible {
    position: fixed;
    inset-block-start: 0.75rem;
    inset-inline-start: 0.75rem;
    z-index: 100;
    background: var(--accent);
    color: var(--accent-ink);
    padding-block: 0.6rem;
    padding-inline: 1rem;
    border-radius: 6px;
    font-weight: 700;
    text-decoration: none;
  }

  .site-header {
    position: sticky;
    inset-block-start: 0;
    z-index: 20;
    background: var(--surface-muted);
    border-block-end: 1px solid var(--border);
  }

  .header-inner {
    max-inline-size: 60rem;
    margin-inline: auto;
    padding-block: 0.7rem;
    padding-inline: 1.25rem;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem 1.25rem;
  }

  .site-brand {
    font-family: var(--font-serif);
    font-size: 1.05rem;
    font-weight: 700;
    color: var(--ink);
    text-decoration: none;
  }

  .site-brand:hover {
    color: var(--accent);
  }

  .nav-list {
    list-style: none;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.25rem;
  }

  .nav-list a {
    display: inline-flex;
    align-items: center;
    min-block-size: 2.25rem;
    padding-block: 0.35rem;
    padding-inline: 0.65rem;
    border-radius: 6px;
    font-size: 0.9rem;
    font-weight: 500;
    color: var(--ink-muted);
    text-decoration: none;
  }

  .nav-list a:hover {
    background: var(--surface);
    color: var(--ink);
  }

  .page-shell {
    max-inline-size: 60rem;
    margin-inline: auto;
    padding-block: 2rem 4rem;
    padding-inline: 1.25rem;
    display: flex;
    flex-direction: column;
    gap: 2.5rem;
  }

  .book-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    box-shadow: var(--shadow);
  }

  .hero-sheet {
    padding-block: clamp(1.75rem, 1.2rem + 2.5vw, 3rem);
    padding-inline: clamp(1.25rem, 0.9rem + 2.5vw, 3rem);
    display: flex;
    flex-direction: column;
    gap: 1rem;
  }

  .kicker {
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--accent);
  }

  .lead {
    font-family: var(--font-serif);
    font-size: clamp(1.05rem, 1rem + 0.3vw, 1.2rem);
    line-height: 1.6;
    color: var(--ink);
  }

  .hero-stats {
    font-size: 0.9rem;
    color: var(--ink-muted);
  }

  .hero-actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.75rem;
    margin-block-start: 0.5rem;
  }

  .btn-primary,
  .btn-secondary {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-block-size: 2.5rem;
    padding-block: 0.55rem;
    padding-inline: 1.1rem;
    border-radius: 8px;
    font-size: 0.92rem;
    font-weight: 600;
    text-decoration: none;
    line-height: 1.3;
  }

  .btn-primary {
    background: var(--accent);
    color: var(--accent-ink);
    border: 1px solid transparent;
  }

  .btn-primary:hover {
    background: var(--accent-hover);
    color: var(--accent-ink);
  }

  .btn-secondary {
    background: var(--surface-muted);
    color: var(--ink);
    border: 1px solid var(--border);
  }

  .btn-secondary:hover {
    border-color: var(--accent);
    color: var(--accent);
  }

  .section-heading {
    margin-block-end: 0.4rem;
  }

  .section-intro {
    font-size: 0.95rem;
    color: var(--ink-muted);
    margin-block-end: 1.25rem;
  }

  .chapter-grid {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 1.25rem;
  }

  .chapter-card {
    min-inline-size: 0;
    padding-block: 1.5rem;
    padding-inline: clamp(1rem, 0.75rem + 1.5vw, 2rem);
    display: flex;
    flex-direction: column;
    gap: 0.85rem;
  }

  .chapter-header {
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
  }

  .chapter-meta {
    font-size: 0.88rem;
    color: var(--ink-muted);
  }

  .chapter-synopsis {
    font-family: var(--font-serif);
    font-size: 1.05rem;
    line-height: 1.58;
    color: var(--ink);
  }

  .concept-tags {
    list-style: none;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
  }

  .concept-tags li {
    background: var(--badge-bg);
    color: var(--badge-ink);
    font-size: 0.8rem;
    font-weight: 600;
    padding-block: 0.25rem;
    padding-inline: 0.65rem;
    border-radius: 999px;
  }

  .chapter-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 0.65rem;
    margin-block-start: 0.25rem;
  }

  .podcast-strip {
    margin-block-start: 0.35rem;
    padding-block: 0.85rem;
    padding-inline: clamp(0.65rem, 0.5rem + 1vw, 1rem);
    background: var(--surface-muted);
    border: 1px solid var(--border);
    border-radius: 8px;
    display: flex;
    flex-direction: column;
    gap: 0.65rem;
    min-inline-size: 0;
    overflow: hidden;
  }

  .podcast-strip-head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem 1rem;
    font-size: 0.88rem;
    color: var(--ink-muted);
  }

  .podcast-strip-head strong {
    color: var(--accent);
  }

  .podcast-strip audio {
    inline-size: 100%;
    min-inline-size: 0;
    max-inline-size: 100%;
  }

  .podcast-strip-links {
    display: flex;
    flex-wrap: wrap;
    gap: 0.6rem 1.1rem;
    font-size: 0.88rem;
    font-weight: 600;
  }

  .concept-list {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 17.5rem), 1fr));
    gap: 1rem;
  }

  .concept-item {
    background: var(--surface);
    border: 1px solid var(--border);
    border-inline-start: 4px solid var(--accent);
    border-radius: 0 10px 10px 0;
    padding-block: 1rem;
    padding-inline: 1.15rem;
    display: flex;
    flex-direction: column;
    gap: 0.4rem;
  }

  .concept-item dt {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.5rem;
    font-family: var(--font-serif);
    font-size: 1.08rem;
    font-weight: 700;
    text-transform: capitalize;
  }

  .concept-item dt a {
    font-family: var(--font-sans);
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: none;
  }

  .concept-item dd {
    font-size: 0.92rem;
    line-height: 1.52;
    color: var(--ink-muted);
  }

  /* 42-Chapter Roadmap Accordion */
  .roadmap-accordion {
    display: flex;
    flex-direction: column;
    gap: 0.75rem;
  }

  .roadmap-part {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
  }

  .roadmap-part > summary {
    list-style: none;
    cursor: pointer;
    padding-block: 0.95rem;
    padding-inline: 1.15rem;
    display: flex;
    align-items: center;
    gap: 0.65rem;
    font-family: var(--font-serif);
    font-size: 1.08rem;
    font-weight: 700;
    color: var(--ink);
    min-block-size: 3rem;
  }

  .roadmap-part > summary::-webkit-details-marker {
    display: none;
  }

  .roadmap-part > summary::before {
    content: "";
    inline-size: 1em;
    block-size: 1em;
    flex-shrink: 0;
    background-color: currentColor;
    mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath fill='black' d='M3.2 5.5a.75.75 0 0 1 1.06 0L8 9.24l3.74-3.74a.75.75 0 1 1 1.06 1.06l-4.27 4.27a.75.75 0 0 1-1.06 0L3.2 6.56a.75.75 0 0 1 0-1.06Z'/%3E%3C/svg%3E") no-repeat center / contain;
    rotate: -90deg;
  }

  .roadmap-part[open] > summary::before {
    rotate: 0deg;
  }

  .roadmap-part > summary:hover {
    color: var(--accent);
  }

  .summary-label {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 0.35rem 0.75rem;
    flex: 1;
    min-inline-size: 0;
  }

  .part-era {
    font-family: var(--font-sans);
    font-size: 0.82rem;
    font-weight: 500;
    color: var(--ink-muted);
  }

  .part-count {
    font-family: var(--font-sans);
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--badge-ink);
    background: var(--badge-bg);
    padding-block: 0.18rem;
    padding-inline: 0.55rem;
    border-radius: 999px;
    margin-inline-start: auto;
  }

  .roadmap-part::details-content {
    interpolate-size: allow-keywords;
    overflow: clip;
    contain: layout;
  }

  .roadmap-part:not([open])::details-content {
    block-size: 0;
  }

  @media (prefers-reduced-motion: no-preference) {
    .roadmap-part > summary::before {
      transition: rotate 0.2s ease;
    }

    .roadmap-part::details-content {
      transition: block-size 0.28s ease-in-out, content-visibility 0.28s ease-in-out, display 0.28s ease-in-out;
      transition-behavior: allow-discrete;
    }
  }

  .roadmap-list {
    list-style: none;
    padding-block: 0.25rem 1rem;
    padding-inline: 1.15rem;
    border-block-start: 1px solid var(--border);
  }

  .roadmap-list li {
    padding-block: 0.7rem;
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
  }

  .roadmap-list li:not(:last-child) {
    border-block-end: 1px solid var(--border);
  }

  .roadmap-row {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.4rem 0.75rem;
  }

  .roadmap-title {
    font-family: var(--font-serif);
    font-size: 1rem;
    font-weight: 700;
  }

  .roadmap-synopsis {
    font-size: 0.88rem;
    color: var(--ink-muted);
  }

  .status-pill {
    font-size: 0.75rem;
    font-weight: 700;
    padding-block: 0.15rem;
    padding-inline: 0.55rem;
    border-radius: 999px;
    white-space: nowrap;
  }

  .status-published {
    background: var(--badge-bg);
    color: var(--badge-ink);
  }

  .status-upcoming {
    background: var(--badge-muted-bg);
    color: var(--badge-muted-ink);
  }

  /* Transcript pages */
  .transcript-sheet {
    padding-block: clamp(1.75rem, 1.2rem + 2vw, 2.75rem);
    padding-inline: clamp(1.25rem, 0.9rem + 2.5vw, 3rem);
  }

  .transcript-header {
    border-block-end: 2px solid var(--border);
    padding-block-end: 1.25rem;
    margin-block-end: 1.75rem;
    display: flex;
    flex-direction: column;
    gap: 0.75rem;
  }

  .transcript-audio {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.75rem 1rem;
    margin-block-start: 0.35rem;
  }

  .transcript-audio audio {
    flex: 1 1 16rem;
    max-inline-size: 32rem;
  }

  .transcript-body {
    font-family: var(--font-serif);
    font-size: 1.08rem;
    line-height: 1.65;
    display: flex;
    flex-direction: column;
    gap: 0.95rem;
  }

  .transcript-body h2 {
    margin-block-start: 1.4rem;
    padding-block-end: 0.35rem;
    border-block-end: 1px solid var(--border);
  }

  .dialogue-turn {
    max-inline-size: 65ch;
  }

  .speaker {
    font-family: var(--font-sans);
    font-size: 0.82rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    padding-block: 0.12rem;
    padding-inline: 0.45rem;
    border-radius: 5px;
    margin-inline-end: 0.35rem;
  }

  .speaker-amy {
    background: var(--badge-bg);
    color: var(--badge-ink);
  }

  .speaker-sam {
    background: var(--badge-muted-bg);
    color: var(--ink);
  }

  .stage-cue {
    font-family: var(--font-sans);
    font-style: italic;
    font-size: 0.86em;
    color: var(--ink-muted);
  }

  .transcript-footer-nav {
    margin-block-start: 2rem;
    padding-block-start: 1.25rem;
    border-block-start: 1px solid var(--border);
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
  }

  .site-footer {
    border-block-start: 1px solid var(--border);
    background: var(--surface-muted);
    padding-block: 1.75rem;
    padding-inline: 1.25rem;
  }

  .footer-inner {
    max-inline-size: 60rem;
    margin-inline: auto;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    font-size: 0.86rem;
    color: var(--ink-muted);
  }

  @media (pointer: coarse) {
    .nav-list a,
    .btn-primary,
    .btn-secondary {
      min-block-size: 2.75rem;
    }
  }

  @media (forced-colors: active) {
    .book-card,
    .concept-item,
    .roadmap-part,
    .podcast-strip,
    .btn-primary,
    .btn-secondary,
    .status-pill,
    .concept-tags li {
      border: 1px solid CanvasText;
    }

    .roadmap-part > summary::before {
      background-color: CanvasText;
    }

    :where(a:any-link, button, summary):focus-visible {
      outline: 3px solid Highlight;
    }
  }
}

@layer utilities {
  .visually-hidden:where(:not(:focus-within, :active)) {
    position: absolute !important;
    clip-path: inset(50%) !important;
    overflow: hidden !important;
    width: 1px !important;
    height: 1px !important;
    margin: -1px !important;
    padding: 0 !important;
    border: 0 !important;
    white-space: nowrap !important;
  }
}
"""


def build_index_html(
    parts: list[OutlinePart],
    published: list[PublishedChapter],
    concepts: list[dict[str, str]],
) -> str:
    published_by_num = {ch.number: ch for ch in published}
    total_outline = sum(len(p.chapters) for p in parts)

    # Published chapter cards
    card_blocks: list[str] = []
    for ch in published:
        synopsis = ch.outline.synopsis if ch.outline else ""
        concept_items = "".join(
            f"<li>{html.escape(c['term'])}</li>" for c in ch.concepts
        )
        concept_list_html = (
            f'<ul class="concept-tags" role="list" aria-label="Chapter {ch.number} social institutions">'
            f"{concept_items}</ul>"
            if concept_items
            else ""
        )

        pdf_link_html = ""
        if ch.pdf_url is not None:
            pp = f" ({ch.pdf_pages} pp.)" if ch.pdf_pages else ""
            pdf_link_html = (
                f'<a class="btn-secondary" href="{html.escape(ch.pdf_url)}" download="{ch.ch_id}-full.pdf">'
                f"Download Chapter {ch.number} PDF{pp}</a>"
            )

        podcast_html = ""
        if ch.mp3_path is not None:
            dur = f", {html.escape(ch.mp3_duration)}" if ch.mp3_duration else ""
            dur_paren = f" ({html.escape(ch.mp3_duration)})" if ch.mp3_duration else ""
            script_link = (
                f'<a href="podcasts/{ch.ch_id}-script.html">Read Episode {ch.number} Script</a>'
                if ch.script_path is not None
                else ""
            )
            mp3_dl = (
                f'<a href="{html.escape(ch.mp3_url)}" download="{ch.ch_id}-episode.mp3">Download Episode {ch.number} MP3{dur_paren}</a>'
                if ch.mp3_url is not None
                else ""
            )
            podcast_html = f"""
        <div class="podcast-strip">
          <div class="podcast-strip-head">
            <span><strong>Companion Podcast</strong> &middot; Episode {ch.number} (Amy &amp; Sam{dur})</span>
          </div>
          <audio controls preload="metadata" src="podcasts/{ch.ch_id}-episode.mp3" aria-label="Companion podcast Episode {ch.number}: {html.escape(ch.title)}"></audio>
          <div class="podcast-strip-links">
            {script_link}
            {mp3_dl}
          </div>
        </div>"""

        card_blocks.append(
            f"""      <article class="book-card chapter-card">
        <div class="chapter-header">
          <p class="kicker">Chapter {ch.number} &middot; {html.escape(ch.part_kicker)}</p>
          <h3>Chapter {ch.number}: {html.escape(ch.title)}</h3>
          <p class="chapter-meta">{html.escape(ch.meta)}</p>
        </div>
        <p class="chapter-synopsis">{html.escape(synopsis)}</p>
        {concept_list_html}
        <div class="chapter-actions">
          <a class="btn-primary" href="chapters/{ch.ch_id}.html">Read Chapter {ch.number}</a>
          {pdf_link_html}
        </div>{podcast_html}
      </article>"""
        )

    # Social Institutions glossary
    concept_blocks: list[str] = []
    for c in concepts:
        ch_id = c["chapter"]
        ch_num = int(ch_id[2:])
        term = c["term"]
        defn = c["definition"]
        ch_link = (
            f'<a href="chapters/{ch_id}.html#toolkit">Chapter {ch_num} toolkit</a>'
            if ch_num in published_by_num
            else f"<span>Chapter {ch_num}</span>"
        )
        concept_blocks.append(
            f"""      <div class="concept-item">
        <dt><span>{html.escape(term)}</span> {ch_link}</dt>
        <dd>{html.escape(defn)}</dd>
      </div>"""
        )

    # Full 42-Chapter Roadmap accordion
    roadmap_blocks: list[str] = []
    for idx, part in enumerate(parts):
        pub_in_part = sum(1 for c in part.chapters if c.number in published_by_num)
        count_text = (
            f"{pub_in_part} of {len(part.chapters)} published"
            if pub_in_part > 0
            else f"{len(part.chapters)} chapters upcoming"
        )
        open_attr = " open" if idx == 0 else ""

        rows: list[str] = []
        for item in part.chapters:
            sub = f" ({item.subtitle})" if item.subtitle else ""
            if item.number in published_by_num:
                pub = published_by_num[item.number]
                title_html = (
                    f'<a class="roadmap-title" href="chapters/{pub.ch_id}.html">'
                    f"Chapter {item.number}: {html.escape(item.title)}{html.escape(sub)}</a>"
                )
                badge_html = '<span class="status-pill status-published">Published</span>'
            else:
                title_html = (
                    f'<span class="roadmap-title">'
                    f"Chapter {item.number}: {html.escape(item.title)}{html.escape(sub)}</span>"
                )
                badge_html = '<span class="status-pill status-upcoming">Upcoming</span>'

            rows.append(
                f"""          <li>
            <div class="roadmap-row">
              {title_html}
              {badge_html}
            </div>
            <p class="roadmap-synopsis">{html.escape(item.synopsis)}</p>
          </li>"""
            )

        roadmap_blocks.append(
            f"""      <details class="roadmap-part"{open_attr}>
        <summary>
          <span class="summary-label">
            <span>{html.escape(part.label)}: {html.escape(part.title)}</span>
            <span class="part-era">({html.escape(part.era)})</span>
            <span class="part-count">{html.escape(count_text)}</span>
          </span>
        </summary>
        <ol class="roadmap-list" role="list">
{chr(10).join(rows)}
        </ol>
      </details>"""
        )

    start_cta = ""
    if published:
        first = published[0]
        start_cta = (
            f'<a class="btn-primary" href="chapters/{first.ch_id}.html">'
            f"Start Reading Chapter {first.number}</a>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>The Mechanics of Civilization | Serious History for Curious Kids</title>
  <meta name="description" content="A 42-chapter illustrated history of human civilization written in plain everyday language, with custom vector diagrams, museum photographs, and companion podcast episodes.">
  <link rel="stylesheet" href="assets/site.css">
</head>
<body>
  <a href="#main-content" class="skip-link visually-hidden">Skip to main content</a>
  <header class="site-header">
    <div class="header-inner">
      <a class="site-brand" href="index.html" aria-current="page">The Mechanics of Civilization</a>
      <nav aria-label="Primary">
        <ul class="nav-list">
          <li><a href="#chapters">Chapters</a></li>
          <li><a href="#institutions">Social Institutions</a></li>
          <li><a href="#roadmap">42-Chapter Plan</a></li>
          <li><a href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a></li>
        </ul>
      </nav>
    </div>
  </header>

  <main class="page-shell">
    <section class="book-card hero-sheet" aria-labelledby="main-content">
      <p class="kicker">Serious History for Curious Kids</p>
      <h1 id="main-content" tabindex="-1">The Mechanics of Civilization</h1>
      <p class="lead">A 42-chapter history of human civilization written for an analytically sharp 9-year-old reader: how societies build rules and politics, how economies and money work, and how monumental engineering solves stubborn physical problems&mdash;explained in concrete everyday language with zero condescension.</p>
      <p class="hero-stats">{len(published)} of {total_outline} chapters published &middot; {len(concepts)} social institutions earned &middot; Custom SVG plates, museum photographs &amp; companion podcast</p>
      <div class="hero-actions">
        {start_cta}
        <a class="btn-secondary" href="#chapters">Browse Published Chapters</a>
        <a class="btn-secondary" href="podcasts/feed.xml">Podcast RSS Feed</a>
      </div>
    </section>

    <section id="chapters" aria-labelledby="chapters-heading">
      <h2 id="chapters-heading" class="section-heading">Published Chapters</h2>
      <p class="section-intro">Every chapter opens as a complete illustrated web reader with diagrams, museum photographs, earned social institution callouts, and scholarly notes.</p>
      <div class="chapter-grid">
{chr(10).join(card_blocks)}
      </div>
    </section>

    <section id="institutions" aria-labelledby="institutions-heading">
      <h2 id="institutions-heading" class="section-heading">Social Institutions Ledger</h2>
      <p class="section-intro">Human-made rules, roles, and systems introduced through concrete historical puzzles before they are named.</p>
      <dl class="concept-list">
{chr(10).join(concept_blocks)}
      </dl>
    </section>

    <section id="roadmap" class="roadmap-accordion" aria-labelledby="roadmap-heading">
      <h2 id="roadmap-heading" class="section-heading">Full 42-Chapter Roadmap</h2>
      <p class="section-intro">Six historical parts tracing how human societies organized surplus, rules, stone, metal, trade, energy, and modern networks.</p>
{chr(10).join(roadmap_blocks)}
    </section>
  </main>

  <footer class="site-footer">
    <div class="footer-inner">
      <p><strong>The Mechanics of Civilization</strong> &middot; All photographs are sourced under open licenses (Public Domain, CC0, CC BY, or CC BY-SA) with full museum attribution inside each chapter&rsquo;s Notes &amp; Sources section. Companion podcast theme: J. S. Bach, BWV 1006a (Emilio Antonucci, CC BY-NC-SA 3.0).</p>
      <p><a href="podcasts/feed.xml">Subscribe via Podcast RSS</a> &middot; <a href="{REPO_URL}" target="_blank" rel="noopener">Source Repository on GitHub</a></p>
    </div>
  </footer>
</body>
</html>
"""


def build_404_html() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Page Not Found | The Mechanics of Civilization</title>
  <style>
    :root {{
      color-scheme: light dark;
      --bg: #FAF7F1;
      --surface: #FFFFFF;
      --ink: #221D18;
      --ink-muted: #61564B;
      --accent: #8F531D;
      --accent-ink: #FFFFFF;
      --border: #D9CEBC;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: #1A1612;
        --surface: #241F1A;
        --ink: #F4EFE6;
        --ink-muted: #C4B7A6;
        --accent: #E09A58;
        --accent-ink: #1A1612;
        --border: #4A3F34;
      }}
    }}
    body {{
      margin: 0;
      min-block-size: 100dvh;
      display: grid;
      place-items: center;
      padding: 1.5rem;
      background: var(--bg);
      color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
      line-height: 1.6;
    }}
    main {{
      max-inline-size: 34rem;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 2rem;
    }}
    h1 {{
      font-family: "Iowan Old Style", Palatino, Georgia, serif;
      font-size: 1.75rem;
      margin: 0 0 0.75rem;
    }}
    p {{
      margin: 0 0 1.25rem;
      color: var(--ink-muted);
    }}
    a {{
      display: inline-flex;
      align-items: center;
      min-block-size: 2.5rem;
      padding: 0.5rem 1.1rem;
      border-radius: 8px;
      background: var(--accent);
      color: var(--accent-ink);
      font-weight: 600;
      text-decoration: none;
    }}
    a:focus-visible {{
      outline: 3px solid var(--accent);
      outline-offset: 3px;
    }}
  </style>
</head>
<body>
  <main>
    <h1>Chapter or page not found</h1>
    <p>That page has not been published yet or the address has moved. Return to the Table of Contents to browse all published chapters.</p>
    <a href="{SITE_BASE_PATH}">&larr; Back to The Mechanics of Civilization</a>
  </main>
</body>
</html>
"""


def build_site(repo: Path, out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    (out / "assets").mkdir(parents=True, exist_ok=True)
    (out / "chapters").mkdir(parents=True, exist_ok=True)
    (out / "podcasts").mkdir(parents=True, exist_ok=True)

    parts = parse_master_outline(repo / "syllabus" / "master-outline.md")
    outline_by_num = {ch.number: ch for p in parts for ch in p.chapters}
    concepts = parse_concepts(repo / "ledger" / "concepts.json")
    concepts_by_ch: dict[str, list[dict[str, str]]] = {}
    for c in concepts:
        concepts_by_ch.setdefault(c["chapter"], []).append(c)

    durations = parse_podcast_durations(repo / "podcasts" / "feed.xml")
    published = discover_published_chapters(repo, outline_by_num, concepts_by_ch, durations)

    # .nojekyll
    (out / ".nojekyll").write_text("", encoding="utf-8")

    # Shared stylesheet
    (out / "assets" / "site.css").write_text(build_site_css(), encoding="utf-8")

    # Index & 404
    (out / "index.html").write_text(build_index_html(parts, published, concepts), encoding="utf-8")
    (out / "404.html").write_text(build_404_html(), encoding="utf-8")

    # Chapters
    for idx, ch in enumerate(published):
        prev_ch = published[idx - 1] if idx > 0 else None
        next_ch = published[idx + 1] if idx + 1 < len(published) else None
        ch_html = build_chapter_html(ch, prev_ch, next_ch)
        (out / "chapters" / f"{ch.ch_id}.html").write_text(ch_html, encoding="utf-8")

    # Podcasts (MP3s, rendered HTML transcripts, RSS feed)
    for ch in published:
        if ch.mp3_path is not None:
            shutil.copy2(ch.mp3_path, out / "podcasts" / ch.mp3_path.name)
        if ch.script_path is not None:
            script_html = render_script_html(ch)
            (out / "podcasts" / f"{ch.ch_id}-script.html").write_text(script_html, encoding="utf-8")

    feed_src = repo / "podcasts" / "feed.xml"
    if feed_src.exists():
        shutil.copy2(feed_src, out / "podcasts" / "feed.xml")

    print(
        f"Built site in {out}: {len(published)} chapter(s), "
        f"{sum(1 for c in published if c.mp3_path)} podcast episode(s), "
        f"{len(concepts)} social institution(s)."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build GitHub Pages book site.")
    parser.add_argument("--repo", type=Path, default=Path("."), help="Repository root directory.")
    parser.add_argument("--out", type=Path, default=Path("_site"), help="Output directory for static site.")
    args = parser.parse_args()
    build_site(args.repo.resolve(), args.out.resolve())


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build the static GitHub Pages book site for Serious History for Curious Kids.

Zero-dependency Python 3 builder (Option C: Museum Exhibition & Story-Atlas):
- index.html: Deep-lapis museum exhibition cover with real museum photo wall,
  published chapter spreads (featured SVG plate + museum photo + Big Mystery +
  direct PDF download + inline podcast player), accessible multi-volume Timeline tabs,
  Social Institutions ledger, and an AI Authorship & 8-Stage Harness disclosure.
- chapters/chXX.html: All compiled build/chXX-preview.html readers enhanced with
  book home navigation, top-toolbar PDF download, automatic podcast play widget,
  HTML transcript links, and previous/next chapter pagers.
- podcasts/chXX-p1-episode.mp3, podcasts/chXX-p2-episode.mp3 (or legacy chXX-episode.mp3),
  podcasts/<episode_id>-script.html, podcasts/feed.xml
- assets/site.css, assets/media/*, 404.html, and .nojekyll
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

HERO_MOSAIC_SPECS: list[tuple[str, str, str, int, int]] = [
    ("ch02-great-pyramid-giza.jpg", "Great Pyramid of Giza", "c. 2560 BCE", 1200, 736),
    ("ch01-barley-tablet.jpg", "Barley Ledger Tablet", "Met Museum", 960, 683),
    ("ch01-ziggurat-ur.jpg", "Ziggurat of Ur", "c. 2100 BCE", 960, 720),
    ("ch02-narmer-palette.jpg", "Narmer Palette", "c. 3100 BCE", 1200, 845),
]

CURATED_CHAPTER_MEDIA: dict[str, tuple[str, str]] = {
    "ch01": ("diagrams/ch01-mesopotamia-map.svg", "photos/ch01-ziggurat-ur.jpg"),
    "ch02": ("diagrams/ch02-giza-food-logistics.svg", "photos/ch02-great-pyramid-giza.jpg"),
    "ch03": ("diagrams/ch03-locator-map.svg", "photos/ch03-silver-debt-envelope.jpg"),
    "ch04": ("diagrams/ch04-stele-anatomy-and-scale.svg", "photos/ch04-hammurabi-shamash-relief.jpg"),
    "ch05": ("diagrams/ch05-city-grid-and-drainage.svg", "photos/ch05-great-bath-mohenjo-daro.jpg"),
    "ch06": ("diagrams/ch06-oracle-bone-anatomy.svg", "photos/ch06-houmuwu-ding.jpg"),
    "ch07": ("diagrams/ch07-chariot-and-kadesh-plate.svg", "photos/ch07-kadesh-peace-treaty.jpg"),
    "ch08": ("diagrams/ch08-knossos-cutaway.svg", "photos/ch08-mycenae-lion-gate.jpg"),
}

CURATED_BIG_MYSTERIES: dict[str, str] = {
    "ch01": (
        "How did 40,000 strangers build cities on dry river mud with almost no stone, "
        "no big forests, and no coins—and why did salt slowly push farming north?"
    ),
    "ch02": (
        "How did Egypt organize state bakeries, cattle ranches, Nile barges, soft copper "
        "chisels, and wet sand to build a 481-foot stone mountain?"
    ),
    "ch03": (
        "How did Assur's merchant families pool money-sacks, sealed clay credit, and "
        "sworn palace treaties to haul tin and wool 650 miles over snowy mountains without coins or an empire?"
    ),
    "ch04": (
        "How did Babylon replace clan blood feuds with courts, sealed deeds, liability rules, and "
        "royal clean-slate decrees—even though real judges never cited Hammurabi's stone pillar?"
    ),
    "ch05": (
        "How did Indus cities house 40,000 people with straight streets, covered drains, and identical "
        "stone weights across a thousand kilometers—without royal palaces, golden tombs, or a single readable law pillar?"
    ),
    "ch06": (
        "How did Shang kings hold a Yellow River realm together through cracked oracle bones, ancestor feasts, "
        "and noble lineages—while farmers still cut millet with stone and shell sickles?"
    ),
    "ch07": (
        "What happens when two rival chariot empires collide and neither side can wipe the other out—and how did "
        "clay letters, royal queens, and a silver tablet turn deadlock into history's earliest surviving peace treaty?"
    ),
    "ch08": (
        "How did rocky Aegean islands build sea-trading palaces and clay-tablet bureaucracies with no great river valley—and "
        "how did Homer's songs preserve real Bronze Age memories across four centuries without writing?"
    ),
}

PIPELINE_STAGES: list[tuple[str, str, str]] = [
    ("01", "Source Ingestion", "Scholarly books, peer-reviewed papers, and primary translations verified into chapter fact sheets and Chicago-style bibliographies—never numbers invented from memory."),
    ("02", "Blueprint & Section Loops", "A 4-section mystery-chain blueprint approved by a human editor, then drafted one section at a time with an independent reviewer checking every section before the next begins."),
    ("03", "Whole-Chapter Dev Editor", "An independent developmental book editor audits overall logic flow, cross-section transitions, concept pacing, and 9-year-old clarity across the full chapter."),
    ("04", "Adversarial Fact & Rigor Audit", "An independent read-only auditor verifies arithmetic, units, geography, scope humility, and phrase-keyed citations—locking the prose and Social Institutions ledger before visuals or audio begin."),
    ("05", "Vector Plate Fleet", "Parallel illustrator agents craft 4–6 custom SVG plates (including a real-coastline locator map) through render-and-inspect loops, cleared by an independent Visual & Factual Plate Auditor."),
    ("06", "Museum Photo Curation", "Open-licensed real-world and museum photographs (CC0, Public Domain, CC BY) visually inspected and logged with creator names, museum accession numbers, and license links."),
    ("07", "Typeset Book & Web Reader", "Compiled into print-ready US Letter PDFs, offline HTML readers, and web chapters with inline plates, museum photo strips, synced Social Institution callouts, and end-of-chapter Notes & Sources."),
    ("08", "Two-Part Podcast & Audio QA", "Each chapter splits into two ~14-minute Amy & Sam episodes—act-by-act drafting, fresh-eyes holistic & seam editors, human review, Gemini multi-speaker synthesis, and two-listener Audio QA."),
]


@dataclass
class OutlineChapter:
    number: int
    title: str
    subtitle: str
    synopsis: str
    part_label: str
    part_title: str
    part_era: str = ""


@dataclass
class OutlinePart:
    label: str
    title: str
    era: str
    chapters: list[OutlineChapter] = field(default_factory=list)


@dataclass
class MediaInfo:
    src_path: Path
    filename: str
    width: int
    height: int
    alt: str
    credit: str = ""


@dataclass
class PodcastEpisode:
    episode_id: str
    part_num: int | None
    title: str
    mp3_path: Path | None
    mp3_url: str | None
    duration: str | None
    script_path: Path | None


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
    episodes: list[PodcastEpisode]
    concepts: list[dict[str, str]]
    outline: OutlineChapter | None
    featured_plate: MediaInfo | None = None
    featured_photo: MediaInfo | None = None


def strip_tags(raw_html: str) -> str:
    text = re.sub(r"<[^>]+>", "", raw_html)
    return html.unescape(re.sub(r"\s+", " ", text).strip())


def parse_master_outline(path: Path) -> list[OutlinePart]:
    parts: list[OutlinePart] = []
    current_part: OutlinePart | None = None
    part_re = re.compile(r"^##\s+((?:Volume|Part)\s+[IVX]+):\s+(.+?)\s+\(([^)]+)\)\s*$")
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
                    part_era=current_part.era,
                )
            )
    return parts


def parse_concepts(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data.get("introduced_concepts", []))


def load_photo_credits(repo: Path) -> dict[str, dict[str, str]]:
    credits: dict[str, dict[str, str]] = {}
    credit_files: list[tuple[int, Path]] = []
    for p in repo.glob("photos/ch*-credits.json"):
        m = re.match(r"ch(\d{2,3})-credits\.json$", p.name)
        if m:
            credit_files.append((int(m.group(1)), p))
    for _, p in sorted(credit_files, key=lambda item: item[0]):
        data = json.loads(p.read_text(encoding="utf-8"))
        for entry in data.get("photos", []):
            fname = entry.get("filename")
            if fname:
                credits[fname] = entry
    return credits


def read_svg_info(svg_path: Path) -> MediaInfo:
    head = svg_path.read_text(encoding="utf-8")[:1200]
    vb = re.search(r'viewBox="[^"]*?\s+([\d.]+)\s+([\d.]+)"', head)
    w = int(float(vb.group(1))) if vb else 960
    h = int(float(vb.group(2))) if vb else 600
    aria = re.search(r'aria-label="([^"]+)"', head)
    alt = html.unescape(aria.group(1)) if aria else svg_path.stem.replace("-", " ").title()
    return MediaInfo(src_path=svg_path, filename=svg_path.name, width=w, height=h, alt=alt)


def read_jpg_dimensions(jpg_path: Path) -> tuple[int, int]:
    """Read JPEG width/height from SOF header using pure Python."""
    data = jpg_path.read_bytes()
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h = (data[i + 5] << 8) | data[i + 6]
            w = (data[i + 7] << 8) | data[i + 8]
            return w, h
        if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
            i += 2
        else:
            seg_len = (data[i + 2] << 8) | data[i + 3]
            i += 2 + seg_len
    return 1200, 800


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
            m = re.search(r"(ch\d{2,3}(?:-p\d+)?)-episode\.mp3", url)
            if m:
                durations[m.group(1)] = dur_el.text.strip()
    return durations


def read_script_title(script_path: Path | None, fallback: str) -> str:
    if script_path is None or not script_path.exists():
        return fallback
    for line in script_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("# "):
            return s[2:].strip()
    return fallback


def discover_chapter_episodes(
    repo: Path,
    ch_id: str,
    ch_num: int,
    ch_title: str,
    durations: dict[str, str],
) -> list[PodcastEpisode]:
    podcasts_dir = repo / "podcasts"
    part_ids: dict[int, str] = {}
    for pattern in (f"{ch_id}-p[0-9]*-episode.mp3", f"{ch_id}-p[0-9]*-script.md"):
        for p in sorted(podcasts_dir.glob(pattern)):
            m = re.match(rf"({re.escape(ch_id)}-p(\d+))-(?:episode\.mp3|script\.md)$", p.name)
            if m:
                part_ids[int(m.group(2))] = m.group(1)

    candidates: list[tuple[int | None, str]] = (
        [(pnum, part_ids[pnum]) for pnum in sorted(part_ids)]
        if part_ids
        else [(None, ch_id)]
    )

    episodes: list[PodcastEpisode] = []
    for part_num, ep_id in candidates:
        mp3_path = podcasts_dir / f"{ep_id}-episode.mp3"
        script_path = podcasts_dir / f"{ep_id}-script.md"
        mp3_exists = mp3_path.exists()
        script_exists = script_path.exists()
        if not mp3_exists and not script_exists:
            continue
        fallback = (
            f"Episode {ch_num}, Part {part_num}: {ch_title}"
            if part_num is not None
            else f"Episode {ch_num}: {ch_title}"
        )
        title = read_script_title(script_path if script_exists else None, fallback)
        episodes.append(
            PodcastEpisode(
                episode_id=ep_id,
                part_num=part_num,
                title=title,
                mp3_path=mp3_path if mp3_exists else None,
                mp3_url=f"{RAW_BASE}/podcasts/{ep_id}-episode.mp3" if mp3_exists else None,
                duration=durations.get(ep_id),
                script_path=script_path if script_exists else None,
            )
        )
    return episodes


def count_pdf_pages(pdf_path: Path) -> int | None:
    if not pdf_path.exists():
        return None
    data = pdf_path.read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page\b(?!s)", data))
    return pages if pages > 0 else None


def resolve_chapter_media(
    repo: Path,
    ch_id: str,
    photo_credits: dict[str, dict[str, str]],
) -> tuple[MediaInfo | None, MediaInfo | None]:
    plate_info: MediaInfo | None = None
    photo_info: MediaInfo | None = None

    curated = CURATED_CHAPTER_MEDIA.get(ch_id)
    plate_candidate = repo / curated[0] if curated else None
    if plate_candidate is None or not plate_candidate.exists():
        svgs = sorted(repo.glob(f"diagrams/{ch_id}-*.svg"))
        plate_candidate = svgs[0] if svgs else None
    if plate_candidate is not None and plate_candidate.exists():
        plate_info = read_svg_info(plate_candidate)

    photo_candidate = repo / curated[1] if curated else None
    if photo_candidate is None or not photo_candidate.exists():
        jpgs = sorted(repo.glob(f"photos/{ch_id}-*.jpg"))
        photo_candidate = jpgs[0] if jpgs else None
    if photo_candidate is not None and photo_candidate.exists():
        w, h = read_jpg_dimensions(photo_candidate)
        meta = photo_credits.get(photo_candidate.name, {})
        alt = meta.get("title") or photo_candidate.stem.replace("-", " ").title()
        credit = meta.get("credit", "")
        photo_info = MediaInfo(
            src_path=photo_candidate,
            filename=photo_candidate.name,
            width=w,
            height=h,
            alt=alt,
            credit=credit,
        )

    return plate_info, photo_info


def discover_published_chapters(
    repo: Path,
    outline_by_num: dict[int, OutlineChapter],
    concepts_by_ch: dict[str, list[dict[str, str]]],
    durations: dict[str, str],
    photo_credits: dict[str, dict[str, str]],
) -> list[PublishedChapter]:
    published: list[PublishedChapter] = []
    preview_candidates: list[tuple[int, Path]] = []
    for preview_path in repo.glob("build/ch*-preview.html"):
        m = re.match(r"ch(\d{2,3})-preview\.html$", preview_path.name)
        if m:
            preview_candidates.append((int(m.group(1)), preview_path))
    for num, preview_path in sorted(preview_candidates, key=lambda item: item[0]):
        ch_id = f"ch{num:02d}"
        raw_html = preview_path.read_text(encoding="utf-8")

        header_match = re.search(r"<header>(.*?)</header>", raw_html, re.DOTALL)
        header_html = header_match.group(1) if header_match else ""

        kicker_m = re.search(r'<div class="part-kicker">(.*?)</div>', header_html, re.DOTALL)
        h1_m = re.search(r"<h1>(.*?)</h1>", header_html, re.DOTALL)
        meta_m = re.search(r'<div class="meta">(.*?)</div>', header_html, re.DOTALL)

        outline = outline_by_num.get(num)
        raw_title = strip_tags(h1_m.group(1)) if h1_m else (outline.title if outline else f"Chapter {num}")
        clean_title = re.sub(rf"^Chapter\s+{num}:\s*", "", raw_title)

        pdf_path = repo / "build" / f"{ch_id}-full.pdf"
        pdf_pages = count_pdf_pages(pdf_path)
        pdf_url = f"{RAW_BASE}/build/{ch_id}-full.pdf" if pdf_path.exists() else None

        episodes = discover_chapter_episodes(repo, ch_id, num, clean_title, durations)
        featured_plate, featured_photo = resolve_chapter_media(repo, ch_id, photo_credits)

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
                episodes=episodes,
                concepts=concepts_by_ch.get(ch_id, []),
                outline=outline,
                featured_plate=featured_plate,
                featured_photo=featured_photo,
            )
        )
    return published


def render_inline_md(text: str, *, stage_cues: bool = False) -> str:
    escaped = html.escape(text)
    links: list[str] = []

    def stash_link(m: re.Match[str]) -> str:
        idx = len(links)
        links.append(
            f'<a href="{m.group(2)}" target="_blank" rel="noopener">{m.group(1)}</a>'
        )
        return f"\x00LINK{idx}\x00"

    escaped = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", stash_link, escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    if stage_cues:
        escaped = re.sub(
            r"\[([a-zA-Z][^\]\n]{1,40})\]",
            r'<span class="stage-cue">[\1]</span>',
            escaped,
        )
    for idx, anchor in enumerate(links):
        escaped = escaped.replace(f"\x00LINK{idx}\x00", anchor)
    return escaped


def render_audio_player(src: str, episode_title: str) -> str:
    safe_src = html.escape(src, quote=True)
    safe_title = html.escape(episode_title, quote=True)
    return (
        f'<div class="audio-controls" data-audio-player>'
        f'<audio controls preload="metadata" src="{safe_src}" '
        f'aria-label="Companion podcast {safe_title}" data-episode-title="{safe_title}"></audio>'
        f'<div class="skip-group">'
        f'<button type="button" class="audio-skip-btn" data-skip="-15" aria-label="Back 15s, {safe_title}">'
        f'<svg aria-hidden="true" focusable="false" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>'
        f'</svg>'
        f'<span>Back 15s</span>'
        f'</button>'
        f'<button type="button" class="audio-skip-btn" data-skip="15" aria-label="Forward 15s, {safe_title}">'
        f'<span>Forward 15s</span>'
        f'<svg aria-hidden="true" focusable="false" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>'
        f'</svg>'
        f'</button>'
        f'</div>'
        f'</div>'
    )


def render_script_html(ch: PublishedChapter, ep: PodcastEpisode) -> str:
    assert ep.script_path is not None
    lines = ep.script_path.read_text(encoding="utf-8").splitlines()
    title = ep.title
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
        if line.startswith("<!--") and line.endswith("-->"):
            continue
        if line.startswith("# "):
            close_list()
            title = line[2:].strip()
            continue
        if line.startswith("## "):
            close_list()
            body_parts.append(f"<h2>{render_inline_md(line[3:].strip(), stage_cues=True)}</h2>")
            continue
        if line.startswith("### "):
            close_list()
            body_parts.append(f"<h3>{render_inline_md(line[4:].strip(), stage_cues=True)}</h3>")
            continue
        if line == "---":
            close_list()
            body_parts.append("<hr>")
            continue
        if line.startswith("- "):
            if not in_list:
                body_parts.append("<ul>")
                in_list = True
            body_parts.append(f"<li>{render_inline_md(line[2:].strip(), stage_cues=True)}</li>")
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
                f'{render_inline_md(utterance, stage_cues=True)}'
                f"</p>"
            )
        else:
            body_parts.append(f"<p>{render_inline_md(line, stage_cues=True)}</p>")

    close_list()

    audio_block = ""
    if ep.mp3_path is not None:
        dur_label = f" ({html.escape(ep.duration)})" if ep.duration else ""
        ep_label = (
            f"Episode {ch.number}, Part {ep.part_num}"
            if ep.part_num is not None
            else f"Episode {ch.number}"
        )
        dl_link = (
            f'<a class="btn-stone" href="{ep.episode_id}-episode.mp3" download="{ep.episode_id}-episode.mp3">'
            f"Download {ep_label} MP3{dur_label}</a>"
        )
        audio_block = f"""
      <div class="transcript-audio">
        {render_audio_player(f"{ep.episode_id}-episode.mp3", title)}
        {dl_link}
      </div>"""

    audio_script = (
        '\n  <script src="../assets/audio-controls.js" defer></script>'
        if ep.mp3_path is not None
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} Transcript | Serious History for Curious Kids</title>
  <link rel="stylesheet" href="../assets/site.css">
</head>
<body>
  <a href="#main-content" class="skip-link visually-hidden">Skip to main content</a>
  <header class="site-topbar">
    <div class="wrap topbar-inner">
      <a class="brand-mark" href="../index.html">Serious History for Curious Kids</a>
      <nav aria-label="Primary">
        <ul class="nav-list">
          <li><a href="../index.html">All Chapters</a></li>
          <li><a href="../chapters/{ch.ch_id}.html">Read Chapter {ch.number}</a></li>
          <li><a href="feed.xml">Podcast RSS</a></li>
        </ul>
      </nav>
    </div>
  </header>
  <main class="wrap page-shell">
    <article class="transcript-sheet">
      <header class="transcript-header">
        <p class="exhibit-meta">Companion Podcast Transcript &middot; Amy &amp; Sam</p>
        <h1 id="main-content" tabindex="-1">{html.escape(title)}</h1>
        <p class="transcript-lead">Verbatim dialogue and vocal cues for Chapter {ch.number}. Read along while listening or jump back to the illustrated chapter.</p>{audio_block}
      </header>
      <div class="transcript-body">
        {"".join(body_parts)}
      </div>
      <nav class="transcript-footer-nav" aria-label="Transcript navigation">
        <a class="btn-lapis" href="../chapters/{ch.ch_id}.html">&larr; Back to Chapter {ch.number}</a>
        <a class="btn-stone" href="../index.html">Table of Contents</a>
      </nav>
    </article>
  </main>
  <footer class="site-footer">
    <div class="wrap footer-inner">
      <p>Companion audio transcript for <em>Serious History for Curious Kids</em>. Theme music: J. S. Bach, BWV 1006a (Emilio Antonucci, CC BY-NC-SA 3.0).</p>
      <p><a href="{REPO_URL}" target="_blank" rel="noopener">View repository on GitHub</a></p>
    </div>
  </footer>{audio_script}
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
    .podcast-bar .audio-skip-btn:focus-visible,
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
    .podcast-bar > span {
      flex: 1 1 100%;
    }
    .podcast-bar strong {
      color: var(--primary, #8F531D);
      font-weight: 700;
    }
    .podcast-bar .audio-controls {
      flex: 1 1 22rem;
      min-inline-size: 0;
      max-inline-size: 100%;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px 10px;
    }
    .podcast-bar .audio-controls audio {
      height: 34px;
      flex: 1 1 220px;
      min-width: min(100%, 180px);
      max-width: 100%;
    }
    .podcast-bar .skip-group {
      display: inline-flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      flex-shrink: 0;
    }
    .podcast-bar .audio-skip-btn {
      appearance: none;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      min-block-size: 34px;
      min-inline-size: 34px;
      padding: 4px 10px;
      background: var(--card, #FFFFFF);
      color: var(--primary, #8F531D);
      border: 1px solid var(--primary, #8F531D);
      border-radius: 999px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-size: 12.5px;
      font-weight: 600;
      line-height: 1.2;
      white-space: nowrap;
      cursor: pointer;
      font-variant-numeric: tabular-nums;
    }
    .podcast-bar .audio-skip-btn svg {
      flex: none;
      pointer-events: none;
    }
    .podcast-bar .audio-skip-btn:hover {
      background: var(--background, #FAF7F1);
    }
    .podcast-bar .audio-skip-btn:active {
      background: var(--border, #E2D9C9);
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
    @media (pointer: coarse) {
      .podcast-bar .audio-skip-btn {
        min-block-size: 44px;
      }
    }
    @media (forced-colors: active) {
      .toolbar-pdf-btn,
      .podcast-bar .audio-skip-btn,
      .chapter-pager a {
        border: 1px solid CanvasText;
      }
      .site-home-link:focus-visible,
      .toolbar-pdf-btn:focus-visible,
      .podcast-bar .audio-skip-btn:focus-visible,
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
    brand_target = "<strong>Serious History for Curious Kids</strong>"
    brand_link = '<a class="site-home-link" href="../index.html">&larr; Serious History for Curious Kids</a>'
    if brand_target in raw:
        raw = raw.replace(brand_target, brand_link, 1)
    else:
        crumb = (
            '<body>\n'
            '  <nav class="site-crumb site-nav-only" aria-label="Book navigation">'
            '<a class="site-home-link" href="../index.html">&larr; All Chapters &mdash; Serious History for Curious Kids</a>'
            "</nav>"
        )
        raw = raw.replace("<body>", crumb, 1)

    # 2a. Keep chapter volume kicker in sync with syllabus/master-outline.md
    if ch.outline is not None:
        kicker_text = (
            f"{html.escape(ch.outline.part_label)} &middot; "
            f"{html.escape(ch.outline.part_title)} ({html.escape(ch.outline.part_era)})"
        )
        raw, _ = re.subn(
            r'<div class="part-kicker">.*?</div>',
            f'<div class="part-kicker">{kicker_text}</div>',
            raw,
            count=1,
            flags=re.DOTALL,
        )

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

    # 3. Ensure every chapter with companion podcast episode(s) has top-of-chapter
    #    play widgets, rendered .html transcript links, and direct MP3 downloads
    if ch.episodes:
        bar_blocks: list[str] = []
        for ep in ch.episodes:
            if ep.mp3_path is None:
                continue
            dur = f", {html.escape(ep.duration)}" if ep.duration else ""
            script_a = (
                f'<a href="../podcasts/{ep.episode_id}-script.html">Read Script</a>'
                if ep.script_path is not None
                else ""
            )
            mp3_dl_link = (
                f'<a href="../podcasts/{ep.episode_id}-episode.mp3" download="{ep.episode_id}-episode.mp3">Download MP3</a>'
            )
            bar_blocks.append(
                f'      <div class="podcast-bar screen-only site-nav-only">\n'
                f'        <span><strong>Companion Podcast</strong> &middot; {html.escape(ep.title)} (Amy &amp; Sam{dur})</span>\n'
                f'        {render_audio_player(f"../podcasts/{ep.episode_id}-episode.mp3", ep.title)}\n'
                f'        {script_a}\n'
                f'        {mp3_dl_link}\n'
                f'      </div>'
            )
        if bar_blocks:
            joined_bars = "\n".join(bar_blocks) + "\n    </header>"
            if 'class="podcast-bar' in raw:
                raw = re.sub(
                    r'\s*<div class="podcast-bar[^>]*>.*?</div>(?:\s*<div class="podcast-bar[^>]*>.*?</div>)*\s*</header>',
                    "\n" + joined_bars,
                    raw,
                    count=1,
                    flags=re.DOTALL,
                )
            elif "</header>" in raw:
                raw = raw.replace("</header>", joined_bars, 1)
            if "</body>" in raw:
                head_part, tail_part = raw.rsplit("</body>", 1)
                raw = f'{head_part}  <script src="../assets/audio-controls.js" defer></script>\n</body>{tail_part}'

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


def build_audio_controls_js() -> str:
    return """(() => {
  const pendingSkips = new WeakMap();
  const audios = Array.from(document.querySelectorAll('audio'));
  let activeAudio = null;

  function clampTime(audio, target) {
    const maxTime = Number.isFinite(audio.duration) ? audio.duration : Infinity;
    return Math.max(0, Math.min(maxTime, target));
  }

  function seekAudio(audio, delta) {
    if (!Number.isFinite(delta) || delta === 0) return;
    if (audio.readyState >= 1) {
      audio.currentTime = clampTime(audio, (audio.currentTime || 0) + delta);
      return;
    }
    if (!pendingSkips.has(audio)) {
      audio.addEventListener(
        'loadedmetadata',
        () => {
          const totalDelta = pendingSkips.get(audio) || 0;
          pendingSkips.delete(audio);
          audio.currentTime = clampTime(audio, (audio.currentTime || 0) + totalDelta);
        },
        { once: true }
      );
      audio.addEventListener(
        'error',
        () => {
          pendingSkips.delete(audio);
        },
        { once: true }
      );
      audio.load();
    }
    pendingSkips.set(audio, (pendingSkips.get(audio) || 0) + delta);
  }

  function setMediaHandler(action, handler) {
    if (!('mediaSession' in navigator)) return;
    try {
      navigator.mediaSession.setActionHandler(action, handler);
    } catch (_) {
      // Action unsupported in this browser
    }
  }

  function updateMediaSession(audio) {
    if (!('mediaSession' in navigator)) return;
    const title = audio.dataset.episodeTitle || audio.getAttribute('aria-label') || document.title;
    if (typeof MediaMetadata === 'function') {
      navigator.mediaSession.metadata = new MediaMetadata({
        title,
        artist: 'Amy & Sam',
        album: 'Serious History for Curious Kids',
      });
    }
    setMediaHandler('seekbackward', (details) => {
      const offset = details && typeof details.seekOffset === 'number' ? details.seekOffset : 15;
      if (activeAudio) seekAudio(activeAudio, -offset);
    });
    setMediaHandler('seekforward', (details) => {
      const offset = details && typeof details.seekOffset === 'number' ? details.seekOffset : 15;
      if (activeAudio) seekAudio(activeAudio, offset);
    });
    setMediaHandler('seekto', (details) => {
      if (!activeAudio || !details || typeof details.seekTime !== 'number') return;
      activeAudio.currentTime = clampTime(activeAudio, details.seekTime);
    });
  }

  audios.forEach((audio) => {
    audio.addEventListener('play', () => {
      activeAudio = audio;
      audios.forEach((other) => {
        if (other !== audio && !other.paused) {
          other.pause();
        }
      });
      updateMediaSession(audio);
    });
  });

  document.addEventListener('click', (event) => {
    const button = event.target instanceof Element ? event.target.closest('button[data-skip]') : null;
    if (!button) return;
    const wrapper = button.closest('[data-audio-player]');
    const audio = wrapper ? wrapper.querySelector('audio') : null;
    if (!audio) return;
    const delta = Number(button.dataset.skip);
    seekAudio(audio, delta);
  });
})();
"""


def build_site_css() -> str:
    return """@layer reset, base, components, utilities;

@layer reset {
  html, body, header, nav, main, article, section, aside, footer,
  figure, figcaption, div, ul, ol, dl, dt, dd, h1, h2, h3, p, a, button, img, audio {
    box-sizing: border-box;
  }

  body, h1, h2, h3, p, ul, ol, dl, dd, figure {
    margin: 0;
  }
}

:root {
  color-scheme: light;
  --limestone: #FAF7F0;
  --paper: #FFFFFF;
  --sand: #EFE8D9;
  --lapis: #16263B;
  --lapis-deep: #0F1B2A;
  --lapis-bright: #1F4B85;
  --ochre: #C47A2C;
  --ochre-hover: #DC9242;
  --ochre-light: #F0B46C;
  --ochre-dark: #8E5116;
  --ink: #1E1A16;
  --ink-muted: #5C5349;
  --border: #D9CEBC;
  --badge-bg: #E8F0F8;
  --badge-ink: #16263B;
  --badge-warm-bg: #F3E6D6;
  --badge-warm-ink: #6D3B0E;
  --font-serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
  --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
}

@layer base {
  html {
    background: var(--limestone);
    color: var(--ink);
    font-family: var(--font-sans);
    line-height: 1.58;
    scroll-behavior: smooth;
  }

  @media (prefers-reduced-motion: reduce) {
    html {
      scroll-behavior: auto;
    }
  }

  body {
    min-block-size: 100dvh;
    background: var(--limestone);
    color: var(--ink);
    text-align: start;
    overflow-wrap: break-word;
  }

  h1, h2, h3 {
    font-family: var(--font-serif);
    line-height: 1.15;
    text-wrap: balance;
  }

  h1 {
    font-size: clamp(2.05rem, 1.35rem + 2.6vw, 3.25rem);
  }

  h2 {
    font-size: clamp(1.4rem, 1.15rem + 0.9vw, 1.85rem);
    color: var(--lapis);
  }

  h3 {
    font-size: clamp(1.2rem, 1.05rem + 0.55vw, 1.55rem);
    color: var(--lapis);
  }

  p {
    text-wrap: pretty;
    max-inline-size: 65ch;
  }

  a {
    color: var(--lapis-bright);
    text-underline-offset: 0.18em;
  }

  a:hover {
    color: var(--ochre-dark);
  }

  :where(a:any-link, button):focus-visible {
    outline: 3px solid var(--lapis-bright);
    outline-offset: 3px;
    border-radius: 3px;
  }
}

@layer components {
  .wrap {
    max-inline-size: 74rem;
    margin-inline: auto;
    padding-inline: clamp(1rem, 2.5vw, 2.5rem);
  }

  .skip-link:focus-visible {
    position: fixed;
    inset-block-start: 0.75rem;
    inset-inline-start: 0.75rem;
    z-index: 100;
    background: var(--ochre);
    color: #161411;
    padding-block: 0.6rem;
    padding-inline: 1rem;
    border-radius: 4px;
    font-weight: 700;
    text-decoration: none;
    outline: 3px solid #FFFFFF;
  }

  /* Exhibition Hero & Top Navigation */
  .exhibition-hero,
  .site-topbar {
    background: var(--lapis);
    color: #F8F4EC;
    border-block-end: 4px solid var(--ochre);
  }

  .exhibition-hero :where(a:any-link, button):focus-visible,
  .site-topbar :where(a:any-link, button):focus-visible {
    outline: 3px solid var(--ochre-light);
    outline-offset: 3px;
  }

  .hero-top-nav {
    border-block-end: 1px solid rgba(255, 255, 255, 0.14);
  }

  .topbar-inner {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.65rem 1.25rem;
    padding-block: 0.7rem;
  }

  .brand-mark {
    font-family: var(--font-serif);
    font-size: 1.05rem;
    font-weight: 700;
    color: #FFFFFF;
    text-decoration: none;
  }

  .brand-mark:hover {
    color: var(--ochre-light);
  }

  .nav-list {
    list-style: none;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.2rem 0.9rem;
  }

  .nav-list a {
    display: inline-flex;
    align-items: center;
    min-block-size: 2.25rem;
    padding-block: 0.25rem;
    padding-inline: 0.35rem;
    font-size: 0.88rem;
    font-weight: 500;
    color: #D7E0EC;
    text-decoration: none;
  }

  .nav-list a:hover {
    color: var(--ochre-light);
    text-decoration: underline;
  }

  .hero-split {
    display: grid;
    grid-template-columns: minmax(0, 1.05fr) minmax(0, 1.05fr);
    gap: 2.25rem;
    padding-block: clamp(1.75rem, 1.2rem + 2vw, 2.75rem);
    align-items: center;
  }

  .eyebrow {
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: var(--ochre-light);
    margin-block-end: 0.75rem;
  }

  .exhibition-hero h1 {
    color: #FFFFFF;
    margin-block-end: 1rem;
  }

  .hero-hook {
    font-family: var(--font-serif);
    font-size: clamp(1.05rem, 0.98rem + 0.35vw, 1.2rem);
    line-height: 1.56;
    color: #E8E2D7;
    max-inline-size: 46ch;
    margin-block-end: 1.35rem;
  }

  .hero-cta-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
    margin-block-end: 1.15rem;
  }

  .btn-ochre,
  .btn-ghost,
  .btn-lapis,
  .btn-stone {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-block-size: 2.6rem;
    padding-block: 0.6rem;
    padding-inline: 1.2rem;
    border-radius: 4px;
    font-size: 0.9rem;
    font-weight: 600;
    text-decoration: none;
    line-height: 1.3;
  }

  .btn-ochre {
    background: var(--ochre);
    color: #161411;
    font-weight: 700;
    border: 1px solid transparent;
  }

  .btn-ochre:hover {
    background: var(--ochre-hover);
    color: #161411;
  }

  .btn-ghost {
    border: 1px solid rgba(255, 255, 255, 0.38);
    color: #F8F4EC;
    background: transparent;
  }

  .btn-ghost:hover {
    border-color: var(--ochre-light);
    color: var(--ochre-light);
  }

  .btn-lapis {
    background: var(--lapis);
    color: #FFFFFF;
    border: 1px solid transparent;
  }

  .btn-lapis:hover {
    background: var(--lapis-bright);
    color: #FFFFFF;
  }

  .btn-stone {
    background: var(--limestone);
    border: 1px solid var(--border);
    color: var(--ink);
  }

  .btn-stone:hover {
    border-color: var(--lapis);
    color: var(--lapis);
  }

  .hero-ai-note {
    font-size: 0.84rem;
    color: #C7D3E2;
    max-inline-size: 54ch;
  }

  .hero-ai-note a {
    color: var(--ochre-light);
    font-weight: 600;
  }

  /* 2x2 Museum Gallery Wall Mosaic */
  .museum-wall {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.75rem;
  }

  .wall-item {
    background: var(--lapis-deep);
    border: 1px solid rgba(240, 180, 108, 0.32);
    padding: 0.4rem;
    border-radius: 3px;
  }

  .wall-item img {
    display: block;
    inline-size: 100%;
    block-size: auto;
    aspect-ratio: 4 / 3;
    object-fit: cover;
  }

  .wall-item figcaption {
    padding-block-start: 0.38rem;
    font-size: 0.74rem;
    color: #D5DEE9;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 0.25rem 0.5rem;
  }

  /* Main Page Shell */
  .page-shell {
    padding-block: 2.5rem 3.5rem;
    display: flex;
    flex-direction: column;
    gap: 3rem;
  }

  .section-intro {
    color: var(--ink-muted);
    font-size: 0.96rem;
    margin-block: 0.35rem 1.4rem;
  }

  /* Exhibition Chapter Spreads */
  .exhibit-stack {
    display: flex;
    flex-direction: column;
    gap: 1.75rem;
  }

  .exhibit-card {
    background: var(--paper);
    border: 1px solid var(--border);
    border-radius: 4px;
    overflow: hidden;
    min-inline-size: 0;
  }

  .exhibit-visuals {
    display: grid;
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
    background: var(--sand);
    border-block-end: 1px solid var(--border);
  }

  .exhibit-plate {
    padding: 0.75rem;
    background: #FCF9F2;
    border-inline-end: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .exhibit-plate img {
    display: block;
    inline-size: 100%;
    max-block-size: 16.5rem;
    block-size: auto;
    object-fit: contain;
  }

  .exhibit-photo img {
    display: block;
    inline-size: 100%;
    block-size: 100%;
    min-block-size: 15rem;
    max-block-size: 18rem;
    object-fit: cover;
  }

  .exhibit-photo.is-portrait {
    background: #EFE9DD;
    padding: 0.55rem;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .exhibit-photo.is-portrait img {
    inline-size: auto;
    block-size: auto;
    min-block-size: 0;
    max-inline-size: 100%;
    max-block-size: 17.5rem;
    object-fit: contain;
    border-radius: 3px;
  }

  .exhibit-body {
    padding-block: 1.45rem;
    padding-inline: clamp(1.1rem, 0.85rem + 1.4vw, 1.85rem);
    display: flex;
    flex-direction: column;
    gap: 0.8rem;
  }

  .exhibit-meta {
    font-size: 0.76rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--ochre-dark);
  }

  .mystery-q {
    font-family: var(--font-serif);
    font-size: 1.08rem;
    line-height: 1.56;
    color: var(--ink);
  }

  .concept-tags {
    list-style: none;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
  }

  .concept-tags li {
    background: var(--badge-warm-bg);
    color: var(--badge-warm-ink);
    font-size: 0.78rem;
    font-weight: 600;
    padding-block: 0.2rem;
    padding-inline: 0.6rem;
    border-radius: 3px;
  }

  .exhibit-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 0.7rem;
    margin-block-start: 0.15rem;
  }

  .listen-strip {
    background: var(--limestone);
    border: 1px solid var(--border);
    border-inline-start: 4px solid var(--ochre);
    border-radius: 3px;
    padding-block: 0.8rem;
    padding-inline: clamp(0.75rem, 0.6rem + 0.8vw, 1.05rem);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.65rem 1.1rem;
    min-inline-size: 0;
  }

  .listen-strip strong {
    color: var(--lapis);
    font-size: 0.86rem;
    flex: 1 1 100%;
  }

  .audio-controls {
    flex: 1 1 22rem;
    min-inline-size: 0;
    max-inline-size: 100%;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem 0.65rem;
  }

  .audio-controls audio {
    flex: 1 1 15rem;
    min-inline-size: min(100%, 14rem);
    max-inline-size: 100%;
  }

  .skip-group {
    display: inline-flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.45rem;
    flex-shrink: 0;
  }

  .audio-skip-btn {
    appearance: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.32rem;
    min-block-size: 2.25rem;
    min-inline-size: 2.25rem;
    padding-block: 0.35rem;
    padding-inline: 0.7rem;
    background: var(--paper);
    color: var(--lapis);
    border: 1px solid #8A7D6B;
    border-radius: 999px;
    font-family: var(--font-sans);
    font-size: 0.8rem;
    font-weight: 600;
    line-height: 1.2;
    white-space: nowrap;
    cursor: pointer;
    font-variant-numeric: tabular-nums;
  }

  .audio-skip-btn svg {
    flex: none;
    pointer-events: none;
  }

  .audio-skip-btn:hover {
    background: var(--sand);
    border-color: var(--lapis);
    color: var(--lapis-deep);
  }

  .audio-skip-btn:active {
    background: var(--badge-warm-bg);
    border-color: var(--ochre-dark);
  }

  .listen-links {
    font-size: 0.84rem;
    font-weight: 600;
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem 1rem;
  }

  /* Accessible Volume Timeline Tabs (horizontal strip on mobile, 3x3 grid on tablet/desktop) */
  .timeline-bar {
    display: flex;
    overflow-x: auto;
    scroll-snap-type: inline proximity;
    gap: 0.5rem;
    padding-block: 0.25rem 0.6rem;
  }

  .era-tab {
    appearance: none;
    position: relative;
    display: flex;
    flex-direction: column;
    justify-content: flex-start;
    flex: 1 0 13.5rem;
    scroll-snap-align: start;
    text-align: start;
    background: var(--paper);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding-block: 0.75rem 0.85rem;
    padding-inline: 0.8rem;
    cursor: pointer;
    color: var(--ink);
    min-block-size: 4.5rem;
  }

  @media (min-width: 48rem) {
    .timeline-bar {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      overflow-x: visible;
      gap: 0.6rem;
    }

    .era-tab {
      min-block-size: 4.5rem;
    }
  }

  .era-tab:hover {
    border-color: var(--lapis);
  }

  .era-date {
    display: block;
    font-size: 0.72rem;
    font-weight: 700;
    color: var(--ochre-dark);
    margin-block-end: 0.2rem;
  }

  .era-label {
    font-family: var(--font-serif);
    font-size: 0.86rem;
    font-weight: 700;
    line-height: 1.25;
    display: block;
  }

  .era-tab[aria-selected="true"] {
    background: var(--lapis);
    border-color: var(--lapis);
    color: #FFFFFF;
  }

  .era-tab[aria-selected="true"] .era-date {
    color: var(--ochre-light);
  }

  .era-tab[aria-selected="true"]::after {
    content: "";
    position: absolute;
    inset: 0 0 auto;
    border-block-start: 4px solid var(--ochre);
  }

  .era-panels {
    margin-block-start: 0.45rem;
  }

  /* Keep border/padding on inner wrapper, never on [role="tabpanel"] itself (hidden=until-found rule) */
  .era-panel-inner {
    background: var(--paper);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding-block: 1.15rem;
    padding-inline: clamp(1rem, 0.85rem + 1vw, 1.5rem);
  }

  .era-list {
    list-style: none;
    padding: 0;
  }

  .era-list li {
    padding-block: 0.7rem;
  }

  .era-list li:not(:last-child) {
    border-block-end: 1px solid var(--sand);
  }

  .era-row-head {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.35rem 0.75rem;
  }

  .era-list a,
  .era-ch-title {
    font-family: var(--font-serif);
    font-size: 1.02rem;
    font-weight: 700;
  }

  .era-badge {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 700;
    padding-block: 0.12rem;
    padding-inline: 0.5rem;
    border-radius: 3px;
    background: var(--badge-bg);
    color: var(--badge-ink);
  }

  .era-soon {
    background: var(--sand);
    color: var(--ink-muted);
  }

  .era-list p {
    font-size: 0.88rem;
    color: var(--ink-muted);
    margin-block-start: 0.2rem;
  }

  /* Social Institutions Ledger */
  .concept-list {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 17.5rem), 1fr));
    gap: 0.9rem;
  }

  .concept-item {
    background: var(--paper);
    border: 1px solid var(--border);
    border-inline-start: 4px solid var(--lapis);
    border-radius: 0 4px 4px 0;
    padding-block: 0.95rem;
    padding-inline: 1.1rem;
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
  }

  .concept-item dt {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.4rem;
    font-family: var(--font-serif);
    font-size: 1.05rem;
    font-weight: 700;
    text-transform: capitalize;
    color: var(--lapis);
  }

  .concept-item dt a {
    font-family: var(--font-sans);
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: none;
  }

  .concept-item dd {
    font-size: 0.9rem;
    line-height: 1.5;
    color: var(--ink-muted);
  }

  /* Parents & Readers AI Authorship Placard */
  .placard {
    background: var(--paper);
    border: 1px solid var(--border);
    border-block-start: 4px solid var(--lapis);
    border-radius: 4px;
    padding-block: clamp(1.35rem, 1rem + 1.4vw, 2rem);
    padding-inline: clamp(1.15rem, 0.9rem + 1.6vw, 2.15rem);
    display: flex;
    flex-direction: column;
    gap: 1.45rem;
  }

  .placard-intro {
    max-inline-size: 72ch;
  }

  .placard h2 {
    margin-block: 0.35rem 0.75rem;
  }

  .placard p {
    font-size: 0.95rem;
    margin-block-end: 0.75rem;
  }

  .placard-links {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem 1.15rem;
    font-size: 0.86rem;
    font-weight: 600;
    margin-block-start: 0.45rem;
  }

  .workflow-figure {
    background: var(--limestone);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: clamp(0.65rem, 0.5rem + 0.6vw, 1rem);
  }

  .workflow-figure img {
    display: block;
    inline-size: 100%;
    block-size: auto;
    border-radius: 4px;
  }

  .workflow-figure figcaption {
    margin-block-start: 0.65rem;
    font-size: 0.82rem;
    line-height: 1.5;
    color: var(--ink-muted);
  }

  .placard-list {
    list-style: none;
    padding-inline-start: 0;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 22rem), 1fr));
    gap: 0.8rem 1.15rem;
    font-size: 0.86rem;
    color: var(--ink-muted);
  }

  .stage-item {
    display: flex;
    align-items: flex-start;
    gap: 0.7rem;
    background: var(--limestone);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding-block: 0.75rem;
    padding-inline: 0.9rem;
    line-height: 1.5;
  }

  .stage-num {
    flex-shrink: 0;
    display: inline-grid;
    place-items: center;
    min-inline-size: 1.75rem;
    block-size: 1.5rem;
    border-radius: 3px;
    background: var(--lapis);
    color: #FFFFFF;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    margin-block-start: 0.1rem;
  }

  .placard-list strong {
    color: var(--ink);
  }

  /* Transcript Pages */
  .transcript-sheet {
    background: var(--paper);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding-block: clamp(1.5rem, 1.1rem + 1.8vw, 2.5rem);
    padding-inline: clamp(1.15rem, 0.85rem + 2.2vw, 2.75rem);
  }

  .transcript-header {
    border-block-end: 2px solid var(--border);
    padding-block-end: 1.25rem;
    margin-block-end: 1.75rem;
    display: flex;
    flex-direction: column;
    gap: 0.7rem;
  }

  .transcript-header h1 {
    color: var(--lapis);
  }

  .transcript-lead {
    font-family: var(--font-serif);
    font-size: 1.08rem;
    color: var(--ink-muted);
  }

  .transcript-audio {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.75rem 1rem;
    margin-block-start: 0.25rem;
  }

  .transcript-audio .audio-controls {
    max-inline-size: 46rem;
  }

  .transcript-audio audio {
    flex: 1 1 16rem;
    min-inline-size: min(100%, 14rem);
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
    margin-block-start: 1.35rem;
    padding-block-end: 0.35rem;
    border-block-end: 1px solid var(--border);
  }

  .speaker {
    font-family: var(--font-sans);
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    padding-block: 0.12rem;
    padding-inline: 0.45rem;
    border-radius: 3px;
    margin-inline-end: 0.35rem;
  }

  .speaker-amy {
    background: var(--badge-bg);
    color: var(--badge-ink);
  }

  .speaker-sam {
    background: var(--badge-warm-bg);
    color: var(--badge-warm-ink);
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

  /* Footer */
  .site-footer {
    border-block-start: 1px solid var(--border);
    background: var(--sand);
    padding-block: 1.75rem;
  }

  .footer-inner {
    display: flex;
    flex-direction: column;
    gap: 0.55rem;
    font-size: 0.84rem;
    color: var(--ink-muted);
  }

  .footer-credits {
    font-size: 0.78rem;
    line-height: 1.5;
  }

  @media (max-width: 900px) {
    .hero-split,
    .exhibit-visuals,
    .placard {
      grid-template-columns: 1fr;
    }

    .exhibit-plate {
      border-inline-end: none;
      border-block-end: 1px solid var(--border);
    }
  }

  @media (pointer: coarse) {
    .nav-list a,
    .btn-ochre,
    .btn-ghost,
    .btn-lapis,
    .btn-stone,
    .audio-skip-btn {
      min-block-size: 2.75rem;
    }
  }

  @media (forced-colors: active) {
    .exhibit-card,
    .concept-item,
    .placard,
    .workflow-figure,
    .stage-item,
    .stage-num,
    .era-tab,
    .era-panel-inner,
    .listen-strip,
    .wall-item,
    .btn-ochre,
    .btn-ghost,
    .btn-lapis,
    .btn-stone,
    .audio-skip-btn,
    .era-badge,
    .concept-tags li {
      border: 1px solid CanvasText;
    }

    .era-tab[aria-selected="true"]::after {
      border-block-start: 4px solid Highlight;
    }

    :where(a:any-link, button):focus-visible {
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
    hero_mosaic: list[tuple[str, str, str, int, int, str]],
    homepage_credits: list[str],
) -> str:
    published_by_num = {ch.number: ch for ch in published}
    total_outline = sum(len(p.chapters) for p in parts)

    # Hero mosaic tiles
    mosaic_html = "\n".join(
        f"""        <figure class="wall-item">
          <img src="assets/media/{html.escape(fname)}" alt="{html.escape(alt)}" width="{w}" height="{h}" fetchpriority="high">
          <figcaption><span>{html.escape(label)}</span><span>{html.escape(date)}</span></figcaption>
        </figure>"""
        for fname, label, date, w, h, alt in hero_mosaic
    )

    # Published chapter exhibition spreads
    card_blocks: list[str] = []
    for ch in published:
        mystery = CURATED_BIG_MYSTERIES.get(
            ch.ch_id,
            ch.outline.synopsis if ch.outline else "",
        )
        visuals_html = ""
        if ch.featured_plate is not None or ch.featured_photo is not None:
            plate_part = (
                f'<div class="exhibit-plate"><img src="assets/media/{html.escape(ch.featured_plate.filename)}" '
                f'alt="{html.escape(ch.featured_plate.alt)}" width="{ch.featured_plate.width}" '
                f'height="{ch.featured_plate.height}" loading="lazy"></div>'
                if ch.featured_plate is not None
                else ""
            )
            photo_cls = (
                "exhibit-photo is-portrait"
                if (ch.featured_photo is not None and ch.featured_photo.width < ch.featured_photo.height)
                else "exhibit-photo"
            )
            photo_part = (
                f'<div class="{photo_cls}"><img src="assets/media/{html.escape(ch.featured_photo.filename)}" '
                f'alt="{html.escape(ch.featured_photo.alt)}" width="{ch.featured_photo.width}" '
                f'height="{ch.featured_photo.height}" loading="lazy"></div>'
                if ch.featured_photo is not None
                else ""
            )
            visuals_html = f"""        <div class="exhibit-visuals">
          {plate_part}
          {photo_part}
        </div>"""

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
                f'<a class="btn-stone" href="{html.escape(ch.pdf_url)}" download="{ch.ch_id}-full.pdf">'
                f"Download Chapter {ch.number} PDF{pp}</a>"
            )

        podcast_strips: list[str] = []
        for ep in ch.episodes:
            if ep.mp3_path is None:
                continue
            dur_paren = f" ({html.escape(ep.duration)})" if ep.duration else ""
            short_label = (
                f"Part {ep.part_num}"
                if ep.part_num is not None
                else f"Episode {ch.number}"
            )
            script_link = (
                f'<a href="podcasts/{ep.episode_id}-script.html">Read {short_label} Script</a>'
                if ep.script_path is not None
                else ""
            )
            mp3_dl = (
                f'<a href="podcasts/{ep.episode_id}-episode.mp3" download="{ep.episode_id}-episode.mp3">'
                f"Download {short_label} MP3{dur_paren}</a>"
                if ep.mp3_path is not None
                else ""
            )
            podcast_strips.append(
                f"""          <div class="listen-strip">
            <strong>Listen With Amy &amp; Sam &middot; {html.escape(ep.title)}{dur_paren}</strong>
            {render_audio_player(f"podcasts/{ep.episode_id}-episode.mp3", ep.title)}
            <div class="listen-links">
              {script_link}
              {mp3_dl}
            </div>
          </div>"""
            )
        podcast_html = "\n".join(podcast_strips)

        card_blocks.append(
            f"""      <article class="exhibit-card">
{visuals_html}
        <div class="exhibit-body">
          <p class="exhibit-meta">Chapter {ch.number} &middot; {html.escape(ch.meta)}</p>
          <h3>{html.escape(ch.title)}</h3>
          <p class="mystery-q"><strong>Big Mystery:</strong> {render_inline_md(mystery)}</p>
          {concept_list_html}
          <div class="exhibit-actions">
            <a class="btn-lapis" href="chapters/{ch.ch_id}.html">Read Illustrated Chapter {ch.number} &rarr;</a>
            {pdf_link_html}
          </div>
{podcast_html}
        </div>
      </article>"""
        )

    # Accessible Volume Timeline Tabs
    era_tabs: list[str] = []
    era_panels: list[str] = []
    for idx, part in enumerate(parts):
        selected = "true" if idx == 0 else "false"
        tabindex = "0" if idx == 0 else "-1"
        hidden_attr = "" if idx == 0 else ' hidden="until-found"'
        ch_range = (
            f" &middot; Ch. {part.chapters[0].number}&ndash;{part.chapters[-1].number}"
            if part.chapters
            else ""
        )

        era_tabs.append(
            f'        <button type="button" class="era-tab" role="tab" id="era-tab-{idx}" '
            f'aria-controls="era-panel-{idx}" aria-selected="{selected}" tabindex="{tabindex}">'
            f'<span class="era-date">{html.escape(part.era)}{ch_range}</span>'
            f'<span class="era-label">{html.escape(part.label)}: {html.escape(part.title)}</span>'
            f"</button>"
        )

        rows: list[str] = []
        for item in part.chapters:
            sub = f" ({item.subtitle})" if item.subtitle else ""
            if item.number in published_by_num:
                pub = published_by_num[item.number]
                title_html = (
                    f'<a href="chapters/{pub.ch_id}.html">'
                    f"Chapter {item.number}: {html.escape(item.title)}{html.escape(sub)}</a>"
                )
                badge_html = '<span class="era-badge">Read Now</span>'
            else:
                title_html = (
                    f'<span class="era-ch-title">'
                    f"Chapter {item.number}: {html.escape(item.title)}{html.escape(sub)}</span>"
                )
                badge_html = '<span class="era-badge era-soon">Upcoming</span>'

            rows.append(
                f"""              <li>
                <div class="era-row-head">{title_html} {badge_html}</div>
                <p>{render_inline_md(item.synopsis)}</p>
              </li>"""
            )

        has_live = any(item.number in published_by_num for item in part.chapters)
        panel_tabindex = "" if has_live else ' tabindex="0"'
        era_panels.append(
            f"""        <div role="tabpanel" id="era-panel-{idx}" aria-labelledby="era-tab-{idx}"{panel_tabindex}{hidden_attr}>
          <div class="era-panel-inner">
            <ol class="era-list" role="list">
{chr(10).join(rows)}
            </ol>
          </div>
        </div>"""
        )

    # Social Institutions glossary
    concept_blocks: list[str] = []
    for c in concepts:
        ch_id = c["chapter"]
        ch_num = int(ch_id[2:])
        ch_link = (
            f'<a href="chapters/{ch_id}.html#toolkit">Chapter {ch_num} toolkit</a>'
            if ch_num in published_by_num
            else f"<span>Chapter {ch_num}</span>"
        )
        concept_blocks.append(
            f"""        <div class="concept-item">
          <dt><span>{html.escape(c["term"])}</span> {ch_link}</dt>
          <dd>{html.escape(c["definition"])}</dd>
        </div>"""
        )

    # 8-Stage AI Editorial Harness list
    stages_html = "\n".join(
        f'        <li class="stage-item"><span class="stage-num" aria-hidden="true">{num}</span>'
        f'<div><strong>{html.escape(name)}:</strong> {html.escape(desc)}</div></li>'
        for num, name, desc in PIPELINE_STAGES
    )

    first_cta = ""
    first_pdf_cta = ""
    if published:
        first = published[0]
        first_cta = (
            f'<a class="btn-ochre" href="chapters/{first.ch_id}.html">'
            f"Start With Chapter {first.number} &rarr;</a>"
        )
        if first.pdf_url is not None:
            pp = f" ({first.pdf_pages} pp.)" if first.pdf_pages else ""
            first_pdf_cta = (
                f'<a class="btn-ghost" href="{html.escape(first.pdf_url)}" download="{first.ch_id}-full.pdf">'
                f"Download Ch. {first.number} PDF{pp}</a>"
            )

    credits_line = " &middot; ".join(html.escape(c) for c in homepage_credits)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Serious History for Curious Kids | {total_outline}-Chapter Illustrated History</title>
  <meta name="description" content="A {len(parts)}-volume, {total_outline}-chapter illustrated history of human civilization written in plain everyday language, with custom vector diagrams, museum photographs, companion podcast episodes, and full scholarly citations.">
  <link rel="stylesheet" href="assets/site.css">
</head>
<body>
  <a href="#main-content" class="skip-link visually-hidden">Skip to main content</a>

  <header class="exhibition-hero">
    <div class="hero-top-nav">
      <div class="wrap topbar-inner">
        <a class="brand-mark" href="index.html" aria-current="page">Serious History for Curious Kids</a>
        <nav aria-label="Primary">
          <ul class="nav-list">
            <li><a href="#chapters">Chapters</a></li>
            <li><a href="#timeline">{total_outline}-Chapter Timeline</a></li>
            <li><a href="#institutions">Social Institutions</a></li>
            <li><a href="#about-ai">How AI Built This</a></li>
            <li><a href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a></li>
          </ul>
        </nav>
      </div>
    </div>

    <div class="wrap hero-split">
      <div>
        <p class="eyebrow">{len(parts)} Volumes &middot; {total_outline} Chapters &middot; {len(published)} Live</p>
        <h1 id="main-content" tabindex="-1">Serious History for Curious Kids</h1>
        <p class="hero-hook">From Sumer&rsquo;s first clay barley ledgers to Athens, Timbuktu, the printing press, and the modern world&mdash;explore the rules, turning-point events, economic puzzles, and remarkable minds that shaped human civilization, with museum artifacts, custom visual plates, and companion audio episodes.</p>
        <div class="hero-cta-row">
          {first_cta}
          {first_pdf_cta}
          <a class="btn-ghost" href="podcasts/feed.xml">Podcast RSS</a>
        </div>
        <p class="hero-ai-note">Written, illustrated &amp; narrated by AI inside a human-directed 8-stage scholarly editorial harness. <a href="#about-ai">Read our note for parents &amp; readers &darr;</a></p>
      </div>
      <div class="museum-wall">
{mosaic_html}
      </div>
    </div>
  </header>

  <main class="wrap page-shell">
    <section id="chapters" aria-labelledby="chapters-heading">
      <h2 id="chapters-heading">Explore Published Chapters</h2>
      <p class="section-intro">Read online with custom vector diagrams and museum photos, download print-ready US Letter PDFs, or listen with Amy &amp; Sam.</p>
      <div class="exhibit-stack">
{chr(10).join(card_blocks)}
      </div>
    </section>

    <section id="timeline" aria-labelledby="timeline-heading">
      <h2 id="timeline-heading">The {total_outline}-Chapter Timeline</h2>
      <p class="section-intro">Explore all {len(parts)} volumes&mdash;from early river kingdoms and classical turning points to global faiths, revolutions, world wars, and our connected planet.</p>
      <div class="timeline-bar" role="tablist" aria-label="{total_outline}-Chapter Historical Volumes">
{chr(10).join(era_tabs)}
      </div>
      <div class="era-panels">
{chr(10).join(era_panels)}
      </div>
    </section>

    <section id="institutions" aria-labelledby="institutions-heading">
      <h2 id="institutions-heading">Social Institutions Ledger</h2>
      <p class="section-intro">{len(concepts)} human-made rules, roles, and economic systems introduced through concrete historical puzzles before they are named.</p>
      <dl class="concept-list">
{chr(10).join(concept_blocks)}
      </dl>
    </section>

    <section id="about-ai" class="placard" aria-labelledby="ai-placard-heading">
      <div class="placard-intro">
        <p class="exhibit-meta">Transparency &amp; Editorial Craftsmanship</p>
        <h2 id="ai-placard-heading">A Note for Parents &amp; Curious Readers: How AI Helped Build This Book</h2>
        <p><strong>Full disclosure:</strong> The prose, custom vector diagrams, and companion podcast episodes in this book are <strong>written, illustrated, and narrated by AI agents</strong> under the direction of a human editor.</p>
        <p>Rather than one-shot AI summaries from memory, every chapter passes through an explicit <strong>8-stage authoring and verification harness</strong> that separates three roles: <strong>AI creator agents</strong> draft, illustrate, and narrate; <strong>independent read-only AI auditors</strong> check facts, math, diagrams, and audio cold against verified sources; and a <strong>human editor</strong> approves blueprints, reviews finished chapters, and signs off on audio. Every date, ration, and dimension is traced to real scholarly books and peer-reviewed papers and backed by phrase-keyed <strong>Notes &amp; Sources</strong> at the end of every chapter.</p>
        <div class="placard-links">
          <a href="{REPO_URL}/blob/main/AGENTS.md" target="_blank" rel="noopener">Authoring Rules (AGENTS.md)</a>
          <a href="{REPO_URL}/blob/main/bibliography/sources.json" target="_blank" rel="noopener">Master Bibliography</a>
          <a href="{REPO_URL}/tree/main/research" target="_blank" rel="noopener">Fact Sheets &amp; Citations</a>
          <a href="{REPO_URL}/blob/main/ledger/concepts.json" target="_blank" rel="noopener">Social Institutions Ledger</a>
        </div>
      </div>
      <figure class="workflow-figure">
        <img src="assets/media/editorial-workflow.svg" alt="Eight-stage editorial workflow from scholarly source ingestion through blueprint approval, section review loops, independent developmental and factual audits, prose locking, parallel vector illustration, museum photo curation, book typesetting, and two-part podcast audio quality assurance." width="960" height="560" loading="lazy">
        <figcaption><strong>How a chapter moves from scholarly sources to finished book &amp; audio:</strong> Prose is verified and locked in Phase 1 (Stages 1–4) before parallel vector plates, museum photography, print typesetting, and two-part podcasts are produced in Phase 2 (Stages 5–8).</figcaption>
      </figure>
      <ol class="placard-list" role="list">
{stages_html}
      </ol>
    </section>
  </main>

  <footer class="site-footer">
    <div class="wrap footer-inner">
      <p><strong>Serious History for Curious Kids</strong> &middot; All photographs are sourced under open licenses (Public Domain, CC0, CC BY, or CC BY-SA) with full museum accession records inside each chapter&rsquo;s Notes &amp; Sources section. Companion podcast theme: J. S. Bach, BWV 1006a (Emilio Antonucci, CC BY-NC-SA 3.0).</p>
      <p class="footer-credits"><strong>Homepage photography:</strong> {credits_line}</p>
      <p><a href="podcasts/feed.xml">Subscribe via Podcast RSS</a> &middot; <a href="{REPO_URL}" target="_blank" rel="noopener">Source Repository on GitHub</a></p>
    </div>
  </footer>

  <script>
    (() => {{
      const tablist = document.querySelector('.timeline-bar');
      const tabs = Array.from(document.querySelectorAll('.timeline-bar [role="tab"]'));
      const panels = Array.from(document.querySelectorAll('.era-panels [role="tabpanel"]'));

      function gridCols() {{
        if (!tablist) return 1;
        const style = getComputedStyle(tablist);
        if (style.display !== 'grid') return 1;
        return style.gridTemplateColumns.trim().split(/\\s+/).length || 1;
      }}

      function selectTab(nextIndex, moveFocus) {{
        tabs.forEach((tab, idx) => {{
          const active = idx === nextIndex;
          tab.setAttribute('aria-selected', String(active));
          tab.tabIndex = active ? 0 : -1;
          if (panels[idx]) {{
            if (active) {{
              panels[idx].removeAttribute('hidden');
            }} else {{
              panels[idx].setAttribute('hidden', 'until-found');
            }}
          }}
        }});
        const selected = tabs[nextIndex];
        if (selected) {{
          selected.scrollIntoView({{ block: 'nearest', inline: 'nearest' }});
          if (moveFocus) selected.focus();
        }}
      }}

      tabs.forEach((tab, idx) => {{
        tab.addEventListener('click', () => selectTab(idx, false));
        tab.addEventListener('keydown', (event) => {{
          let next = null;
          const cols = gridCols();
          if (event.key === 'ArrowRight') next = (idx + 1) % tabs.length;
          else if (event.key === 'ArrowLeft') next = (idx - 1 + tabs.length) % tabs.length;
          else if (event.key === 'ArrowDown' && cols > 1) {{
            next = (idx + cols < tabs.length) ? idx + cols : idx % cols;
          }} else if (event.key === 'ArrowUp' && cols > 1) {{
            let target = idx - cols;
            if (target < 0) {{
              const rem = idx % cols;
              target = tabs.length - 1;
              while (target % cols !== rem && target > 0) target--;
            }}
            next = target;
          }} else if (event.key === 'Home') next = 0;
          else if (event.key === 'End') next = tabs.length - 1;
          if (next !== null) {{
            event.preventDefault();
            selectTab(next, true);
          }}
        }});
      }});

      panels.forEach((panel, idx) => {{
        panel.addEventListener('beforematch', () => selectTab(idx, false));
      }});
    }})();
  </script>
  <script src="assets/audio-controls.js" defer></script>
</body>
</html>
"""


def build_404_html() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Page Not Found | Serious History for Curious Kids</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #FAF7F0;
      --surface: #FFFFFF;
      --ink: #1E1A16;
      --ink-muted: #5C5349;
      --lapis: #16263B;
      --ochre: #C47A2C;
      --border: #D9CEBC;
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
      border-block-start: 4px solid var(--lapis);
      border-radius: 4px;
      padding: 2rem;
    }}
    h1 {{
      font-family: "Iowan Old Style", Palatino, Georgia, serif;
      font-size: 1.75rem;
      color: var(--lapis);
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
      padding: 0.55rem 1.15rem;
      border-radius: 4px;
      background: var(--lapis);
      color: #FFFFFF;
      font-weight: 600;
      text-decoration: none;
    }}
    a:hover {{
      background: #1F4B85;
    }}
    a:focus-visible {{
      outline: 3px solid var(--ochre);
      outline-offset: 3px;
    }}
  </style>
</head>
<body>
  <main>
    <h1>Chapter or page not found</h1>
    <p>That page has not been published yet or the address has moved. Return to the Table of Contents to browse all published chapters.</p>
    <a href="{SITE_BASE_PATH}">&larr; Back to Serious History for Curious Kids</a>
  </main>
</body>
</html>
"""


def build_site(repo: Path, out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    media_dir = out / "assets" / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    (out / "chapters").mkdir(parents=True, exist_ok=True)
    (out / "podcasts").mkdir(parents=True, exist_ok=True)

    parts = parse_master_outline(repo / "syllabus" / "master-outline.md")
    outline_by_num = {ch.number: ch for p in parts for ch in p.chapters}
    concepts = parse_concepts(repo / "ledger" / "concepts.json")
    concepts_by_ch: dict[str, list[dict[str, str]]] = {}
    for c in concepts:
        concepts_by_ch.setdefault(c["chapter"], []).append(c)

    photo_credits = load_photo_credits(repo)
    durations = parse_podcast_durations(repo / "podcasts" / "feed.xml")
    published = discover_published_chapters(repo, outline_by_num, concepts_by_ch, durations, photo_credits)

    # Copy editorial workflow diagram to _site/assets/media/
    workflow_svg = repo / "diagrams" / "site-editorial-workflow.svg"
    if workflow_svg.exists():
        shutil.copy2(workflow_svg, media_dir / "editorial-workflow.svg")

    # Copy hero mosaic & chapter featured media to _site/assets/media/
    hero_mosaic: list[tuple[str, str, str, int, int, str]] = []
    homepage_credits: list[str] = []
    seen_credits: set[str] = set()

    def record_credit(fname: str) -> None:
        meta = photo_credits.get(fname, {})
        credit = meta.get("credit")
        title = meta.get("title")
        if credit and fname not in seen_credits:
            seen_credits.add(fname)
            homepage_credits.append(f"{title}: {credit}" if title else credit)

    for fname, label, date, w, h in HERO_MOSAIC_SPECS:
        src = repo / "photos" / fname
        if src.exists():
            shutil.copy2(src, media_dir / fname)
            meta = photo_credits.get(fname, {})
            alt = meta.get("title") or label
            hero_mosaic.append((fname, label, date, w, h, alt))
            record_credit(fname)

    for ch in published:
        if ch.featured_plate is not None:
            shutil.copy2(ch.featured_plate.src_path, media_dir / ch.featured_plate.filename)
        if ch.featured_photo is not None:
            shutil.copy2(ch.featured_photo.src_path, media_dir / ch.featured_photo.filename)
            record_credit(ch.featured_photo.filename)

    # .nojekyll
    (out / ".nojekyll").write_text("", encoding="utf-8")

    # Shared stylesheet & audio controls script
    (out / "assets" / "site.css").write_text(build_site_css(), encoding="utf-8")
    (out / "assets" / "audio-controls.js").write_text(build_audio_controls_js(), encoding="utf-8")

    # Index & 404
    (out / "index.html").write_text(
        build_index_html(parts, published, concepts, hero_mosaic, homepage_credits),
        encoding="utf-8",
    )
    (out / "404.html").write_text(build_404_html(), encoding="utf-8")

    # Chapters
    for idx, ch in enumerate(published):
        prev_ch = published[idx - 1] if idx > 0 else None
        next_ch = published[idx + 1] if idx + 1 < len(published) else None
        ch_html = build_chapter_html(ch, prev_ch, next_ch)
        (out / "chapters" / f"{ch.ch_id}.html").write_text(ch_html, encoding="utf-8")

    # Podcasts (MP3s, rendered HTML transcripts, RSS feed)
    for ch in published:
        for ep in ch.episodes:
            if ep.mp3_path is not None:
                shutil.copy2(ep.mp3_path, out / "podcasts" / ep.mp3_path.name)
            if ep.script_path is not None:
                script_html = render_script_html(ch, ep)
                (out / "podcasts" / f"{ep.episode_id}-script.html").write_text(script_html, encoding="utf-8")

    feed_src = repo / "podcasts" / "feed.xml"
    if feed_src.exists():
        shutil.copy2(feed_src, out / "podcasts" / "feed.xml")

    print(
        f"Built site in {out}: {len(published)} chapter(s), "
        f"{sum(len(c.episodes) for c in published)} podcast episode(s), "
        f"{len(concepts)} social institution(s), "
        f"{len(list(media_dir.iterdir()))} media asset(s)."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build GitHub Pages book site.")
    parser.add_argument("--repo", type=Path, default=Path("."), help="Repository root directory.")
    parser.add_argument("--out", type=Path, default=Path("_site"), help="Output directory for static site.")
    args = parser.parse_args()
    build_site(args.repo.resolve(), args.out.resolve())


if __name__ == "__main__":
    main()

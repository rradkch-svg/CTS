"""Pure-stdlib YouTube Shorts Search SEO, tag-budget, anti-spam, and title front-load helpers.

Zero third-party dependencies so both offline packaging/QA and zero-dep GitHub Actions
publishing (`python -m cts_factory.publish`) share one canonical source of truth.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

YOUTUBE_TAGS_HARD_LIMIT_CHARS = 500
YOUTUBE_DESCRIPTION_DEFAULT_MAX_CHARS = 450
YOUTUBE_SHELF_PREVIEW_CHARS = 35
YOUTUBE_FRONT_LOAD_MAX_WORD_INDEX = 4

_TOKEN_SPLIT_RE = re.compile(r"[\s/\u2013\u2014]+")
_WEAK_PREFIX_RE = re.compile(
    r"^(?:the\s+(?:hidden|secret|genius|tiny|weird|crazy)|a\s+(?:hidden|secret|tiny))\b",
    re.IGNORECASE,
)
_SENTENCE_PUNCT_RE = re.compile(r"[.!?]")
_PT_DIACRITICS_RE = re.compile(r"[ãõçáéíóúâêôàÃÕÇÁÉÍÓÚÂÊÔÀ]")


def youtube_tag_char_cost(tag: str) -> int:
    """Official YouTube Data API v3 tag length rule: tags with spaces add +2 chars for quotes."""
    cleaned = tag.strip()
    if not cleaned:
        return 0
    return len(cleaned) + (2 if any(ch.isspace() for ch in cleaned) else 0)


def youtube_tag_budget_chars(tags: Sequence[str]) -> int:
    """Compute exact YouTube Data API v3 snippet.tags character budget (including commas & space quotes)."""
    cleaned = [t.strip() for t in tags if isinstance(t, str) and t.strip()]
    if not cleaned:
        return 0
    return sum(youtube_tag_char_cost(t) for t in cleaned) + max(0, len(cleaned) - 1)


def pack_youtube_tags(
    raw_tags: Sequence[str],
    *,
    max_chars: int = YOUTUBE_TAGS_HARD_LIMIT_CHARS,
) -> list[str]:
    """Clean, strip leading '#', deduplicate case-insensitively, and pack within YouTube's 500-char rule."""
    packed: list[str] = []
    seen: set[str] = set()
    used_chars = 0

    for raw in raw_tags:
        if not isinstance(raw, str):
            continue
        cleaned = " ".join(raw.strip().lstrip("#").replace("<", "(").replace(">", ")").split())
        if not cleaned:
            continue
        key = cleaned.lower()
        if key in seen:
            continue
        item_cost = youtube_tag_char_cost(cleaned)
        sep_cost = 1 if packed else 0
        if used_chars + sep_cost + item_cost > max_chars:
            continue
        seen.add(key)
        packed.append(cleaned)
        used_chars += sep_cost + item_cost

    return packed


def validate_youtube_tags(
    tags: Sequence[str],
    *,
    max_chars: int = YOUTUBE_TAGS_HARD_LIMIT_CHARS,
    max_count: int = 15,
) -> list[str]:
    """Validate YouTube tags against YouTube's official 500-char (+2 space quote) & hygiene rules."""
    violations: list[str] = []
    seen: set[str] = set()
    cleaned_list: list[str] = []

    for idx, raw in enumerate(tags):
        if not isinstance(raw, str) or not raw.strip():
            violations.append(f"youtube_tags[{idx}] must be a non-empty string.")
            continue
        tag = raw.strip()
        if "#" in tag:
            violations.append(f"youtube_tags[{idx}] must not contain '#' ({tag!r}).")
        if "<" in tag or ">" in tag:
            violations.append(f"youtube_tags[{idx}] must not contain '<' or '>' ({tag!r}).")
        if _PT_DIACRITICS_RE.search(tag):
            violations.append(f"youtube_tags[{idx}] must be pure en-US ({tag!r}).")
        key = tag.lower()
        if key in seen:
            violations.append(f"youtube_tags contains duplicate entry {tag!r}.")
        seen.add(key)
        cleaned_list.append(tag)

    if len(cleaned_list) > max_count:
        violations.append(
            f"youtube_tags has {len(cleaned_list)} items (keep <= {max_count} focused engineering queries)."
        )

    budget = youtube_tag_budget_chars(cleaned_list)
    if budget > max_chars:
        violations.append(
            f"youtube_tags total YouTube budget {budget} chars exceeds limit {max_chars} "
            "(note: multi-word tags count +2 chars for quotes)."
        )
    return violations


def looks_like_keyword_stuffing(description: str) -> bool:
    """Detect raw comma-separated tag dumps that violate YouTube's Spam, Deceptive Practices & Scams Policy.

    Example rejected pattern (from external spam playbooks):
      'Summary sentence.\\n\\nair brakes, semi truck, trucks, engineering, physics,'
    Natural English prose with normal clause commas ('spring-brake chambers, 120 PSI air pressure,
    and fail-safe heavy truck engineering on FailSafe Lab.') passes cleanly.
    """
    if not description or not description.strip():
        return False

    for raw_line in description.splitlines():
        line = raw_line.strip()
        if not line or line.count(",") < 3:
            continue
        # Strip a single trailing comma if someone ended a raw keyword list with ','
        trimmed = line.rstrip(",").strip()
        parts = [p.strip() for p in trimmed.split(",") if p.strip()]
        if len(parts) < 4:
            continue
        # A raw keyword dump has no terminal sentence punctuation and almost every fragment is 1..3 bare words
        # without coordinating prose conjunctions ('and', 'or', 'because', 'when', 'while').
        has_sentence_punct = bool(_SENTENCE_PUNCT_RE.search(trimmed))
        short_fragments = sum(1 for p in parts if len(p.split()) <= 3)
        has_prose_conjunction = any(
            re.match(r"^(?:and|or|but|while|when|because|where|until)\b", p, re.IGNORECASE)
            for p in parts[1:]
        )
        if not has_sentence_punct and not has_prose_conjunction and short_fragments >= 4 and (
            short_fragments / len(parts) >= 0.75
        ):
            return True
    return False


def validate_youtube_description_seo(
    description: str,
    *,
    require_non_empty: bool = False,
    min_chars: int = 80,
    max_chars: int = YOUTUBE_DESCRIPTION_DEFAULT_MAX_CHARS,
) -> list[str]:
    """Validate YouTube description for natural-prose Search SEO and spam-policy compliance."""
    violations: list[str] = []
    if not isinstance(description, str):
        return ["youtube_description must be a string."]

    stripped = description.strip()
    if require_non_empty and not stripped:
        violations.append(
            "youtube_description is blank (populate 1-2 natural English SEO sentences, 120-320 chars, 0 '#')."
        )
        return violations

    if not stripped:
        return violations

    if len(stripped) > max_chars:
        violations.append(
            f"youtube_description length {len(stripped)} exceeds max {max_chars} chars."
        )
    if require_non_empty and len(stripped) < min_chars:
        violations.append(
            f"youtube_description length {len(stripped)} is too short for Search SEO (recommend >= {min_chars} chars)."
        )
    if "#" in stripped:
        violations.append("youtube_description must not contain '#' hashtags.")
    if "<" in stripped or ">" in stripped:
        violations.append("youtube_description must not contain '<' or '>' characters (rejected by YouTube API).")
    if _PT_DIACRITICS_RE.search(stripped):
        violations.append("youtube_description must be pure en-US.")
    if looks_like_keyword_stuffing(stripped):
        violations.append(
            "youtube_description looks like raw comma-separated keyword stuffing "
            "(violates YouTube Spam Policy — use 1-2 natural English sentences instead)."
        )
    return violations


def check_youtube_title_front_load(
    title: str,
    *,
    max_hook_word_index: int = YOUTUBE_FRONT_LOAD_MAX_WORD_INDEX,
    shelf_preview_chars: int = YOUTUBE_SHELF_PREVIEW_CHARS,
) -> dict[str, Any]:
    """Analyze mobile YouTube Shorts shelf truncation & front-loading (non-breaking UX telemetry)."""
    clean = (title or "").strip()
    shelf_preview = clean[:shelf_preview_chars]
    tokens = [tok for tok in _TOKEN_SPLIT_RE.split(clean) if tok]

    emphasis_word: str | None = None
    emphasis_word_index: int | None = None
    emphasis_end_char: int | None = None

    search_pos = 0
    for idx, tok in enumerate(tokens, start=1):
        found_at = clean.find(tok, search_pos)
        if found_at != -1:
            search_pos = found_at + len(tok)
        alpha = "".join(ch for ch in tok if ch.isalpha())
        if len(alpha) >= 2 and alpha.isupper():
            emphasis_word = tok
            emphasis_word_index = idx
            emphasis_end_char = (found_at + len(tok)) if found_at != -1 else None
            break

    warnings: list[str] = []
    if _WEAK_PREFIX_RE.search(clean):
        warnings.append(
            f"Title opens with vague filler prefix ({shelf_preview!r}); lead directly with the machine/subject."
        )
    if emphasis_word is None:
        warnings.append("Title has no ALL-CAPS emphasis word.")
    else:
        if emphasis_word_index is not None and emphasis_word_index > max_hook_word_index:
            warnings.append(
                f"Emphasis word {emphasis_word!r} sits at word #{emphasis_word_index} "
                f"(recommend words 1..{max_hook_word_index} for mobile Shorts shelf legibility)."
            )
        if emphasis_end_char is not None and emphasis_end_char > shelf_preview_chars:
            warnings.append(
                f"Emphasis word {emphasis_word!r} ends at char {emphasis_end_char} > {shelf_preview_chars} "
                f"(mobile shelf preview: {shelf_preview!r})."
            )

    return {
        "front_loaded": len(warnings) == 0,
        "shelf_preview_35": shelf_preview,
        "emphasis_word": emphasis_word,
        "emphasis_word_index": emphasis_word_index,
        "emphasis_end_char": emphasis_end_char,
        "warnings": warnings,
    }


def build_default_seo_description(
    *,
    youtube_title: str,
    ig_tiktok_caption: str,
    channel_name: str = "FailSafe Lab",
    max_chars: int = 300,
) -> str:
    """Derive a clean, policy-safe 1-2 sentence natural-prose YouTube description from existing copy."""
    raw = " ".join((ig_tiktok_caption or "").replace("<", "(").replace(">", ")").split())
    # Strip any trailing hashtags or comment CTA question so YouTube description stays pure Search prose
    raw = re.sub(r"#\w+", "", raw).strip()
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", raw) if s.strip()]
    prose = [
        s
        for s in sentences
        if not re.search(r"\bcomment\s+yes\s+or\s+no\b|\bwould you\b|\bcan you\b|\bhave you\b", s, re.IGNORECASE)
    ]

    picked: list[str] = []
    for sent in prose:
        candidate = " ".join(picked + [sent])
        if len(candidate) <= max_chars - len(f" Explained in 3D cutaway engineering on {channel_name}."):
            picked.append(sent)
        if len(picked) >= 2:
            break

    if picked:
        base = " ".join(picked)
        if channel_name.lower() not in base.lower():
            suffix = f" 3D mechanical cutaway by {channel_name}."
            if len(base) + len(suffix) <= max_chars:
                base = f"{base}{suffix}"
        return base[:max_chars].strip()

    fallback = f"{youtube_title.strip()} — explained inside a 3D mechanical cutaway on {channel_name}."
    return fallback[:max_chars].strip()

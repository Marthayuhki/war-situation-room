"""
Timeline Construction Module.

Builds a chronological timeline of war events from collected news articles
using deterministic keyword matching, priority-based event type resolution,
and same-date deduplication.
"""

from collections import defaultdict

from war_situation_room.config import (
    EVENT_KEYWORDS,
    EVENT_TYPE_KEYWORD_MAP,
    EVENT_TYPE_PRIORITY,
)


def _determine_event_type(text: str) -> str | None:
    """Determine the event type of an article based on keyword matching.

    Searches the text for all EVENT_KEYWORDS, maps each found keyword to
    its event type via EVENT_TYPE_KEYWORD_MAP, then resolves conflicts
    using EVENT_TYPE_PRIORITY (highest priority wins).

    Args:
        text: Combined title + snippet text to search.

    Returns:
        One of the event type strings, or None if no event keywords found.
    """
    text_lower = text.lower()
    matched_types: set[str] = set()

    for keyword in EVENT_KEYWORDS:
        if keyword in text_lower:
            event_type = EVENT_TYPE_KEYWORD_MAP.get(keyword)
            if event_type:
                matched_types.add(event_type)

    if not matched_types:
        return None

    # Apply priority: return the type with the lowest index in EVENT_TYPE_PRIORITY
    for priority_type in EVENT_TYPE_PRIORITY:
        if priority_type in matched_types:
            return priority_type

    # Fallback (should not reach here if EVENT_TYPE_PRIORITY covers all mapped types)
    return matched_types.pop()


def _determine_actor_target(
    title: str, snippet: str, country1: str, country2: str
) -> tuple[str, str]:
    """Determine which country is the actor and which is the target.

    Uses a position-based heuristic: the country mentioned first in the
    headline is typically the actor (subject of the sentence). In Korean
    news headlines, the subject tends to appear before the object.

    Args:
        title: Article title.
        snippet: Article snippet.
        country1: First country name.
        country2: Second country name.

    Returns:
        Tuple of (actor, target) country names.
    """
    # Search in title first (higher signal for actor determination)
    c1_pos_title = title.find(country1)
    c2_pos_title = title.find(country2)

    # Both found in title - use position
    if c1_pos_title >= 0 and c2_pos_title >= 0:
        if c1_pos_title < c2_pos_title:
            return (country1, country2)
        else:
            return (country2, country1)

    # Only one found in title
    if c1_pos_title >= 0:
        return (country1, country2)
    if c2_pos_title >= 0:
        return (country2, country1)

    # Neither found in title - try snippet
    c1_pos_snip = snippet.find(country1)
    c2_pos_snip = snippet.find(country2)

    if c1_pos_snip >= 0 and c2_pos_snip >= 0:
        if c1_pos_snip < c2_pos_snip:
            return (country1, country2)
        else:
            return (country2, country1)

    if c1_pos_snip >= 0:
        return (country1, country2)
    if c2_pos_snip >= 0:
        return (country2, country1)

    # Neither found anywhere - default
    return (country1, country2)


def build_timeline(
    raw_articles: list[dict],
    inferred_war_start_date: str | None,
    country1: str,
    country2: str,
) -> list[dict]:
    """Build a chronological timeline of war events from articles.

    Algorithm:
        1. Filter articles on/after inferred_war_start_date (or use all if None).
        2. Match articles containing EVENT_KEYWORDS in title or snippet.
        3. Determine event type with priority resolution.
        4. Determine actor/target using position heuristic.
        5. Deduplicate same-date, same-event-type events (keep higher-coverage press).
        6. Sort by date ascending.

    Args:
        raw_articles: List of article dicts from crawl().
        inferred_war_start_date: "YYYY-MM-DD" or None.
        country1: First country name.
        country2: Second country name.

    Returns:
        List of event dicts sorted by date ascending. Each event has 8 fields:
        date, time, actor, target, event_type, summary, source, url.
    """
    # Step 1: Date filtering
    if inferred_war_start_date is not None:
        filtered_articles: list[dict] = []
        for article in raw_articles:
            published_at = article.get("published_at", "")
            article_date = published_at[:10]
            # Lexicographic comparison works for YYYY-MM-DD format
            if article_date >= inferred_war_start_date:
                filtered_articles.append(article)
    else:
        filtered_articles = list(raw_articles)  # use all

    # Step 2 & 3: Event keyword matching + event dict construction
    events: list[dict] = []
    for article in filtered_articles:
        title = article.get("title", "")
        snippet = article.get("snippet", "")
        combined_text = title + " " + snippet

        event_type = _determine_event_type(combined_text)
        if event_type is None:
            continue  # not an event article

        published_at = article.get("published_at", "")
        date_str = published_at[:10] if len(published_at) >= 10 else ""
        time_str = published_at[11:16] if len(published_at) >= 16 else ""

        actor, target = _determine_actor_target(
            title, snippet, country1, country2
        )

        summary = title[:50]

        event = {
            "date": date_str,
            "time": time_str,
            "actor": actor,
            "target": target,
            "event_type": event_type,
            "summary": summary,
            "source": article.get("press", ""),
            "url": article.get("url", ""),
        }
        events.append(event)

    total_matched = len(events)
    print(f"[분석] 이벤트 기사 추출: {total_matched}건")

    # Step 4: Same-date deduplication
    # Count total articles per press in the full raw_articles (for priority ranking)
    press_article_count: dict[str, int] = defaultdict(int)
    for article in raw_articles:
        press_name = article.get("press", "")
        if press_name:
            press_article_count[press_name] += 1

    # Group events by (date, event_type)
    event_groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for event in events:
        key = (event["date"], event["event_type"])
        event_groups[key].append(event)

    deduplicated_events: list[dict] = []
    for key, group in event_groups.items():
        if len(group) == 1:
            deduplicated_events.append(group[0])
        else:
            # Keep the one with the highest press article count
            best = max(
                group,
                key=lambda e: press_article_count.get(e["source"], 0),
            )
            deduplicated_events.append(best)

    # Step 5: Sort by date ascending
    deduplicated_events.sort(key=lambda e: e["date"])

    print(f"[분석] 타임라인 구성: {len(deduplicated_events)}개 이벤트")

    return deduplicated_events

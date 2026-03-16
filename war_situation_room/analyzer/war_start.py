"""
War Start Date Inference Module.

Infers the most likely war start date from collected news articles using
deterministic keyword matching and unique press count aggregation.

This is NOT AI inference. It is pure keyword matching + statistical aggregation,
mandated by P1 (hallucination containment).
"""

from collections import defaultdict

from war_situation_room.config import WAR_START_KEYWORDS


def infer_war_start(raw_articles: list[dict]) -> dict:
    """Infer the war start date from collected articles.

    Algorithm:
        1. Filter articles containing any WAR_START_KEYWORDS in title or snippet.
        2. Group filtered articles by date (YYYY-MM-DD from published_at).
        3. Count unique press sources per date.
        4. Select the date with the highest unique press count.
        5. Tie-break: earliest date wins.

    Args:
        raw_articles: List of article dicts, each with keys
            title, press, published_at, url, snippet.

    Returns:
        Dict with keys:
            inferred_date: str ("YYYY-MM-DD") or None if no match.
            confidence: int - number of unique publishers on the inferred date.
            basis_articles: list[dict] - up to 5 articles with "title" and "url".
    """
    # Step 1: Keyword filtering
    matched_articles: list[dict] = []
    for article in raw_articles:
        combined_text = (
            article.get("title", "") + " " + article.get("snippet", "")
        ).lower()
        for keyword in WAR_START_KEYWORDS:
            if keyword in combined_text:
                matched_articles.append(article)
                break  # one match per article is enough

    # Step 2: Group by date
    date_groups: dict[str, list[dict]] = defaultdict(list)
    for article in matched_articles:
        published_at = article.get("published_at", "")
        if not published_at:
            continue
        # Extract date portion: "YYYY-MM-DD HH:MM" -> "YYYY-MM-DD"
        date_str = published_at[:10]
        # Validate format
        if len(date_str) == 10 and date_str[4] == "-" and date_str[7] == "-":
            date_groups[date_str].append(article)

    # Step 3: Count unique press per date
    press_count: dict[str, int] = {}
    for date_str, articles_on_date in date_groups.items():
        unique_press = set(a.get("press", "") for a in articles_on_date)
        unique_press.discard("")  # remove empty press names
        press_count[date_str] = len(unique_press)

    # Step 4: Select inferred date
    if not press_count:
        # Zero-match case
        print("[분석] 전쟁 시작 시점 추론 불가 - 전체 기사로 타임라인 구성")
        return {
            "inferred_date": None,
            "confidence": 0,
            "basis_articles": [],
        }

    max_count = max(press_count.values())
    candidates = [d for d, c in press_count.items() if c == max_count]
    candidates.sort()  # ascending date sort for tie-breaking
    inferred_date = candidates[0]  # earliest date with max press count

    # Step 5: Build result
    basis_articles_raw = date_groups[inferred_date][:5]  # up to 5
    basis_articles = [
        {"title": a.get("title", ""), "url": a.get("url", "")}
        for a in basis_articles_raw
    ]

    print(
        f"[분석] 전쟁 시작 추정일: {inferred_date} "
        f"(근거 언론사 {max_count}곳, 근거 기사 {len(basis_articles)}건)"
    )

    return {
        "inferred_date": inferred_date,
        "confidence": max_count,
        "basis_articles": basis_articles,
    }

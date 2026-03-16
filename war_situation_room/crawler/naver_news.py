"""
Naver News Crawler Module - Crawl and parse Naver News search results.

Provides functions to search Naver News for articles about conflicts
between two countries, parse HTML results using stable CSS selectors
(data-heatmap-target attributes), and return deduplicated article dicts.

Safety: validate_url() is called before every HTTP request to ensure
only whitelisted domains (ALLOWED_DOMAINS) are contacted.
"""

import random
import re
import time
from datetime import datetime, timedelta
from urllib.parse import quote, urlparse

import requests
from bs4 import BeautifulSoup

from war_situation_room.config import (
    ALLOWED_DOMAINS,
    HTTP_HEADERS,
    QUERY_TEMPLATES,
    REQUEST_DELAY_MAX,
    REQUEST_DELAY_MIN,
    REQUEST_TIMEOUT,
    SEARCH_DAYS,
    SNIPPET_MAX_LENGTH,
)


def validate_url(url: str) -> bool:
    """Validate that a URL's domain is in the ALLOWED_DOMAINS whitelist.

    CRITICAL SAFETY FUNCTION - called before every requests.get().

    Checks if the URL's hostname matches or is a subdomain of any
    domain in the ALLOWED_DOMAINS list. For example, 'n.news.naver.com'
    is accepted because it is a subdomain of 'news.naver.com'.

    Args:
        url: The URL to validate.

    Returns:
        True if the domain is allowed, False if blocked or invalid.
    """
    parsed = urlparse(url)
    hostname = parsed.hostname

    if hostname is None:
        print(f"[수집] 오류: URL에서 도메인 추출 실패 - {url}")
        return False

    for allowed_domain in ALLOWED_DOMAINS:
        if hostname == allowed_domain or hostname.endswith(f".{allowed_domain}"):
            return True

    print(f"[수집] 오류: 허용되지 않은 도메인 - {hostname} (URL: {url})")
    return False


def _build_search_url(query: str, start_date: str, end_date: str) -> str:
    """Build a Naver News search URL.

    Args:
        query: Search query string (Korean text, will be URL-encoded).
        start_date: Start date in 'YYYY.MM.DD' format.
        end_date: End date in 'YYYY.MM.DD' format.

    Returns:
        Complete Naver News search URL with all required parameters.
    """
    encoded_query = quote(query)
    url = (
        f"https://search.naver.com/search.naver"
        f"?where=news"
        f"&query={encoded_query}"
        f"&sort=1"
        f"&ds={start_date}"
        f"&de={end_date}"
    )
    return url


def _parse_naver_date(text: str, reference_time: datetime | None = None) -> str:
    """Parse Naver's date/time text into a standardized string.

    Handles two formats:
        1. Relative: "N초 전" (seconds), "N분 전" (minutes), "N시간 전" (hours), "N일 전" (days)
        2. Absolute: "YYYY.MM.DD." (trailing dot optional)

    Args:
        text: Raw date/time text from Naver search results.
        reference_time: Reference datetime for relative calculations.
                       Defaults to datetime.now() if None.

    Returns:
        Date string in 'YYYY-MM-DD HH:MM' format.
        Returns 'YYYY-MM-DD 00:00' for absolute dates (time unknown).
        Returns empty string if parsing fails.
    """
    if reference_time is None:
        reference_time = datetime.now()

    text = text.strip()

    # Pattern 0: "N초 전" (N seconds ago)
    m = re.match(r'(\d+)초\s*전', text)
    if m:
        dt = reference_time - timedelta(seconds=int(m.group(1)))
        return dt.strftime('%Y-%m-%d %H:%M')

    # Pattern 1: "N분 전" (N minutes ago)
    m = re.match(r'(\d+)분\s*전', text)
    if m:
        dt = reference_time - timedelta(minutes=int(m.group(1)))
        return dt.strftime('%Y-%m-%d %H:%M')

    # Pattern 2: "N시간 전" (N hours ago)
    m = re.match(r'(\d+)시간\s*전', text)
    if m:
        dt = reference_time - timedelta(hours=int(m.group(1)))
        return dt.strftime('%Y-%m-%d %H:%M')

    # Pattern 3: "N일 전" (N days ago)
    m = re.match(r'(\d+)일\s*전', text)
    if m:
        dt = reference_time - timedelta(days=int(m.group(1)))
        return dt.strftime('%Y-%m-%d %H:%M')

    # Pattern 4: "YYYY.MM.DD." (trailing dot optional)
    m = re.match(r'(\d{4})\.(\d{2})\.(\d{2})\.?', text)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)} 00:00"

    # Unparseable
    return ""


def _parse_search_results(html: str) -> list[dict]:
    """Parse Naver News search result HTML into a list of article dicts.

    Uses stable CSS selectors based on data-heatmap-target attributes.
    Only includes articles that have a Naver News URL (news.naver.com)
    via the data-heatmap-target='.nav' link. Articles without this link
    are external-only and are skipped.

    Args:
        html: Raw HTML string of the search results page.

    Returns:
        List of article dicts, each with 5 fields:
        title (str), press (str), published_at (str), url (str), snippet (str).
        Returns empty list on parse failure or empty input.
    """
    soup = BeautifulSoup(html, "html.parser")
    articles: list[dict] = []

    # Find all title links (most stable selector)
    title_links = soup.select('a[data-heatmap-target=".tit"]')

    for title_link in title_links:
        try:
            # Navigate to article container
            article_block = title_link.find_parent(
                "div",
                class_=lambda c: c and "n8_DDlCjHxLYRO50CY50" in c
            )
            if not article_block:
                # Fallback: navigate up through sds-comps-vertical-layout
                article_block = title_link.find_parent(
                    "div",
                    class_=lambda c: c and "sds-comps-full-layout" in c
                                     and "sds-comps-vertical-layout" in c
                )
            if not article_block:
                continue

            # Extract Naver News URL (MUST exist)
            nav_link = article_block.select_one('a[data-heatmap-target=".nav"]')
            if not nav_link:
                # No Naver News link - skip this article
                continue
            naver_url = nav_link.get("href", "")

            # Validate that the URL is actually a news.naver.com URL
            parsed_url = urlparse(naver_url)
            if not parsed_url.hostname or not (
                parsed_url.hostname == "news.naver.com"
                or parsed_url.hostname.endswith(".news.naver.com")
            ):
                continue

            # Extract title
            title_span = title_link.select_one("span")
            title = title_span.get_text(strip=True) if title_span else title_link.get_text(strip=True)

            # Extract press name
            prof_links = article_block.select('a[data-heatmap-target=".prof"]')
            press = ""
            for prof_link in prof_links:
                inner_span = prof_link.select_one("span")
                if inner_span:
                    candidate = inner_span.get_text(strip=True)
                    if candidate:
                        press = candidate
                        break

            # Extract date/time from profile-info-subtext elements
            published_at = ""
            subtext_elements = article_block.select(".sds-comps-profile-info-subtext")
            for subtext_el in subtext_elements:
                text = subtext_el.get_text(strip=True)
                # Skip "네이버뉴스" link text
                if text == "네이버뉴스":
                    continue
                # Check if this is a time/date string (not newspaper section info)
                if (re.match(r'(\d+)(초|분|시간|일)\s*전', text)
                        or re.match(r'\d{4}\.\d{2}\.\d{2}', text)):
                    published_at = _parse_naver_date(text)
                    break

            # Extract snippet
            body_link = article_block.select_one('a[data-heatmap-target=".body"]')
            snippet = ""
            if body_link:
                snippet = body_link.get_text(strip=True)
                if len(snippet) > SNIPPET_MAX_LENGTH:
                    snippet = snippet[:SNIPPET_MAX_LENGTH]

            # Build article dict
            article = {
                "title": title,
                "press": press,
                "published_at": published_at,
                "url": naver_url,
                "snippet": snippet,
            }
            articles.append(article)

        except Exception:
            # Silently skip articles that fail to parse
            continue

    return articles


def crawl(country1: str, country2: str) -> list[dict]:
    """Crawl Naver News for articles about a conflict between two countries.

    Builds 3 search queries from QUERY_TEMPLATES, executes them sequentially
    with random delays between requests, parses the HTML results, and returns
    a deduplicated list of article dicts.

    Args:
        country1: First country name (e.g., "이스라엘").
        country2: Second country name (e.g., "이란").

    Returns:
        Deduplicated list of article dicts (5 fields each).
        Returns empty list if all queries fail.
    """
    today = datetime.now()
    start_date_dt = today - timedelta(days=SEARCH_DAYS)
    start_date = start_date_dt.strftime("%Y.%m.%d")
    end_date = today.strftime("%Y.%m.%d")

    all_articles_by_url: dict[str, dict] = {}

    for i, template in enumerate(QUERY_TEMPLATES, start=1):
        query = template.format(c1=country1, c2=country2)

        # Build URL
        search_url = _build_search_url(query, start_date, end_date)

        # CRITICAL: Domain validation BEFORE request
        if not validate_url(search_url):
            print(f"쿼리 '{query}' 수집 실패 - 건너뜀")
            continue

        # Send HTTP request
        try:
            response = requests.get(
                search_url,
                headers=HTTP_HEADERS,
                timeout=REQUEST_TIMEOUT,
            )
        except requests.RequestException:
            print(f"쿼리 '{query}' 수집 실패 - 건너뜀")
            time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))
            continue

        # Check HTTP status
        if response.status_code != 200:
            print(f"쿼리 '{query}' 수집 실패 - 건너뜀")
            time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))
            continue

        # Parse HTML
        try:
            parsed_articles = _parse_search_results(response.text)
        except Exception:
            print("페이지 파싱 실패 - 네이버 구조 변경 가능성")
            time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))
            continue

        if not parsed_articles and response.status_code == 200:
            # Only warn about structure change if HTML contains article-like elements
            # but parsing returned nothing (distinguishes "no results" from "parse failure")
            if 'data-heatmap-target' in response.text or 'sds-comps' in response.text:
                print("페이지 파싱 실패 - 네이버 구조 변경 가능성")

        # Add to collection (URL-based dedup via dict key)
        for article in parsed_articles:
            url = article["url"]
            if url not in all_articles_by_url:
                all_articles_by_url[url] = article

        count = len(parsed_articles)
        print(f"[수집] 쿼리 {i}/3: '{query}' - {count}건 수집")

        # Rate limiting: sleep between requests (skip after last query)
        if i < len(QUERY_TEMPLATES):
            time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))

    # Deduplicated results
    unique_articles = list(all_articles_by_url.values())
    print(f"[정제] 중복 제거 후 총 {len(unique_articles)}건")

    return unique_articles

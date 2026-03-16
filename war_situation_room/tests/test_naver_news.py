"""
Tests for war_situation_room/crawler/naver_news.py - Naver News Crawler Module.

Validates validate_url, _build_search_url, _parse_search_results, and crawl,
including domain validation, URL construction, HTML parsing, deduplication,
and article schema conformance.
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pytest


# ---------------------------------------------------------------------------
# HTML fixture for parse tests
# ---------------------------------------------------------------------------

NAVER_SEARCH_HTML_FIXTURE = """
<div class="sds-comps-full-layout sds-comps-vertical-layout n8_DDlCjHxLYRO50CY50">
  <a data-heatmap-target=".tit" href="https://hankookilbo.com/external/article/123">
    <span>Test Article Title About Bombing</span>
  </a>
  <a data-heatmap-target=".prof" href="https://news.naver.com/press/001">
    <span>\ud55c\uad6d\uc77c\ubcf4</span>
  </a>
  <div class="sds-comps-profile-info-subtext">2026.03.01.</div>
  <a data-heatmap-target=".nav" href="https://n.news.naver.com/article/001/0001234567">
    <span>\ub124\uc774\ubc84\ub274\uc2a4</span>
  </a>
  <a data-heatmap-target=".body" href="https://n.news.naver.com/article/001/0001234567">
    <span>This is a test snippet for the article about recent events in the region.</span>
  </a>
</div>

<div class="sds-comps-full-layout sds-comps-vertical-layout n8_DDlCjHxLYRO50CY50">
  <a data-heatmap-target=".tit" href="https://another.com/article/456">
    <span>Second Article Title About Missile Strike</span>
  </a>
  <a data-heatmap-target=".prof" href="https://news.naver.com/press/002">
    <span>\uc870\uc120\uc77c\ubcf4</span>
  </a>
  <div class="sds-comps-profile-info-subtext">3\uc2dc\uac04 \uc804</div>
  <a data-heatmap-target=".nav" href="https://n.news.naver.com/article/002/0009876543">
    <span>\ub124\uc774\ubc84\ub274\uc2a4</span>
  </a>
  <a data-heatmap-target=".body" href="https://n.news.naver.com/article/002/0009876543">
    <span>Detailed snippet about the missile attack situation.</span>
  </a>
</div>

<div class="sds-comps-full-layout sds-comps-vertical-layout n8_DDlCjHxLYRO50CY50">
  <a data-heatmap-target=".tit" href="https://external.com/article/789">
    <span>External Only Article Without Naver Link</span>
  </a>
  <a data-heatmap-target=".prof" href="https://external.com/press">
    <span>External Press</span>
  </a>
  <div class="sds-comps-profile-info-subtext">2026.03.02.</div>
  <a data-heatmap-target=".body" href="https://external.com/article/789">
    <span>This article has no nav link and should be skipped.</span>
  </a>
</div>
"""


# ---------------------------------------------------------------------------
# Tests for validate_url
# ---------------------------------------------------------------------------

class TestValidateUrl:
    """Tests for validate_url function."""

    def test_accepts_search_naver_com(self):
        from war_situation_room.crawler.naver_news import validate_url
        assert validate_url("https://search.naver.com/search.naver?query=test") is True

    def test_accepts_news_naver_com(self):
        from war_situation_room.crawler.naver_news import validate_url
        assert validate_url("https://news.naver.com/article/123") is True

    def test_accepts_subdomain_of_news_naver(self):
        """n.news.naver.com is a subdomain of news.naver.com and should be allowed."""
        from war_situation_room.crawler.naver_news import validate_url
        assert validate_url("https://n.news.naver.com/article/001/0001234567") is True

    def test_rejects_google_com(self):
        from war_situation_room.crawler.naver_news import validate_url
        assert validate_url("https://www.google.com/search?q=test") is False

    def test_rejects_empty_string(self):
        from war_situation_room.crawler.naver_news import validate_url
        assert validate_url("") is False

    def test_rejects_random_domain(self):
        from war_situation_room.crawler.naver_news import validate_url
        assert validate_url("https://evil-site.com/phishing") is False

    def test_rejects_naver_without_news(self):
        """naver.com alone (without search. or news. prefix) should be rejected."""
        from war_situation_room.crawler.naver_news import validate_url
        assert validate_url("https://www.naver.com") is False


# ---------------------------------------------------------------------------
# Tests for _build_search_url
# ---------------------------------------------------------------------------

class TestBuildSearchUrl:
    """Tests for _build_search_url function."""

    def test_url_contains_where_news(self):
        from war_situation_room.crawler.naver_news import _build_search_url
        url = _build_search_url("test query", "2026.02.14", "2026.03.16")
        assert "where=news" in url

    def test_url_contains_sort_1(self):
        from war_situation_room.crawler.naver_news import _build_search_url
        url = _build_search_url("test query", "2026.02.14", "2026.03.16")
        assert "sort=1" in url

    def test_url_contains_date_range(self):
        from war_situation_room.crawler.naver_news import _build_search_url
        url = _build_search_url("test", "2026.02.14", "2026.03.16")
        assert "ds=2026.02.14" in url
        assert "de=2026.03.16" in url

    def test_url_starts_with_correct_base(self):
        from war_situation_room.crawler.naver_news import _build_search_url
        url = _build_search_url("test", "2026.02.14", "2026.03.16")
        assert url.startswith("https://search.naver.com/search.naver")

    def test_url_encodes_korean_query(self):
        """Korean query text must be URL-encoded."""
        from war_situation_room.crawler.naver_news import _build_search_url
        url = _build_search_url("\uc774\uc2a4\ub77c\uc5d8 \uc774\ub780 \uc804\uc7c1",
                                "2026.02.14", "2026.03.16")
        # The raw Korean characters should NOT appear in the URL
        assert "\uc804\uc7c1" not in url  # 전쟁 should be encoded
        assert "query=" in url


# ---------------------------------------------------------------------------
# Tests for _parse_search_results
# ---------------------------------------------------------------------------

class TestParseSearchResults:
    """Tests for _parse_search_results function."""

    def test_extracts_articles_from_html_fixture(self):
        """Should extract articles that have nav links from the fixture HTML."""
        from war_situation_room.crawler.naver_news import _parse_search_results
        articles = _parse_search_results(NAVER_SEARCH_HTML_FIXTURE)
        # The fixture has 3 article blocks, but the 3rd has no nav link
        # so only 2 should be extracted
        assert len(articles) == 2

    def test_article_has_5_required_fields(self):
        from war_situation_room.crawler.naver_news import _parse_search_results
        articles = _parse_search_results(NAVER_SEARCH_HTML_FIXTURE)
        assert len(articles) > 0
        required_keys = {"title", "press", "published_at", "url", "snippet"}
        for article in articles:
            assert set(article.keys()) == required_keys, (
                f"Article dict has keys {set(article.keys())}, expected {required_keys}"
            )

    def test_extracts_title_text(self):
        from war_situation_room.crawler.naver_news import _parse_search_results
        articles = _parse_search_results(NAVER_SEARCH_HTML_FIXTURE)
        titles = [a["title"] for a in articles]
        assert "Test Article Title About Bombing" in titles

    def test_extracts_press_name(self):
        from war_situation_room.crawler.naver_news import _parse_search_results
        articles = _parse_search_results(NAVER_SEARCH_HTML_FIXTURE)
        press_names = [a["press"] for a in articles]
        assert "\ud55c\uad6d\uc77c\ubcf4" in press_names  # 한국일보

    def test_extracts_naver_news_url_not_external(self):
        """URL must be from news.naver.com, not from external press sites."""
        from war_situation_room.crawler.naver_news import _parse_search_results
        articles = _parse_search_results(NAVER_SEARCH_HTML_FIXTURE)
        for article in articles:
            assert "news.naver.com" in article["url"], (
                f"URL '{article['url']}' is not from news.naver.com"
            )

    def test_skips_articles_without_nav_link(self):
        """Articles without data-heatmap-target='.nav' must be skipped."""
        from war_situation_room.crawler.naver_news import _parse_search_results
        articles = _parse_search_results(NAVER_SEARCH_HTML_FIXTURE)
        urls = [a["url"] for a in articles]
        # The external-only article should not appear
        for url in urls:
            assert "external.com" not in url

    def test_empty_html_returns_empty_list(self):
        from war_situation_room.crawler.naver_news import _parse_search_results
        articles = _parse_search_results("")
        assert articles == []

    def test_snippet_truncated_to_max_length(self):
        """Snippet must be truncated to <= 200 characters (SNIPPET_MAX_LENGTH)."""
        from war_situation_room.crawler.naver_news import _parse_search_results

        # Create HTML with a very long snippet
        long_text = "A" * 500
        html = f"""
        <div class="sds-comps-full-layout sds-comps-vertical-layout n8_DDlCjHxLYRO50CY50">
          <a data-heatmap-target=".tit" href="https://ext.com/1">
            <span>Long Snippet Test</span>
          </a>
          <a data-heatmap-target=".prof" href="https://news.naver.com/press/001">
            <span>TestPress</span>
          </a>
          <div class="sds-comps-profile-info-subtext">2026.03.01.</div>
          <a data-heatmap-target=".nav" href="https://n.news.naver.com/article/001/long">
            <span>nav</span>
          </a>
          <a data-heatmap-target=".body" href="https://n.news.naver.com/article/001/long">
            <span>{long_text}</span>
          </a>
        </div>
        """
        articles = _parse_search_results(html)
        assert len(articles) == 1
        assert len(articles[0]["snippet"]) <= 200


# ---------------------------------------------------------------------------
# Tests for crawl
# ---------------------------------------------------------------------------

class TestCrawl:
    """Tests for crawl function."""

    def test_crawl_returns_list_of_dicts(self, monkeypatch):
        """crawl must return a list of dicts, even if empty."""
        from war_situation_room.crawler import naver_news

        # Mock requests.get to avoid actual network calls
        class MockResponse:
            status_code = 200
            text = NAVER_SEARCH_HTML_FIXTURE

        monkeypatch.setattr("war_situation_room.crawler.naver_news.requests.get",
                            lambda *args, **kwargs: MockResponse())
        # Remove sleep to speed up test
        monkeypatch.setattr("war_situation_room.crawler.naver_news.time.sleep",
                            lambda _: None)

        result = naver_news.crawl("A", "B")
        assert isinstance(result, list)
        for item in result:
            assert isinstance(item, dict)

    def test_crawl_each_article_has_5_fields(self, monkeypatch):
        """Each article dict must have exactly 5 fields."""
        from war_situation_room.crawler import naver_news

        class MockResponse:
            status_code = 200
            text = NAVER_SEARCH_HTML_FIXTURE

        monkeypatch.setattr("war_situation_room.crawler.naver_news.requests.get",
                            lambda *args, **kwargs: MockResponse())
        monkeypatch.setattr("war_situation_room.crawler.naver_news.time.sleep",
                            lambda _: None)

        result = naver_news.crawl("A", "B")
        expected_keys = {"title", "press", "published_at", "url", "snippet"}
        for article in result:
            assert set(article.keys()) == expected_keys

    def test_crawl_url_deduplication(self, monkeypatch):
        """Same URL from different queries should result in only 1 entry."""
        from war_situation_room.crawler import naver_news

        # All 3 queries return the same HTML with the same URLs
        class MockResponse:
            status_code = 200
            text = NAVER_SEARCH_HTML_FIXTURE

        monkeypatch.setattr("war_situation_room.crawler.naver_news.requests.get",
                            lambda *args, **kwargs: MockResponse())
        monkeypatch.setattr("war_situation_room.crawler.naver_news.time.sleep",
                            lambda _: None)

        result = naver_news.crawl("A", "B")
        # Despite 3 queries returning the same articles, URLs should be unique
        urls = [a["url"] for a in result]
        assert len(urls) == len(set(urls)), "Duplicate URLs found after dedup"

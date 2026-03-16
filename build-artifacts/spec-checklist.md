# Specification Checklist — WarTimeline Monitoring System

> Extracted from PRD v1.0.0 (2026-03-15). Every implementable specification is listed as a checkbox item, organized by module.

---

## Module 1: `config.py` — Central Configuration

### 1.1 Constants: Search Scope

- [ ] `SEARCH_DAYS`: `30` (integer — how many days back from today to search)

### 1.2 Constants: Paths

- [ ] `OUTPUT_DIR`: `"output"` (string — root directory for result storage)

### 1.3 Constants: Crawling — ALLOWED_DOMAINS (2 entries)

- [ ] `ALLOWED_DOMAINS`: list containing exactly 2 entries:
  1. `"search.naver.com"`
  2. `"news.naver.com"`

### 1.4 Constants: Crawling — Request Timing

- [ ] `REQUEST_DELAY_MIN`: `1.0` (float — seconds)
- [ ] `REQUEST_DELAY_MAX`: `2.5` (float — seconds)
- [ ] `REQUEST_TIMEOUT`: `10` (integer — seconds)

### 1.5 Constants: HTTP_HEADERS (3 key-value pairs)

- [ ] `HTTP_HEADERS`: dict containing exactly 3 entries:
  1. `"User-Agent"`: `"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"`
  2. `"Referer"`: `"https://search.naver.com"`
  3. `"Accept-Language"`: `"ko-KR,ko;q=0.9"`

### 1.6 Constants: QUERY_TEMPLATES (3 templates)

- [ ] `QUERY_TEMPLATES`: list containing exactly 3 format strings:
  1. `"{c1} {c2} 전쟁"`
  2. `"{c1} {c2} 공격"`
  3. `"{c1} {c2} 교전"`

### 1.7 Constants: WAR_START_KEYWORDS (5 keywords)

- [ ] `WAR_START_KEYWORDS`: list containing exactly 5 keywords:
  1. `"전쟁 시작"`
  2. `"교전 시작"`
  3. `"침공"`
  4. `"선전포고"`
  5. `"전면전"`

### 1.8 Constants: EVENT_KEYWORDS (17 keywords)

- [ ] `EVENT_KEYWORDS`: list containing exactly 17 keywords:
  1. `"폭격"`
  2. `"미사일"`
  3. `"드론"`
  4. `"공습"`
  5. `"포격"`
  6. `"침투"`
  7. `"격추"`
  8. `"교전"`
  9. `"사상자"`
  10. `"사망"`
  11. `"피해"`
  12. `"반격"`
  13. `"보복"`
  14. `"진격"`
  15. `"후퇴"`
  16. `"점령"`
  17. `"탈환"`

### 1.9 Constants: EVENT_TYPES (5 types)

- [ ] `EVENT_TYPES`: list containing exactly 5 types:
  1. `"공격"`
  2. `"반격"`
  3. `"방어"`
  4. `"협상"`
  5. `"기타"`

### 1.10 Constants: Snippet

- [ ] `SNIPPET_MAX_LENGTH`: `200` (integer — max characters for article snippet)

### 1.11 Cross-Module Dependency

- [ ] `config.py` has NO imports from other project modules (it is the root dependency)
- [ ] ALL other modules (`main.py`, `crawler/naver_news.py`, `analyzer/war_start.py`, `analyzer/timeline_builder.py`, `storage/result_manager.py`) import from `config.py`

---

## Module 2: `main.py` — CLI Entry Point

### 2.1 Input Modes

- [ ] Argument mode: accepts `--country1` and `--country2` CLI flags
- [ ] Conversation mode: sequential prompts when no arguments provided
  - Prompt 1: `"첫 번째 국가를 입력하세요: "`
  - Prompt 2: `"두 번째 국가를 입력하세요: "`
- [ ] `--refresh` flag: forces re-collection, ignoring existing results

### 2.2 Pipeline Flow

- [ ] Step 1: `check_existing(country1, country2)` — check for prior results
- [ ] Step 2a (if exists, no `--refresh`): load existing results, display summary, prompt `"업데이트하시겠습니까? (y/n)"`
- [ ] Step 2b (if not exists, or `--refresh`, or user says "y"): proceed to crawling
- [ ] Step 3: Call crawler — `crawl(country1, country2)` — returns `raw_articles`
- [ ] Step 4: Call war start analyzer — `infer_war_start(raw_articles)` — returns inference result
- [ ] Step 5: Call timeline builder — `build_timeline(raw_articles, inferred_war_start_date, country1, country2)` — returns timeline events (SPEC DEVIATION: country params added for actor/target determination per implementation-design.md §7)
- [ ] Step 6: Call result manager — `save_result(country1, country2, data)` — saves 4 files
- [ ] Step 7: Output `report.md` content to console

### 2.3 Console Progress Logs

- [ ] `"[수집] 쿼리 {n}/3: '{query}' — {count}건 수집"` for each query
- [ ] `"[정제] 중복 제거 후 총 {count}건"` after dedup
- [ ] `"[분석] 전쟁 시작 추론: {date} (근거 언론사 {count}개)"` after war start inference
- [ ] `"[분석] 이벤트 기사 추출: {count}건"` after event extraction
- [ ] `"[분석] 타임라인 구성: {count}개 이벤트"` after timeline construction
- [ ] `"[저장] output/{c1}_vs_{c2}/ 에 저장 완료"` after save
- [ ] `"[보고서] report.md 생성 완료"` after report generation

### 2.4 Idempotency

- [ ] Same country pair re-execution preserves existing results
- [ ] Shows existing `metadata.json` last run timestamp
- [ ] Only re-collects when user confirms or `--refresh` is set

### 2.5 Cross-Module Dependencies

- [ ] Imports from: `config`, `crawler.naver_news`, `analyzer.war_start`, `analyzer.timeline_builder`, `storage.result_manager`

---

## Module 3: `crawler/naver_news.py` — Naver News Crawler

### 3.1 Function Signature

- [ ] `crawl(country1: str, country2: str) -> list[dict]`
  - Returns list of article dicts (schema per 3.4)

### 3.2 Domain Validation

- [ ] Before EVERY `requests.get()` call: parse URL -> check domain against `ALLOWED_DOMAINS`
- [ ] On domain validation failure: abort request + log error (do NOT send HTTP request)

### 3.3 Search URL Construction

- [ ] Base URL: `https://search.naver.com/search.naver?where=news&query={query}&sort=1&ds={start}&de={end}`
- [ ] `sort=1`: newest first
- [ ] `ds`/`de` date format: `YYYY.MM.DD` (e.g., `2026.02.13`)
- [ ] Date range: today minus `SEARCH_DAYS` (30 days) to today

### 3.4 Article Schema (5 fields)

- [ ] `title`: `string` — article title
- [ ] `press`: `string` — publisher name
- [ ] `published_at`: `string` — publish datetime (`YYYY-MM-DD HH:MM` or relative time)
- [ ] `url`: `string` — Naver News internal URL only (no external publisher URLs)
- [ ] `snippet`: `string` — first 200 characters of body text (from search result snippet)

### 3.5 Query Strategy

- [ ] Execute 3 queries sequentially using `QUERY_TEMPLATES` from `config.py`
- [ ] After all 3 queries complete: URL-based deduplication (use URL as dict key for natural dedup)

### 3.6 HTTP Configuration

- [ ] Use `HTTP_HEADERS` from `config.py` (all 3 headers) on every request
- [ ] `timeout=10` (from `REQUEST_TIMEOUT`) on every request
- [ ] Non-200 responses: skip (no retry)

### 3.7 Safety: Rate Limiting

- [ ] Between requests: `time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))` i.e., `random.uniform(1.0, 2.5)` seconds

### 3.8 Parsing

- [ ] Use `BeautifulSoup` (from `beautifulsoup4`) for HTML parsing
- [ ] Snippet max length: 200 characters (`SNIPPET_MAX_LENGTH` from config)

### 3.9 URL Filtering

- [ ] Only store URLs with `news.naver.com` domain (filter out individual publisher URLs from search results)

### 3.10 Cross-Module Dependencies

- [ ] Imports from: `config`
- [ ] External dependencies: `requests`, `beautifulsoup4`

---

## Module 4: `analyzer/war_start.py` — War Start Date Inference

### 4.1 Function Signature

- [ ] `infer_war_start(raw_articles: list[dict]) -> dict`
  - Returns dict with keys: `inferred_date`, `confidence`, `basis_articles`

### 4.2 Inference Logic

- [ ] Step 1: Filter articles matching any keyword in `WAR_START_KEYWORDS` (5 keywords) in title or snippet
- [ ] Step 2: Group matched articles by date
- [ ] Step 3: Count unique publishers (press) per date
- [ ] Step 4: Select date with most publishers as `inferred_date`
- [ ] Step 5: Tie-breaking rule — if multiple dates have same publisher count, pick the EARLIEST date

### 4.3 Output Schema

- [ ] `inferred_date`: ISO format string `YYYY-MM-DD`
- [ ] `confidence`: integer — number of unique publishers on the inferred date
- [ ] `basis_articles`: list of up to 5 articles (title + URL) used as evidence

### 4.4 Edge Case: No Matches

- [ ] If 0 articles match keywords: return inference failure
- [ ] User-facing message: `"전쟁 시작 시점 추론 불가 — 전체 기사로 타임라인 구성"` (PRD section 6.2)
- [ ] When inference fails: timeline builder uses ALL articles (no date filtering)

### 4.5 Design Rationale

- [ ] Uses deterministic keyword matching + statistical aggregation (NOT AI inference) — P1 hallucination containment

### 4.6 Cross-Module Dependencies

- [ ] Imports from: `config`

---

## Module 5: `analyzer/timeline_builder.py` — Timeline Construction

### 5.1 Function Signature

- [ ] `build_timeline(raw_articles: list[dict], inferred_war_start_date: str | None, country1: str, country2: str) -> list[dict]`
  - Returns list of event dicts (schema per 5.3)
  - SPEC DEVIATION: `country1`, `country2` params added for actor/target determination (justified in implementation-design.md §7.5)

### 5.2 Filtering

- [ ] If `inferred_war_start_date` is provided: only include articles published ON or AFTER that date
- [ ] If `inferred_war_start_date` is None (inference failed): use ALL articles

### 5.3 Event Schema (8 fields)

- [ ] `date`: `string` — event date
- [ ] `time`: `string` — event time
- [ ] `actor`: `string` — attacking/acting party
- [ ] `target`: `string` — target party
- [ ] `event_type`: `string` — one of the 5 EVENT_TYPES
- [ ] `summary`: `string` — max 50 characters
- [ ] `source`: `string` — publisher name
- [ ] `url`: `string` — article URL

### 5.4 EVENT_TYPE_KEYWORD_MAP (17 keywords mapped to 5 types)

- [ ] **"공격" (Attack)** maps to 8 keywords:
  1. `"폭격"`
  2. `"미사일"`
  3. `"드론"`
  4. `"공습"`
  5. `"포격"`
  6. `"침투"`
  7. `"진격"`
  8. `"점령"`
- [ ] **"반격" (Counterattack)** maps to 3 keywords:
  1. `"반격"`
  2. `"보복"`
  3. `"탈환"`
- [ ] **"방어" (Defense)** maps to 1 keyword:
  1. `"격추"`
- [ ] **"협상" (Negotiation)** maps to 0 keywords:
  - (Reserved for future expansion — no EVENT_KEYWORDS currently map here)
- [ ] **"기타" (Other)** maps to 5 keywords:
  1. `"교전"`
  2. `"사상자"`
  3. `"사망"`
  4. `"피해"`
  5. `"후퇴"`

### 5.5 Multi-Keyword Priority Rule

- [ ] When an article contains keywords from multiple event types, assign SINGLE type by priority:
  - Priority order: `공격 > 반격 > 방어 > 기타`
  - (협상 has no keywords, so it never conflicts)

### 5.6 Sorting

- [ ] Events sorted by date in ASCENDING order (oldest first)

### 5.7 Duplicate Handling

- [ ] Same-date duplicate events: keep the one from the publisher with higher article count (prioritize by press coverage)

### 5.8 Cross-Module Dependencies

- [ ] Imports from: `config`

---

## Module 6: `storage/result_manager.py` — Result Storage

### 6.1 Storage Path

- [ ] Directory pattern: `output/{country1}_vs_{country2}/`
- [ ] Uses `OUTPUT_DIR` from `config.py` as root

### 6.2 File Composition (4 files per country pair)

- [ ] `metadata.json`
- [ ] `raw_articles.json`
- [ ] `timeline.json`
- [ ] `report.md`

### 6.3 API: 3 Functions

#### 6.3.1 `check_existing(c1: str, c2: str) -> bool`

- [ ] Checks if output directory exists AND `metadata.json` is valid
- [ ] Returns `bool`

#### 6.3.2 `load_existing(c1: str, c2: str) -> dict`

- [ ] Loads all existing results
- [ ] Returns dict with keys: `"metadata"`, `"raw_articles"`, `"timeline"`, `"report"`

#### 6.3.3 `save_result(c1: str, c2: str, data: dict) -> None`

- [ ] Saves all 4 files atomically (no partial failures)
- [ ] On save failure: atomic rollback

### 6.4 metadata.json Schema (5 fields)

- [ ] `last_run`: `string` — ISO datetime (e.g., `"2026-03-15T14:30:00"`)
- [ ] `inferred_war_start_date`: `string` — ISO date (e.g., `"2026-03-01"`)
- [ ] `total_articles_collected`: `integer` — total article count
- [ ] `queries_used`: `list[string]` — list of actual query strings used
- [ ] `date_range`: `object` with `start` (string) and `end` (string) — search date range

### 6.5 File I/O Constraints

- [ ] ALL file operations must use `encoding='utf-8'` explicitly

### 6.6 Cross-Module Dependencies

- [ ] Imports from: `config`

---

## Module 7: Report Generation (within pipeline, produces `report.md`)

### 7.1 report.md Sections (5 sections with exact headings)

- [ ] **Section 1 — Header**: `# 전쟁상황실 보고서: {c1} vs {c2}`
- [ ] **Section 2 — Meta**: Generation datetime, collection period, data source (네이버 뉴스)
- [ ] **Section 3 — War Start Inference**: Inferred date, number of basis publishers, top 3 basis article titles
- [ ] **Section 4 — Timeline**: Date-based table with columns: 날짜 / 공격주체 / 피격주체 / 이벤트 유형 / 요약 / 출처
- [ ] **Section 5 — Statistics**: Total event count, country1-led attack count, country2-led attack count

### 7.2 Statistics Detail (from US-06)

- [ ] Total event count
- [ ] Country1-led attack count
- [ ] Country2-led attack count
- [ ] Event type distribution breakdown (공격/반격/방어/협상/기타)

---

## Module 8: Error Handling (5 error cases from PRD section 6.2)

### 8.1 Exact Korean Error Messages

- [ ] **Network failure**: `"쿼리 '{query}' 수집 실패 — 건너뜀"` (skip query, proceed to next)
- [ ] **HTML parse failure**: `"페이지 파싱 실패 — 네이버 구조 변경 가능성"` (skip page)
- [ ] **Zero results collected**: `"최근 30일 내 관련 뉴스 없음"` (abort pipeline)
- [ ] **War start inference failure**: `"전쟁 시작 시점 추론 불가 — 전체 기사로 타임라인 구성"` (fallback: build timeline from all articles)
- [ ] **Save failure**: `"결과 저장 실패 — 디스크 공간/권한 확인"` (atomic rollback)

### 8.2 Additional Error Messages (from US-05)

- [ ] Network error: `"네이버 뉴스 연결 실패. 네트워크 상태를 확인하세요."`
- [ ] Search result 0: `"{country1} {country2} 관련 뉴스가 최근 30일 내 없습니다."`
- [ ] HTML parse failure: `"네이버 뉴스 페이지 구조 변경 감지. 크롤러 업데이트가 필요합니다."`

---

## Module 9: Project Infrastructure

### 9.1 Project Structure

- [ ] `war_situation_room/main.py`
- [ ] `war_situation_room/config.py`
- [ ] `war_situation_room/crawler/__init__.py`
- [ ] `war_situation_room/crawler/naver_news.py`
- [ ] `war_situation_room/analyzer/__init__.py`
- [ ] `war_situation_room/analyzer/war_start.py`
- [ ] `war_situation_room/analyzer/timeline_builder.py`
- [ ] `war_situation_room/storage/__init__.py`
- [ ] `war_situation_room/storage/result_manager.py`
- [ ] `war_situation_room/requirements.txt`

### 9.2 requirements.txt — Exactly 3 Dependencies

- [ ] `requests>=2.28.0`
- [ ] `beautifulsoup4>=4.12.0`
- [ ] `python-dateutil>=2.8.0`
- [ ] NO additional dependencies allowed

### 9.3 Runtime Constraints

- [ ] Python 3.9+
- [ ] OS: Windows, macOS, Linux
- [ ] Encoding: UTF-8 globally

---

## Cross-Module Dependency Map

```
main.py ──────> config.py
main.py ──────> crawler/naver_news.py
main.py ──────> analyzer/war_start.py
main.py ──────> analyzer/timeline_builder.py
main.py ──────> storage/result_manager.py

crawler/naver_news.py ──────> config.py
analyzer/war_start.py ──────> config.py
analyzer/timeline_builder.py ──────> config.py
storage/result_manager.py ──────> config.py
```

- [ ] `config.py` is leaf dependency (imports nothing from project)
- [ ] `main.py` is the sole orchestrator (imports all other modules)
- [ ] No circular dependencies
- [ ] No inter-module dependencies except through `config.py` and `main.py`

---

## Safety Constraints Summary

- [ ] Domain whitelist: ONLY `search.naver.com` and `news.naver.com`
- [ ] Domain validation BEFORE every HTTP request
- [ ] Rate limiting: `random.uniform(1.0, 2.5)` seconds between requests
- [ ] Timeout: `10` seconds on every request
- [ ] No retries: non-200 responses are skipped
- [ ] URL filtering: only `news.naver.com` URLs stored in articles
- [ ] Idempotency: same input preserves existing results unless `--refresh`
- [ ] Encoding: `encoding='utf-8'` on ALL file I/O
- [ ] Atomic saves: partial save failure triggers rollback
- [ ] Deterministic inference: keyword matching + statistical aggregation (no AI/LLM)

---

## VERIFICATION SUMMARY

| Specification | Expected Count | Extracted Count | Status | Items |
|---|---|---|---|---|
| **ALLOWED_DOMAINS** | 2 | 2 | PASS | `search.naver.com`, `news.naver.com` |
| **HTTP_HEADERS** | 3 key-value pairs | 3 | PASS | `User-Agent`, `Referer`, `Accept-Language` (exact values listed in section 1.5) |
| **QUERY_TEMPLATES** | 3 templates | 3 | PASS | `"{c1} {c2} 전쟁"`, `"{c1} {c2} 공격"`, `"{c1} {c2} 교전"` |
| **WAR_START_KEYWORDS** | 5 keywords | 5 | PASS | `전쟁 시작`, `교전 시작`, `침공`, `선전포고`, `전면전` |
| **EVENT_KEYWORDS** | 17 keywords | 17 | PASS | `폭격`, `미사일`, `드론`, `공습`, `포격`, `침투`, `격추`, `교전`, `사상자`, `사망`, `피해`, `반격`, `보복`, `진격`, `후퇴`, `점령`, `탈환` |
| **EVENT_TYPES** | 5 types | 5 | PASS | `공격`, `반격`, `방어`, `협상`, `기타` |
| **EVENT_TYPE_KEYWORD_MAP** | 17 keywords -> 5 types | 17 -> 5 | PASS | 공격(8): 폭격,미사일,드론,공습,포격,침투,진격,점령; 반격(3): 반격,보복,탈환; 방어(1): 격추; 협상(0): none; 기타(5): 교전,사상자,사망,피해,후퇴 |
| **Article schema** | 5 fields | 5 | PASS | `title`, `press`, `published_at`, `url`, `snippet` |
| **Event schema** | 8 fields | 8 | PASS | `date`, `time`, `actor`, `target`, `event_type`, `summary`, `source`, `url` |
| **metadata.json schema** | 5 fields | 5 | PASS | `last_run`, `inferred_war_start_date`, `total_articles_collected`, `queries_used`, `date_range` |
| **Error cases (PRD 6.2)** | 5 cases | 5 | PASS | Network failure, HTML parse failure, zero results, inference failure, save failure (exact Korean messages listed in section 8.1) |
| **result_manager API** | 3 functions | 3 | PASS | `check_existing(c1, c2) -> bool`, `load_existing(c1, c2) -> dict`, `save_result(c1, c2, data) -> None` |
| **report.md sections** | 5 sections | 5 | PASS | Header (`# 전쟁상황실 보고서: {c1} vs {c2}`), Meta, War Start Inference, Timeline table, Statistics |

### Total Specification Items Extracted

| Category | Count |
|---|---|
| config.py constants | 13 items |
| main.py specifications | 18 items |
| crawler/naver_news.py specifications | 16 items |
| analyzer/war_start.py specifications | 9 items |
| analyzer/timeline_builder.py specifications | 12 items |
| storage/result_manager.py specifications | 10 items |
| Report generation specifications | 6 items |
| Error handling specifications | 8 items |
| Project infrastructure specifications | 14 items |
| Cross-module dependencies | 4 items |
| Safety constraints | 10 items |
| **TOTAL** | **120 items** |

All 13 verification targets: **13/13 PASS**

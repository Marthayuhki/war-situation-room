# PRD: 전쟁상황실 (WarTimeline Monitoring System)

> **문서 유형**: Product Requirements Document (PRD)
> **버전**: 1.0.0
> **작성일**: 2026-03-15
> **상태**: Draft
> **대상 시스템**: AI Agentic Workflow Automation System

---

## 1. 개요 (Executive Summary)

### 1.1 제품 정의

전쟁상황실(WarTimeline Monitoring)은 **두 국가 간 무력 충돌 상황을 자동으로 수집·분석·시각화하는 AI 에이전트 기반 파이프라인**이다. 사용자가 두 국가명만 입력하면, 시스템이 네이버 뉴스에서 관련 기사를 수집하고, 전쟁 시작 시점을 추론하며, 교전 타임라인을 자동 구성하여 구조화된 보고서를 산출한다.

### 1.2 왜 만드는가 — 자동화 목적

| 문제 | 현상 | 해결 |
|------|------|------|
| **정보 과부하** | 전쟁 발발 시 수백~수천 건의 뉴스가 쏟아지며, 사람이 시간순 정리하는 데 수 시간 소요 | 에이전트가 자동 수집·분류·시간순 정렬 |
| **시점 추론의 어려움** | "전쟁이 정확히 언제 시작됐는가?"에 대한 답은 단일 기사가 아닌 다수 보도의 교차 검증으로만 가능 | 다수 언론사 보도 날짜의 통계적 추론 |
| **반복 모니터링 비용** | 상황 변화를 추적하려면 동일 검색을 반복해야 함 | 멱등 파이프라인 + 증분 업데이트 |
| **구조화 부재** | 뉴스는 비구조화 텍스트. 공격 주체/피격 대상/이벤트 유형별 분류가 자동으로 안 됨 | 키워드 기반 이벤트 분류 + 구조화 JSON |

### 1.3 AgenticWorkflow DNA 계승

이 시스템은 AgenticWorkflow의 **자식 유기체**로서, 부모의 전체 게놈을 내장한다.

```
AgenticWorkflow (부모)
    │
    ├── 절대 기준 3개 (품질 > SOT > CCP)
    ├── 3단계 구조 (Research → Planning → Implementation)
    ├── 4계층 검증 (L0 → L1 → L1.5 → L2)
    ├── P1 봉쇄 (결정론적 검증)
    ├── Safety Hook (도메인 화이트리스트 = P1의 구현체)
    ├── Adversarial Review
    ├── Decision Log
    ├── Context Preservation
    └── SOT 단일 파일 패턴
         │
         ▼
    전쟁상황실 (자식)
    ├── 절대 기준: 보고서 품질 > 수집 속도
    ├── 3단계: 뉴스 수집 → 분석/추론 → 보고서 생성
    ├── 검증: 도메인 화이트리스트 + 중복 제거 + 교차 검증
    ├── Safety: ALLOWED_DOMAINS 강제
    ├── SOT: state.yaml (또는 metadata.json)
    └── Context: 기존 결과 보존 + 증분 업데이트
```

---

## 2. 핵심 기능 (Core Features)

### 2.1 기능 맵

```mermaid
graph TB
    subgraph INPUT["입력 계층"]
        A[사용자: 국가명 2개 입력]
        B[CLI 인터페이스]
    end

    subgraph COLLECT["Phase 1: Research — 데이터 수집"]
        C[네이버 뉴스 크롤러]
        D[도메인 화이트리스트 검증]
        E[3-쿼리 순차 수집]
        F[URL 기준 중복 제거]
    end

    subgraph ANALYZE["Phase 2: Planning — 분석/추론"]
        G[전쟁 시작 시점 추론]
        H[타임라인 구성]
        I[이벤트 분류 / 구조화]
    end

    subgraph OUTPUT["Phase 3: Implementation — 산출물 생성"]
        J[raw_articles.json]
        K[timeline.json]
        L[metadata.json]
        M[report.md]
    end

    A --> B --> C
    C --> D --> E --> F
    F --> G --> H --> I
    I --> J & K & L & M
```

### 2.2 기능 상세

#### F1: CLI 인터페이스 (`main.py`)

| 속성 | 명세 |
|------|------|
| **입력 모드** | (1) 인자 모드: `--country1`, `--country2` (2) 대화 모드: 순차 프롬프트 |
| **실행 트리거** | 대화 모드에서 두 국가 입력 완료 후, "실행하라" 커맨드 또는 Enter 입력으로 파이프라인 시작 |
| **플래그** | `--refresh`: 기존 결과 무시하고 재수집 |
| **멱등성** | 동일 국가쌍 재실행 시 기존 결과 로드 → 요약 출력 → 업데이트 여부 확인 |
| **파이프라인** | `check_existing` → 분기(로드 or 수집) → 분석 → 저장 → 보고서 출력 |

#### F1.5: 설정 관리 (`config.py`)

시스템 전역 설정값을 중앙 집중 관리하는 모듈. 모든 모듈이 이 파일을 참조한다.

| 설정 카테고리 | 설정 항목 | 기본값 |
|--------------|----------|--------|
| **검색 범위** | `SEARCH_DAYS` — 오늘 기준 몇 일 전까지 검색할지 | `30` |
| **경로** | `OUTPUT_DIR` — 결과 저장 루트 디렉토리 | `"output"` |
| **크롤링** | `ALLOWED_DOMAINS` — 허용 도메인 목록 | `["search.naver.com", "news.naver.com"]` |
| **크롤링** | `REQUEST_DELAY_MIN` / `REQUEST_DELAY_MAX` — 요청 간 딜레이 범위(초) | `1.0` / `2.5` |
| **크롤링** | `REQUEST_TIMEOUT` — HTTP 요청 타임아웃(초) | `10` |
| **크롤링** | `HTTP_HEADERS` — 필수 HTTP 헤더 딕셔너리 | 하단 F2 참조 |
| **쿼리** | `QUERY_TEMPLATES` — 검색 쿼리 템플릿 리스트 | `["{c1} {c2} 전쟁", "{c1} {c2} 공격", "{c1} {c2} 교전"]` |
| **분석 — 시점 추론** | `WAR_START_KEYWORDS` — 전쟁 시작 추론용 키워드 | `["전쟁 시작", "교전 시작", "침공", "선전포고", "전면전"]` |
| **분석 — 이벤트** | `EVENT_KEYWORDS` — 교전 이벤트 추출용 키워드 17개 | 하단 F4 참조 |
| **분석 — 이벤트** | `EVENT_TYPES` — 이벤트 유형 분류 | `["공격", "반격", "방어", "협상", "기타"]` |
| **스니펫** | `SNIPPET_MAX_LENGTH` — 본문 snippet 최대 글자 수 | `200` |

#### F2: 네이버 뉴스 크롤러 (`crawler/naver_news.py`)

| 속성 | 명세 |
|------|------|
| **허용 도메인** | `search.naver.com`, `news.naver.com` (상수 `ALLOWED_DOMAINS`) |
| **도메인 검증** | 모든 `requests.get()` 호출 전 URL 파싱 → 도메인 화이트리스트 매칭 → 실패 시 요청 중단 + 오류 로그 |
| **검색 URL** | `https://search.naver.com/search.naver?where=news&query={query}&sort=1&ds={start}&de={end}` |
| **URL 파라미터** | `sort=1`: 최신순 정렬. `ds`/`de`: 검색 시작·종료 날짜 (형식: **YYYY.MM.DD**, 예: `2026.02.13`) |
| **날짜 범위** | 오늘 기준 최근 30일 (고정) |
| **쿼리 전략** | 기본 `{c1} {c2} 전쟁` + 보조 `공격`, `교전` — 3개 순차 실행 후 URL 기준 dedup |
| **파싱 도구** | `BeautifulSoup` (beautifulsoup4) — HTML 파싱 전용 |
| **수집 항목** | 제목, 언론사, 발행일시, URL (네이버 뉴스 내부 URL만), 본문 snippet 200자 |
| **HTTP 헤더** | 아래 3종 필수 (정확한 값 고정, 하단 코드 블록 참조) |
| **안전 규칙** | 요청 간 `random.uniform(1.0, 2.5)` 초 딜레이, `timeout=10`, 200 외 응답 skip |

**필수 HTTP 헤더 (정확한 값 — 변경 불가)**:
```python
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://search.naver.com",
    "Accept-Language": "ko-KR,ko;q=0.9"
}
```

#### F3: 전쟁 시작 시점 추론 (`analyzer/war_start.py`)

| 속성 | 명세 |
|------|------|
| **입력** | `raw_articles` 리스트 |
| **키워드 필터** | "전쟁 시작", "교전 시작", "침공", "선전포고", "전면전" |
| **추론 로직** | 키워드 매칭 기사 → 날짜별 언론사 수 집계 → 최다 언론사 날짜 = 추론 결과 (동점: 가장 이른 날짜) |
| **출력** | `{ inferred_date, confidence(언론사 수), basis_articles(최대 5개) }` |
| **설계 근거** | 단일 기사 의존 대신 다수 언론사 교차 검증 — 할루시네이션 봉쇄(P1) 원칙 적용 |

#### F4: 타임라인 구성 (`analyzer/timeline_builder.py`)

| 속성 | 명세 |
|------|------|
| **입력** | `raw_articles` + `inferred_war_start_date` |
| **필터링** | 전쟁 시작일 이후 기사만 |
| **이벤트 키워드** | 17개: 폭격, 미사일, 드론, 공습, 포격, 침투, 격추, 교전, 사상자, 사망, 피해, 반격, 보복, 진격, 후퇴, 점령, 탈환 |
| **이벤트 구조** | `{ date, time, actor, target, event_type, summary(50자), source, url }` |
| **event_type 분류** | 키워드 → 유형 매핑 규칙 (하단 참조) |
| **정렬** | 날짜 오름차순 |
| **중복 처리** | 동일 날짜 중복 이벤트 → 언론사 수 기준 우선 유지 |

**`event_type` 키워드 매핑 규칙**:

| event_type | 매핑 키워드 | 판별 로직 |
|------------|-----------|-----------|
| **공격** | 폭격, 미사일, 드론, 공습, 포격, 침투, 진격, 점령 | 선제적·공세적 행위 키워드 |
| **반격** | 반격, 보복, 탈환 | "반격", "보복", "탈환" 키워드 명시적 포함 |
| **방어** | 격추 | 방어적 요격 행위 |
| **협상** | (이벤트 키워드 17개에 해당 없음 — 향후 확장 예약) | — |
| **기타** | 교전, 사상자, 사망, 피해, 후퇴 | 위 4개 유형에 매핑되지 않는 나머지 |

> 하나의 기사에 복수 키워드가 포함된 경우: **공격 > 반격 > 방어 > 기타** 우선순위로 단일 유형 할당.

#### F5: 결과 관리 (`storage/result_manager.py`)

| 속성 | 명세 |
|------|------|
| **저장 경로** | `output/{country1}_vs_{country2}/` |
| **파일 구성** | `metadata.json`, `raw_articles.json`, `timeline.json`, `report.md` |
| **API** | 3개 함수: `check_existing()`, `load_existing()`, `save_result()` |
| **`check_existing(c1, c2)`** | output 디렉토리 존재 여부 + `metadata.json` 유효성으로 판단 → `bool` 반환 |
| **`load_existing(c1, c2)`** | 기존 결과 전체 로드 후 딕셔너리 반환 (`metadata`, `raw_articles`, `timeline`, `report` 키 포함) |
| **`save_result(c1, c2, data)`** | 4개 파일 일괄 원자적 저장 (부분 실패 방지) |

**`metadata.json` 스키마**:
```json
{
  "last_run": "2026-03-15T14:30:00",
  "inferred_war_start_date": "2026-03-01",
  "total_articles_collected": 89,
  "queries_used": ["이스라엘 이란 전쟁", "이스라엘 이란 공격", "이스라엘 이란 교전"],
  "date_range": {"start": "2026-02-13", "end": "2026-03-15"}
}
```

#### F6: 마크다운 보고서 생성

| 섹션 | 내용 |
|------|------|
| **헤더** | `# 전쟁상황실 보고서: {c1} vs {c2}` |
| **메타** | 생성 일시, 수집 기간, 데이터 출처(네이버 뉴스) |
| **시점 추론** | 추론 날짜, 근거 언론사 수, 근거 기사 제목 3개 |
| **타임라인** | 날짜별 테이블: 날짜 / 공격주체 / 피격주체 / 이벤트 유형 / 요약 / 출처 |
| **통계** | 총 이벤트 수, 국가별 주도 공격 수 |

---

## 3. 사용자 스토리 (User Stories)

### 3.1 핵심 사용자 페르소나

| 페르소나 | 설명 | 핵심 니즈 |
|----------|------|-----------|
| **분석가 A** | 국제정세 리서처. 특정 분쟁의 시간순 전개를 빠르게 파악해야 함 | 구조화된 타임라인 + 출처 링크 |
| **기자 B** | 뉴스 데스크 편집자. 보도 기획을 위해 기존 보도 현황을 한눈에 봐야 함 | 언론사별 보도량 + 핵심 사건 요약 |
| **학생 C** | 국제관계학 전공. 과제용으로 분쟁 타임라인이 필요함 | 마크다운 보고서 + 인용 가능한 출처 |

### 3.2 사용자 스토리 목록

#### US-01: 최초 분석 실행
> **As a** 국제정세 분석가,
> **I want to** 두 국가명만 입력하면 자동으로 전쟁 타임라인이 생성되기를,
> **So that** 수백 건의 뉴스를 수동으로 읽고 정리하는 시간을 절약할 수 있다.

**인수 조건 (Acceptance Criteria)**:
- `python main.py --country1 "이스라엘" --country2 "이란"` 실행 시 파이프라인 자동 시작
- 완료 후 `output/이스라엘_vs_이란/` 디렉토리에 4개 파일 생성
- `report.md`에 타임라인 테이블 포함
- 전체 과정에서 네이버 뉴스 외 도메인 요청 0건

#### US-02: 기존 결과 재활용
> **As a** 반복 사용자,
> **I want to** 이전에 분석한 국가쌍을 다시 실행하면 기존 결과를 보여주고 업데이트 여부를 물어보기를,
> **So that** 불필요한 크롤링을 피하고 네이버 서버에 부담을 주지 않을 수 있다.

**인수 조건**:
- 기존 결과가 있으면 요약 출력 후 "업데이트하시겠습니까? (y/n)" 프롬프트
- `--refresh` 플래그 시 확인 없이 재수집
- 기존 `metadata.json`의 마지막 실행 시각 표시

#### US-03: 전쟁 시작 시점 추론
> **As a** 편집자,
> **I want to** 시스템이 "전쟁이 언제 시작됐는가"를 자동 추론하고 근거를 제시하기를,
> **So that** 보도 기획의 기준점을 빠르게 잡을 수 있다.

**인수 조건**:
- `inferred_date`가 ISO 형식(`YYYY-MM-DD`)
- `confidence` 값이 근거 언론사 수와 일치
- `basis_articles`에 최대 5개 기사의 제목/URL 포함
- 키워드 매칭 기사가 0건이면 "추론 불가" 메시지 출력

#### US-04: 교전 타임라인 열람
> **As a** 학생,
> **I want to** 날짜순으로 정렬된 교전 이벤트 테이블을 마크다운으로 받기를,
> **So that** 과제에 바로 인용하고 출처를 달 수 있다.

**인수 조건**:
- 테이블 컬럼: 날짜 / 공격주체 / 피격주체 / 이벤트 유형 / 요약 / 출처
- 모든 이벤트에 네이버 뉴스 URL 포함
- 날짜 오름차순 정렬

#### US-05: 오류 상황 안내
> **As a** 일반 사용자,
> **I want to** 크롤링 실패, 검색 결과 없음, 파싱 오류 시 명확한 안내 메시지를 받기를,
> **So that** 원인을 이해하고 대응할 수 있다.

**인수 조건**:
- 네트워크 오류: "네이버 뉴스 연결 실패. 네트워크 상태를 확인하세요."
- 검색 결과 0건: "{country1} {country2} 관련 뉴스가 최근 30일 내 없습니다."
- HTML 파싱 실패: "네이버 뉴스 페이지 구조 변경 감지. 크롤러 업데이트가 필요합니다."

#### US-06: 교전 통계 확인
> **As a** 분석가,
> **I want to** 보고서 하단에 국가별 공격 주도 횟수와 총 이벤트 수 통계를 보기를,
> **So that** 분쟁의 전체 양상을 수치로 파악할 수 있다.

**인수 조건**:
- 총 이벤트 수 표시
- country1 주도 공격 수, country2 주도 공격 수 각각 표시
- 이벤트 유형별 분포 (공격/반격/방어/협상/기타)

---

## 4. 데이터 소스 (Data Sources)

### 4.1 단일 소스 원칙 — 절대 규칙

```
┌─────────────────────────────────────────────────────────┐
│                    데이터 소스 정책                       │
│                                                         │
│  허용: search.naver.com, news.naver.com                 │
│  금지: 그 외 모든 도메인 (구글, 다음, RSS, 개별 언론사)    │
│                                                         │
│  이 원칙은 어떤 이유로도 예외 없이 지켜져야 한다.           │
└─────────────────────────────────────────────────────────┘
```

### 4.2 데이터 수집 경로

```mermaid
sequenceDiagram
    participant User
    participant CLI as main.py
    participant Crawler as naver_news.py
    participant Naver as search.naver.com

    User->>CLI: country1, country2 입력
    CLI->>Crawler: crawl(country1, country2)

    loop 3개 쿼리 순차 실행
        Crawler->>Crawler: URL 도메인 검증 (ALLOWED_DOMAINS)
        Crawler->>Naver: GET /search.naver?where=news&query=...
        Naver-->>Crawler: HTML 응답
        Crawler->>Crawler: BeautifulSoup 파싱
        Crawler->>Crawler: sleep(random 1.0~2.5초)
    end

    Crawler->>Crawler: URL 기준 중복 제거
    Crawler-->>CLI: raw_articles 리스트 반환
```

### 4.3 수집 데이터 스키마

```json
{
  "article": {
    "title": "string — 기사 제목",
    "press": "string — 언론사명",
    "published_at": "string — 발행일시 (YYYY-MM-DD HH:MM 또는 상대시간)",
    "url": "string — 네이버 뉴스 내부 URL만 허용",
    "snippet": "string — 본문 앞 200자 (검색 결과 snippet)"
  }
}
```

### 4.4 데이터 무결성 보장 메커니즘

| 메커니즘 | 구현 위치 | 동작 |
|----------|-----------|------|
| **도메인 화이트리스트** | `naver_news.py` 상단 상수 | 요청 전 URL 파싱 → 허용 목록 매칭 → 실패 시 중단 |
| **URL 중복 제거** | 3-쿼리 합산 후 | URL을 key로 dict 사용 → 자연 dedup |
| **HTTP 상태 검증** | 각 요청 후 | 200 아니면 skip (재시도 없음) |
| **인코딩 강제** | 모든 파일 저장 | `encoding='utf-8'` 명시 |

---

## 5. 시스템 아키텍처

### 5.1 프로젝트 구조

```
war_situation_room/
├── main.py                  # 진입점 (CLI 인터페이스)
├── config.py                # 설정값 (검색 범위, 경로, 키워드 등)
├── crawler/
│   ├── __init__.py
│   └── naver_news.py        # 네이버 뉴스 전용 크롤러
├── analyzer/
│   ├── __init__.py
│   ├── war_start.py         # 전쟁 시작 시점 추론 모듈
│   └── timeline_builder.py  # 타임라인 구성 모듈
├── storage/
│   ├── __init__.py
│   └── result_manager.py    # 결과물 저장/조회 관리
├── output/
│   └── (결과 JSON 및 마크다운 파일 저장 위치)
└── requirements.txt
```

### 5.2 모듈 의존성

```mermaid
graph LR
    main --> config
    main --> crawler/naver_news
    main --> analyzer/war_start
    main --> analyzer/timeline_builder
    main --> storage/result_manager

    crawler/naver_news --> config
    analyzer/war_start --> config
    analyzer/timeline_builder --> config
    storage/result_manager --> config
```

### 5.3 의존성 (최소주의)

```
requests>=2.28.0
beautifulsoup4>=4.12.0
python-dateutil>=2.8.0
```

표준 라이브러리만으로 해결 가능한 부분은 외부 패키지를 사용하지 않는다. 위 3개 패키지 외 추가 의존성 금지.

---

## 6. 파이프라인 흐름 (End-to-End Flow)

### 6.1 정상 흐름 (Happy Path)

```mermaid
flowchart TD
    A["사용자 입력: country1, country2"] --> B{"기존 결과 존재?"}
    B -->|Yes| C["기존 결과 로드 + 요약 출력"]
    C --> D{"업데이트 할까?"}
    D -->|No| END["종료"]
    D -->|Yes| E["크롤링 시작"]
    B -->|No| E

    E --> F["쿼리 1: '{c1} {c2} 전쟁'"]
    F --> G["쿼리 2: '{c1} {c2} 공격'"]
    G --> H["쿼리 3: '{c1} {c2} 교전'"]
    H --> I["URL 중복 제거"]

    I --> J["전쟁 시작 시점 추론"]
    J --> K["타임라인 구성"]
    K --> L["결과 저장 (4개 파일)"]
    L --> M["report.md 콘솔 출력"]
    M --> END
```

### 6.2 에러 흐름

| 에러 지점 | 동작 | 사용자 메시지 |
|-----------|------|--------------|
| 네트워크 실패 | 해당 쿼리 skip, 다음 쿼리 진행 | "쿼리 '{query}' 수집 실패 — 건너뜀" |
| HTML 파싱 실패 | 해당 페이지 skip | "페이지 파싱 실패 — 네이버 구조 변경 가능성" |
| 수집 결과 0건 | 파이프라인 중단 | "최근 30일 내 관련 뉴스 없음" |
| 전쟁 시작 추론 실패 | 타임라인은 전체 기사 대상으로 구성 | "전쟁 시작 시점 추론 불가 — 전체 기사로 타임라인 구성" |
| 저장 실패 | 원자적 롤백 | "결과 저장 실패 — 디스크 공간/권한 확인" |

---

## 7. 안전 및 제약 조건 (Safety & Constraints)

### 7.1 네트워크 안전

| 규칙 | 구현 |
|------|------|
| **도메인 제한** | `ALLOWED_DOMAINS` 상수 + 요청 전 검증 함수 |
| **요청 속도 제한** | `random.uniform(1.0, 2.5)` 초 간격 |
| **타임아웃** | `timeout=10` 고정 |
| **재시도 없음** | HTTP 200 외 응답 → skip |
| **User-Agent 명시** | 봇 차단 방지용 브라우저 UA 헤더 |

### 7.2 데이터 안전

| 규칙 | 구현 |
|------|------|
| **외부 URL 수집 금지** | 검색 결과 내 개별 언론사 URL 필터링 — 네이버 뉴스 도메인 URL만 저장 |
| **멱등성** | 동일 입력 → 기존 결과 보존. `--refresh` 플래그 있을 때만 재수집 |
| **인코딩 강제** | 모든 I/O에서 `encoding='utf-8'` |

### 7.3 AgenticWorkflow 안전 계승

- **P1 봉쇄**: AI 추론이 아닌 결정론적 키워드 매칭 + 통계적 집계로 시점 추론 (할루시네이션 원천 차단)
- **Safety Hook 적용**: `block_destructive_commands.py`가 위험 명령 차단 (시스템 레벨)
- **SOT 패턴**: `metadata.json`이 실행 상태의 단일 진실 소스

---

## 8. 성공 지표 (Success Metrics)

### 8.1 기능 지표 (Functional Metrics)

| 지표 | 목표 | 측정 방법 |
|------|------|-----------|
| **파이프라인 완주율** | 95% 이상 | 입력 → 보고서 생성 완료 비율 |
| **수집 기사 수** | 쿼리당 최소 10건 (실제 뉴스 존재 시) | `raw_articles.json` 레코드 수 |
| **도메인 위반율** | 0% (절대) | 코드 내 모든 HTTP 요청의 도메인 검증 로그 |
| **중복 제거율** | 100% | URL 기준 unique 검증 |
| **멱등성 준수** | 100% | 동일 입력 재실행 시 기존 결과 보존 여부 |

### 8.2 품질 지표 (Quality Metrics)

| 지표 | 목표 | 측정 방법 |
|------|------|-----------|
| **전쟁 시작 추론 정확도** | 수동 교차 검증 대비 날짜 ±1일 이내 | 5개 이상 실제 분쟁 케이스로 검증 |
| **이벤트 분류 정밀도** | 80% 이상 (키워드 매칭 기반 한계 인정) | 수동 샘플 검증 50건 |
| **보고서 가독성** | 비전문가가 5분 내 상황 파악 가능 | 사용자 피드백 |
| **타임라인 완성도** | 주요 교전 이벤트 70% 이상 포착 | 수동 비교 검증 |

### 8.3 운영 지표 (Operational Metrics)

| 지표 | 목표 | 측정 방법 |
|------|------|-----------|
| **실행 시간** | 3분 이내 (30일 × 3쿼리) | 파이프라인 시작~종료 시간 |
| **네이버 서버 부하** | 요청 간 최소 1초 간격 | 딜레이 로그 |
| **디스크 사용량** | 국가쌍당 10MB 이내 | output 디렉토리 크기 |
| **오류 복구율** | 부분 실패 시 나머지 정상 완료 | 에러 로그 분석 |

### 8.4 DNA 유전 검증 지표

| 지표 | 검증 대상 | 방법 |
|------|-----------|------|
| **절대 기준 1 준수** | 품질 > 속도 의사결정이 코드에 반영되었는가 | 코드 리뷰: 3-쿼리 전략, 교차 검증 로직 존재 확인 |
| **절대 기준 2 준수** | SOT 패턴 적용되었는가 | `metadata.json` 단일 상태 파일 확인 |
| **절대 기준 3 준수** | CCP 프로토콜 적용되었는가 | 변경 시 의도→영향→설계 단계 수행 여부 |
| **P1 봉쇄** | 결정론적 검증이 적용되었는가 | 도메인 화이트리스트 + 키워드 매칭 = 비AI 결정론적 로직 |
| **Safety** | 위험 차단이 작동하는가 | ALLOWED_DOMAINS 검증 테스트 |

---

## 9. 비기능 요구사항 (Non-Functional Requirements)

### 9.1 성능

- 단일 쿼리 응답 대기: 최대 10초 (timeout)
- 전체 파이프라인: 3분 이내 목표
- 메모리: 수집 기사 1000건 기준 100MB 이내

### 9.2 확장성

- 검색 쿼리 추가: `config.py`에 키워드 리스트 확장으로 대응
- 이벤트 키워드 추가: `config.py`에 리스트 확장으로 대응
- 날짜 범위 변경: `config.py` 설정값 변경으로 대응

### 9.3 유지보수성

- 네이버 뉴스 HTML 구조 변경 시: `naver_news.py`만 수정하면 됨 (크롤러 격리)
- 분석 로직 변경 시: `analyzer/` 내 모듈만 수정
- 출력 형식 변경 시: `report.md` 생성 로직만 수정

### 9.4 호환성

- Python 3.9 이상
- OS: Windows, macOS, Linux
- 인코딩: UTF-8 전역

---

## 10. 향후 확장 가능성 (Future Considerations)

> 현재 범위(v1.0)에는 포함하지 않으나, 아키텍처가 수용할 수 있도록 설계 시 고려하는 항목.

| 확장 | 설명 | 아키텍처 영향 |
|------|------|--------------|
| **LLM 기반 요약** | 기사 snippet 대신 전체 본문 LLM 요약 | `analyzer/` 에 새 모듈 추가, 기존 구조 영향 없음 |
| **다국어 쿼리** | 영어 키워드 병행 검색 | `config.py` 쿼리 리스트 확장 |
| **스케줄링** | 주기적 자동 실행 (cron/scheduler) | `main.py` 위에 스케줄러 래퍼 추가 |
| **웹 UI** | 브라우저 기반 대시보드 | 별도 프론트엔드 프로젝트, API 계층 추가 |
| **알림** | 새 이벤트 감지 시 Slack/이메일 알림 | `output/` 후처리 훅 추가 |

---

## 11. 용어 정의 (Glossary)

| 용어 | 정의 |
|------|------|
| **전쟁상황실** | 이 시스템의 프로젝트명. 두 국가 간 무력 충돌을 자동 모니터링하는 파이프라인 |
| **타임라인** | 교전 이벤트를 시간순으로 정렬한 구조화된 데이터 |
| **전쟁 시작 추론** | 다수 언론사의 보도 날짜를 통계적으로 집계하여 전쟁 시작일을 결정론적으로 추론하는 로직 |
| **이벤트 기사** | 17개 교전 키워드 중 하나 이상을 포함하는 뉴스 기사 |
| **멱등성** | 동일 입력으로 반복 실행해도 부작용 없이 동일 결과를 보장하는 성질 |
| **도메인 화이트리스트** | 요청이 허용되는 도메인 목록. 이 시스템에서는 `search.naver.com`, `news.naver.com` 만 허용 |
| **SOT** | Single Source of Truth. 단일 진실 소스. 공유 상태가 단 하나의 파일에만 기록되는 패턴 |
| **P1 봉쇄** | AI 할루시네이션을 결정론적 검증으로 원천 차단하는 설계 원칙 |
| **DNA 유전** | AgenticWorkflow 부모 시스템의 설계 원칙이 자식 시스템에 구조적으로 내장되는 것 |

---

## 12. 실행 예시

### 12.1 CLI 실행

```bash
# 인자 모드
python main.py --country1 "이스라엘" --country2 "이란"

# 대화 모드
python main.py
> 첫 번째 국가를 입력하세요: 이스라엘
> 두 번째 국가를 입력하세요: 이란
> 파이프라인을 시작합니다...

# 강제 재수집
python main.py --country1 "이스라엘" --country2 "이란" --refresh
```

### 12.2 예상 출력

```
[수집] 쿼리 1/3: '이스라엘 이란 전쟁' — 47건 수집
[수집] 쿼리 2/3: '이스라엘 이란 공격' — 38건 수집
[수집] 쿼리 3/3: '이스라엘 이란 교전' — 22건 수집
[정제] 중복 제거 후 총 89건
[분석] 전쟁 시작 추론: 2026-03-01 (근거 언론사 12개)
[분석] 이벤트 기사 추출: 34건
[분석] 타임라인 구성: 28개 이벤트
[저장] output/이스라엘_vs_이란/ 에 저장 완료
[보고서] report.md 생성 완료
```

### 12.3 산출물 구조

```
output/이스라엘_vs_이란/
├── metadata.json       # { last_run, inferred_date, article_count }
├── raw_articles.json   # 89건의 원본 기사 데이터
├── timeline.json       # 28개 구조화된 이벤트
└── report.md           # 사람이 읽는 최종 보고서
```

---

## 부록 A: 구현 제약 체크리스트

구현 시 반드시 확인해야 할 항목:

- [ ] `ALLOWED_DOMAINS` 상수가 `naver_news.py` 상단에 선언되어 있는가
- [ ] 모든 `requests.get()` 호출 전 도메인 검증 함수를 거치는가
- [ ] 코드 전체에서 `search.naver.com`, `news.naver.com` 외 도메인 요청이 없는가
- [ ] 요청 간 `random.uniform(1.0, 2.5)` 딜레이가 적용되는가
- [ ] `timeout=10`이 모든 요청에 설정되어 있는가
- [ ] HTTP 헤더 3종(User-Agent, Referer, Accept-Language)이 포함되어 있는가
- [ ] 동일 국가쌍 재실행 시 기존 결과가 보존되는가
- [ ] `--refresh` 플래그가 동작하는가
- [ ] 모든 파일 저장에 `encoding='utf-8'`이 명시되어 있는가
- [ ] 외부 의존성이 `requests`, `beautifulsoup4`, `python-dateutil` 3개뿐인가
- [ ] 에러 발생 시 명확한 한국어 안내 메시지가 출력되는가
- [ ] 각 단계별 진행 로그가 콘솔에 출력되는가

---

## 부록 B: AI Agentic Workflow로서의 정체성

### B.1 왜 "Agentic"인가

이 시스템은 단순 Python 스크립트가 아니다. AgenticWorkflow 프레임워크 위에서 **에이전트 기반 자동화 파이프라인**으로 구동된다. "Agentic"이라 함은:

1. **자율 실행**: 사용자가 두 국가명만 입력하면, 이후 수집→분석→보고서 생성까지 **사람의 개입 없이** 파이프라인이 자율적으로 완주한다
2. **상태 인식**: `result_manager`가 기존 상태를 인식하고, 재수집 여부를 자율 판단한다 (멱등성)
3. **안전 자율성**: 도메인 화이트리스트가 런타임에서 자율적으로 위반을 차단한다 (Safety Hook)
4. **결정론적 추론**: 전쟁 시작 시점을 통계적 집계로 자율 추론한다 (P1 봉쇄 — AI 할루시네이션 없이)

### B.2 워크플로우 3단계 매핑

이 PRD를 `workflow.md`로 전환할 때의 구조:

```mermaid
graph TD
    subgraph ORCHESTRATOR["Orchestrator (main.py)"]
        O[파이프라인 조율 + 상태 관리]
    end

    subgraph RESEARCH["Phase 1: Research"]
        R1["Crawler Agent<br/>naver_news.py"]
        R2["도메인 검증 Guard<br/>ALLOWED_DOMAINS"]
        R1 --> R2
    end

    subgraph PLANNING["Phase 2: Planning"]
        P1["War Start Analyzer<br/>war_start.py"]
        P2["Timeline Builder<br/>timeline_builder.py"]
        P1 --> P2
    end

    subgraph IMPLEMENTATION["Phase 3: Implementation"]
        I1["Result Manager<br/>result_manager.py"]
        I2["Report Generator<br/>report.md 생성"]
        I1 --> I2
    end

    O --> RESEARCH --> PLANNING --> IMPLEMENTATION
    IMPLEMENTATION --> O
```

| AgenticWorkflow 단계 | 전쟁상황실 매핑 | 에이전트 역할 | SOT 기록 |
|----------------------|----------------|-------------|----------|
| **Research** | 네이버 뉴스 크롤링 + 원본 수집 | Crawler Agent: 3-쿼리 순차 실행, 도메인 검증, 중복 제거 | `raw_articles.json` |
| **Planning** | 시점 추론 + 이벤트 분류 + 타임라인 구성 | Analyzer Agent: 키워드 매칭, 통계적 추론, 구조화 | `timeline.json` |
| **Implementation** | 결과 저장 + 보고서 생성 | Report Agent: 원자적 저장, 마크다운 렌더링 | `report.md` + `metadata.json` |

### B.3 에이전트 자동화가 해결하는 것

| 수동 작업 | 에이전트 자동화 |
|-----------|---------------|
| 네이버 뉴스 검색 → 기사 하나씩 읽기 → 수동 정리 | Crawler Agent가 3개 쿼리를 순차 실행하고 구조화된 JSON으로 수집 |
| "전쟁이 언제 시작됐지?" → 여러 기사 교차 확인 → 사람이 판단 | Analyzer Agent가 날짜별 언론사 수 집계로 결정론적 추론 |
| 기사 읽으며 공격/반격 분류 → 시간순 정렬 → 표 작성 | Timeline Builder가 17개 키워드 매핑으로 자동 분류·정렬 |
| 워드/한글로 보고서 작성 | Report Agent가 마크다운 보고서 자동 생성 |

### B.4 Autopilot 모드 호환

이 파이프라인은 AgenticWorkflow의 Autopilot 모드와 호환되도록 설계한다:
- `(human)` 단계: CLI에서 국가명 입력 + 업데이트 확인 (2곳)
- 나머지 모든 단계: 에이전트 자율 실행
- Autopilot 모드 시: `(human)` 단계도 자동 승인 → **완전 무인 실행**

> 이 매핑은 향후 `workflow.md` 작성 시 참조용이다. 현재 문서는 PRD 범위에 한정한다.

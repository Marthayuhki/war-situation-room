# 명세 체크리스트 — WarTimeline 모니터링 시스템

> PRD v1.0.0 (2026-03-15)에서 추출. 구현 가능한 모든 명세를 모듈별 체크박스 항목으로 정리하였다.

---

## 모듈 1: `config.py` — 중앙 설정

### 1.1 상수: 검색 범위

- [ ] `SEARCH_DAYS`: `30` (정수 — 오늘 기준 과거 몇 일까지 검색할지)

### 1.2 상수: 경로

- [ ] `OUTPUT_DIR`: `"output"` (문자열 — 결과 저장 루트 디렉터리)

### 1.3 상수: 크롤링 — ALLOWED_DOMAINS (2개 항목)

- [ ] `ALLOWED_DOMAINS`: 정확히 2개 항목을 포함하는 리스트:
  1. `"search.naver.com"`
  2. `"news.naver.com"`

### 1.4 상수: 크롤링 — 요청 타이밍

- [ ] `REQUEST_DELAY_MIN`: `1.0` (실수 — 초)
- [ ] `REQUEST_DELAY_MAX`: `2.5` (실수 — 초)
- [ ] `REQUEST_TIMEOUT`: `10` (정수 — 초)

### 1.5 상수: HTTP_HEADERS (3개 키-값 쌍)

- [ ] `HTTP_HEADERS`: 정확히 3개 항목을 포함하는 딕셔너리:
  1. `"User-Agent"`: `"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"`
  2. `"Referer"`: `"https://search.naver.com"`
  3. `"Accept-Language"`: `"ko-KR,ko;q=0.9"`

### 1.6 상수: QUERY_TEMPLATES (3개 템플릿)

- [ ] `QUERY_TEMPLATES`: 정확히 3개 포맷 문자열을 포함하는 리스트:
  1. `"{c1} {c2} 전쟁"`
  2. `"{c1} {c2} 공격"`
  3. `"{c1} {c2} 교전"`

### 1.7 상수: WAR_START_KEYWORDS (5개 키워드)

- [ ] `WAR_START_KEYWORDS`: 정확히 5개 키워드를 포함하는 리스트:
  1. `"전쟁 시작"`
  2. `"교전 시작"`
  3. `"침공"`
  4. `"선전포고"`
  5. `"전면전"`

### 1.8 상수: EVENT_KEYWORDS (17개 키워드)

- [ ] `EVENT_KEYWORDS`: 정확히 17개 키워드를 포함하는 리스트:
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

### 1.9 상수: EVENT_TYPES (5개 유형)

- [ ] `EVENT_TYPES`: 정확히 5개 유형을 포함하는 리스트:
  1. `"공격"`
  2. `"반격"`
  3. `"방어"`
  4. `"협상"`
  5. `"기타"`

### 1.10 상수: 스니펫

- [ ] `SNIPPET_MAX_LENGTH`: `200` (정수 — 기사 스니펫 최대 글자 수)

### 1.11 모듈 간 의존성

- [ ] `config.py`는 프로젝트 내 다른 모듈을 임포트하지 않는다 (최하위 의존성)
- [ ] 나머지 모든 모듈(`main.py`, `crawler/naver_news.py`, `analyzer/war_start.py`, `analyzer/timeline_builder.py`, `storage/result_manager.py`)이 `config.py`를 임포트한다

---

## 모듈 2: `main.py` — CLI 진입점

### 2.1 입력 모드

- [ ] 인자 모드: `--country1`과 `--country2` CLI 플래그를 받는다
- [ ] 대화 모드: 인자가 없을 경우 순차적으로 입력을 요청한다
  - 프롬프트 1: `"첫 번째 국가를 입력하세요: "`
  - 프롬프트 2: `"두 번째 국가를 입력하세요: "`
- [ ] `--refresh` 플래그: 기존 결과를 무시하고 재수집을 강제한다

### 2.2 파이프라인 흐름

- [ ] 1단계: `check_existing(country1, country2)` — 기존 결과 존재 여부 확인
- [ ] 2a단계 (결과 존재 + `--refresh` 미설정): 기존 결과를 로드하고 요약을 표시한 뒤 `"업데이트하시겠습니까? (y/n)"` 프롬프트 출력
- [ ] 2b단계 (결과 미존재, 또는 `--refresh` 설정, 또는 사용자가 "y" 입력): 크롤링 진행
- [ ] 3단계: 크롤러 호출 — `crawl(country1, country2)` — `raw_articles` 반환
- [ ] 4단계: 전쟁 시작 분석기 호출 — `infer_war_start(raw_articles)` — 추론 결과 반환
- [ ] 5단계: 타임라인 빌더 호출 — `build_timeline(raw_articles, inferred_war_start_date)` — 타임라인 이벤트 반환
- [ ] 6단계: 결과 관리자 호출 — `save_result(country1, country2, data)` — 4개 파일 저장
- [ ] 7단계: `report.md` 내용을 콘솔에 출력

### 2.3 콘솔 진행 로그

- [ ] 각 쿼리마다 `"[수집] 쿼리 {n}/3: '{query}' — {count}건 수집"` 출력
- [ ] 중복 제거 후 `"[정제] 중복 제거 후 총 {count}건"` 출력
- [ ] 전쟁 시작 추론 후 `"[분석] 전쟁 시작 추론: {date} (근거 언론사 {count}개)"` 출력
- [ ] 이벤트 추출 후 `"[분석] 이벤트 기사 추출: {count}건"` 출력
- [ ] 타임라인 구성 후 `"[분석] 타임라인 구성: {count}개 이벤트"` 출력
- [ ] 저장 후 `"[저장] output/{c1}_vs_{c2}/ 에 저장 완료"` 출력
- [ ] 보고서 생성 후 `"[보고서] report.md 생성 완료"` 출력

### 2.4 멱등성

- [ ] 동일한 국가 쌍으로 재실행 시 기존 결과를 보존한다
- [ ] 기존 `metadata.json`의 마지막 실행 타임스탬프를 표시한다
- [ ] 사용자가 확인하거나 `--refresh`가 설정된 경우에만 재수집한다

### 2.5 모듈 간 의존성

- [ ] 임포트 대상: `config`, `crawler.naver_news`, `analyzer.war_start`, `analyzer.timeline_builder`, `storage.result_manager`

---

## 모듈 3: `crawler/naver_news.py` — 네이버 뉴스 크롤러

### 3.1 함수 시그니처

- [ ] `crawl(country1: str, country2: str) -> list[dict]`
  - 기사 딕셔너리 리스트 반환 (스키마는 3.4 참조)

### 3.2 도메인 유효성 검증

- [ ] 모든 `requests.get()` 호출 전: URL을 파싱하여 도메인이 `ALLOWED_DOMAINS`에 포함되는지 확인
- [ ] 도메인 검증 실패 시: 요청을 중단하고 에러를 로깅한다 (HTTP 요청을 보내지 않는다)

### 3.3 검색 URL 구성

- [ ] 기본 URL: `https://search.naver.com/search.naver?where=news&query={query}&sort=1&ds={start}&de={end}`
- [ ] `sort=1`: 최신순
- [ ] `ds`/`de` 날짜 형식: `YYYY.MM.DD` (예: `2026.02.13`)
- [ ] 날짜 범위: 오늘 기준 `SEARCH_DAYS`(30일) 전부터 오늘까지

### 3.4 기사 스키마 (5개 필드)

- [ ] `title`: `string` — 기사 제목
- [ ] `press`: `string` — 언론사명
- [ ] `published_at`: `string` — 게시 일시 (`YYYY-MM-DD HH:MM` 또는 상대 시간)
- [ ] `url`: `string` — 네이버 뉴스 내부 URL만 (외부 언론사 URL 불가)
- [ ] `snippet`: `string` — 본문 첫 200자 (검색 결과 스니펫 기준)

### 3.5 쿼리 전략

- [ ] `config.py`의 `QUERY_TEMPLATES`를 사용하여 3개 쿼리를 순차 실행
- [ ] 3개 쿼리 완료 후: URL 기반 중복 제거 (URL을 딕셔너리 키로 사용하여 자연스럽게 중복 제거)

### 3.6 HTTP 설정

- [ ] `config.py`의 `HTTP_HEADERS`(3개 헤더 전체)를 모든 요청에 사용
- [ ] 모든 요청에 `timeout=10` (`REQUEST_TIMEOUT` 기준) 적용
- [ ] 200이 아닌 응답: 건너뜀 (재시도 없음)

### 3.7 안전 장치: 속도 제한

- [ ] 요청 사이: `time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))` 즉, `random.uniform(1.0, 2.5)` 초 대기

### 3.8 파싱

- [ ] HTML 파싱에 `BeautifulSoup` (`beautifulsoup4` 패키지) 사용
- [ ] 스니펫 최대 길이: 200자 (config의 `SNIPPET_MAX_LENGTH` 기준)

### 3.9 URL 필터링

- [ ] `news.naver.com` 도메인의 URL만 저장 (검색 결과에서 개별 언론사 URL은 제외)

### 3.10 모듈 간 의존성

- [ ] 임포트 대상: `config`
- [ ] 외부 의존성: `requests`, `beautifulsoup4`

---

## 모듈 4: `analyzer/war_start.py` — 전쟁 시작일 추론

### 4.1 함수 시그니처

- [ ] `infer_war_start(raw_articles: list[dict]) -> dict`
  - 반환 딕셔너리 키: `inferred_date`, `confidence`, `basis_articles`

### 4.2 추론 로직

- [ ] 1단계: 제목 또는 스니펫에서 `WAR_START_KEYWORDS`(5개 키워드) 중 하나라도 포함된 기사를 필터링
- [ ] 2단계: 매칭된 기사를 날짜별로 그룹화
- [ ] 3단계: 날짜별 고유 언론사(press) 수 집계
- [ ] 4단계: 언론사 수가 가장 많은 날짜를 `inferred_date`로 선정
- [ ] 5단계: 동점 처리 규칙 — 언론사 수가 같은 날짜가 여러 개일 경우, 가장 이른 날짜를 선택

### 4.3 출력 스키마

- [ ] `inferred_date`: ISO 형식 문자열 `YYYY-MM-DD`
- [ ] `confidence`: 정수 — 추론된 날짜의 고유 언론사 수
- [ ] `basis_articles`: 근거로 사용된 기사 최대 5건의 리스트 (제목 + URL)

### 4.4 엣지 케이스: 매칭 결과 없음

- [ ] 키워드에 매칭되는 기사가 0건인 경우: 추론 실패를 반환
- [ ] 사용자 표시 메시지: `"전쟁 시작 시점 추론 불가 — 전체 기사로 타임라인 구성"` (PRD 6.2절)
- [ ] 추론 실패 시: 타임라인 빌더가 전체 기사를 사용 (날짜 필터링 없음)

### 4.5 설계 근거

- [ ] 결정론적 키워드 매칭 + 통계적 집계 방식 사용 (AI 추론이 아님) — P1 환각 억제

### 4.6 모듈 간 의존성

- [ ] 임포트 대상: `config`

---

## 모듈 5: `analyzer/timeline_builder.py` — 타임라인 구성

### 5.1 함수 시그니처

- [ ] `build_timeline(raw_articles: list[dict], inferred_war_start_date: str | None) -> list[dict]`
  - 이벤트 딕셔너리 리스트 반환 (스키마는 5.3 참조)

### 5.2 필터링

- [ ] `inferred_war_start_date`가 제공된 경우: 해당 날짜 이후(당일 포함)에 게시된 기사만 포함
- [ ] `inferred_war_start_date`가 None인 경우 (추론 실패): 전체 기사를 사용

### 5.3 이벤트 스키마 (8개 필드)

- [ ] `date`: `string` — 이벤트 날짜
- [ ] `time`: `string` — 이벤트 시간
- [ ] `actor`: `string` — 공격/행동 주체
- [ ] `target`: `string` — 대상
- [ ] `event_type`: `string` — 5개 EVENT_TYPES 중 하나
- [ ] `summary`: `string` — 최대 50자
- [ ] `source`: `string` — 언론사명
- [ ] `url`: `string` — 기사 URL

### 5.4 EVENT_TYPE_KEYWORD_MAP (17개 키워드를 5개 유형에 매핑)

- [ ] **"공격" (Attack)** 에 8개 키워드 매핑:
  1. `"폭격"`
  2. `"미사일"`
  3. `"드론"`
  4. `"공습"`
  5. `"포격"`
  6. `"침투"`
  7. `"진격"`
  8. `"점령"`
- [ ] **"반격" (Counterattack)** 에 3개 키워드 매핑:
  1. `"반격"`
  2. `"보복"`
  3. `"탈환"`
- [ ] **"방어" (Defense)** 에 1개 키워드 매핑:
  1. `"격추"`
- [ ] **"협상" (Negotiation)** 에 0개 키워드 매핑:
  - (향후 확장을 위해 예약 — 현재 매핑된 EVENT_KEYWORDS 없음)
- [ ] **"기타" (Other)** 에 5개 키워드 매핑:
  1. `"교전"`
  2. `"사상자"`
  3. `"사망"`
  4. `"피해"`
  5. `"후퇴"`

### 5.5 다중 키워드 우선순위 규칙

- [ ] 기사에 여러 이벤트 유형의 키워드가 포함된 경우, 우선순위에 따라 단일 유형을 할당한다:
  - 우선순위: `공격 > 반격 > 방어 > 기타`
  - (협상은 매핑된 키워드가 없으므로 충돌이 발생하지 않음)

### 5.6 정렬

- [ ] 이벤트를 날짜 오름차순으로 정렬 (오래된 순서부터)

### 5.7 중복 처리

- [ ] 동일 날짜의 중복 이벤트: 기사 수가 더 많은 언론사의 것을 유지 (보도량 기준 우선)

### 5.8 모듈 간 의존성

- [ ] 임포트 대상: `config`

---

## 모듈 6: `storage/result_manager.py` — 결과 저장

### 6.1 저장 경로

- [ ] 디렉터리 패턴: `output/{country1}_vs_{country2}/`
- [ ] `config.py`의 `OUTPUT_DIR`을 루트로 사용

### 6.2 파일 구성 (국가 쌍당 4개 파일)

- [ ] `metadata.json`
- [ ] `raw_articles.json`
- [ ] `timeline.json`
- [ ] `report.md`

### 6.3 API: 3개 함수

#### 6.3.1 `check_existing(c1: str, c2: str) -> bool`

- [ ] 출력 디렉터리 존재 여부와 `metadata.json` 유효성을 확인
- [ ] `bool` 반환

#### 6.3.2 `load_existing(c1: str, c2: str) -> dict`

- [ ] 기존 결과 전체를 로드
- [ ] 반환 딕셔너리 키: `"metadata"`, `"raw_articles"`, `"timeline"`, `"report"`

#### 6.3.3 `save_result(c1: str, c2: str, data: dict) -> None`

- [ ] 4개 파일을 원자적으로 저장 (부분 실패 없음)
- [ ] 저장 실패 시: 원자적 롤백

### 6.4 metadata.json 스키마 (5개 필드)

- [ ] `last_run`: `string` — ISO 일시 (예: `"2026-03-15T14:30:00"`)
- [ ] `inferred_war_start_date`: `string` — ISO 날짜 (예: `"2026-03-01"`)
- [ ] `total_articles_collected`: `integer` — 총 기사 수
- [ ] `queries_used`: `list[string]` — 실제 사용된 쿼리 문자열 리스트
- [ ] `date_range`: `object` — `start`(문자열)와 `end`(문자열)를 가진 객체 — 검색 날짜 범위

### 6.5 파일 I/O 제약

- [ ] 모든 파일 작업에 `encoding='utf-8'`을 명시적으로 지정해야 한다

### 6.6 모듈 간 의존성

- [ ] 임포트 대상: `config`

---

## 모듈 7: 보고서 생성 (파이프라인 내에서 `report.md` 생성)

### 7.1 report.md 섹션 (정확한 제목의 5개 섹션)

- [ ] **섹션 1 — 헤더**: `# 전쟁상황실 보고서: {c1} vs {c2}`
- [ ] **섹션 2 — 메타 정보**: 생성 일시, 수집 기간, 데이터 출처 (네이버 뉴스)
- [ ] **섹션 3 — 전쟁 시작 추론**: 추론된 날짜, 근거 언론사 수, 상위 3개 근거 기사 제목
- [ ] **섹션 4 — 타임라인**: 날짜별 테이블 (열: 날짜 / 공격주체 / 피격주체 / 이벤트 유형 / 요약 / 출처)
- [ ] **섹션 5 — 통계**: 총 이벤트 수, country1 주도 공격 수, country2 주도 공격 수

### 7.2 통계 세부 항목 (US-06 기준)

- [ ] 총 이벤트 수
- [ ] Country1 주도 공격 수
- [ ] Country2 주도 공격 수
- [ ] 이벤트 유형별 분포 (공격/반격/방어/협상/기타)

---

## 모듈 8: 에러 처리 (PRD 6.2절의 5개 에러 케이스)

### 8.1 정확한 한국어 에러 메시지

- [ ] **네트워크 실패**: `"쿼리 '{query}' 수집 실패 — 건너뜀"` (해당 쿼리를 건너뛰고 다음으로 진행)
- [ ] **HTML 파싱 실패**: `"페이지 파싱 실패 — 네이버 구조 변경 가능성"` (해당 페이지 건너뜀)
- [ ] **수집 결과 0건**: `"최근 30일 내 관련 뉴스 없음"` (파이프라인 중단)
- [ ] **전쟁 시작 추론 실패**: `"전쟁 시작 시점 추론 불가 — 전체 기사로 타임라인 구성"` (대체: 전체 기사로 타임라인 구성)
- [ ] **저장 실패**: `"결과 저장 실패 — 디스크 공간/권한 확인"` (원자적 롤백)

### 8.2 추가 에러 메시지 (US-05 기준)

- [ ] 네트워크 에러: `"네이버 뉴스 연결 실패. 네트워크 상태를 확인하세요."`
- [ ] 검색 결과 0건: `"{country1} {country2} 관련 뉴스가 최근 30일 내 없습니다."`
- [ ] HTML 파싱 실패: `"네이버 뉴스 페이지 구조 변경 감지. 크롤러 업데이트가 필요합니다."`

---

## 모듈 9: 프로젝트 인프라

### 9.1 프로젝트 구조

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

### 9.2 requirements.txt — 정확히 3개 의존성

- [ ] `requests>=2.28.0`
- [ ] `beautifulsoup4>=4.12.0`
- [ ] `python-dateutil>=2.8.0`
- [ ] 추가 의존성 불허

### 9.3 런타임 제약

- [ ] Python 3.9+
- [ ] OS: Windows, macOS, Linux
- [ ] 인코딩: 전역 UTF-8

---

## 모듈 간 의존성 맵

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

- [ ] `config.py`는 최하위 의존성이다 (프로젝트 내 아무것도 임포트하지 않음)
- [ ] `main.py`는 유일한 오케스트레이터이다 (다른 모든 모듈을 임포트)
- [ ] 순환 의존성 없음
- [ ] `config.py`와 `main.py`를 통한 것 외에 모듈 간 직접 의존성 없음

---

## 안전 제약 요약

- [ ] 도메인 화이트리스트: `search.naver.com`과 `news.naver.com`만 허용
- [ ] 모든 HTTP 요청 전 도메인 유효성 검증
- [ ] 속도 제한: 요청 간 `random.uniform(1.0, 2.5)` 초 대기
- [ ] 타임아웃: 모든 요청에 `10`초 적용
- [ ] 재시도 없음: 200이 아닌 응답은 건너뜀
- [ ] URL 필터링: `news.naver.com` URL만 기사에 저장
- [ ] 멱등성: 동일 입력 시 `--refresh` 없으면 기존 결과 보존
- [ ] 인코딩: 모든 파일 I/O에 `encoding='utf-8'` 적용
- [ ] 원자적 저장: 부분 저장 실패 시 롤백 수행
- [ ] 결정론적 추론: 키워드 매칭 + 통계적 집계 (AI/LLM 미사용)

---

## 검증 요약

| 명세 항목 | 예상 수 | 추출 수 | 상태 | 항목 |
|---|---|---|---|---|
| **ALLOWED_DOMAINS** | 2 | 2 | PASS | `search.naver.com`, `news.naver.com` |
| **HTTP_HEADERS** | 3개 키-값 쌍 | 3 | PASS | `User-Agent`, `Referer`, `Accept-Language` (정확한 값은 1.5절에 명시) |
| **QUERY_TEMPLATES** | 3개 템플릿 | 3 | PASS | `"{c1} {c2} 전쟁"`, `"{c1} {c2} 공격"`, `"{c1} {c2} 교전"` |
| **WAR_START_KEYWORDS** | 5개 키워드 | 5 | PASS | `전쟁 시작`, `교전 시작`, `침공`, `선전포고`, `전면전` |
| **EVENT_KEYWORDS** | 17개 키워드 | 17 | PASS | `폭격`, `미사일`, `드론`, `공습`, `포격`, `침투`, `격추`, `교전`, `사상자`, `사망`, `피해`, `반격`, `보복`, `진격`, `후퇴`, `점령`, `탈환` |
| **EVENT_TYPES** | 5개 유형 | 5 | PASS | `공격`, `반격`, `방어`, `협상`, `기타` |
| **EVENT_TYPE_KEYWORD_MAP** | 17개 키워드 -> 5개 유형 | 17 -> 5 | PASS | 공격(8): 폭격,미사일,드론,공습,포격,침투,진격,점령; 반격(3): 반격,보복,탈환; 방어(1): 격추; 협상(0): 없음; 기타(5): 교전,사상자,사망,피해,후퇴 |
| **기사 스키마** | 5개 필드 | 5 | PASS | `title`, `press`, `published_at`, `url`, `snippet` |
| **이벤트 스키마** | 8개 필드 | 8 | PASS | `date`, `time`, `actor`, `target`, `event_type`, `summary`, `source`, `url` |
| **metadata.json 스키마** | 5개 필드 | 5 | PASS | `last_run`, `inferred_war_start_date`, `total_articles_collected`, `queries_used`, `date_range` |
| **에러 케이스 (PRD 6.2)** | 5개 케이스 | 5 | PASS | 네트워크 실패, HTML 파싱 실패, 수집 결과 0건, 추론 실패, 저장 실패 (정확한 한국어 메시지는 8.1절에 명시) |
| **result_manager API** | 3개 함수 | 3 | PASS | `check_existing(c1, c2) -> bool`, `load_existing(c1, c2) -> dict`, `save_result(c1, c2, data) -> None` |
| **report.md 섹션** | 5개 섹션 | 5 | PASS | 헤더 (`# 전쟁상황실 보고서: {c1} vs {c2}`), 메타 정보, 전쟁 시작 추론, 타임라인 테이블, 통계 |

### 추출된 총 명세 항목 수

| 카테고리 | 수 |
|---|---|
| config.py 상수 | 13개 항목 |
| main.py 명세 | 18개 항목 |
| crawler/naver_news.py 명세 | 16개 항목 |
| analyzer/war_start.py 명세 | 9개 항목 |
| analyzer/timeline_builder.py 명세 | 12개 항목 |
| storage/result_manager.py 명세 | 10개 항목 |
| 보고서 생성 명세 | 6개 항목 |
| 에러 처리 명세 | 8개 항목 |
| 프로젝트 인프라 명세 | 14개 항목 |
| 모듈 간 의존성 | 4개 항목 |
| 안전 제약 | 10개 항목 |
| **합계** | **120개 항목** |

전체 13개 검증 대상: **13/13 PASS**

# 전쟁상황실 (War Situation Room)

## 개요

두 국가 간 무력 충돌을 분석하는 파이프라인으로, 네이버 뉴스를 크롤링하여 전쟁 시작 시점을 추론하고, 교전 타임라인을 구축하며, 구조화된 보고서를 생성합니다. 본 시스템은 한국어 뉴스 기사에서 군사 충돌 관련 키워드를 검색하고, 결정론적 휴리스틱을 적용하여 적대 행위의 시작 시점을 추론하며, 시간순 교전 타임라인을 구성하고, 통계를 포함한 종합 마크다운 보고서를 출력합니다.

## 사전 요구사항

- Python 3.9 이상
- pip

## 설치

```bash
pip install -r requirements.txt
```

## 사용법

### CLI 모드 (직접 실행)

```bash
# 인자 지정
python -m war_situation_room.main --country1 "이스라엘" --country2 "이란"

# 대화형 모드 (국가명 입력 프롬프트)
python -m war_situation_room.main

# 강제 재수집 (캐시된 결과 무시)
python -m war_situation_room.main --country1 "이스라엘" --country2 "이란" --refresh
```

### Claude Code 슬래시 커맨드

```
/war-room 이스라엘 이란
/war-room 우크라이나 러시아 실행하라
/war-room (대화형 — 국가명 질문)
```

## 출력 구조

```
output/{country1}_vs_{country2}/
├── metadata.json       # 실행 메타데이터: 타임스탬프, 검색어, 수집 기간
├── raw_articles.json   # 수집된 전체 기사 (제목, URL, 날짜, 스니펫)
├── timeline.json       # 교전 타임라인 이벤트
└── report.md           # 최종 마크다운 보고서
```

## 데이터 출처 정책

- **유일한 출처**: 네이버 뉴스 (`search.naver.com`, `news.naver.com`)
- 다른 도메인에는 접근하지 않음
- `crawler/naver_news.py`의 `validate_url()`을 통해 도메인 화이트리스트를 프로그래밍적으로 적용
- 허용 도메인은 `config.py`의 `ALLOWED_DOMAINS`에 정의

## 프로젝트 구조

```
war_situation_room/
├── __init__.py                  # 패키지 마커
├── config.py                    # 중앙 설정 — 모든 명명된 상수
├── main.py                      # CLI 진입점 및 파이프라인 오케스트레이터
├── requirements.txt             # Python 의존성
├── analyzer/
│   ├── __init__.py
│   ├── war_start.py             # 전쟁 시작 시점 추론 로직
│   └── timeline_builder.py      # 교전 타임라인 구축
├── crawler/
│   ├── __init__.py
│   └── naver_news.py            # 네이버 뉴스 크롤러 (도메인 유효성 검증 포함)
├── storage/
│   ├── __init__.py
│   └── result_manager.py        # 결과 영속성 관리 (저장/불러오기/존재 확인)
└── tests/
    ├── __init__.py
    ├── test_config.py            # 설정 상수 테스트
    ├── test_main.py              # CLI 및 파이프라인 테스트
    ├── test_naver_news.py        # 크롤러 테스트
    ├── test_result_manager.py    # 저장소 테스트
    ├── test_timeline_builder.py  # 타임라인 빌더 테스트
    └── test_war_start.py         # 전쟁 시작 추론 테스트
```

## 의존성

| 패키지 | 버전 | 용도 |
|--------|------|------|
| requests | >= 2.28.0 | 네이버 뉴스에 대한 HTTP 요청 |
| beautifulsoup4 | >= 4.12.0 | 뉴스 페이지 HTML 파싱 |
| python-dateutil | >= 2.8.0 | 기사 메타데이터에서 날짜 파싱 |

## 파이프라인 흐름

1. **CLI 인자 파싱** 또는 대화형으로 국가명 입력 받기
2. **기존 결과 확인** (`--refresh` 플래그 설정 시 생략)
3. **네이버 뉴스 크롤링** — 한국어 검색 쿼리 사용 (`{c1} {c2} 전쟁`, `공격`, `교전`)
4. **전쟁 시작 시점 추론** — 기사 전반의 키워드 빈도 분석 기반
5. **교전 타임라인 구축** — 이벤트를 5가지 유형으로 분류 (공격, 반격, 방어, 협상, 기타)
6. **마크다운 보고서 생성** — 개요, 추론 결과, 타임라인 표, 통계 포함
7. **결과 저장** — `output/{country1}_vs_{country2}/` 경로에 저장

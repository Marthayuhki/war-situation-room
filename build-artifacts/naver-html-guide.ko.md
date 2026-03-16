# 네이버 뉴스 검색 결과 — HTML 구조 가이드

> 2026-03-16에 `search.naver.com`에서 캡처.
> 쿼리: `https://search.naver.com/search.naver?where=news&query=<URL-encoded-keyword>&sort=1`
> 네이버는 SDS(Search Design System) 클래스 기반의 **Fender** 컴포넌트 시스템을 사용한다.

---

## 1. 페이지 컨테이너 계층 구조

```
<section class="sc_new sp_nnews _fe_news_collection _prs_nws">
  <div class="group_news">
    <ul class="list_news _infinite_list" data-img-mutation>
      <div data-fender-root="true"
           data-block-id="news/prs_template_v2_news_tab_desk.ts"
           data-meta-area="nws"
           data-collection="fender_renderer">
        <div class="tLa72Ci06FLHG1XaGULW desktop_mode api_subject_bx">
          <!-- vertical layout wrapping all articles -->
          <div class="sds-comps-vertical-layout ... fds-news-item-list-tab">
            <!-- ARTICLE ITEM (repeated) -->
            <div class="sds-comps-vertical-layout sds-comps-full-layout n8_DDlCjHxLYRO50CY50">
              ...
            </div>
            <!-- DIVIDER between articles -->
            <span class="sds-comps-divider sds-comps-divider-horz ..." data-sds-comp="HorzDivider"></span>
          </div>
        </div>
      </div>
    </ul>
  </div>
</section>
```

**주요 컨테이너 셀렉터:**
- 외부 섹션: `section.sc_new.sp_nnews`
- 뉴스 그룹: `div.group_news`
- 무한 스크롤 목록: `ul.list_news._infinite_list`
- Fender 루트: `div[data-fender-root="true"][data-meta-area="nws"]`

---

## 2. CSS 셀렉터

| 요소 | 셀렉터 | 비고 |
|---------|----------|-------|
| **기사 항목** | `div.n8_DDlCjHxLYRO50CY50` | 각 뉴스 기사 블록. **주의**: 이 해시 기반 클래스는 재배포 시 변경될 수 있다. 대안: `fds-news-item-list-tab` 컨테이너의 직접 자식인 `div.sds-comps-vertical-layout.sds-comps-full-layout`. |
| **기사 제목 (링크)** | `a[data-heatmap-target=".tit"]` | 네이버 분석용 속성 기반의 안정적인 셀렉터. `href`는 **외부 언론사 사이트 URL**을 가리킨다. |
| **기사 제목 (텍스트)** | `a[data-heatmap-target=".tit"] > span.sds-comps-text-type-headline1` | 이 `<span>`의 텍스트 내용이 기사 제목이다. |
| **기사 설명 (링크)** | `a[data-heatmap-target=".body"]` | 제목 링크와 동일한 `href`. |
| **기사 설명 (텍스트)** | `a[data-heatmap-target=".body"] > span.sds-comps-text-ellipsis-3.sds-comps-text-type-body1` | 요약 텍스트. 검색 키워드 주위에 `<mark>` 태그가 포함될 수 있다. |
| **언론사명 (링크)** | `a[data-heatmap-target=".prof"]` | `href`는 `https://media.naver.com/press/{press_id}` 패턴을 따른다. |
| **언론사명 (텍스트)** | `a[data-heatmap-target=".prof"] > span` | 내부 `<span>` 텍스트 = 언론사명 (예: "한국일보", "SBS", "KBS"). |
| **언론사 로고** | `div[data-sds-comp="ProfileThumbnail"] img` | 언론사 로고 이미지. `alt` = "{언론사명}의 프로필 이미지". |
| **네이버뉴스 링크** | `a[data-heatmap-target=".nav"]` | 해당 기사가 네이버뉴스에도 있을 때만 존재. 텍스트는 항상 "네이버뉴스". `href`는 `n.news.naver.com` URL이다. |
| **시간/날짜** | `div.GOWcekJV4wHE8GArxPuu > span` | `sds-comps-profile-info-subtext` 래퍼 내부. 날짜 형식 섹션 참조. **주의**: `GOWcekJV4wHE8GArxPuu`는 해시 클래스이다. |
| **썸네일 이미지** | `a[data-heatmap-target=".img"] img` | 대부분의 기사에 존재 (샘플 기준 10개 중 9개). 일부 기사에는 없음. `src`는 `search.pstatic.net` CDN을 가리킨다. |
| **기사 구분선** | `span[data-sds-comp="HorzDivider"]` | 기사 사이에 위치. |
| **콘텐츠 영역** | `div.SvKNcbTDZMLM80Kh6x7y` | 제목 + 설명 + 선택적 썸네일을 감싼다. **해시 클래스, 변경될 수 있음.** |

### 권장 안정 셀렉터 (data-heatmap-target 기반)

네이버의 내부 분석 마커로, **가장 안정적인** 셀렉터이다:

| 대상 | `data-heatmap-target` 값 | 용도 |
|--------|---------------------------|---------|
| 제목 | `.tit` | 기사 제목 링크 |
| 본문/요약 | `.body` | 기사 설명 링크 |
| 언론사 프로필 | `.prof` | 언론사명 링크 |
| 네이버뉴스 링크 | `.nav` | 네이버뉴스 버전 링크 |
| 썸네일 | `.img` | 기사 썸네일 이미지 |

---

## 3. URL 패턴

### 내부 (네이버뉴스) URL
```
Pattern: https://n.news.naver.com/mnews/article/{press_id}/{article_id}?sid={section_id}
Regex:   ^https?://n\.news\.naver\.com/mnews/article/(\d+)/(\d+)\?sid=(\d+)$
Example: https://n.news.naver.com/mnews/article/469/0000919585?sid=104
```

- `press_id`: 3자리 언론사 식별자 (예: 469 = 한국일보, 005 = 국민일보)
- `article_id`: 10자리 0-패딩 기사 ID
- `sid`: 섹션 ID (104 = 세계/World, 110 = 오피니언/Opinion)

**중요**: 네이버뉴스 URL은 `a[data-heatmap-target=".nav"]`에 나타나며, 제목 링크에는 나타나지 않는다. 제목 링크(`a[data-heatmap-target=".tit"]`)는 항상 **외부 언론사 사이트**를 가리킨다.

### 외부 (언론사 사이트) URL
```
Regex: ^https?://(?!n\.news\.naver\.com|media\.naver\.com|search\.pstatic\.net|keep\.naver\.com).*
Examples:
  https://www.hankookilbo.com/news/article/A2026031523520002990?did=NA
  https://www.kmib.co.kr/article/view.asp?arcid=1773556269&code=11171111&cp=nv
  https://news.kbs.co.kr/news/pc/view/view.do?ncd=8508858&ref=A
  https://www.yna.co.kr/view/AKR20260316000600085?input=1195m
```

### 스포츠 뉴스 URL (변형)
```
Pattern: https://m.sports.naver.com/{sport}/article/{press_id}/{article_id}
Example: https://m.sports.naver.com/wfootball/article/022/0004112985
```
이 유형의 기사에는 별도의 `a[data-heatmap-target=".nav"]` 링크가 없을 수 있다.

### 언론사 프로필 URL
```
Pattern: https://media.naver.com/press/{press_id}
Example: https://media.naver.com/press/469
```

---

## 4. 날짜 형식

날짜는 `sds-comps-profile-info-subtexts` 컨테이너 내부의 `div.GOWcekJV4wHE8GArxPuu > span`에 표시된다.

### 상대 날짜 (최근 기사)
| 한국어 | 의미 | 정규식 |
|--------|---------|-------|
| `N분 전` | N분 전 | `(\d+)분\s*전` |
| `N시간 전` | N시간 전 | `(\d+)시간\s*전` |
| `N일 전` | N일 전 | `(\d+)일\s*전` |

### 절대 날짜 (오래된 기사, 일반적으로 1주일 이상)
| 형식 | 예시 | 정규식 |
|--------|---------|-------|
| `YYYY.MM.DD.` | `2025.01.15.` | `(\d{4})\.(\d{2})\.(\d{2})\.?` |

일(day) 뒤에 **마침표가 붙는 점**에 유의할 것. 실제 렌더링된 텍스트에 존재한다.

### 신문 지면 정보 (선택, 시간 앞에 표시)
일부 기사에는 신문 지면/섹션 정보가 포함된다:
- `31면 1단` (31면 1단)
- `A12면 1단`
- `3면 TOP`

이 정보는 시간 요소 앞에 별도의 `sds-comps-profile-info-subtext` 요소로 표시되며, 점 구분자(`sds-comps-divider-dot`)로 구분된다.

### 프로필 정보 내 하위 텍스트 순서
`sds-comps-profile-info-subtexts` 컨테이너는 다음 순서로 항목을 담고 있다:
1. (선택) 신문 지면 정보 (예: "31면 1단")
2. 시간/날짜 (예: "2분 전" 또는 "2025.01.15.")
3. (선택) "네이버뉴스" 링크 (기사가 네이버뉴스에 있는 경우)

각 하위 텍스트 항목은 점 구분자(`span[data-sds-comp="DotDivider"]`)로 구분된다.

---

## 5. 페이지네이션

네이버 뉴스 검색은 전통적인 페이지 번호가 아닌 **무한 스크롤** 방식을 사용한다.

### 메커니즘
- 기사 목록은 `ul.list_news._infinite_list` 내부에 위치한다
- 새 기사는 API 엔드포인트로의 AJAX 요청을 통해 로드되어 `._infinite_list`에 추가된다
- 로딩 인디케이터: `div._infinite_loading`
- 오류/재시도 UI: `div._infinite_error` / `a._infinite_retry`

### 다음 페이지 API 엔드포인트
```
https://s.search.naver.com/p/newssearch/3/api/tab/more?
  query=<URL-encoded-query>
  &sort=1              (0=관련도순, 1=최신순)
  &start=11            (오프셋: 1 기반, 10씩 증가)
  &nso=so:dd,p:all,a:all
  &...
```

### 전통적 페이지네이션 (URL 방식)
검색 URL에 `&start=N`을 추가하여 페이지네이션을 구현할 수 있다:
```
Page 1: &start=1  (기본값, 항목 1-10 표시)
Page 2: &start=11
Page 3: &start=21
...
```

### 최대 결과 수
네이버는 쿼리당 뉴스 검색 결과를 **2,000건**으로 제한한다. 한도에 도달하면 페이지에 다음 메시지가 표시된다:
> "네이버 검색은 최상의 검색 결과 품질을 위해 뉴스 검색결과를 2,000건까지 제공합니다."

---

## 6. 검색 쿼리 파라미터

| 파라미터 | 값 | 설명 |
|-----------|--------|-------------|
| `where` | `news` | 검색 유형 ("news"여야 함) |
| `query` | URL 인코딩 문자열 | 검색 키워드 |
| `sort` | `0` (관련도순), `1` (최신순) | 정렬 순서 |
| `start` | `1`, `11`, `21`, ... | 페이지네이션 오프셋 (페이지당 10개) |
| `nso` | `so:dd,p:all,a:all` | 정렬 옵션. `p:` = 기간 (`all`, `from{YYYYMMDD}to{YYYYMMDD}`) |
| `ds` | `YYYY.MM.DD` | 날짜 범위 필터 시작일 |
| `de` | `YYYY.MM.DD` | 날짜 범위 필터 종료일 |
| `pd` | `-1` (전체), `4` (1주일) 등 | 사전 정의 기간 |

---

## 7. 키워드 하이라이팅

검색 키워드는 설명/요약 텍스트 내에서 `<mark>` 태그로 감싸진다:
```html
<span class="sds-comps-text ...sds-comps-text-type-body1">
  하지만 이스라엘군이 <mark>전쟁</mark>으로 가자지구 넓은 지역을...
</span>
```

텍스트를 추출할 때 BeautifulSoup의 `.get_text()`를 사용하면 깔끔한 텍스트를 얻을 수 있으며, 또는 `<mark>` 태그를 명시적으로 처리할 수 있다.

---

## 8. 테스트 픽스처

### 픽스처 1: 단일 기사 (썸네일 및 네이버뉴스 링크 포함)

```html
<div class="sds-comps-vertical-layout sds-comps-full-layout n8_DDlCjHxLYRO50CY50">
  <div class="sds-comps-horizontal-layout sds-comps-full-layout sds-comps-profile type-basic size-lg title-color-g10 RQNKk8QZaQZble3gmgEj" data-sds-comp="Profile">
    <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-source">
      <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-source-thumb">
        <a nocr="1" href="https://media.naver.com/press/469" class="fender-ui_228e3bd1" target="_blank" data-heatmap-target=".prof">
          <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-thumbnail type-basic size-lg" data-sds-comp="ProfileThumbnail">
            <div class="sds-comps-base-layout sds-comps-inline-layout sds-comps-image sds-comps-image-circle fit-cover" style="width:24px;height:24px" data-sds-comp="RectangleImage">
              <img width="24" height="24" alt="한국일보의 프로필 이미지" src="https://search.pstatic.net/common/?src=https%3A%2F%2Fmimgnews.pstatic.net%2Fimage%2Fupload%2Foffice_logo%2F469%2F2025%2F03%2F07%2Flogo_469_100_20250307145719.png&amp;type=f54_54"/>
            </div>
          </div>
        </a>
      </div>
      <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-info-title">
        <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm sds-comps-profile-info-title-text">
          <a nocr="1" href="https://media.naver.com/press/469" class="fender-ui_228e3bd1 jc1mr5QktDIXqL4VPQ4h" target="_blank" data-heatmap-target=".prof">
            <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm">한국일보</span>
          </a>
        </span>
      </div>
      <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-info-subtexts">
        <span class="sds-comps-base-layout sds-comps-full-layout sds-comps-divider sds-comps-divider-dot" data-sds-comp="DotDivider"></span>
        <span class="sds-comps-text sds-comps-text-type-body2 sds-comps-text-weight-sm sds-comps-profile-info-subtext">
          <div class="sds-comps-base-layout sds-comps-inline-layout GOWcekJV4wHE8GArxPuu">
            <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm">2분 전</span>
          </div>
        </span>
        <span class="sds-comps-base-layout sds-comps-full-layout sds-comps-divider sds-comps-divider-dot" data-sds-comp="DotDivider"></span>
        <span class="sds-comps-text sds-comps-text-type-body2 sds-comps-text-weight-sm sds-comps-profile-info-subtext">
          <a nocr="1" href="https://n.news.naver.com/mnews/article/469/0000919585?sid=104" class="fender-ui_228e3bd1 GOWcekJV4wHE8GArxPuu" target="_blank" data-heatmap-target=".nav">
            <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm">네이버뉴스</span>
          </a>
        </span>
      </div>
    </div>
  </div>
  <div class="sds-comps-base-layout sds-comps-full-layout SvKNcbTDZMLM80Kh6x7y">
    <div class="sds-comps-vertical-layout sds-comps-full-layout N3Y_9mfLLRCahBMLLOji">
      <a nocr="1" href="https://www.hankookilbo.com/news/article/A2026031523520002990?did=NA" class="fender-ui_228e3bd1 XEtVZ4N7DI2Pv29xe7f3" target="_blank" data-heatmap-target=".tit">
        <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-headline1">이스라엘, 가자지구 공습…어린이·임산부 등 최소 12명 숨져</span>
      </a>
      <a nocr="1" href="https://www.hankookilbo.com/news/article/A2026031523520002990?did=NA" class="fender-ui_228e3bd1 foqlPlw9ES2wADoQwpMw" target="_blank" data-heatmap-target=".body">
        <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-3 sds-comps-text-type-body1">하지만 이스라엘군이 <mark>전쟁</mark>으로 가자지구 넓은 지역을 장악하고 하마스 보안 조직을 공습 대상으로 삼으면서 경찰 조직은 사실상 활동을 중단했다.</span>
      </a>
    </div>
    <a nocr="1" href="https://www.hankookilbo.com/news/article/A2026031523520002990?did=NA" class="fender-ui_228e3bd1" target="_blank" data-heatmap-target=".img">
      <div class="sds-comps-base-layout sds-comps-inline-layout sds-comps-image fender-ui_cd2d368c jBtOqrPO4wN51ALqO8AE fit-contain forced-ratio" style="width:104px;aspect-ratio:1/1" data-sds-comp="RectangleImage">
        <img width="104" alt="이스라엘, 가자지구 공습…어린이·임산부 등 최소 12명 숨져의 이미지" src="https://search.pstatic.net/common/?src=https%3A%2F%2Fimgnews.pstatic.net%2Fimage%2Forigin%2F469%2F2026%2F03%2F16%2F919585.jpg&amp;type=fface200_200"/>
      </div>
    </a>
  </div>
</div>
```

### 픽스처 2: 썸네일 없음, 네이버뉴스 링크 없는 기사

```html
<div class="sds-comps-vertical-layout sds-comps-full-layout n8_DDlCjHxLYRO50CY50">
  <div class="sds-comps-horizontal-layout sds-comps-full-layout sds-comps-profile type-basic size-lg title-color-g10 RQNKk8QZaQZble3gmgEj" data-sds-comp="Profile">
    <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-source">
      <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-source-thumb">
        <a nocr="1" href="https://media.naver.com/press/056" class="fender-ui_228e3bd1" target="_blank" data-heatmap-target=".prof">
          <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-thumbnail type-basic size-lg" data-sds-comp="ProfileThumbnail">
            <div class="sds-comps-base-layout sds-comps-inline-layout sds-comps-image sds-comps-image-circle fit-cover" style="width:24px;height:24px" data-sds-comp="RectangleImage">
              <img width="24" height="24" alt="KBS의 프로필 이미지" src="https://search.pstatic.net/common/?src=https%3A%2F%2Fmimgnews.pstatic.net%2Fimage%2Fupload%2Foffice_logo%2F056%2F2025%2F01%2F01%2Flogo_056_100.png&amp;type=f54_54"/>
            </div>
          </div>
        </a>
      </div>
      <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-info-title">
        <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm sds-comps-profile-info-title-text">
          <a nocr="1" href="https://media.naver.com/press/056" class="fender-ui_228e3bd1 jc1mr5QktDIXqL4VPQ4h" target="_blank" data-heatmap-target=".prof">
            <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm">KBS</span>
          </a>
        </span>
      </div>
      <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-info-subtexts">
        <span class="sds-comps-base-layout sds-comps-full-layout sds-comps-divider sds-comps-divider-dot" data-sds-comp="DotDivider"></span>
        <span class="sds-comps-text sds-comps-text-type-body2 sds-comps-text-weight-sm sds-comps-profile-info-subtext">
          <div class="sds-comps-base-layout sds-comps-inline-layout GOWcekJV4wHE8GArxPuu">
            <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm">13분 전</span>
          </div>
        </span>
      </div>
    </div>
  </div>
  <div class="sds-comps-base-layout sds-comps-full-layout SvKNcbTDZMLM80Kh6x7y">
    <div class="sds-comps-vertical-layout sds-comps-full-layout N3Y_9mfLLRCahBMLLOji">
      <a nocr="1" href="https://news.kbs.co.kr/news/pc/view/view.do?ncd=8508858&amp;ref=A" class="fender-ui_228e3bd1 XEtVZ4N7DI2Pv29xe7f3" target="_blank" data-heatmap-target=".tit">
        <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-headline1">트럼프 '호르무즈 군함 요구'에 영국 "모든 옵션 검토"</span>
      </a>
      <a nocr="1" href="https://news.kbs.co.kr/news/pc/view/view.do?ncd=8508858&amp;ref=A" class="fender-ui_228e3bd1 foqlPlw9ES2wADoQwpMw" target="_blank" data-heatmap-target=".body">
        <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-3 sds-comps-text-type-body1">이어 "해협을 다시 열도록 하는 가장 좋고 가장 확실한 방법은 <mark>전쟁</mark>을 끝내는 것"이라고 덧붙였습니다.</span>
      </a>
    </div>
  </div>
</div>
```

### 픽스처 3: 절대 날짜 및 신문 지면 정보가 포함된 기사

```html
<div class="sds-comps-vertical-layout sds-comps-full-layout n8_DDlCjHxLYRO50CY50">
  <div class="sds-comps-horizontal-layout sds-comps-full-layout sds-comps-profile type-basic size-lg title-color-g10 RQNKk8QZaQZble3gmgEj" data-sds-comp="Profile">
    <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-source">
      <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-source-thumb">
        <a nocr="1" href="https://media.naver.com/press/005" class="fender-ui_228e3bd1" target="_blank" data-heatmap-target=".prof">
          <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-thumbnail type-basic size-lg" data-sds-comp="ProfileThumbnail">
            <div class="sds-comps-base-layout sds-comps-inline-layout sds-comps-image sds-comps-image-circle fit-cover" style="width:24px;height:24px" data-sds-comp="RectangleImage">
              <img width="24" height="24" alt="국민일보의 프로필 이미지" src="https://search.pstatic.net/common/?src=https%3A%2F%2Fmimgnews.pstatic.net%2Fimage%2Fupload%2Foffice_logo%2F005%2Flogo_005_100.png&amp;type=f54_54"/>
            </div>
          </div>
        </a>
      </div>
      <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-info-title">
        <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm sds-comps-profile-info-title-text">
          <a nocr="1" href="https://media.naver.com/press/005" class="fender-ui_228e3bd1 jc1mr5QktDIXqL4VPQ4h" target="_blank" data-heatmap-target=".prof">
            <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm">국민일보</span>
          </a>
        </span>
      </div>
      <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-info-subtexts">
        <span class="sds-comps-base-layout sds-comps-full-layout sds-comps-divider sds-comps-divider-dot" data-sds-comp="DotDivider"></span>
        <span class="sds-comps-text sds-comps-text-type-body2 sds-comps-text-weight-sm sds-comps-profile-info-subtext">
          <div class="sds-comps-base-layout sds-comps-inline-layout GOWcekJV4wHE8GArxPuu">
            <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm">31면 1단</span>
          </div>
        </span>
        <span class="sds-comps-base-layout sds-comps-full-layout sds-comps-divider sds-comps-divider-dot" data-sds-comp="DotDivider"></span>
        <span class="sds-comps-text sds-comps-text-type-body2 sds-comps-text-weight-sm sds-comps-profile-info-subtext">
          <div class="sds-comps-base-layout sds-comps-inline-layout GOWcekJV4wHE8GArxPuu">
            <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm">2025.01.15.</span>
          </div>
        </span>
        <span class="sds-comps-base-layout sds-comps-full-layout sds-comps-divider sds-comps-divider-dot" data-sds-comp="DotDivider"></span>
        <span class="sds-comps-text sds-comps-text-type-body2 sds-comps-text-weight-sm sds-comps-profile-info-subtext">
          <a nocr="1" href="https://n.news.naver.com/mnews/article/005/0001837254?sid=110" class="fender-ui_228e3bd1 GOWcekJV4wHE8GArxPuu" target="_blank" data-heatmap-target=".nav">
            <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-body2 sds-comps-text-weight-sm">네이버뉴스</span>
          </a>
        </span>
      </div>
    </div>
  </div>
  <div class="sds-comps-base-layout sds-comps-full-layout SvKNcbTDZMLM80Kh6x7y">
    <div class="sds-comps-vertical-layout sds-comps-full-layout N3Y_9mfLLRCahBMLLOji">
      <a nocr="1" href="https://www.kmib.co.kr/article/view.asp?arcid=1773556269&amp;code=11171111&amp;cp=nv" class="fender-ui_228e3bd1 XEtVZ4N7DI2Pv29xe7f3" target="_blank" data-heatmap-target=".tit">
        <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-1 sds-comps-text-type-headline1">[사설] 속도 붙이는 추경, '핀셋 설계' 필요하다</span>
      </a>
      <a nocr="1" href="https://www.kmib.co.kr/article/view.asp?arcid=1773556269&amp;code=11171111&amp;cp=nv" class="fender-ui_228e3bd1 foqlPlw9ES2wADoQwpMw" target="_blank" data-heatmap-target=".body">
        <span class="sds-comps-text sds-comps-text-ellipsis sds-comps-text-ellipsis-3 sds-comps-text-type-body1">경기 침체와 <mark>전쟁</mark> 위기 속에서 정부가 추가경정예산안 편성에 속도를 내고 있다.</span>
      </a>
    </div>
    <a nocr="1" href="https://www.kmib.co.kr/article/view.asp?arcid=1773556269&amp;code=11171111&amp;cp=nv" class="fender-ui_228e3bd1" target="_blank" data-heatmap-target=".img">
      <div class="sds-comps-base-layout sds-comps-inline-layout sds-comps-image fender-ui_cd2d368c jBtOqrPO4wN51ALqO8AE fit-contain forced-ratio" style="width:104px;aspect-ratio:1/1" data-sds-comp="RectangleImage">
        <img width="104" alt="[사설] 속도 붙이는 추경, '핀셋 설계' 필요하다의 이미지" src="https://search.pstatic.net/common/?src=https%3A%2F%2Fimgnews.pstatic.net%2Fimage%2Forigin%2F005%2F2026%2F03%2F16%2F1837254.jpg&amp;type=fface200_200"/>
      </div>
    </a>
  </div>
</div>
```

### 픽스처 4: 전체 페이지 래퍼 (통합 테스트용)

```html
<section class="sc_new sp_nnews _fe_news_collection _prs_nws">
  <div class="group_news">
    <ul class="list_news _infinite_list" data-img-mutation>
      <div data-fender-root="true"
           data-block-id="news/prs_template_v2_news_tab_desk.ts"
           data-meta-area="nws"
           data-collection="fender_renderer">
        <div class="tLa72Ci06FLHG1XaGULW desktop_mode api_subject_bx">
          <div class="sds-comps-vertical-layout sds-comps-full-layout">
            <div class="sds-comps-vertical-layout sds-comps-full-layout fds-news-item-list-tab">

              <!-- Article 1: with thumbnail + Naver News link -->
              <div class="sds-comps-vertical-layout sds-comps-full-layout n8_DDlCjHxLYRO50CY50">
                <!-- Profile (press info) -->
                <div class="sds-comps-horizontal-layout sds-comps-full-layout sds-comps-profile type-basic size-lg title-color-g10 RQNKk8QZaQZble3gmgEj" data-sds-comp="Profile">
                  <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-source">
                    <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-source-thumb">
                      <a nocr="1" href="https://media.naver.com/press/469" data-heatmap-target=".prof">
                        <div data-sds-comp="ProfileThumbnail">
                          <div data-sds-comp="RectangleImage">
                            <img width="24" height="24" alt="한국일보의 프로필 이미지" src="https://search.pstatic.net/common/?src=logo_469.png"/>
                          </div>
                        </div>
                      </a>
                    </div>
                    <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-info-title">
                      <span class="sds-comps-profile-info-title-text">
                        <a nocr="1" href="https://media.naver.com/press/469" data-heatmap-target=".prof">
                          <span>한국일보</span>
                        </a>
                      </span>
                    </div>
                    <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-info-subtexts">
                      <span data-sds-comp="DotDivider"></span>
                      <span class="sds-comps-profile-info-subtext">
                        <div class="GOWcekJV4wHE8GArxPuu"><span>2분 전</span></div>
                      </span>
                      <span data-sds-comp="DotDivider"></span>
                      <span class="sds-comps-profile-info-subtext">
                        <a nocr="1" href="https://n.news.naver.com/mnews/article/469/0000919585?sid=104" data-heatmap-target=".nav">
                          <span>네이버뉴스</span>
                        </a>
                      </span>
                    </div>
                  </div>
                </div>
                <!-- Content area -->
                <div class="SvKNcbTDZMLM80Kh6x7y">
                  <div class="N3Y_9mfLLRCahBMLLOji">
                    <a nocr="1" href="https://www.hankookilbo.com/news/article/A2026031523520002990?did=NA" data-heatmap-target=".tit">
                      <span class="sds-comps-text-type-headline1">이스라엘, 가자지구 공습…어린이·임산부 등 최소 12명 숨져</span>
                    </a>
                    <a nocr="1" href="https://www.hankookilbo.com/news/article/A2026031523520002990?did=NA" data-heatmap-target=".body">
                      <span class="sds-comps-text-type-body1">하지만 이스라엘군이 <mark>전쟁</mark>으로 가자지구를 장악하고...</span>
                    </a>
                  </div>
                  <a nocr="1" href="https://www.hankookilbo.com/news/article/A2026031523520002990?did=NA" data-heatmap-target=".img">
                    <div data-sds-comp="RectangleImage">
                      <img width="104" alt="이스라엘, 가자지구 공습의 이미지" src="https://search.pstatic.net/common/?src=919585.jpg"/>
                    </div>
                  </a>
                </div>
              </div>

              <!-- Divider -->
              <span class="sds-comps-divider sds-comps-divider-horz" data-sds-comp="HorzDivider"></span>

              <!-- Article 2: no thumbnail, no Naver News link -->
              <div class="sds-comps-vertical-layout sds-comps-full-layout n8_DDlCjHxLYRO50CY50">
                <div class="sds-comps-horizontal-layout sds-comps-full-layout sds-comps-profile type-basic size-lg title-color-g10 RQNKk8QZaQZble3gmgEj" data-sds-comp="Profile">
                  <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-source">
                    <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-source-thumb">
                      <a nocr="1" href="https://media.naver.com/press/056" data-heatmap-target=".prof">
                        <div data-sds-comp="ProfileThumbnail">
                          <div data-sds-comp="RectangleImage">
                            <img width="24" height="24" alt="KBS의 프로필 이미지" src="https://search.pstatic.net/common/?src=logo_056.png"/>
                          </div>
                        </div>
                      </a>
                    </div>
                    <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-info-title">
                      <span class="sds-comps-profile-info-title-text">
                        <a nocr="1" href="https://media.naver.com/press/056" data-heatmap-target=".prof">
                          <span>KBS</span>
                        </a>
                      </span>
                    </div>
                    <div class="sds-comps-horizontal-layout sds-comps-inline-layout sds-comps-profile-info-subtexts">
                      <span data-sds-comp="DotDivider"></span>
                      <span class="sds-comps-profile-info-subtext">
                        <div class="GOWcekJV4wHE8GArxPuu"><span>2025.01.15.</span></div>
                      </span>
                    </div>
                  </div>
                </div>
                <div class="SvKNcbTDZMLM80Kh6x7y">
                  <div class="N3Y_9mfLLRCahBMLLOji">
                    <a nocr="1" href="https://news.kbs.co.kr/news/pc/view/view.do?ncd=8508858" data-heatmap-target=".tit">
                      <span class="sds-comps-text-type-headline1">트럼프 '호르무즈 군함 요구'에 영국 "모든 옵션 검토"</span>
                    </a>
                    <a nocr="1" href="https://news.kbs.co.kr/news/pc/view/view.do?ncd=8508858" data-heatmap-target=".body">
                      <span class="sds-comps-text-type-body1">해협을 다시 열도록 하는 가장 확실한 방법은 <mark>전쟁</mark>을 끝내는 것이라고 덧붙였습니다.</span>
                    </a>
                  </div>
                </div>
              </div>

            </div>
          </div>
        </div>
      </div>
    </ul>
  </div>
</section>
```

---

## 9. BeautifulSoup4 추출 레시피

### 모든 기사 추출
```python
from bs4 import BeautifulSoup

soup = BeautifulSoup(html, "html.parser")

# Method 1: Via data-heatmap-target (RECOMMENDED - most stable)
for title_link in soup.select('a[data-heatmap-target=".tit"]'):
    title_text = title_link.get_text(strip=True)
    article_url = title_link["href"]

    # Navigate up to article container, then find siblings
    article_block = title_link.find_parent(
        "div", class_=lambda c: c and "n8_DDlCjHxLYRO50CY50" in c
    )
    if not article_block:
        # Fallback: go up through content area
        article_block = title_link.find_parent(
            "div", class_=lambda c: c and "sds-comps-vertical-layout" in c
                                    and "sds-comps-full-layout" in c
        )

    # Press name
    prof_link = article_block.select_one('a[data-heatmap-target=".prof"]')
    press_name = prof_link.get_text(strip=True) if prof_link else None

    # Description
    body_link = article_block.select_one('a[data-heatmap-target=".body"]')
    description = body_link.get_text(strip=True) if body_link else None

    # Naver News URL (optional)
    nav_link = article_block.select_one('a[data-heatmap-target=".nav"]')
    naver_url = nav_link["href"] if nav_link else None

    # Thumbnail
    img_link = article_block.select_one('a[data-heatmap-target=".img"] img')
    thumbnail_url = img_link["src"] if img_link else None

    # Date/time - find in profile-info-subtext, excluding the "네이버뉴스" link
    date_text = None
    for subtext in article_block.select(".sds-comps-profile-info-subtext"):
        text = subtext.get_text(strip=True)
        if text != "네이버뉴스" and not text.startswith("Keep"):
            # Could be time ("2분 전"), date ("2025.01.15."), or section ("31면 1단")
            import re
            if re.match(r'(\d+)(분|시간|일)\s*전', text) or re.match(r'\d{4}\.\d{2}\.\d{2}', text):
                date_text = text
```

### 날짜/시간 파싱
```python
import re
from datetime import datetime, timedelta

def parse_naver_date(text: str, reference_time: datetime = None) -> datetime:
    """Parse Naver's date/time text into a datetime object."""
    if reference_time is None:
        reference_time = datetime.now()

    # Relative: "N분 전"
    m = re.match(r'(\d+)분\s*전', text)
    if m:
        return reference_time - timedelta(minutes=int(m.group(1)))

    # Relative: "N시간 전"
    m = re.match(r'(\d+)시간\s*전', text)
    if m:
        return reference_time - timedelta(hours=int(m.group(1)))

    # Relative: "N일 전"
    m = re.match(r'(\d+)일\s*전', text)
    if m:
        return reference_time - timedelta(days=int(m.group(1)))

    # Absolute: "YYYY.MM.DD." (trailing dot optional)
    m = re.match(r'(\d{4})\.(\d{2})\.(\d{2})\.?', text)
    if m:
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))

    return None
```

---

## 10. 안티스크래핑 관련 참고사항

### 관찰된 동작
1. **HEAD 요청은 빈 본문 반환**: `search.naver.com`에 대한 HTTP HEAD 요청은 `content-length: 0`을 반환한다. GET만 동작한다.
2. **User-Agent 필수**: 브라우저와 유사한 `User-Agent` 헤더 없이 요청하면 다른 콘텐츠를 받거나 차단될 수 있다.
3. **Accept-Language 중요**: 올바른 한국어 콘텐츠 렌더링과 리다이렉트 방지를 위해 `ko-KR,ko;q=0.9`를 포함할 것.
4. **세션 쿠키**: 네이버는 `page_uid`와 `_naver_usersession_` 쿠키를 설정한다 (max-age 300초 = 5분). 기본 접근에는 필수가 아니다.
5. **CAPTCHA 시스템**: 네이버는 페이지에 CAPTCHA API(`captcha.nid.naver.com`)가 설정되어 있지만, 단순 GET 요청으로는 트리거되지 않는다.
6. **검색에 대한 robots.txt 차단 없음**: 검색 결과 페이지 자체는 접근 가능하나, 공격적인 스크래핑은 속도 제한을 유발할 수 있다.
7. **결과 제한**: 페이지네이션과 무관하게 쿼리당 최대 2,000건.
8. **무한 스크롤 API**: 다음 페이지 API 엔드포인트는 `s.search.naver.com`에 있다 (참고: `search.naver.com`과 다른 서브도메인). 서버 사이드 스크래핑의 경우 메인 URL에 `&start=N`을 사용할 것.

### 권장 사항
- 요청 간 1~2초 지연 추가
- 다수의 요청을 보낼 경우 User-Agent 문자열 순환 사용
- 무한 스크롤 API 대신 `&start=N` 파라미터를 사용한 페이지네이션
- `Accept-Language: ko-KR,ko;q=0.9` 헤더 설정
- 상대 날짜와 절대 날짜 형식 모두 처리

### 해시 기반 CSS 클래스 (취약성 경고)
다음 클래스명은 네이버의 빌드 시스템에 의해 생성된 것으로 보이며, 네이버 재배포 시 **예고 없이 변경될 수 있다**:
- `n8_DDlCjHxLYRO50CY50` (기사 항목)
- `RQNKk8QZaQZble3gmgEj` (프로필 컨테이너)
- `GOWcekJV4wHE8GArxPuu` (시간/날짜 래퍼)
- `SvKNcbTDZMLM80Kh6x7y` (콘텐츠 영역)
- `N3Y_9mfLLRCahBMLLOji` (제목+설명 래퍼)
- `XEtVZ4N7DI2Pv29xe7f3` (제목 링크 스타일)
- `foqlPlw9ES2wADoQwpMw` (설명 링크 스타일)
- `jBtOqrPO4wN51ALqO8AE` (썸네일 스타일)
- `tLa72Ci06FLHG1XaGULW` (메인 래퍼)
- `jc1mr5QktDIXqL4VPQ4h` (언론사명 링크 스타일)

**셀렉터로는 `data-heatmap-target`과 `data-sds-comp` 속성을 우선 사용할 것** — 이들은 의미론적(semantic)이며 더 안정적이다.

### 안정 속성 (셀렉터 권장)
| 속성 | 값 | 안정성 |
|-----------|--------|-----------|
| `data-heatmap-target` | `.tit`, `.body`, `.prof`, `.nav`, `.img` | 높음 - 분석 마커 |
| `data-sds-comp` | `Profile`, `ProfileThumbnail`, `RectangleImage`, `HorzDivider`, `DotDivider`, `IconSingleButton` | 높음 - 디자인 시스템 |
| `data-fender-root` | `true` | 높음 - 프레임워크 마커 |
| `data-meta-area` | `nws` | 높음 - 콘텐츠 유형 마커 |
| `class` (SDS 접두사) | `sds-comps-profile-info-subtext`, `sds-comps-text-type-headline1`, `sds-comps-text-type-body1` | 중간 - 디자인 시스템이나 장황함 |
| `class` (해시) | `n8_DDlCjHxLYRO50CY50` 등 | 낮음 - 재배포 시 변경됨 |

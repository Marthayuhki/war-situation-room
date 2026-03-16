# Naver News Search Results — HTML Structure Guide

> Captured from `search.naver.com` on 2026-03-16.
> Query: `https://search.naver.com/search.naver?where=news&query=<URL-encoded-keyword>&sort=1`
> Naver uses a **Fender** component system with SDS (Search Design System) classes.

---

## 1. Page Container Hierarchy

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

**Key container selectors:**
- Outer section: `section.sc_new.sp_nnews`
- News group: `div.group_news`
- Infinite scroll list: `ul.list_news._infinite_list`
- Fender root: `div[data-fender-root="true"][data-meta-area="nws"]`

---

## 2. CSS Selectors

| Element | Selector | Notes |
|---------|----------|-------|
| **Article item** | `div.n8_DDlCjHxLYRO50CY50` | Each news article block. **WARNING**: This hash-based class may change on redeployment. Fallback: `div.sds-comps-vertical-layout.sds-comps-full-layout` direct children of the `fds-news-item-list-tab` container. |
| **Article title (link)** | `a[data-heatmap-target=".tit"]` | Stable selector based on Naver's analytics attribute. The `href` points to the **external press site URL**. |
| **Article title (text)** | `a[data-heatmap-target=".tit"] > span.sds-comps-text-type-headline1` | The text content of this `<span>` is the article title. |
| **Article description (link)** | `a[data-heatmap-target=".body"]` | Same `href` as title link. |
| **Article description (text)** | `a[data-heatmap-target=".body"] > span.sds-comps-text-ellipsis-3.sds-comps-text-type-body1` | Snippet text. May contain `<mark>` tags around the search keyword. |
| **Press name (link)** | `a[data-heatmap-target=".prof"]` | The `href` follows pattern `https://media.naver.com/press/{press_id}`. |
| **Press name (text)** | `a[data-heatmap-target=".prof"] > span` | Inner `<span>` text = press name (e.g., "한국일보", "SBS", "KBS"). |
| **Press logo** | `div[data-sds-comp="ProfileThumbnail"] img` | Press logo image. `alt` = "{press_name}의 프로필 이미지". |
| **Naver News link** | `a[data-heatmap-target=".nav"]` | Present only when the article is also on Naver News. Text is always "네이버뉴스". The `href` is the `n.news.naver.com` URL. |
| **Time/date** | `div.GOWcekJV4wHE8GArxPuu > span` | Inside `sds-comps-profile-info-subtext` wrapper. See Date Formats section. **WARNING**: `GOWcekJV4wHE8GArxPuu` is a hash class. |
| **Thumbnail image** | `a[data-heatmap-target=".img"] img` | Present on most articles (9/10 in sample). Absent on some. `src` points to `search.pstatic.net` CDN. |
| **Article divider** | `span[data-sds-comp="HorzDivider"]` | Between articles. |
| **Content area** | `div.SvKNcbTDZMLM80Kh6x7y` | Wraps title + description + optional thumbnail. **Hash class, may change.** |

### Recommended Stable Selectors (data-heatmap-target based)

These are Naver's internal analytics markers and are the **most stable** selectors:

| Target | `data-heatmap-target` value | Purpose |
|--------|---------------------------|---------|
| Title | `.tit` | Article title link |
| Body/Snippet | `.body` | Article description link |
| Press profile | `.prof` | Press name link |
| Naver News link | `.nav` | Link to Naver News version |
| Thumbnail | `.img` | Article thumbnail image |

---

## 3. URL Patterns

### Internal (Naver News) URLs
```
Pattern: https://n.news.naver.com/mnews/article/{press_id}/{article_id}?sid={section_id}
Regex:   ^https?://n\.news\.naver\.com/mnews/article/(\d+)/(\d+)\?sid=(\d+)$
Example: https://n.news.naver.com/mnews/article/469/0000919585?sid=104
```

- `press_id`: 3-digit press identifier (e.g., 469 = 한국일보, 005 = 국민일보)
- `article_id`: 10-digit zero-padded article ID
- `sid`: Section ID (104 = 세계/World, 110 = 오피니언/Opinion)

**IMPORTANT**: The Naver News URL appears in `a[data-heatmap-target=".nav"]`, NOT in the title link. The title link (`a[data-heatmap-target=".tit"]`) always points to the **external press site**.

### External (Press Site) URLs
```
Regex: ^https?://(?!n\.news\.naver\.com|media\.naver\.com|search\.pstatic\.net|keep\.naver\.com).*
Examples:
  https://www.hankookilbo.com/news/article/A2026031523520002990?did=NA
  https://www.kmib.co.kr/article/view.asp?arcid=1773556269&code=11171111&cp=nv
  https://news.kbs.co.kr/news/pc/view/view.do?ncd=8508858&ref=A
  https://www.yna.co.kr/view/AKR20260316000600085?input=1195m
```

### Sports News URLs (variant)
```
Pattern: https://m.sports.naver.com/{sport}/article/{press_id}/{article_id}
Example: https://m.sports.naver.com/wfootball/article/022/0004112985
```
These articles may NOT have a separate `a[data-heatmap-target=".nav"]` link.

### Press Profile URLs
```
Pattern: https://media.naver.com/press/{press_id}
Example: https://media.naver.com/press/469
```

---

## 4. Date Formats

Dates appear inside `div.GOWcekJV4wHE8GArxPuu > span` within the `sds-comps-profile-info-subtexts` container.

### Relative Dates (for recent articles)
| Korean | Meaning | Regex |
|--------|---------|-------|
| `N분 전` | N minutes ago | `(\d+)분\s*전` |
| `N시간 전` | N hours ago | `(\d+)시간\s*전` |
| `N일 전` | N days ago | `(\d+)일\s*전` |

### Absolute Dates (for older articles, typically > 1 week)
| Format | Example | Regex |
|--------|---------|-------|
| `YYYY.MM.DD.` | `2025.01.15.` | `(\d{4})\.(\d{2})\.(\d{2})\.?` |

Note the **trailing dot** after the day. It is present in the actual rendered text.

### Newspaper Section Info (optional, appears before time)
Some articles include newspaper page/section info:
- `31면 1단` (page 31, section 1)
- `A12면 1단`
- `3면 TOP`

These appear as a separate `sds-comps-profile-info-subtext` element before the time element and are separated by dot dividers (`sds-comps-divider-dot`).

### Subtext Order in Profile Info
The `sds-comps-profile-info-subtexts` container holds these in order:
1. (Optional) Newspaper section info (e.g., "31면 1단")
2. Time/date (e.g., "2분 전" or "2025.01.15.")
3. (Optional) "네이버뉴스" link (when article is on Naver News)

Each subtext item is separated by a dot divider (`span[data-sds-comp="DotDivider"]`).

---

## 5. Pagination

Naver News search uses **infinite scroll**, NOT traditional page numbers.

### Mechanism
- The article list lives inside `ul.list_news._infinite_list`
- New articles are loaded via AJAX to an API endpoint and appended to `._infinite_list`
- Loading indicator: `div._infinite_loading`
- Error/retry UI: `div._infinite_error` / `a._infinite_retry`

### API Endpoint for Next Page
```
https://s.search.naver.com/p/newssearch/3/api/tab/more?
  query=<URL-encoded-query>
  &sort=1              (0=relevance, 1=newest)
  &start=11            (offset: 1-based, increments by 10)
  &nso=so:dd,p:all,a:all
  &...
```

### For Traditional Pagination (via URL)
You can simulate pagination by adding `&start=N` to the search URL:
```
Page 1: &start=1  (default, shows items 1-10)
Page 2: &start=11
Page 3: &start=21
...
```

### Maximum Results
Naver limits news search results to **2,000 items** per query. The page displays this message when the limit is reached:
> "네이버 검색은 최상의 검색 결과 품질을 위해 뉴스 검색결과를 2,000건까지 제공합니다."

---

## 6. Search Query Parameters

| Parameter | Values | Description |
|-----------|--------|-------------|
| `where` | `news` | Search type (must be "news") |
| `query` | URL-encoded string | Search keyword |
| `sort` | `0` (relevance), `1` (newest first) | Sort order |
| `start` | `1`, `11`, `21`, ... | Pagination offset (10 per page) |
| `nso` | `so:dd,p:all,a:all` | Sort options. `p:` = period (`all`, `from{YYYYMMDD}to{YYYYMMDD}`) |
| `ds` | `YYYY.MM.DD` | Date start (for date range filter) |
| `de` | `YYYY.MM.DD` | Date end (for date range filter) |
| `pd` | `-1` (all), `4` (1 week), etc. | Predefined date period |

---

## 7. Keyword Highlighting

Search keywords in the description/snippet are wrapped in `<mark>` tags:
```html
<span class="sds-comps-text ...sds-comps-text-type-body1">
  하지만 이스라엘군이 <mark>전쟁</mark>으로 가자지구 넓은 지역을...
</span>
```

When extracting text, use `.get_text()` in BeautifulSoup to get clean text, or explicitly handle `<mark>` tags.

---

## 8. Test Fixtures

### Fixture 1: Single Article (with thumbnail and Naver News link)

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

### Fixture 2: Article WITHOUT thumbnail, WITHOUT Naver News link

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

### Fixture 3: Article with Absolute Date and Newspaper Section Info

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

### Fixture 4: Full Page Wrapper (for integration tests)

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

## 9. BeautifulSoup4 Extraction Recipes

### Extract All Articles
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

### Parse Date/Time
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

## 10. Anti-Scraping Notes

### Observed Behaviors
1. **HEAD requests return empty body**: HTTP HEAD to `search.naver.com` returns `content-length: 0`. Only GET works.
2. **User-Agent required**: Requests without a browser-like `User-Agent` header may receive different content or be blocked.
3. **Accept-Language matters**: Include `ko-KR,ko;q=0.9` for proper Korean content rendering and to avoid redirects.
4. **Session cookies**: Naver sets `page_uid` and `_naver_usersession_` cookies (max-age 300s = 5 minutes). These are not required for basic access.
5. **CAPTCHA system**: Naver has a CAPTCHA API (`captcha.nid.naver.com`) configured in the page but is not triggered on simple GET requests.
6. **No robots.txt blocking for search**: The search results page itself is accessible, but aggressive scraping may trigger rate limiting.
7. **Result limit**: Maximum 2,000 results per query, regardless of pagination.
8. **Infinite scroll API**: The next-page API endpoint is at `s.search.naver.com` (note: different subdomain from `search.naver.com`). For server-side scraping, use `&start=N` on the main URL instead.

### Recommended Practices
- Add 1-2 second delays between requests
- Rotate User-Agent strings if making many requests
- Use the `&start=N` parameter for pagination instead of the infinite scroll API
- Set `Accept-Language: ko-KR,ko;q=0.9` header
- Handle both relative and absolute date formats

### Hash-Based CSS Classes (Fragility Warning)
The following class names appear to be generated by Naver's build system and **may change without notice** when Naver redeploys:
- `n8_DDlCjHxLYRO50CY50` (article item)
- `RQNKk8QZaQZble3gmgEj` (profile container)
- `GOWcekJV4wHE8GArxPuu` (time/date wrapper)
- `SvKNcbTDZMLM80Kh6x7y` (content area)
- `N3Y_9mfLLRCahBMLLOji` (title+description wrapper)
- `XEtVZ4N7DI2Pv29xe7f3` (title link style)
- `foqlPlw9ES2wADoQwpMw` (description link style)
- `jBtOqrPO4wN51ALqO8AE` (thumbnail style)
- `tLa72Ci06FLHG1XaGULW` (main wrapper)
- `jc1mr5QktDIXqL4VPQ4h` (press name link style)

**Prefer `data-heatmap-target` and `data-sds-comp` attributes** for selectors, as these are semantic and more stable.

### Stable Attributes (Recommended for Selectors)
| Attribute | Values | Stability |
|-----------|--------|-----------|
| `data-heatmap-target` | `.tit`, `.body`, `.prof`, `.nav`, `.img` | HIGH - analytics markers |
| `data-sds-comp` | `Profile`, `ProfileThumbnail`, `RectangleImage`, `HorzDivider`, `DotDivider`, `IconSingleButton` | HIGH - design system |
| `data-fender-root` | `true` | HIGH - framework marker |
| `data-meta-area` | `nws` | HIGH - content type marker |
| `class` (SDS prefix) | `sds-comps-profile-info-subtext`, `sds-comps-text-type-headline1`, `sds-comps-text-type-body1` | MEDIUM - design system, but verbose |
| `class` (hash) | `n8_DDlCjHxLYRO50CY50`, etc. | LOW - changes on redeployment |

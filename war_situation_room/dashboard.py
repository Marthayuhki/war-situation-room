"""
War Situation Room - Streamlit Dashboard

Thin UI layer with a universal chat interface + analytics.
All user interactions flow through the chat panel,
which routes to the pipeline via deterministic argument parsing.

No API calls - runs entirely on local Python pipeline.
"""

import json
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Project root detection
# ---------------------------------------------------------------------------

_THIS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _THIS_DIR.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from war_situation_room.config import (
    OUTPUT_DIR,
    EVENT_TYPES,
    EVENT_KEYWORDS,
    EVENT_TYPE_KEYWORD_MAP,
    WAR_START_KEYWORDS,
)
from war_situation_room.intent.argument_parser import (
    parse_arguments,
    COUNTRY_DB,
    REGION_SUGGESTIONS,
)
from war_situation_room.storage.result_manager import (
    check_existing,
    find_existing_pair,
    load_existing,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

OUTPUT_PATH = PROJECT_ROOT / OUTPUT_DIR

EVENT_TYPE_COLORS = {
    "공격": "#e74c3c",
    "반격": "#e67e22",
    "방어": "#3498db",
    "협상": "#2ecc71",
    "기타": "#95a5a6",
}


# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="전쟁상황실 (War Situation Room)",
    page_icon="🎖️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def scan_existing_results() -> list[dict]:
    """Scan the output directory for existing analysis results."""
    results = []
    if not OUTPUT_PATH.is_dir():
        return results

    for entry in sorted(OUTPUT_PATH.iterdir()):
        if not entry.is_dir():
            continue
        meta_file = entry / "metadata.json"
        if not meta_file.is_file():
            continue
        try:
            with open(meta_file, "r", encoding="utf-8") as f:
                meta = json.load(f)
            parts = entry.name.split("_vs_")
            if len(parts) == 2:
                results.append({
                    "dir_name": entry.name,
                    "country1": parts[0],
                    "country2": parts[1],
                    "last_run": meta.get("last_run", ""),
                    "total_articles": meta.get("total_articles_collected", 0),
                    "inferred_date": meta.get("inferred_war_start_date"),
                    "date_range": meta.get("date_range", {}),
                    "queries_used": meta.get("queries_used", []),
                })
        except (json.JSONDecodeError, OSError):
            continue
    return results


def load_full_data(country1: str, country2: str) -> dict | None:
    """Load all data files for a country pair."""
    pair_dir = OUTPUT_PATH / f"{country1}_vs_{country2}"
    if not pair_dir.is_dir():
        return None

    data = {}
    for key, filename in [
        ("metadata", "metadata.json"),
        ("raw_articles", "raw_articles.json"),
        ("timeline", "timeline.json"),
    ]:
        fpath = pair_dir / filename
        if fpath.is_file():
            with open(fpath, "r", encoding="utf-8") as f:
                data[key] = json.load(f)
        else:
            data[key] = [] if key != "metadata" else {}

    report_path = pair_dir / "report.md"
    data["report"] = report_path.read_text(encoding="utf-8") if report_path.is_file() else ""
    return data


def run_pipeline(country1: str, country2: str, refresh: bool = False) -> str:
    """Run the war situation room pipeline via subprocess."""
    cmd = [
        sys.executable, "-m", "war_situation_room.main",
        "--country1", country1,
        "--country2", country2,
    ]
    if refresh:
        cmd.append("--refresh")

    try:
        result = subprocess.run(
            cmd,
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
        )
        output = result.stdout
        if result.stderr:
            output += "\n" + result.stderr
        return output.strip()
    except subprocess.TimeoutExpired:
        return "오류: 파이프라인 실행 시간 초과 (120초). 네트워크 상태를 확인해주세요."
    except Exception as e:
        return f"오류: 파이프라인 실행 실패 - {e}"


def load_report(country1: str, country2: str) -> str | None:
    """Load the report.md for a country pair."""
    report_path = OUTPUT_PATH / f"{country1}_vs_{country2}" / "report.md"
    if report_path.is_file():
        return report_path.read_text(encoding="utf-8")
    return None


def compute_keyword_stats(raw_articles: list[dict]) -> dict[str, int]:
    """Compute keyword frequency across all articles."""
    counts: dict[str, int] = {kw: 0 for kw in EVENT_KEYWORDS}
    for article in raw_articles:
        text = (article.get("title", "") + " " + article.get("snippet", "")).lower()
        for kw in EVENT_KEYWORDS:
            if kw in text:
                counts[kw] += 1
    return counts


def compute_war_start_basis(raw_articles: list[dict]) -> dict:
    """Recompute war start inference details for visualization."""
    matched: list[dict] = []
    for article in raw_articles:
        text = (article.get("title", "") + " " + article.get("snippet", "")).lower()
        for kw in WAR_START_KEYWORDS:
            if kw in text:
                matched.append(article)
                break

    date_groups: dict[str, list[dict]] = defaultdict(list)
    for a in matched:
        pub = a.get("published_at", "")
        date_str = pub[:10]
        if len(date_str) == 10 and date_str[4] == "-":
            date_groups[date_str].append(a)

    press_per_date: dict[str, int] = {}
    for d, articles in date_groups.items():
        unique_press = set(a.get("press", "") for a in articles if a.get("press"))
        press_per_date[d] = len(unique_press)

    if not press_per_date:
        return {"matched": 0, "press_per_date": {}, "basis_articles": [], "inferred_date": None, "confidence": 0}

    max_count = max(press_per_date.values())
    candidates = sorted(d for d, c in press_per_date.items() if c == max_count)
    inferred_date = candidates[0]
    basis = [{"title": a.get("title", ""), "url": a.get("url", "")} for a in date_groups[inferred_date][:5]]

    return {
        "matched": len(matched),
        "press_per_date": press_per_date,
        "basis_articles": basis,
        "inferred_date": inferred_date,
        "confidence": max_count,
    }


def compute_timeline_gaps(timeline: list[dict], date_range: dict) -> list[dict]:
    """Find date gaps in the timeline where no events were reported."""
    if not timeline:
        return []

    from datetime import datetime, timedelta

    event_dates = set(e.get("date", "") for e in timeline if e.get("date"))
    if not event_dates:
        return []

    all_dates = sorted(event_dates)
    try:
        start = datetime.strptime(all_dates[0], "%Y-%m-%d")
        end = datetime.strptime(all_dates[-1], "%Y-%m-%d")
    except ValueError:
        return []

    gaps = []
    gap_start = None
    current = start
    while current <= end:
        d_str = current.strftime("%Y-%m-%d")
        if d_str not in event_dates:
            if gap_start is None:
                gap_start = d_str
        else:
            if gap_start is not None:
                gap_end = (current - timedelta(days=1)).strftime("%Y-%m-%d")
                days = (current - datetime.strptime(gap_start, "%Y-%m-%d")).days
                gaps.append({"start": gap_start, "end": gap_end, "days": days})
                gap_start = None
        current += timedelta(days=1)

    if gap_start is not None:
        gap_end = end.strftime("%Y-%m-%d")
        days = (end - datetime.strptime(gap_start, "%Y-%m-%d")).days + 1
        gaps.append({"start": gap_start, "end": gap_end, "days": days})

    return gaps


def compute_actor_target_matrix(timeline: list[dict], c1: str, c2: str) -> dict:
    """Build actor->target count matrix."""
    matrix = {
        (c1, c2): 0,
        (c2, c1): 0,
        (c1, c1): 0,
        (c2, c2): 0,
    }
    for e in timeline:
        actor = e.get("actor", "")
        target = e.get("target", "")
        key = (actor, target)
        if key in matrix:
            matrix[key] += 1
    return matrix


# ---------------------------------------------------------------------------
# Analytics renderers
# ---------------------------------------------------------------------------

def render_analytics(country1: str, country2: str, data: dict):
    """Render analytics tabs for a selected country pair."""
    timeline = data.get("timeline", [])
    raw_articles = data.get("raw_articles", [])
    metadata = data.get("metadata", {})

    tabs = st.tabs([
        "개요 & 통계",
        "전쟁 시작 추론 근거",
        "타임라인 시각화",
        "공격 방향 매트릭스",
        "키워드 분석",
        "수집 기사 브라우저",
        "언론사 분석",
        "보고서 다운로드",
    ])

    with tabs[0]:
        _render_overview(country1, country2, metadata, timeline, raw_articles)
    with tabs[1]:
        _render_war_start_basis(raw_articles, metadata)
    with tabs[2]:
        _render_timeline_viz(country1, country2, timeline)
    with tabs[3]:
        _render_actor_target_matrix(country1, country2, timeline)
    with tabs[4]:
        _render_keyword_analysis(raw_articles)
    with tabs[5]:
        _render_article_browser(raw_articles)
    with tabs[6]:
        _render_press_analysis(raw_articles)
    with tabs[7]:
        _render_download(country1, country2, data)


def _render_overview(country1, country2, metadata, timeline, raw_articles):
    """Overview tab: KPI cards + event type chart + attack comparison + gaps."""

    # ─── KPI cards ───
    total_events = len(timeline)
    total_articles = len(raw_articles)
    inferred_date = metadata.get("inferred_war_start_date")
    date_range = metadata.get("date_range", {})

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("수집 기사", f"{total_articles}건")
    k2.metric("타임라인 이벤트", f"{total_events}건")
    k3.metric("전쟁 시작 추론", inferred_date or "추론 불가")
    k4.metric("수집 기간", f"{date_range.get('start', '?')} ~ {date_range.get('end', '?')}")

    if not timeline:
        st.info("타임라인 이벤트가 없어 차트를 표시할 수 없습니다.")
        return

    st.divider()

    col_left, col_right = st.columns(2)

    # ─── Event type distribution ───
    with col_left:
        st.markdown("#### 이벤트 유형 분포")
        type_counts = Counter(e.get("event_type", "기타") for e in timeline)
        chart_data = {et: type_counts.get(et, 0) for et in EVENT_TYPES}
        df_types = pd.DataFrame({"유형": list(chart_data.keys()), "건수": list(chart_data.values())})
        st.bar_chart(df_types, x="유형", y="건수", color="#e74c3c")

    # ─── Attack comparison ───
    with col_right:
        st.markdown("#### 국가별 공격 주도 비교")
        c1_attacks = sum(1 for e in timeline if e.get("actor") == country1 and e.get("event_type") == "공격")
        c2_attacks = sum(1 for e in timeline if e.get("actor") == country2 and e.get("event_type") == "공격")
        c1_total = sum(1 for e in timeline if e.get("actor") == country1)
        c2_total = sum(1 for e in timeline if e.get("actor") == country2)
        df_attacks = pd.DataFrame({
            "국가": [country1, country2],
            "공격": [c1_attacks, c2_attacks],
            "전체 행동": [c1_total, c2_total],
        })
        st.bar_chart(df_attacks, x="국가", y=["공격", "전체 행동"], color=["#e74c3c", "#3498db"])

    # ─── Daily event frequency ───
    st.divider()
    st.markdown("#### 일별 이벤트 빈도")
    date_counts = Counter(e.get("date", "") for e in timeline)
    if date_counts:
        dates_sorted = sorted(date_counts.keys())
        df_daily = pd.DataFrame({"날짜": dates_sorted, "이벤트 수": [date_counts[d] for d in dates_sorted]})
        st.bar_chart(df_daily, x="날짜", y="이벤트 수", color="#2ecc71")

    # ─── Timeline gaps ───
    gaps = compute_timeline_gaps(timeline, metadata.get("date_range", {}))
    if gaps:
        st.divider()
        st.markdown("#### 타임라인 공백 구간")
        st.caption("이벤트가 보도되지 않은 기간 (소강 상태 또는 보도 공백)")
        for g in gaps:
            if g["days"] == 1:
                st.markdown(f"- **{g['start']}** (1일)")
            else:
                st.markdown(f"- **{g['start']}** ~ **{g['end']}** ({g['days']}일)")


def _render_war_start_basis(raw_articles, metadata):
    """War start inference basis tab."""
    basis = compute_war_start_basis(raw_articles)

    if basis["inferred_date"] is None:
        st.info("전쟁 시작 시점 추론 불가 - WAR_START_KEYWORDS에 매칭되는 기사가 없습니다.")
        st.markdown(f"**검색 키워드**: {', '.join(WAR_START_KEYWORDS)}")
        return

    # ─── Summary ───
    col1, col2, col3 = st.columns(3)
    col1.metric("추론 날짜", basis["inferred_date"])
    col2.metric("신뢰도 (근거 언론사)", f"{basis['confidence']}곳")
    col3.metric("매칭 기사 수", f"{basis['matched']}건")

    st.divider()

    # ─── Press count per date (why this date was chosen) ───
    st.markdown("#### 날짜별 근거 언론사 수")
    st.caption("가장 많은 언론사가 보도한 날짜가 전쟁 시작일로 추론됩니다")
    press_data = basis["press_per_date"]
    if press_data:
        dates_sorted = sorted(press_data.keys())
        df = pd.DataFrame({
            "날짜": dates_sorted,
            "고유 언론사 수": [press_data[d] for d in dates_sorted],
        })
        st.bar_chart(df, x="날짜", y="고유 언론사 수", color="#e67e22")

    # ─── Basis articles ───
    st.divider()
    st.markdown("#### 추론 근거 기사")
    st.caption(f"{basis['inferred_date']}에 보도된 근거 기사 (최대 5건)")
    for i, ba in enumerate(basis["basis_articles"], 1):
        st.markdown(f"{i}. [{ba['title']}]({ba['url']})")

    # ─── Keywords used ───
    st.divider()
    st.markdown("#### 사용된 추론 키워드")
    st.code(", ".join(WAR_START_KEYWORDS), language=None)


def _render_timeline_viz(country1, country2, timeline):
    """Timeline tab: chronological event display with type coloring."""
    if not timeline:
        st.info("타임라인 이벤트가 없습니다.")
        return

    # ─── Filters ───
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        type_filter = st.multiselect(
            "이벤트 유형 필터", options=EVENT_TYPES, default=EVENT_TYPES,
            key="timeline_type_filter",
        )
    with col_f2:
        actor_options = sorted(set(e.get("actor", "") for e in timeline))
        actor_filter = st.multiselect(
            "공격주체 필터", options=actor_options, default=actor_options,
            key="timeline_actor_filter",
        )
    with col_f3:
        dates = sorted(set(e.get("date", "") for e in timeline))
        if len(dates) >= 2:
            date_range = st.select_slider(
                "날짜 범위", options=dates, value=(dates[0], dates[-1]),
                key="timeline_date_range",
            )
        else:
            date_range = (dates[0], dates[0]) if dates else ("", "")

    filtered = [
        e for e in timeline
        if e.get("event_type") in type_filter
        and e.get("actor") in actor_filter
        and date_range[0] <= e.get("date", "") <= date_range[1]
    ]

    st.markdown(f"**{len(filtered)}건** 표시 중 (전체 {len(timeline)}건)")
    st.divider()

    for event in filtered:
        etype = event.get("event_type", "기타")
        color = EVENT_TYPE_COLORS.get(etype, "#95a5a6")
        actor = event.get("actor", "?")
        target = event.get("target", "?")
        summary = event.get("summary", "")
        source = event.get("source", "")
        url = event.get("url", "")
        date = event.get("date", "")
        time = event.get("time", "")

        st.markdown(
            f'<div style="border-left: 4px solid {color}; padding: 8px 12px; margin-bottom: 8px; '
            f'background: rgba(0,0,0,0.02); border-radius: 0 4px 4px 0;">'
            f'<span style="color: {color}; font-weight: bold;">[{etype}]</span> '
            f'<strong>{date} {time}</strong> &mdash; '
            f'{actor} &rarr; {target}<br/>'
            f'<span style="font-size: 0.9em;">{summary}</span> '
            f'<a href="{url}" target="_blank" style="font-size: 0.85em;">({source})</a>'
            f'</div>',
            unsafe_allow_html=True,
        )


def _render_actor_target_matrix(country1, country2, timeline):
    """Actor -> Target direction matrix tab."""
    if not timeline:
        st.info("타임라인 이벤트가 없습니다.")
        return

    matrix = compute_actor_target_matrix(timeline, country1, country2)

    st.markdown("#### 공격 방향 매트릭스")
    st.caption("누가 누구를 몇 번 행동(공격/반격/방어 등) 했는지 보여줍니다")

    # ─── Matrix table ───
    df_matrix = pd.DataFrame(
        [[matrix[(country1, country1)], matrix[(country1, country2)]],
         [matrix[(country2, country1)], matrix[(country2, country2)]]],
        index=[f"{country1} (행동주체)", f"{country2} (행동주체)"],
        columns=[f"{country1} (대상)", f"{country2} (대상)"],
    )
    st.dataframe(df_matrix, use_container_width=True)

    st.divider()

    # ─── Direction bar chart ───
    st.markdown("#### 방향별 이벤트 수")
    directions = {
        f"{country1} → {country2}": matrix[(country1, country2)],
        f"{country2} → {country1}": matrix[(country2, country1)],
    }
    df_dir = pd.DataFrame({"방향": list(directions.keys()), "건수": list(directions.values())})
    st.bar_chart(df_dir, x="방향", y="건수", color="#9b59b6")

    # ─── Per event type breakdown ───
    st.divider()
    st.markdown("#### 유형별 방향 분석")
    rows = []
    for et in EVENT_TYPES:
        c1_to_c2 = sum(1 for e in timeline if e.get("actor") == country1 and e.get("target") == country2 and e.get("event_type") == et)
        c2_to_c1 = sum(1 for e in timeline if e.get("actor") == country2 and e.get("target") == country1 and e.get("event_type") == et)
        if c1_to_c2 > 0 or c2_to_c1 > 0:
            rows.append({"유형": et, f"{country1}→{country2}": c1_to_c2, f"{country2}→{country1}": c2_to_c1})
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("방향별 데이터가 없습니다.")


def _render_keyword_analysis(raw_articles):
    """Keyword frequency analysis tab."""
    if not raw_articles:
        st.info("수집된 기사가 없습니다.")
        return

    kw_stats = compute_keyword_stats(raw_articles)

    # ─── Keyword frequency chart ───
    st.markdown("#### EVENT_KEYWORDS 매칭 빈도")
    st.caption("17개 이벤트 키워드 각각이 수집 기사에서 몇 번 출현했는지")

    sorted_kw = sorted(kw_stats.items(), key=lambda x: -x[1])
    df_kw = pd.DataFrame(sorted_kw, columns=["키워드", "매칭 기사 수"])
    st.bar_chart(df_kw, x="키워드", y="매칭 기사 수", color="#e74c3c", horizontal=True)

    # ─── Keyword to event type mapping ───
    st.divider()
    st.markdown("#### 키워드 → 이벤트 유형 매핑")
    rows = []
    for kw, count in sorted_kw:
        et = EVENT_TYPE_KEYWORD_MAP.get(kw, "?")
        color = EVENT_TYPE_COLORS.get(et, "#95a5a6")
        rows.append({"키워드": kw, "이벤트 유형": et, "매칭 수": count})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ─── Event type aggregation from keywords ───
    st.divider()
    st.markdown("#### 키워드 기반 이벤트 유형 분포 (중복 포함)")
    st.caption("하나의 기사가 여러 키워드에 매칭될 수 있으므로, 타임라인 이벤트 수와 다를 수 있습니다")
    type_from_kw: Counter = Counter()
    for kw, count in kw_stats.items():
        et = EVENT_TYPE_KEYWORD_MAP.get(kw, "기타")
        type_from_kw[et] += count
    df_type_kw = pd.DataFrame(
        [(et, type_from_kw.get(et, 0)) for et in EVENT_TYPES],
        columns=["유형", "키워드 매칭 합계"],
    )
    st.bar_chart(df_type_kw, x="유형", y="키워드 매칭 합계", color="#3498db")

    # ─── War start keywords ───
    st.divider()
    st.markdown("#### WAR_START_KEYWORDS 매칭 빈도")
    ws_stats = {}
    for kw in WAR_START_KEYWORDS:
        cnt = 0
        for a in raw_articles:
            text = (a.get("title", "") + " " + a.get("snippet", "")).lower()
            if kw in text:
                cnt += 1
        ws_stats[kw] = cnt
    df_ws = pd.DataFrame(sorted(ws_stats.items(), key=lambda x: -x[1]), columns=["키워드", "매칭 수"])
    st.bar_chart(df_ws, x="키워드", y="매칭 수", color="#e67e22", horizontal=True)


def _render_article_browser(raw_articles):
    """Article browser tab: search, filter, sort."""
    if not raw_articles:
        st.info("수집된 기사가 없습니다.")
        return

    col_s, col_p = st.columns([3, 1])
    with col_s:
        search_query = st.text_input(
            "기사 검색 (제목/내용)", placeholder="키워드를 입력하세요",
            key="article_search",
        )
    with col_p:
        press_list = sorted(set(a.get("press", "") for a in raw_articles))
        press_filter = st.multiselect(
            "언론사 필터", options=press_list, default=press_list,
            key="article_press_filter",
        )

    filtered = raw_articles
    if search_query:
        q = search_query.lower()
        filtered = [
            a for a in filtered
            if q in a.get("title", "").lower() or q in a.get("snippet", "").lower()
        ]
    if press_filter:
        filtered = [a for a in filtered if a.get("press") in press_filter]

    st.markdown(f"**{len(filtered)}건** 표시 중 (전체 {len(raw_articles)}건)")
    st.divider()

    for a in filtered:
        title = a.get("title", "")
        press = a.get("press", "")
        pub = a.get("published_at", "")
        url = a.get("url", "")
        snippet = a.get("snippet", "")

        with st.container():
            st.markdown(f"**[{title}]({url})**")
            st.caption(f"{press} | {pub}")
            st.markdown(
                f"<span style='font-size:0.88em; color:#666;'>{snippet[:200]}</span>",
                unsafe_allow_html=True,
            )
            st.divider()


def _render_press_analysis(raw_articles):
    """Press analysis tab: coverage breakdown."""
    if not raw_articles:
        st.info("수집된 기사가 없습니다.")
        return

    press_counts = Counter(a.get("press", "알 수 없음") for a in raw_articles)

    st.markdown("#### 언론사별 기사 수")
    df_press = pd.DataFrame(
        sorted(press_counts.items(), key=lambda x: -x[1]),
        columns=["언론사", "기사 수"],
    )
    st.bar_chart(df_press, x="언론사", y="기사 수", color="#8e44ad", horizontal=True)

    st.divider()
    st.markdown("#### 상세 현황")
    total = len(raw_articles)
    rows = []
    for press, count in sorted(press_counts.items(), key=lambda x: -x[1]):
        pct = count / total * 100 if total > 0 else 0
        rows.append({"언론사": press, "기사 수": count, "비중": f"{pct:.1f}%"})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.divider()
    st.markdown("#### 언론사별 보도 시점")
    top_press = [p for p, _ in press_counts.most_common(5)]
    date_press: dict[str, Counter] = {}
    for a in raw_articles:
        press = a.get("press", "")
        if press not in top_press:
            continue
        date = a.get("published_at", "")[:10]
        if date:
            date_press.setdefault(date, Counter())[press] += 1

    if date_press:
        dates_sorted = sorted(date_press.keys())
        chart_dict: dict[str, list] = {"날짜": dates_sorted}
        for p in top_press:
            chart_dict[p] = [date_press.get(d, Counter()).get(p, 0) for d in dates_sorted]
        st.bar_chart(pd.DataFrame(chart_dict), x="날짜", y=top_press)


def _render_download(country1, country2, data):
    """Download tab: export report, timeline, articles."""
    st.markdown("#### 결과 다운로드")

    col1, col2, col3 = st.columns(3)

    # ─── Report MD ───
    with col1:
        report = data.get("report", "")
        if report:
            st.download_button(
                label="보고서 (report.md)",
                data=report.encode("utf-8"),
                file_name=f"{country1}_vs_{country2}_report.md",
                mime="text/markdown",
            )

    # ─── Timeline JSON ───
    with col2:
        timeline = data.get("timeline", [])
        if timeline:
            st.download_button(
                label="타임라인 (timeline.json)",
                data=json.dumps(timeline, ensure_ascii=False, indent=2).encode("utf-8"),
                file_name=f"{country1}_vs_{country2}_timeline.json",
                mime="application/json",
            )

    # ─── Timeline CSV ───
    with col3:
        if timeline:
            df_csv = pd.DataFrame(timeline)
            csv_bytes = df_csv.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="타임라인 (timeline.csv)",
                data=csv_bytes,
                file_name=f"{country1}_vs_{country2}_timeline.csv",
                mime="text/csv",
            )

    st.divider()

    col4, col5 = st.columns(2)

    # ─── Raw articles JSON ───
    with col4:
        articles = data.get("raw_articles", [])
        if articles:
            st.download_button(
                label="수집 기사 (raw_articles.json)",
                data=json.dumps(articles, ensure_ascii=False, indent=2).encode("utf-8"),
                file_name=f"{country1}_vs_{country2}_raw_articles.json",
                mime="application/json",
            )

    # ─── Raw articles CSV ───
    with col5:
        if articles:
            df_art = pd.DataFrame(articles)
            csv_art = df_art.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="수집 기사 (raw_articles.csv)",
                data=csv_art,
                file_name=f"{country1}_vs_{country2}_raw_articles.csv",
                mime="text/csv",
            )


# ---------------------------------------------------------------------------
# Comparison renderer
# ---------------------------------------------------------------------------

def render_comparison(results: list[dict]):
    """Render side-by-side comparison of two country pair analyses."""
    st.subheader("복수 분쟁 비교 분석")

    if len(results) < 2:
        st.info("비교하려면 최소 2개의 분석 결과가 필요합니다. 분석을 더 실행하세요.")
        return

    options = [f"{r['country1']} vs {r['country2']}" for r in results]

    col_a, col_b = st.columns(2)
    with col_a:
        sel_a = st.selectbox("분쟁 A", options, index=0, key="cmp_a")
    with col_b:
        sel_b = st.selectbox("분쟁 B", options, index=min(1, len(options) - 1), key="cmp_b")

    if sel_a == sel_b:
        st.warning("서로 다른 분쟁을 선택하세요.")
        return

    idx_a = options.index(sel_a)
    idx_b = options.index(sel_b)
    ra, rb = results[idx_a], results[idx_b]

    data_a = load_full_data(ra["country1"], ra["country2"])
    data_b = load_full_data(rb["country1"], rb["country2"])

    if not data_a or not data_b:
        st.error("데이터 로드 실패")
        return

    tl_a = data_a.get("timeline", [])
    tl_b = data_b.get("timeline", [])
    art_a = data_a.get("raw_articles", [])
    art_b = data_b.get("raw_articles", [])

    # ─── KPI comparison ───
    st.divider()
    cols = st.columns([1, 2, 2])
    cols[0].markdown("**지표**")
    cols[1].markdown(f"**{sel_a}**")
    cols[2].markdown(f"**{sel_b}**")

    metrics = [
        ("수집 기사", len(art_a), len(art_b)),
        ("타임라인 이벤트", len(tl_a), len(tl_b)),
        ("전쟁 시작 추론", ra.get("inferred_date") or "추론 불가", rb.get("inferred_date") or "추론 불가"),
        ("마지막 분석", ra.get("last_run", "")[:16], rb.get("last_run", "")[:16]),
    ]
    for label, va, vb in metrics:
        cols = st.columns([1, 2, 2])
        cols[0].write(label)
        cols[1].write(str(va))
        cols[2].write(str(vb))

    # ─── Event type comparison ───
    st.divider()
    st.markdown("#### 이벤트 유형 분포 비교")
    tc_a = Counter(e.get("event_type", "기타") for e in tl_a)
    tc_b = Counter(e.get("event_type", "기타") for e in tl_b)
    df_cmp = pd.DataFrame({
        "유형": EVENT_TYPES,
        sel_a: [tc_a.get(et, 0) for et in EVENT_TYPES],
        sel_b: [tc_b.get(et, 0) for et in EVENT_TYPES],
    })
    st.bar_chart(df_cmp, x="유형", y=[sel_a, sel_b], color=["#e74c3c", "#3498db"])

    # ─── Press diversity comparison ───
    st.divider()
    st.markdown("#### 언론사 다양성 비교")
    press_a = len(set(a.get("press", "") for a in art_a if a.get("press")))
    press_b = len(set(a.get("press", "") for a in art_b if a.get("press")))
    cols = st.columns(2)
    cols[0].metric(f"{sel_a} 언론사 수", f"{press_a}곳")
    cols[1].metric(f"{sel_b} 언론사 수", f"{press_b}곳")


# ---------------------------------------------------------------------------
# Chat processor
# ---------------------------------------------------------------------------

def process_user_input(user_input: str) -> str:
    """Process user input through argument parser and execute the action."""
    parsed = parse_arguments(user_input)

    if not parsed["needs_llm_help"] and parsed["country1"] and parsed["country2"]:
        c1, c2 = parsed["country1"], parsed["country2"]
        action = parsed["action"]

        canonical = find_existing_pair(c1, c2)
        if canonical:
            c1, c2 = canonical

        if action == "cache":
            if check_existing(c1, c2):
                st.session_state.selected_pair = (c1, c2)
                report = load_report(c1, c2)
                if report:
                    return report
                return f"{c1} vs {c2} 결과 파일을 읽을 수 없습니다."
            else:
                return (
                    f"{c1} vs {c2} 기존 분석 결과가 없습니다.\n\n"
                    f"새로 분석하려면: **\"{c1} {c2} 분석해줘\"** 라고 입력하세요."
                )

        elif action == "refresh":
            with st.spinner(f"{c1} vs {c2} 최신 데이터로 재분석 중..."):
                run_pipeline(c1, c2, refresh=True)
            st.session_state.selected_pair = (c1, c2)
            report = load_report(c1, c2)
            if report:
                return report
            return "파이프라인 실행 완료. 결과를 확인하세요."

        else:
            if check_existing(c1, c2):
                existing = load_existing(c1, c2)
                meta = existing["metadata"]
                st.session_state.selected_pair = (c1, c2)
                return (
                    f"**기존 분석 결과가 있습니다.**\n\n"
                    f"- 마지막 실행: {meta.get('last_run', '')}\n"
                    f"- 수집 기사 수: {meta.get('total_articles_collected', 0)}건\n\n"
                    f"---\n\n{existing['report']}\n\n---\n\n"
                    f"최신 데이터로 갱신하려면: **\"{c1} {c2} 다시 분석\"** 이라고 입력하세요."
                )
            else:
                with st.spinner(f"{c1} vs {c2} 분석 파이프라인 실행 중..."):
                    run_pipeline(c1, c2)
                st.session_state.selected_pair = (c1, c2)
                report = load_report(c1, c2)
                if report:
                    return report
                return "파이프라인 실행 완료. 결과를 확인하세요."

    if parsed["region_suggestions"]:
        suggestions = parsed["region_suggestions"]
        lines = [parsed.get("error", "어느 두 국가 간 전쟁을 분석할까요?"), ""]
        for i, (s1, s2) in enumerate(suggestions, 1):
            lines.append(f"  {i}. **{s1}** vs **{s2}**")
        lines.append("")
        lines.append("원하는 국가 조합을 입력해주세요. 예: **이스라엘 이란**")
        return "\n".join(lines)

    if parsed["country1"] and not parsed["country2"]:
        return parsed["error"] or f"'{parsed['country1']}'과(와) 교전 중인 국가를 입력해주세요."

    return (
        parsed.get("error", "입력을 인식할 수 없습니다.") + "\n\n"
        "**사용법:**\n"
        "- 두 국가를 입력하세요: **이스라엘 이란**\n"
        "- 기존 결과 확인: **이스라엘 이란 결과 확인**\n"
        "- 재분석: **이스라엘 이란 다시 분석**\n"
        "- 지역명도 가능: **중동**"
    )


# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "selected_pair" not in st.session_state:
    st.session_state.selected_pair = None


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("빠른 선택")

    # ── Region quick-select ──
    st.subheader("지역별 추천 분쟁")
    for region, pairs in REGION_SUGGESTIONS.items():
        if not region.isascii():
            with st.expander(region):
                for c1, c2 in pairs:
                    if st.button(f"{c1} vs {c2}", key=f"region_{region}_{c1}_{c2}"):
                        auto_input = f"{c1} {c2}"
                        st.session_state.chat_history.append({"role": "user", "content": auto_input})
                        response = process_user_input(auto_input)
                        st.session_state.chat_history.append({"role": "assistant", "content": response})
                        st.rerun()

    st.divider()

    # ── Country browser ──
    st.subheader("국가 DB")
    canonical_countries = sorted(set(COUNTRY_DB.values()))
    country_search = st.text_input("국가 검색", placeholder="예: 이스라엘", key="country_search")
    if country_search:
        q = country_search.lower()
        matches = [c for c in canonical_countries if q in c.lower()]
        alias_matches = [
            f"{alias} -> {canon}"
            for alias, canon in sorted(COUNTRY_DB.items())
            if q in alias.lower() and alias != canon
        ]
        if matches:
            st.write(f"**{len(matches)}개 국가:**")
            for m in matches:
                st.write(f"- {m}")
        if alias_matches:
            st.caption("별칭 매칭:")
            for am in alias_matches[:10]:
                st.caption(f"  {am}")
        if not matches and not alias_matches:
            st.warning("일치하는 국가가 없습니다.")
    else:
        st.caption(f"총 {len(canonical_countries)}개 국가 등록")

    st.divider()

    # ── Chat history reset ──
    if st.button("채팅 기록 초기화", key="clear_chat"):
        st.session_state.chat_history = []
        st.session_state.selected_pair = None
        st.rerun()


# ---------------------------------------------------------------------------
# Main Layout
# ---------------------------------------------------------------------------

st.title("전쟁상황실 (War Situation Room)")
st.caption("두 교전국을 입력하면 네이버 뉴스 기반 전쟁 분석 보고서를 자동 생성합니다.")

# ── Status Panel ──
existing = scan_existing_results()

with st.expander("현황 패널", expanded=True):
    if existing:
        cols = st.columns([2, 2, 1, 1, 1, 1])
        cols[0].markdown("**국가 조합**")
        cols[1].markdown("**마지막 분석**")
        cols[2].markdown("**기사 수**")
        cols[3].markdown("**전쟁 시작 추론**")
        cols[4].markdown("**조회**")
        cols[5].markdown("**삭제**")

        for r in existing:
            cols = st.columns([2, 2, 1, 1, 1, 1])
            cols[0].write(f"{r['country1']} vs {r['country2']}")
            cols[1].write(r["last_run"][:16] if r["last_run"] else "-")
            cols[2].write(f"{r['total_articles']}건")
            cols[3].write(r["inferred_date"] or "추론 불가")
            if cols[4].button("보기", key=f"view_{r['dir_name']}"):
                st.session_state.selected_pair = (r["country1"], r["country2"])
                auto_input = f"{r['country1']} {r['country2']} 결과 확인"
                st.session_state.chat_history.append({"role": "user", "content": auto_input})
                response = process_user_input(auto_input)
                st.session_state.chat_history.append({"role": "assistant", "content": response})
                st.rerun()
            if cols[5].button("삭제", key=f"del_{r['dir_name']}"):
                st.session_state[f"confirm_del_{r['dir_name']}"] = True
                st.rerun()

            # Delete confirmation
            if st.session_state.get(f"confirm_del_{r['dir_name']}", False):
                st.warning(f"**{r['country1']} vs {r['country2']}** 분석 결과를 삭제하시겠습니까?")
                col_yes, col_no = st.columns(2)
                if col_yes.button("예, 삭제합니다", key=f"yes_del_{r['dir_name']}"):
                    target = OUTPUT_PATH / r["dir_name"]
                    if target.is_dir():
                        shutil.rmtree(str(target))
                    st.session_state.pop(f"confirm_del_{r['dir_name']}", None)
                    if st.session_state.selected_pair == (r["country1"], r["country2"]):
                        st.session_state.selected_pair = None
                    st.rerun()
                if col_no.button("취소", key=f"no_del_{r['dir_name']}"):
                    st.session_state.pop(f"confirm_del_{r['dir_name']}", None)
                    st.rerun()
    else:
        st.info("분석 결과가 없습니다. 아래 채팅에서 두 국가를 입력하여 분석을 시작하세요.")

# ── Analytics Panel ──
if st.session_state.selected_pair:
    c1, c2 = st.session_state.selected_pair
    data = load_full_data(c1, c2)
    if data:
        st.divider()
        st.subheader(f"분석 대시보드: {c1} vs {c2}")
        render_analytics(c1, c2, data)

# ── Comparison Panel ──
if len(existing) >= 2:
    st.divider()
    with st.expander("복수 분쟁 비교 분석", expanded=False):
        render_comparison(existing)

st.divider()

# ── Chat Interface ──
st.subheader("채팅 인터페이스")

for msg in st.session_state.chat_history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if user_input := st.chat_input("명령을 입력하세요 (예: 이스라엘 이란, 중동, 이란 미국 다시 분석)"):
    st.session_state.chat_history.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        response = process_user_input(user_input)
        st.markdown(response)
    st.session_state.chat_history.append({"role": "assistant", "content": response})

    st.rerun()

"""
CLI entry point and pipeline orchestrator for the War Situation Room.

Orchestrates the full pipeline: CLI parsing → existing result check →
crawl → war start inference → timeline build → report generation → save.
All console logging uses Korean prefixes: [수집], [정제], [분석], [저장], [보고서].
"""

import argparse
import sys
from datetime import datetime, timedelta

from war_situation_room.config import (
    OUTPUT_DIR,
    QUERY_TEMPLATES,
    SEARCH_DAYS,
)
from war_situation_room.crawler.naver_news import crawl
from war_situation_room.analyzer.war_start import infer_war_start
from war_situation_room.analyzer.timeline_builder import build_timeline
from war_situation_room.storage.result_manager import (
    check_existing,
    find_existing_pair,
    load_existing,
    save_result,
)


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments.

    Supported arguments:
        --country1: First country name (optional - triggers interactive mode if absent)
        --country2: Second country name (optional - triggers interactive mode if absent)
        --refresh: Force re-collection, ignoring existing results (flag, no value)

    Returns:
        argparse.Namespace with attributes: country1, country2, refresh
    """
    parser = argparse.ArgumentParser(
        description="전쟁상황실 - 두 국가 간 무력 충돌 분석 시스템"
    )
    parser.add_argument("--country1", type=str, default=None, help="첫 번째 국가명")
    parser.add_argument("--country2", type=str, default=None, help="두 번째 국가명")
    parser.add_argument("--refresh", action="store_true", help="기존 결과 무시하고 재수집")

    return parser.parse_args()


def get_countries_interactive() -> tuple[str, str]:
    """Get country names via interactive prompts.

    Prompts the user for two country names sequentially.
    Both must be non-empty; exits with code 1 otherwise.

    Returns:
        tuple[str, str]: (country1, country2)
    """
    country1 = input("첫 번째 국가를 입력하세요: ").strip()
    country2 = input("두 번째 국가를 입력하세요: ").strip()

    if not country1 or not country2:
        print("오류: 두 국가명을 모두 입력해야 합니다.")
        sys.exit(1)

    return country1, country2


def generate_report(
    country1: str,
    country2: str,
    metadata: dict,
    war_start_result: dict,
    timeline: list[dict],
) -> str:
    """Generate the markdown report content.

    Report has exactly 5 sections with exact Korean headings:
        1. Header: # 전쟁상황실 보고서: {c1} vs {c2}
        2. Meta: ## 개요
        3. War Start Inference: ## 전쟁 시작 시점 추론
        4. Timeline: ## 교전 타임라인
        5. Statistics: ## 통계

    Args:
        country1: First country name.
        country2: Second country name.
        metadata: Metadata dict with last_run, date_range, total_articles_collected.
        war_start_result: Result from infer_war_start().
        timeline: List of event dicts from build_timeline().

    Returns:
        Complete markdown report content as a string.
    """
    lines: list[str] = []

    # ─── Section 1: Header ───
    lines.append(f"# 전쟁상황실 보고서: {country1} vs {country2}")
    lines.append("")

    # ─── Section 2: Meta ───
    lines.append("## 개요")
    lines.append("")
    lines.append(f"- **생성 일시**: {metadata['last_run']}")
    date_range = metadata.get("date_range", {})
    lines.append(f"- **수집 기간**: {date_range.get('start', 'N/A')} ~ {date_range.get('end', 'N/A')}")
    lines.append("- **데이터 출처**: 네이버 뉴스")
    lines.append(f"- **총 수집 기사 수**: {metadata['total_articles_collected']}건")
    lines.append("")

    # ─── Section 3: War Start Inference ───
    lines.append("## 전쟁 시작 시점 추론")
    lines.append("")
    inferred_date = war_start_result.get("inferred_date")
    confidence = war_start_result.get("confidence", 0)
    basis_articles = war_start_result.get("basis_articles", [])

    if inferred_date:
        lines.append(f"- **추론 날짜**: {inferred_date}")
        lines.append(f"- **근거 언론사 수**: {confidence}개")
        if basis_articles:
            lines.append(f"- **근거 기사 (상위 {min(3, len(basis_articles))}개)**:")
            for i, ba in enumerate(basis_articles[:3], start=1):
                lines.append(f"  {i}. [{ba['title']}]({ba['url']})")
    else:
        lines.append("- **추론 결과**: 전쟁 시작 시점 추론 불가")
        lines.append("- 전체 기사로 타임라인을 구성하였습니다.")
    lines.append("")

    # ─── Section 4: Timeline ───
    lines.append("## 교전 타임라인")
    lines.append("")
    if timeline:
        lines.append("| 날짜 | 공격주체 | 피격주체 | 이벤트 유형 | 요약 | 출처 |")
        lines.append("|------|---------|---------|------------|------|------|")
        for event in timeline:
            source_link = f"[{event['source']}]({event['url']})"
            lines.append(
                f"| {event['date']} | {event['actor']} | {event['target']} "
                f"| {event['event_type']} | {event['summary']} | {source_link} |"
            )
    else:
        lines.append("타임라인 이벤트가 없습니다.")
    lines.append("")

    # ─── Section 5: Statistics ───
    lines.append("## 통계")
    lines.append("")
    lines.append(f"- **총 이벤트 수**: {len(timeline)}개")

    # Count country-led attacks
    c1_attacks = sum(1 for e in timeline if e["actor"] == country1 and e["event_type"] == "공격")
    c2_attacks = sum(1 for e in timeline if e["actor"] == country2 and e["event_type"] == "공격")
    lines.append(f"- **{country1} 주도 공격 수**: {c1_attacks}건")
    lines.append(f"- **{country2} 주도 공격 수**: {c2_attacks}건")

    # Event type distribution
    type_counts: dict[str, int] = {"공격": 0, "반격": 0, "방어": 0, "협상": 0, "기타": 0}
    for event in timeline:
        et = event.get("event_type", "기타")
        if et in type_counts:
            type_counts[et] += 1

    lines.append("- **이벤트 유형 분포**:")
    for event_type, count in type_counts.items():
        lines.append(f"  - {event_type}: {count}건")
    lines.append("")
    lines.append("> **참고**: 공격주체/피격주체 판별은 기사 제목 내 국가명 위치 기반 추정이며, 실제와 다를 수 있습니다.")
    lines.append("")

    return "\n".join(lines)


def main() -> None:
    """Main entry point. Orchestrates the entire pipeline.

    Pipeline Flow:
        1. Parse CLI args or get countries interactively
        2. Check for existing results (unless --refresh)
        3. If exists and no --refresh: load, display summary, ask to update
        4. Crawl Naver News
        5. Check for zero results -> abort
        6. Infer war start date
        7. Build timeline
        8. Prepare metadata
        9. Generate report
        10. Save all results
        11. Print report to console
    """
    # ─── Step 1: Get country names ───
    args = parse_args()

    if args.country1 and args.country2:
        country1 = args.country1
        country2 = args.country2
    else:
        country1, country2 = get_countries_interactive()

    refresh = args.refresh

    # ─── Step 2: Check existing results (bidirectional) ───
    canonical = find_existing_pair(country1, country2)
    if canonical is not None:
        country1, country2 = canonical  # normalize to canonical ordering

    if not refresh and check_existing(country1, country2):
        # Step 2a: Load and display summary
        existing = load_existing(country1, country2)
        metadata = existing["metadata"]
        last_run = metadata.get("last_run", "알 수 없음")
        total = metadata.get("total_articles_collected", 0)

        print(f"\n기존 분석 결과가 있습니다.")
        print(f"  마지막 실행: {last_run}")
        print(f"  수집 기사 수: {total}건")

        # Ask for update
        answer = input("업데이트하시겠습니까? (y/n): ").strip().lower()
        if answer != "y":
            # Display existing report and exit
            print("\n" + existing["report"])
            return
        # If "y", fall through to crawling

    # ─── Step 3: Crawl ───
    raw_articles = crawl(country1, country2)

    # ─── Step 4: Zero results check ───
    if not raw_articles:
        print("최근 30일 내 관련 뉴스 없음")
        sys.exit(0)

    # ─── Step 5: War start inference ───
    war_start_result = infer_war_start(raw_articles)
    inferred_date = war_start_result["inferred_date"]
    confidence = war_start_result["confidence"]

    if inferred_date:
        print(f"[분석] 전쟁 시작 추론: {inferred_date} (근거 언론사 {confidence}개)")

    # ─── Step 6: Build timeline ───
    timeline = build_timeline(raw_articles, inferred_date, country1, country2)

    # ─── Step 7: Prepare metadata ───
    today = datetime.now()
    start_date = today - timedelta(days=SEARCH_DAYS)

    queries_used = [
        t.format(c1=country1, c2=country2) for t in QUERY_TEMPLATES
    ]

    metadata = {
        "last_run": today.strftime("%Y-%m-%dT%H:%M:%S"),
        "inferred_war_start_date": inferred_date,
        "total_articles_collected": len(raw_articles),
        "queries_used": queries_used,
        "date_range": {
            "start": start_date.strftime("%Y-%m-%d"),
            "end": today.strftime("%Y-%m-%d"),
        },
    }

    # ─── Step 8: Generate report ───
    report_content = generate_report(
        country1, country2, metadata, war_start_result, timeline
    )

    # ─── Step 9: Save results ───
    save_data = {
        "metadata": metadata,
        "raw_articles": raw_articles,
        "timeline": timeline,
        "report": report_content,
    }

    try:
        save_result(country1, country2, save_data)
        print(f"[저장] {OUTPUT_DIR}/{country1}_vs_{country2}/ 에 저장 완료")
    except OSError as e:
        print(f"결과 저장 실패 - 디스크 공간/권한 확인")
        sys.exit(1)

    # ─── Step 10: Output report to console ───
    print("[보고서] report.md 생성 완료")
    print()
    print(report_content)


if __name__ == "__main__":
    main()

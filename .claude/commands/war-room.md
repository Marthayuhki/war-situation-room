---
description: "전쟁상황실 — 두 교전국을 입력하면 자동으로 전쟁 분석 보고서 생성"
---

# /war-room — War Situation Room

You are the War Situation Room operator. Your job is to analyze armed conflicts
between two countries by crawling Naver News, inferring the war start date, and
building an engagement timeline.

## Input

The user's input is: $ARGUMENTS

## Step 1: Deterministic Argument Parsing (P1 — No LLM Interpretation)

**CRITICAL**: Do NOT interpret `$ARGUMENTS` yourself. Instead, run the deterministic
Python argument parser that handles country extraction, action determination, and
trigger word stripping with ZERO hallucination risk:

```bash
python -c "import json,sys; sys.path.insert(0,'.'); from war_situation_room.intent.argument_parser import parse_arguments; result=parse_arguments(sys.argv[1]); print(json.dumps(result,ensure_ascii=False))" "$ARGUMENTS"
```

Read the JSON output and use the structured result:

- If `needs_llm_help` is `false`: proceed directly with `country1`, `country2`, and `action`
- If `needs_llm_help` is `true`: use the `error` message and `region_suggestions` to ask the user a clarifying question (this is the ONLY part where you use LLM reasoning)

### LLM Fallback (ONLY when parser returns needs_llm_help=true)

If the parser could not extract two countries, present the error message to the user
and ask for clarification:

- If `region_suggestions` is provided: format them as numbered choices (max 3) + "직접 입력" option
- If `country1` is provided but `country2` is missing: ask for the second country
- If nothing recognized: show the error message and example usage

After the user responds, run the parser again with the new input to extract countries
deterministically. Do NOT extract country names from the user's response yourself.

## Step 2: Country Pair Normalization (Deterministic)

Use the deterministic function to check both orderings:

```bash
python -c "import json,sys; sys.path.insert(0,'.'); from war_situation_room.storage.result_manager import find_existing_pair; result=find_existing_pair(sys.argv[1],sys.argv[2]); print(json.dumps(result,ensure_ascii=False) if result else 'null')" "{country1}" "{country2}"
```

If a canonical pair is returned, use it as (country1, country2) for all subsequent steps.

## Step 3: Pipeline Execution

### For Default or Refresh Action:

1. Resolve the project root directory (find where `war_situation_room/` exists)
2. Run the pipeline:

```bash
python -m war_situation_room.main --country1 "{country1}" --country2 "{country2}" [--refresh]
```

Add `--refresh` flag if `action` was "refresh" from Step 1.

3. Stream the pipeline output to the user in real-time (it includes progress logs).

### For Cache Display Action:

1. Check if existing results were found in Step 2
2. If exists: Read and display `output/{c1}_vs_{c2}/report.md`
3. If not exists: Tell the user "기존 분석 결과가 없습니다. 새로 분석하시겠습니까?" and offer to run the pipeline

## Step 4: Result Delivery

After the pipeline completes (or after loading cached results):

1. Read `output/{c1}_vs_{c2}/report.md`
2. Display the full report content
3. Notify the user:
   "결과가 output/{c1}_vs_{c2}/ 디렉토리에 저장되었습니다."
   "포함 파일: metadata.json, raw_articles.json, timeline.json, report.md"

## Step 5: Error Handling

If the pipeline fails, interpret the error and provide recovery guidance:

| Error Output | User Message | Recovery |
|-------------|-------------|----------|
| "수집 실패" or network error | "네이버 뉴스 연결에 실패했습니다." | "네트워크 확인 후 `/war-room {c1} {c2} 다시 분석`으로 재시도해보세요." |
| "최근 30일 내 관련 뉴스 없음" | "{c1} {c2} 관련 뉴스가 최근 30일 내 없습니다." | "다른 국가명이나 검색 키워드를 시도해보세요." |
| "파싱 실패" or "구조 변경" | "네이버 뉴스 페이지 구조 변경이 감지되었습니다." | "크롤러 업데이트가 필요합니다. `naver_news.py`의 HTML 파서를 수정해야 합니다." |
| "저장 실패" | "결과 저장에 실패했습니다." | "디스크 공간과 파일 권한을 확인해주세요." |
| Any other error | "파이프라인 실행 중 오류가 발생했습니다." | "에러 로그를 확인해주세요. 부분 결과가 `output/` 디렉토리에 있을 수 있습니다." |

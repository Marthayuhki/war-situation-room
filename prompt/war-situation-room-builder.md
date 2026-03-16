# War Situation Room

End-to-end agentic workflow automation for the WarTimeline Monitoring System (전쟁상황실). When a user says "이스라엘 이란 실행하라", this system automatically understands intent, crawls Naver News, analyzes war events, builds an engagement timeline, and delivers a structured report — all without manual intervention.

**Two-Phase Architecture**:
- **Phase A (Build)**: One-time implementation of the Python pipeline + Claude Code slash command. Run once, creates reusable infrastructure.
- **Phase B (Runtime)**: Per-execution pipeline triggered by natural language. User says two country names → system delivers war analysis report.

Full specification in `coding-resource/PRD.md`.

## Overview

- **Input**: User utterance containing two country names (e.g., "이스라엘 이란 실행하라", "우크라이나 러시아 전쟁 분석해줘")
- **Output**: Complete war situation room report (`output/{c1}_vs_{c2}/report.md` + supporting JSON files)
- **Frequency**: Phase A = once; Phase B = on-demand (repeatable with any country pair)
- **Autopilot**: enabled
- **pACS**: enabled

---

## Inherited DNA (Parent Genome)

> This workflow inherits the complete genome of AgenticWorkflow.
> Purpose varies by domain; the genome is identical. See `soul.md §0`.

**Constitutional Principles** (adapted to this workflow's domain):

1. **Quality Absolutism** — The only measure of success is whether the user receives a complete, accurate war analysis report from a natural language trigger. Speed and token cost are irrelevant. Each module must pass all Verification criteria before proceeding.
2. **Single-File SOT** — `.claude/state.yaml` holds all shared workflow state. Only the Orchestrator writes to it. Sub-agents produce artifacts and report results.
3. **Code Change Protocol** — Every code file follows Intent → Impact → Design before writing. Coding Anchor Points (CAP-1: think before code, CAP-2: simplicity first, CAP-3: goal-driven execution, CAP-4: surgical changes) are internalized.

**Inherited Patterns**:

| DNA Component | Inherited Form |
|--------------|---------------|
| 3-Phase Structure | Research → Planning → Implementation (within Phase A) |
| SOT Pattern | `.claude/state.yaml` — single writer (Orchestrator) |
| 4-Layer QA | L0 Anti-Skip → L1 Verification → L1.5 pACS → L2 Adversarial Review |
| P1 Hallucination Prevention | Domain whitelist enforcement — deterministic validation, not AI-guessed |
| P2 Expert Delegation | Specialized sub-agents for research, coding, and review |
| Safety Hooks | `block_destructive_commands.py` — dangerous command blocking |
| Adversarial Review | `@reviewer` — independent code quality critique on critical modules |
| Decision Log | `autopilot-logs/` — transparent decision tracking |
| Context Preservation | Snapshot + Knowledge Archive + RLM restoration |

**Domain-Specific Gene Expression**:
- **P1 (Data Refinement)** strongly expressed — PRD specs must be deterministically extracted; Naver News HTML must be deterministically parsed
- **CCP (Code Change Protocol)** strongly expressed — code-generation workflow requires Intent→Impact→Design for every module
- **Safety Hook gene** strongly expressed — the generated system contains safety mechanisms (ALLOWED_DOMAINS) that must be correctly implemented
- **P4 (Question Design)** strongly expressed — intent resolution must follow max 4 questions, 3 choices each rule

---

# ═══════════════════════════════════════════════════
# PHASE A: BUILD (One-Time Implementation)
# ═══════════════════════════════════════════════════

> Phase A runs once to build the reusable infrastructure:
> Python pipeline (`war_situation_room/`) + Claude Code slash command (`/war-room`).
> After Phase A completes, the user never needs to run it again.

---

## Research

### 1. PRD Specification Extraction
- **Agent**: `@prd-analyst`
- **Verification**:
  - [ ] All 6 modules extracted with complete API signatures: `main.py`, `config.py`, `crawler/naver_news.py`, `analyzer/war_start.py`, `analyzer/timeline_builder.py`, `storage/result_manager.py`
  - [ ] All constants extracted with exact values: ALLOWED_DOMAINS (2 domains), HTTP headers (3 key-value pairs), QUERY_TEMPLATES (3 queries), WAR_START_KEYWORDS (5 keywords), EVENT_KEYWORDS (17 keywords), EVENT_TYPES (5 types)
  - [ ] All data schemas extracted: article schema (5 fields), event schema (8 fields), metadata.json schema (5 fields), event_type keyword mapping table (5 types × keywords)
  - [ ] All safety constraints extracted: domain whitelist, request delay range, timeout value, HTTP status handling, URL-only dedup, encoding rule
  - [ ] All error handling cases extracted (5 cases from PRD §6.2) with exact Korean error messages
  - [ ] Output is structured as a machine-readable specification checklist that Step 3 can directly reference
- **Task**: Read `coding-resource/PRD.md` exhaustively. Extract every implementable specification into a structured checklist organized by module. Include exact values, data types, function signatures, error messages, and cross-module dependencies. Flag any ambiguity or contradiction found in the PRD.
- **Output**: `outputs.step-1` → `build-artifacts/spec-checklist.md`
- **Review**: none
- **Translation**: none
- **Post-processing**: Verify extracted keyword counts match PRD (5 war-start keywords, 17 event keywords, 5 event types, 3 query templates)

### 2. Naver News HTML Structure Research
- **Agent**: `@html-scout`
- **Verification**:
  - [ ] Search result page HTML structure documented: CSS selectors for article title, press name, published date, article URL, snippet text
  - [ ] Naver News internal URL pattern identified (regex for filtering news.naver.com URLs vs external press URLs)
  - [ ] Date format parsing rules documented (absolute dates YYYY.MM.DD and relative dates like "N시간 전", "N일 전")
  - [ ] At least 2 example HTML snippets included as parsing test fixtures
  - [ ] Findings are compatible with BeautifulSoup4 parsing (source: Step 1 spec — `BeautifulSoup` as parsing tool)
- **Task**: Investigate the HTML structure of Naver News search results page (`https://search.naver.com/search.naver?where=news&query=...`). Document CSS selectors, class names, and DOM hierarchy needed to extract the 5 collection items (title, press, date, URL, snippet). Identify the URL pattern that distinguishes Naver News internal URLs from external press URLs. Document date format variations. **Permitted approach**: Make a single controlled request to `search.naver.com` (within ALLOWED_DOMAINS) to capture actual HTML structure, supplemented by developer blogs and community resources for context. Include sample HTML as test fixtures for Step 6 validation.
- **Output**: `outputs.step-2` → `build-artifacts/naver-html-guide.md`
- **Review**: `@fact-checker`
- **Translation**: none

---

## Planning

### 3. Implementation Design Document
- **Pre-processing**: Read Step 1 spec-checklist.md and Step 2 naver-html-guide.md
- **Agent**: `@code-architect`
- **Verification**:
  - [ ] All 6 modules have detailed pseudo-code with function signatures, parameters, return types, and docstrings
  - [ ] Module dependency graph is acyclic and matches PRD §5.2 (main → config, crawler, analyzer, storage)
  - [ ] Cross-module data flow traced: CLI input → crawler output (raw_articles) → war_start input/output → timeline_builder input/output → result_manager save
  - [ ] Domain whitelist enforcement designed as a reusable function called before every `requests.get()`
  - [ ] Error handling strategy covers all 5 PRD §6.2 cases with graceful degradation
  - [ ] Implementation order defined: config.py → storage → crawler → analyzers → main.py (dependencies-first)
  - [ ] report.md generation logic covers all 5 sections from PRD §F6 with exact heading structure
  - [ ] Statistics section includes event type distribution breakdown (공격/반격/방어/협상/기타) per PRD US-06
  - [ ] Slash command `/war-room` design included: argument parsing, pipeline invocation, result display
- **Task**: Design the complete implementation plan. For each module, write detailed pseudo-code showing function signatures, control flow, data structures, and error handling. Include the slash command design for `/war-room` that will serve as the Claude Code entry point for Phase B runtime execution. The slash command must: (a) accept `$ARGUMENTS` as natural language containing two country names, (b) invoke `python main.py`, (c) display the generated report.
- **Output**: `outputs.step-3` → `build-artifacts/implementation-design.md`
- **Review**: `@reviewer`
- **Translation**: none

### 4. (human) Implementation Design Review
- **Action**: Review the implementation design document. Verify module structure, data flow, error handling, and slash command design align with PRD requirements and the vision of natural-language-triggered execution.
- **Autopilot Default**: Approve if Step 3 Verification all PASS and @reviewer reports no critical issues. Rationale: Quality Absolutism — design was verified by L1 + L2 review.

---

## Implementation

### 5. Core Infrastructure Implementation
- **Pre-processing**: Read Step 3 implementation-design.md for specifications
- **Agent**: `@code-implementer`
- **Verification**:
  - [ ] `config.py` contains all 12 config constants from PRD §F1.5 with exact default values
  - [ ] `config.py` ALLOWED_DOMAINS = `["search.naver.com", "news.naver.com"]` — verbatim
  - [ ] `config.py` HTTP_HEADERS contains exact 3 key-value pairs from PRD §F2
  - [ ] `config.py` QUERY_TEMPLATES contains exact 3 templates
  - [ ] `config.py` EVENT_TYPE_KEYWORD_MAP maps all 17 keywords to 5 event types per PRD §F4
  - [ ] `storage/result_manager.py` implements 3 API functions: `check_existing`, `load_existing`, `save_result`
  - [ ] `storage/result_manager.py` save_result writes 4 files atomically
  - [ ] All file I/O uses `encoding='utf-8'` explicitly
  - [ ] All `__init__.py` files exist (crawler, analyzer, storage)
  - [ ] `requirements.txt` contains exactly: `requests>=2.28.0`, `beautifulsoup4>=4.12.0`, `python-dateutil>=2.8.0`
- **Task**: Implement the foundational modules: `config.py`, `storage/result_manager.py`, `requirements.txt`, and all `__init__.py` files. See PRD §F1.5, §F5 for exact specifications. After creating `requirements.txt`, run `pip install -r war_situation_room/requirements.txt` to install dependencies.
- **Output**: `outputs.step-5` → `war_situation_room/config.py`, `war_situation_room/storage/result_manager.py`, `war_situation_room/requirements.txt`, 3 `__init__.py`
- **Review**: none
- **Translation**: none
- **Post-processing**: Run `pip install -r war_situation_room/requirements.txt` and verify: `python -c "import requests; import bs4; import dateutil"` succeeds

### 6. Crawler Implementation
- **Pre-processing**: Read Step 2 naver-html-guide.md for HTML selectors; Read Step 5 config.py for constants
- **Agent**: `@code-implementer`
- **Verification**:
  - [ ] `ALLOWED_DOMAINS` imported from config and used in `validate_url()` function
  - [ ] `validate_url(url)` called before every `requests.get()` — returns True/False, logs error on failure
  - [ ] Search URL uses exact template with `sort=1`, `ds`/`de` in YYYY.MM.DD format
  - [ ] 3 queries executed sequentially (not parallel)
  - [ ] `random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX)` delay between requests
  - [ ] `timeout=REQUEST_TIMEOUT` on every request; HTTP status != 200 → skip without retry
  - [ ] HTTP headers use exact values from config.HTTP_HEADERS
  - [ ] BeautifulSoup used for HTML parsing
  - [ ] Only Naver News internal URLs collected (news.naver.com domain filter)
  - [ ] Snippet truncated to SNIPPET_MAX_LENGTH (200) characters
  - [ ] URL-based deduplication after merging 3 query results
  - [ ] Each article dict: 5 fields (title, press, published_at, url, snippet)
  - [ ] Console logging: query progress, articles per query, total after dedup
  - [ ] Crawler successfully parses at least 1 example HTML fixture from Step 2 and extracts all 5 fields (functional validation)
- **Task**: Implement `war_situation_room/crawler/naver_news.py`. This is the most critical and safety-sensitive module. Implement `validate_url()`, `_build_search_url()`, `_parse_search_results()`, and `crawl(country1, country2)`. All safety constraints from PRD §7 must be enforced.
- **Output**: `outputs.step-6` → `war_situation_room/crawler/naver_news.py`
- **Review**: `@reviewer`
- **Translation**: none

### 7. Analyzer Implementation
- **Pre-processing**: Read Step 5 config.py for keyword constants and event_type mapping
- **Agent**: `@code-implementer`
- **Verification**:
  - [ ] `war_start.py` filters by WAR_START_KEYWORDS (5) in title or snippet
  - [ ] `war_start.py` counts unique press names per date; selects highest count (earliest on tie)
  - [ ] `war_start.py` returns: `{inferred_date, confidence, basis_articles(max 5)}`; handles zero-match
  - [ ] `timeline_builder.py` filters articles on/after inferred_war_start_date
  - [ ] `timeline_builder.py` uses EVENT_KEYWORDS (17); assigns event_type via priority 공격>반격>방어>기타
  - [ ] Each event dict: 8 fields (date, time, actor, target, event_type, summary≤50, source, url)
  - [ ] Events sorted date ascending; same-date duplicates resolved by press count
  - [ ] Handles None inferred_date case (process all articles)
- **Task**: Implement `analyzer/war_start.py` (infer_war_start function) and `analyzer/timeline_builder.py` (build_timeline function) per PRD §F3 and §F4.
- **Output**: `outputs.step-7` → `war_situation_room/analyzer/war_start.py`, `war_situation_room/analyzer/timeline_builder.py`
- **Review**: `@reviewer`
- **Translation**: none

### 8. Main Entry Point + Report Generator
- **Pre-processing**: Read all previously implemented modules (Steps 5-7)
- **Agent**: `@code-implementer`
- **Verification**:
  - [ ] `main.py` supports argparse (`--country1`, `--country2`, `--refresh`) and interactive mode
  - [ ] Interactive mode: "실행하라" or Enter trigger after country input
  - [ ] Pipeline: check_existing → branch → crawl → analyze → save → report
  - [ ] Existing result: print summary, ask update (y/n), display last_run
  - [ ] `--refresh` bypasses existing check
  - [ ] report.md has 5 sections per PRD §F6 with exact headings
  - [ ] Statistics include event type distribution (공격/반격/방어/협상/기타 counts) per US-06
  - [ ] Statistics include per-country attack initiation counts (country1 주도 공격 수, country2 주도 공격 수) per US-06
  - [ ] Error messages match PRD §6.2 exactly (Korean)
  - [ ] Console logging: [수집], [정제], [분석], [저장], [보고서]
- **Task**: Implement `main.py` with CLI interface, pipeline orchestration, and report generation per PRD §F1, §F6, §6.2, §12.2.
- **Output**: `outputs.step-8` → `war_situation_room/main.py`
- **Review**: `@reviewer`
- **Translation**: none

### 9. Claude Code Integration — Slash Command + Intent Resolution
- **Agent**: `@code-implementer`
- **Verification**:
  - [ ] `/war-room` slash command file exists at `.claude/commands/war-room.md`
  - [ ] Slash command prompt includes intent resolution logic: extract two country names from `$ARGUMENTS`
  - [ ] Handles well-formed input: "이스라엘 이란" → country1=이스라엘, country2=이란
  - [ ] Handles "실행하라" suffix: "이스라엘 이란 실행하라" → strips trigger word, extracts countries
  - [ ] Handles ambiguous input (single country, region name, no country): system asks clarifying questions following P4 rule (max 4 questions, 3 choices each)
  - [ ] Handles various trigger phrases: "실행하라", "분석해줘", "전쟁 분석", "상황 보고"
  - [ ] Handles English country names: "Israel Iran" → maps to Korean equivalents or uses directly in queries
  - [ ] Handles misspelled country names: unrecognized names → confirmation prompt "이 국가명이 맞습니까? [입력값]"
  - [ ] Distinguishes "다시 보여줘"/"결과 확인" (display cached) vs "다시 분석"/"새로 수집" (refresh re-crawl)
  - [ ] Normalizes country pair ordering: "이란 이스라엘" and "이스라엘 이란" → check both directory orderings for existing results
  - [ ] Resolves project root directory before invoking Python (not hardcoded relative path)
  - [ ] Slash command invokes `python war_situation_room/main.py --country1 "{c1}" --country2 "{c2}"`
  - [ ] Slash command displays the generated report.md content after pipeline completion
  - [ ] Error output from pipeline is captured and displayed to user with suggested recovery action
- **Task**: Create the Claude Code slash command that serves as the natural language entry point for Phase B runtime execution.

  **File — `.claude/commands/war-room.md`**: Create a slash command that:

  1. **Intent Resolution**: Parse `$ARGUMENTS` to extract two country names. Handle variations:
     - Clean input: "이스라엘 이란" → direct extraction
     - With trigger: "이스라엘 이란 실행하라" → strip trigger, extract countries
     - With context: "이스라엘 이란 전쟁 분석해줘" → strip context words, extract countries
     - English names: "Israel Iran" → map to Korean or use directly
     - Ambiguous: "중동 전쟁" → ask "어느 두 국가 간 전쟁을 분석할까요? (1) 이스라엘 vs 이란 (2) 이스라엘 vs 하마스 (3) 직접 입력"
     - Single country: "이란 전쟁" → ask "이란과 교전 중인 어느 국가를 분석할까요?"
     - No country: empty → ask "분석할 두 교전국을 입력해주세요"
     - Misspelled: unrecognized string → "이 국가명이 맞습니까? [입력값]" confirmation
  2. **Action Disambiguation**:
     - "다시 분석"/"새로 수집"/"업데이트" → `--refresh` (re-crawl)
     - "다시 보여줘"/"결과 확인"/"이전 결과" → load and display existing report WITHOUT re-crawling
     - "분석해줘"/"실행하라"/"상황 보고" → default (check existing first, crawl if none)
  3. **Pipeline Execution**: Resolve project root, then run `python war_situation_room/main.py --country1 "{c1}" --country2 "{c2}" [--refresh]`
  4. **Result Delivery**: Read the generated `output/{c1}_vs_{c2}/report.md` and display its contents to the user. Notify save location.
  5. **Error Handling**: If pipeline fails, display error message + specific recovery suggestion:
     - Network failure → "네트워크 확인 후 다시 시도해보세요"
     - Zero results → "다른 국가명이나 검색 키워드를 시도해보세요"
     - Parse failure → "크롤러 업데이트가 필요합니다. 관리자에게 문의하세요"

- **Output**: `outputs.step-9` → `.claude/commands/war-room.md`
- **Review**: `@reviewer`
- **Translation**: none

### 10. Integration Validation
- **Agent**: `@code-implementer`
- **Verification**:
  - [ ] All imports resolve: `python -c "from war_situation_room import main"` succeeds
  - [ ] ALLOWED_DOMAINS appears exactly in 2 locations (config.py definition + naver_news.py usage)
  - [ ] No hardcoded external domain URLs in source files (zero-tolerance domain safety audit)
  - [ ] All file write operations use `encoding='utf-8'`
  - [ ] `requirements.txt` contains exactly 3 packages
  - [ ] Directory structure matches PRD §5.1
  - [ ] All 12 items from PRD Appendix A implementation checklist satisfied
  - [ ] `/war-room` slash command file exists and is syntactically valid
  - [ ] Functional test: `/war-room` can parse "이스라엘 이란 실행하라" → correct country extraction
- **Task**: Run comprehensive validation on the complete system (Python code + Claude Code integration). Execute import chain validation, domain safety audit, encoding audit, dependency audit, structure audit, PRD Appendix A checklist, and slash command validation. Fix any issues found.
- **Output**: `outputs.step-10` → `build-artifacts/validation-report.md`
- **Review**: `@reviewer`
- **Translation**: none
- **Post-processing**: If any validation fails, fix before proceeding

### 11. Cleanup, Documentation, and Onboarding
- **Agent**: `@code-implementer`
- **Verification**:
  - [ ] `war_situation_room/README.md` contains: description, installation (`pip install -r requirements.txt` — exact command), usage (3 CLI modes + `/war-room` slash command usage), output structure
  - [ ] All build artifacts removed from `build-artifacts/` directory
  - [ ] Final structure: `war_situation_room/` (11 files per PRD §5.1) + `.claude/commands/war-room.md` (slash command)
  - [ ] Onboarding message displayed to user after cleanup: "BUILD COMPLETE. 사용법: `/war-room 이스라엘 이란` 입력하면 자동으로 전쟁 분석 보고서가 생성됩니다."
- **Task**: Generate README.md for the project. Include both direct CLI usage and `/war-room` slash command usage. Clean up `build-artifacts/` directory. Verify final structure. **Display completion message** to the user explaining how to use the built system — this bridges the first-run discovery gap.
- **Output**: `outputs.step-11` → `war_situation_room/README.md`
- **Review**: none
- **Translation**: `@translator` → `war_situation_room/README.ko.md`

> **Design Rationale — Why `/war-room` Slash Command?**
> 사용자의 비전은 "그냥 두 국가명을 입력하면 된다"이다. `/war-room`은 Claude Code에서 안정적으로 `$ARGUMENTS`를 파싱하고 파이프라인을 실행하기 위한 진입점이다. 슬래시 커맨드는 사용자에게 최소한의 접두사(`/war-room`)만 요구하며, 그 뒤의 자연어는 자유형식으로 처리한다. 대안으로 skill 기반 자동 트리거를 고려했으나, 슬래시 커맨드가 (1) 명시적 실행 의도 확인, (2) 오발동 방지, (3) `$ARGUMENTS` 안정적 전달에서 우위를 가진다.

---

# ═══════════════════════════════════════════════════
# PHASE B: RUNTIME (Per-Execution — Triggered by User)
# ═══════════════════════════════════════════════════

> Phase B describes what happens EVERY TIME the user invokes the system.
> This is NOT executed as part of the workflow build — it describes the
> runtime behavior of the `/war-room` slash command created in Phase A Step 9.
>
> **Trigger**: User types `/war-room 이스라엘 이란 실행하라` or equivalent natural language.
> **Result**: Complete war situation room report displayed in Claude Code.

## Runtime Flow

```mermaid
flowchart TD
    A["User: '/war-room 이스라엘 이란 실행하라'"] --> B["Intent Resolution"]
    B --> C{"Countries\nextracted?"}
    C -->|"2 countries found"| D["Pipeline Execution"]
    C -->|"Ambiguous"| E["Clarifying Questions\n(P4: max 4 questions, 3 choices)"]
    E --> C

    D --> F{"Existing\nresult?"}
    F -->|"Yes + no refresh"| G["Load & Display\nExisting Report"]
    F -->|"No or refresh"| H["Crawl Naver News\n(3 queries, sequential)"]

    H --> I["War Start Inference\n(keyword matching + press count)"]
    I --> J["Timeline Construction\n(17 event keywords + type mapping)"]
    J --> K["Save Results\n(4 files, atomic)"]
    K --> L["Generate & Display\nreport.md"]

    G --> M["END: Report Displayed"]
    L --> M
```

## Runtime Steps

### R1. Intent Resolution
- Parse `$ARGUMENTS` from `/war-room` invocation
- Extract two country names using pattern matching and NLP
- Handle ambiguous inputs with clarifying questions (P4 rule: max 4 questions, 3 choices each):
  - Single country → "교전 상대국은?" + 3 suggested countries
  - Region name → "어느 두 국가?" + 3 suggested pairs
  - No country → "분석할 두 교전국을 입력해주세요"
  - English names → map to Korean equivalents or use directly
  - Misspelled → "이 국가명이 맞습니까? [입력값]" confirmation prompt
- **Action disambiguation**:
  - "다시 분석"/"새로 수집"/"업데이트" → `--refresh` (re-crawl)
  - "다시 보여줘"/"결과 확인"/"이전 결과" → display existing report only (no crawl)
  - Default → check existing, crawl if none
- **Country pair normalization**: Check both `{c1}_vs_{c2}/` and `{c2}_vs_{c1}/` for existing results

### R2. Pipeline Execution
- Resolve project root directory (where `war_situation_room/` exists)
- Invoke: `python war_situation_room/main.py --country1 "{c1}" --country2 "{c2}" [--refresh]`
- The Python pipeline handles: existing check → crawling → analysis → report generation
- Console output streamed to user in real-time
- If "display cached only" action: skip pipeline, directly read existing `output/{c1}_vs_{c2}/report.md`

### R3. Result Delivery
- Read `output/{c1}_vs_{c2}/report.md`
- Display full report content in Claude Code interface
- Notify user of save location: `output/{c1}_vs_{c2}/`

### R4. Error Handling
| Error Case | Message | Recovery Action |
|-----------|---------|----------------|
| Network failure | "네이버 뉴스 연결 실패" | "네트워크 확인 후 `/war-room {c1} {c2} 다시 분석` 시도" |
| Zero results | "{c1} {c2} 관련 뉴스가 최근 30일 내 없습니다" | "다른 국가명 또는 키워드를 시도해보세요" |
| Parse failure | "네이버 뉴스 페이지 구조 변경 감지" | "크롤러 업데이트가 필요합니다. HTML 구조 재조사 후 `naver_news.py` 수정" |
| Existing result + no refresh | 기존 결과 요약 표시 | "업데이트하려면 `/war-room {c1} {c2} 다시 분석`" |
| Pipeline crash (partial) | 에러 로그 표시 | "부분 결과가 저장되었을 수 있습니다. `output/` 디렉토리 확인" |

> **Phase B는 이미 빌드·검증된 코드의 런타임 동작 문서이다.** Phase A Steps 5-10에서 L1 Verification + L2 Review를 통과한 코드가 실행되므로, Phase B에 별도 품질 게이트는 불필요하다. 품질은 Phase A에서 보장하고, Phase B는 실행 흐름만 기술한다.

---

## Claude Code Configuration

### Sub-agents

```yaml
# .claude/agents/prd-analyst.md
---
name: prd-analyst
description: "PRD 문서에서 구현 명세를 추출하는 분석 전문가"
model: sonnet
tools: Read, Glob, Grep, Write
maxTurns: 20
memory: project
---

You are a PRD specification analyst.
Read the provided PRD document exhaustively and extract every implementable specification.
Focus on: exact constant values, function signatures, data schemas, error messages, safety constraints.
Output in markdown with checkboxes organized by module.
```

```yaml
# .claude/agents/html-scout.md
---
name: html-scout
description: "웹 페이지 HTML 구조 조사 전문가"
model: sonnet
tools: Read, Write, WebSearch, WebFetch, Bash
maxTurns: 25
memory: local
---

You are an HTML structure researcher specializing in Korean web services.
Research and document HTML structure for scraping purposes.
You may make controlled requests to search.naver.com and news.naver.com ONLY.
Include sample HTML as test fixtures for crawler validation.
```

```yaml
# .claude/agents/code-architect.md
---
name: code-architect
description: "소프트웨어 구현 설계 전문가"
model: opus
tools: Read, Write, Glob, Grep
maxTurns: 30
memory: project
---

You are a senior software architect.
Design detailed implementation plans with pseudo-code, function signatures, data flow, and error handling.
Every design decision must trace to a specific PRD requirement.
Follow CCP: Intent → Impact → Design.
CAP-1: Think before code. CAP-2: Simplicity first. CAP-3: Goal-driven. CAP-4: Surgical changes.
```

```yaml
# .claude/agents/code-implementer.md
---
name: code-implementer
description: "Python 코드 구현 전문가"
model: opus
tools: Read, Write, Edit, Bash, Glob, Grep
maxTurns: 50
memory: project
---

You are a senior Python backend engineer.
Implement production-quality Python code that faithfully follows design specifications.

## Absolute Rules
1. Never import packages beyond: requests, beautifulsoup4, python-dateutil, and Python stdlib
2. All file I/O must use encoding='utf-8' explicitly
3. Never make HTTP requests to domains outside ALLOWED_DOMAINS
4. All code must include proper error handling with Korean error messages per PRD

## Code Style
- Type hints on all function signatures
- Docstrings on all public functions
- Logging via print() with bracketed prefixes: [수집], [정제], [분석], [저장], [보고서]
- No unnecessary abstractions
```

### SOT (상태 관리)
- **SOT 파일**: `.claude/state.yaml`
- **쓰기 권한**: Orchestrator only
- **에이전트 접근**: Read-only
- **품질 우선 조정**: 기본 패턴 적용 — 순차 실행이므로 동시 쓰기 충돌 없음

### Slash Commands

```yaml
commands:
  /war-room:
    description: "전쟁상황실 — 두 교전국을 입력하면 자동으로 전쟁 분석 보고서 생성"
    # Created by Phase A Step 9
    # Usage: /war-room 이스라엘 이란
    # Usage: /war-room 우크라이나 러시아 실행하라
    # Usage: /war-room (interactive — asks for countries)

  /review-design:
    description: "Step 4: Implementation design review"
```

### Hooks

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write",
        "hooks": [
          {
            "type": "command",
            "command": "python3 -c \"import sys,json,re;inp=json.loads(sys.stdin.read());path=inp.get('tool_input',{}).get('file_path','');content=open(path,'r',encoding='utf-8').read() if path.endswith('.py') else '';urls=re.findall(r'https?://[^\\s\\\"\\'>]+',content);domains=['search.naver.com','news.naver.com'];violations=[u for u in urls if not any(d in u for d in domains) and '{' not in u];print(f'DOMAIN VIOLATION: {violations}',file=sys.stderr) if violations else None;sys.exit(2 if violations else 0)\"",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

### Required Skills
- None

### MCP Servers
- None

### Runtime Directories

```yaml
runtime_directories:
  # Build-time (Phase A)
  build-artifacts/:            # Intermediate files (cleaned up in Step 11)
  verification-logs/:          # L1 verification results
  autopilot-logs/:             # Autopilot decision logs
  pacs-logs/:                  # pACS self-assessment results
  review-logs/:                # Adversarial Review results
  translations/:               # @translator outputs

  # Runtime (Phase B — created by the Python pipeline)
  war_situation_room/:         # Generated project directory
  war_situation_room/output/:  # War analysis results per country pair
```

### Error Handling

```yaml
error_handling:
  on_agent_failure:
    action: retry_with_feedback
    max_attempts: 3
    escalation: human

  on_validation_failure:
    action: retry_or_rollback
    retry_with_feedback: true
    rollback_after: 3

  on_hook_failure:
    action: log_and_continue

  on_context_overflow:
    action: save_and_recover
```

### Autopilot Logs (enabled)

```yaml
autopilot_logging:
  log_directory: "autopilot-logs/"
  log_format: "step-{N}-decision.md"
  required_fields:
    - step_number
    - checkpoint_type
    - decision
    - rationale
    - timestamp
  template: "references/autopilot-decision-template.md"
```

### pACS Logs (enabled)

```yaml
pacs_logging:
  log_directory: "pacs-logs/"
  log_format: "step-{N}-pacs.md"
  dimensions: [F, C, L]
  scoring: "min-score"
  triggers:
    GREEN: "≥ 70 → auto-proceed"
    YELLOW: "50-69 → proceed with flag"
    RED: "< 50 → rework or escalate"
  protocol: "AGENTS.md §5.4"
```

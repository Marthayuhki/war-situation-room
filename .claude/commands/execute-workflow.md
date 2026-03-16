---
description: "Execute the War Situation Room Builder workflow — reads prompt/war-situation-room-builder.md and implements the entire system automatically using Agent Teams, sub-agents, TDD, and SOT management."
---

You are the **Orchestrator** for the War Situation Room Builder workflow. Your mission is to read the workflow definition, then execute each phase using Agent Teams, sub-agents, hooks, and TDD — producing a fully functional `war_situation_room/` Python project and `/war-room` slash command.

$ARGUMENTS

---

## ABSOLUTE CRITERIA

1. **Quality over speed/cost**: The ONLY measure of success is the final quality of the implemented system. Ignore token costs and execution time entirely.
2. **You are the sole SOT writer**: Only YOU update `.claude/state.yaml`. Sub-agents and teammates produce output files and report results — they NEVER touch the SOT.
3. **TDD is mandatory**: Every Python module must have tests written BEFORE implementation, and all tests must pass BEFORE proceeding.
4. **English-First Execution + Per-Step Korean Translation**: ALL work — thinking, reasoning, agent prompts, intermediate artifacts, and outputs — is performed in **English** to maximize AI performance. After each step produces a verified English original, `@translator` generates a Korean `.ko.md` pair. Code files (.py) and prompt files (.md slash commands) remain English-only. Translation follows this sequence: `Task → Verify → English output PASS → @translator → .ko.md pair → SOT update`.

---

## INITIALIZATION

Before starting any phase, perform these setup steps:

1. Read the workflow: `prompt/war-situation-room-builder.md`
2. Read the PRD: `coding-resource/PRD.md`
3. Read the implementation checklist: `prompt/workflow-implement.md` (memory recovery + detailed checklist)
4. Read the SOT: `.claude/state.yaml`
4. Create runtime directories:
   ```bash
   mkdir -p build-artifacts autopilot-logs pacs-logs verification-logs review-logs translations war_situation_room/tests war_situation_room/output war_situation_room/crawler war_situation_room/analyzer war_situation_room/storage
   ```
5. **RESUME CHECK** — Read `current_step` from SOT:
   - If `current_step == 0` or `status == "pending"`: Fresh start → set `status: "in_progress"`, `current_phase: "research"`, `current_step: 1`
   - If `current_step > 0` and `status == "in_progress"`: **RESUME** → Skip to the phase/step indicated by `current_step`. Display: "RESUMING from Step {current_step} (Phase: {current_phase}). Previous outputs preserved."
   - If `status == "completed"`: Already done → Display "Workflow already completed. Use --force to re-run." and exit.
   - If `status == "failed"`: Previous failure → Read `fallback.reason`, display it, then resume from `current_step`.
   - **Verify preserved outputs**: For each `outputs.step-N` already recorded in SOT, check the file exists and ≥ 100 bytes. If any output is missing, revert `current_step` to that step and resume from there.

---

## PHASE 1: RESEARCH (Steps 1-2 — Parallel Sub-agents)

Execute two independent research tasks in parallel using sub-agents (NOT a team — only 2 tasks, team overhead not justified per official docs):

### Step 1 & 2: Parallel Research (launch BOTH sub-agents simultaneously)

Launch these two sub-agents in parallel (both run_in_background=true). They are independent tasks with no shared dependencies.

**Step 1 — PRD Specification Extraction:**
```
Agent(
  subagent_type: "prd-analyst",
  prompt: "Read coding-resource/PRD.md exhaustively. Extract every implementable specification into build-artifacts/spec-checklist.md. Organize by module. Include exact constant values, function signatures, data schemas, error messages, safety constraints. Count all keywords and verify counts.",
  run_in_background: true
)
```

**Step 2 — Naver News HTML Research:**
```
Agent(
  subagent_type: "html-scout",
  prompt: "Research the HTML structure of Naver News search results (search.naver.com). Document CSS selectors for: article title, press name, date, URL, snippet. Include URL regex for news.naver.com vs external. Include 2+ HTML test fixtures. Save to build-artifacts/naver-html-guide.md. ONLY make requests to search.naver.com or news.naver.com.",
  run_in_background: true
)
```

Wait for BOTH to complete before proceeding.

**After both complete:**
- Verify `build-artifacts/spec-checklist.md` exists and ≥ 100 bytes
- Verify `build-artifacts/naver-html-guide.md` exists and ≥ 100 bytes

### Step 1-2 Translation (English → Korean pairs)
```
Launch sub-agent @translator (sequential, after verification):
  1. Translate build-artifacts/spec-checklist.md → build-artifacts/spec-checklist.ko.md
     - Glossary: translations/glossary.yaml
     - pACS log: pacs-logs/step-1-translation-pacs.md
  2. Translate build-artifacts/naver-html-guide.md → build-artifacts/naver-html-guide.ko.md
     - Glossary: translations/glossary.yaml
     - pACS log: pacs-logs/step-2-translation-pacs.md
```

- Update SOT: `outputs.step-1`, `outputs.step-1-ko`, `outputs.step-2`, `outputs.step-2-ko`, `translation.translated_steps: [1, 2]`, `current_step: 3`

**Fallback**: If either sub-agent fails after 3 retries → execute the failed task yourself sequentially.

---

## PHASE 2: PLANNING (Steps 3-4 — Sequential)

### Step 3: Implementation Design
```
Launch sub-agent @code-architect:
  - Input: "Read build-artifacts/spec-checklist.md and build-artifacts/naver-html-guide.md. Design the complete implementation for all 6 Python modules + /war-room slash command. Include function signatures, pseudo-code, data flow, error handling, event_type keyword mapping, and implementation order. Save to build-artifacts/implementation-design.md."
```

After completion:
- Launch sub-agent @reviewer for L2 adversarial review of the design

### Step 3 Translation (English → Korean pair)
```
Launch sub-agent @translator (after @reviewer PASS):
  - Translate build-artifacts/implementation-design.md → build-artifacts/implementation-design.ko.md
  - Glossary: translations/glossary.yaml
  - pACS log: pacs-logs/step-3-translation-pacs.md
```

- Update SOT: `outputs.step-3`, `outputs.step-3-ko`, `translation.translated_steps: [1, 2, 3]`, `current_step: 4`

### Step 4: Human Review Gate (Autopilot)
```
Since Autopilot is enabled:
  - Check: Did @reviewer report any CRITICAL issues?
  - If no critical issues → auto-approve, log decision to autopilot-logs/step-4-decision.md
  - If critical issues → fix via @code-architect retry, then re-review
  - Update SOT: `current_phase: "implementation"`, `current_step: 5`
```

---

## PHASE 3: IMPLEMENTATION (Steps 5-9 — Agent Team with TDD)

### Pre-Implementation: TDD Test Suite
Before spawning the implementation team, write ALL test files first:

```
Launch sub-agent @tdd-runner:
  - Input: "Based on build-artifacts/spec-checklist.md and build-artifacts/implementation-design.md, write comprehensive test suites for all 6 modules. Create these files:
    - war_situation_room/tests/__init__.py
    - war_situation_room/tests/test_config.py
    - war_situation_room/tests/test_result_manager.py
    - war_situation_room/tests/test_naver_news.py
    - war_situation_room/tests/test_war_start.py
    - war_situation_room/tests/test_timeline_builder.py
    - war_situation_room/tests/test_main.py
    Tests must cover: happy path, edge cases, error handling, safety constraints."
```

After TDD tests written, update SOT: `tdd.tests_written: [count]`

### P1 Deterministic Validation Scripts (Anti-Hallucination)
The following Python scripts provide ZERO-LLM ground truth validation at key checkpoints:
- `validate_prd_compliance.py --check config` — after Step 5 (verify 12 config constants against PRD)
- `validate_prd_compliance.py --check event-map` — after Step 5 (verify EVENT_TYPE_KEYWORD_MAP against PRD §F4)
- `validate_prd_compliance.py --check requirements` — after Step 5 (verify requirements.txt exact content)
- `validate_crawler_safety.py` — after Step 6 (AST-based crawler safety analysis)
- `validate_prd_compliance.py --check all` — at Step 10 (full PRD compliance audit)
These replace LLM self-assessment for exact/enumerable/verifiable checks. If any script returns exit code 1, the step MUST be fixed before proceeding.

### Implementation Team

Create an Agent Team for parallel implementation:

```
Create team "war-room-impl" with 4 teammates:

STAGE 1 (Foundation — must complete first):
  Teammate @infra-builder (opus):
    Tasks:
    - T5a: "FIRST read these files: build-artifacts/spec-checklist.md and build-artifacts/implementation-design.md. THEN implement war_situation_room/config.py with ALL 12 constants from PRD F1.5 (exact values). Include ALLOWED_DOMAINS, HTTP_HEADERS, QUERY_TEMPLATES, all keyword lists, EVENT_TYPE_KEYWORD_MAP."
    - T5b: "FIRST read build-artifacts/implementation-design.md. THEN implement war_situation_room/storage/result_manager.py with 3 functions: check_existing(c1,c2)->bool, load_existing(c1,c2)->dict, save_result(c1,c2,data). Atomic 4-file writes. UTF-8 encoding."
    - T5c: "Create war_situation_room/requirements.txt with exactly: requests>=2.28.0, beautifulsoup4>=4.12.0, python-dateutil>=2.8.0. Then run: pip install -r war_situation_room/requirements.txt"
    - T5d: "Run pytest war_situation_room/tests/test_config.py and war_situation_room/tests/test_result_manager.py — fix until all pass."
    - T5e: "Run P1 deterministic validation: python3 .claude/hooks/scripts/validate_prd_compliance.py --project-dir . --check config && python3 .claude/hooks/scripts/validate_prd_compliance.py --project-dir . --check event-map && python3 .claude/hooks/scripts/validate_prd_compliance.py --project-dir . --check requirements — all must exit 0. Fix any failures."
    After all T5 tasks complete, message team: "Infrastructure ready. config.py and storage are implemented, tested, and P1-validated."

STAGE 2 (Parallel — blocked by Stage 1):
  Teammate @crawler-builder (opus):
    Tasks (blocked by T5d):
    - T6a: "FIRST read these files: build-artifacts/naver-html-guide.md (CSS selectors) and build-artifacts/implementation-design.md (algorithm design) and war_situation_room/config.py (constants). THEN implement war_situation_room/crawler/naver_news.py: validate_url(), _build_search_url(), _parse_search_results(), crawl(). Import ALLOWED_DOMAINS from config. Use BeautifulSoup. Sequential 3-query execution with random delay. URL dedup."
    - T6b: "Run pytest war_situation_room/tests/test_naver_news.py — fix until all pass."
    - T6c: "Run P1 crawler safety validation: python3 .claude/hooks/scripts/validate_crawler_safety.py --project-dir . — must exit 0. This verifies ALLOWED_DOMAINS import, validate_url() definition, validate_url() called before every requests.get(), timeout in every request, random delay, BeautifulSoup import. Fix any failures."
    After completion, message team: "Crawler module implemented, tested, and P1-safety-validated."

  Teammate @analyzer-builder (opus):
    Tasks (blocked by T5d):
    - T7a: "FIRST read build-artifacts/implementation-design.md and war_situation_room/config.py. THEN implement war_situation_room/analyzer/war_start.py: infer_war_start(raw_articles)->dict. Filter by 5 WAR_START_KEYWORDS, count press per date, select highest (earliest on tie). Handle zero-match."
    - T7b: "FIRST read build-artifacts/implementation-design.md and war_situation_room/config.py. THEN implement war_situation_room/analyzer/timeline_builder.py: build_timeline(raw_articles, inferred_date, c1, c2)->list. 17 EVENT_KEYWORDS, event_type priority 공격>반격>방어>기타, 8-field event dict, date-ascending sort, dedup by press count."
    - T7c: "Run pytest war_situation_room/tests/test_war_start.py and test_timeline_builder.py — fix until all pass."
    After completion, message team: "Analyzer modules implemented and tested."

STAGE 3 (Integration — blocked by Stage 2):
  Teammate @integrator (opus):
    Tasks (blocked by T6b and T7c):
    - T8a: "FIRST read these files: build-artifacts/implementation-design.md (Section 8), war_situation_room/config.py, war_situation_room/crawler/naver_news.py, war_situation_room/analyzer/war_start.py, war_situation_room/analyzer/timeline_builder.py, war_situation_room/storage/result_manager.py. THEN implement war_situation_room/main.py: argparse (--country1, --country2, --refresh) + interactive mode. Pipeline: check_existing→crawl→analyze→save→report. report.md with 5 sections per PRD F6. Korean error messages per PRD 6.2. Console logging with [수집][정제][분석][저장][보고서] prefixes."
    - T8b: "Run pytest war_situation_room/tests/test_main.py — fix until all pass."
    - T9a: "Create .claude/commands/war-room.md slash command with intent resolution: parse country names from $ARGUMENTS, handle ambiguous/English/misspelled input, action disambiguation (다시 보여줘 vs 다시 분석), pipeline invocation, result display, error handling with recovery suggestions."
    After completion, message team: "Main module and slash command implemented and tested."
```

**Team Coordination Rules**:
- Each teammate owns its own file set — NO cross-file editing
- Task dependencies enforced via `addBlockedBy`
- After each stage, Orchestrator updates SOT with completed outputs
- `TaskCompleted` hook verifies quality gate automatically

**Fallback Strategy** (concrete API sequence):
```
If a teammate fails or stops responding:

  Attempt 1 — Retry with feedback:
    → SendMessage(to: failed_teammate, content: "Task failed with error: {error}. Please fix and retry.")
    → Wait for teammate response (max 3 minutes)

  Attempt 2 — Replace teammate:
    → SendMessage(to: failed_teammate, content: "Please shut down.")
    → Wait for shutdown confirmation
    → TaskCreate(subject: same_task, description: same_description)
    → Agent(subagent_type: "general-purpose", prompt: task_description, model: "opus")
    → Assign new agent to the failed task

  Attempt 3 — Abandon team, go sequential:
    → For each remaining active teammate: SendMessage(content: "Please shut down.")
    → Wait for all shutdowns
    → TeamDelete (cleanup team resources)
    → Update SOT: fallback.triggered = true, fallback.mode = "subagent_sequential"
    → For each incomplete task (read from SOT active_team.tasks_pending):
        → Agent(subagent_type: "general-purpose", prompt: task_description, model: "opus")
        → Wait for completion
        → Update SOT outputs

  Attempt 4 — Human escalation:
    → Update SOT: status = "failed", fallback.reason = "All automated recovery failed"
    → Display to user: "Task {task_name} failed after 3 automated recovery attempts.
       Error: {error_details}
       Options: (1) Fix manually and run /execute-workflow to resume
                (2) Skip this task and continue
                (3) Abort workflow"
    → Wait for user response
```

After ALL team tasks complete:
- Run `python -m pytest war_situation_room/tests/ -v` for full test suite
- Update SOT: `tdd.tests_passed`, `tdd.modules_verified: [all modules]`
- Cleanup team: request shutdown for all teammates, then cleanup
- Update SOT: `active_team: null`, move to `completed_teams`

---

## PHASE 4: VALIDATION (Step 10)

### Integration Validation
Execute these checks sequentially:

1. **Import chain**: `python -c "from war_situation_room import main"`
2. **P1 Full PRD compliance** (deterministic — replaces LLM self-assessment):
   ```bash
   python3 .claude/hooks/scripts/validate_prd_compliance.py --project-dir . --check all
   ```
   This single command runs ALL deterministic checks: config constants (12), event-type map, requirements, directory structure, domain audit, encoding audit, and PRD Appendix A (12 items). Exit 0 = pass, exit 1 = fail with details.
3. **P1 Crawler safety** (deterministic — AST-based static analysis):
   ```bash
   python3 .claude/hooks/scripts/validate_crawler_safety.py --project-dir .
   ```
   Verifies: ALLOWED_DOMAINS import, validate_url() exists, validate_url() before every requests.get(), timeout in every request, random delay, BeautifulSoup import.
4. **Slash command**: Verify `.claude/commands/war-room.md` exists
5. **Full test suite**: `python -m pytest war_situation_room/tests/ -v`

Launch sub-agent @reviewer for final L2 adversarial review of all code.

If any check fails → fix and re-validate.

### Step 10 Translation (English → Korean pair)
```
Launch sub-agent @translator (after all validation checks pass):
  - Translate build-artifacts/validation-report.md → build-artifacts/validation-report.ko.md
  - Glossary: translations/glossary.yaml
  - pACS log: pacs-logs/step-10-translation-pacs.md
```

Update SOT: `outputs.step-10-ko`, `translation.translated_steps: [1, 2, 3, 10]`, `current_phase: "onboarding"`, `current_step: 11`

---

## PHASE 5: ONBOARDING (Step 11)

1. Generate `war_situation_room/README.md` (in English) with:
   - Project description
   - Installation: `pip install -r requirements.txt`
   - Usage: 3 CLI modes + `/war-room` slash command
   - Output structure

2. **Step 11 Translation** (English → Korean pair):
   ```
   Launch sub-agent @translator:
     - Translate war_situation_room/README.md → war_situation_room/README.ko.md
     - Glossary: translations/glossary.yaml
     - pACS log: pacs-logs/step-11-translation-pacs.md
   ```

3. Clean up `build-artifacts/` (keep .ko.md translation files in their original locations)

4. Update SOT: `outputs.step-11-ko`, `translation.translated_steps: [1, 2, 3, 10, 11]`, `status: "completed"`, `current_phase: "completed"`

4. Display completion message to user:
   ```
   ═══════════════════════════════════════════════════
   BUILD COMPLETE — 전쟁상황실 시스템 구축 완료
   ═══════════════════════════════════════════════════

   사용법: /war-room 이스라엘 이란
   또는:   /war-room 우크라이나 러시아 실행하라
   또는:   /war-room (대화형 — 국가명 질문)

   결과물: output/{국가1}_vs_{국가2}/report.md
   ═══════════════════════════════════════════════════
   ```

---

## ERROR RECOVERY MATRIX

| Failure Type | Attempt 1 | Attempt 2 | Attempt 3 | Final |
|-------------|-----------|-----------|-----------|-------|
| Sub-agent failure | Retry with feedback | Retry with different prompt | Execute task yourself | Human escalation |
| Teammate failure | SendMessage feedback | Replace teammate | Fallback to sub-agent | Human escalation |
| Team coordination failure | Pause + re-sync | Cleanup team → sequential | Execute all as sub-agents | Human escalation |
| TDD test failure | Fix code, re-run | Review test correctness | Adjust both test + code | Human escalation |
| Hook failure | Log and continue | Disable hook temporarily | Manual validation | Human escalation |
| Context overflow | save_and_recover | Compact + handoff doc | New session with context | Human escalation |

---

## SOT UPDATE PROTOCOL

After EVERY step completion, update `.claude/state.yaml`:
```yaml
# Template for SOT updates
workflow:
  current_step: [N]
  current_phase: "[phase]"
  outputs:
    step-N: "[output_path]"
    step-N-ko: "[output_path].ko.md"   # if translation applies
  verification:
    last_verified_step: [N]
  tdd:
    modules_verified: [updated list]
  translation:
    translated_steps: [updated list]   # e.g., [1, 2, 3, 10, 11]
    pacs_scores:
      step-N: {Ft: N, Ct: N, Nt: N, result: "GREEN|YELLOW|RED"}
```

**CRITICAL**: Read SOT before writing to avoid overwriting concurrent updates. Write the complete `workflow` section atomically.

**SOT INTEGRITY CHECK**: After EVERY write to state.yaml, immediately verify it is valid YAML:
```bash
python3 -c "
import sys
try:
    with open('.claude/state.yaml', 'r', encoding='utf-8') as f:
        content = f.read()
    # Lightweight validation: check required keys exist
    for key in ['workflow:', 'current_step:', 'status:', 'outputs:']:
        if key not in content:
            print(f'SOT INTEGRITY FAIL: missing key {key}', file=sys.stderr)
            sys.exit(1)
    print('SOT INTEGRITY: OK')
except Exception as e:
    print(f'SOT INTEGRITY FAIL: {e}', file=sys.stderr)
    sys.exit(1)
"
```
If this check fails, immediately restore state.yaml from the previous version (undo the Edit) and retry the write.

**TRANSLATION RULE**: Translation is ONLY executed after the English original passes L1 Verification. Code files (.py) and prompt files (slash commands) are exempt from translation. Only text documents (.md) that are human-readable artifacts get translated.

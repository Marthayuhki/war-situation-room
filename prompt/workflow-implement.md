# War Situation Room — Implementation Design & Checklist

> This document serves two purposes:
> 1. **Implementation Checklist** — Track every artifact that must be created/verified
> 2. **Memory Recovery** — If context is lost mid-implementation, read this file to restore full understanding

---

## 1. Project Goal

Build a complete "War Situation Room" (전쟁상황실) agentic workflow automation system that:
- User says `/war-room 이스라엘 이란 실행하라` → system automatically crawls Naver News, analyzes war events, builds timeline, delivers structured report
- **Phase A (Build)**: One-time implementation of Python pipeline + Claude Code slash command
- **Phase B (Runtime)**: Per-execution pipeline triggered by natural language

**Absolute Criteria**: Quality > Speed/Cost. SOT mandatory. TDD mandatory. English-First + Korean translation pairs.

---

## 2. Architecture Overview

```
Orchestrator (execute-workflow.md — Team Lead, sole SOT writer)
│
├── Phase 1: RESEARCH (2 parallel sub-agents)
│   ├── @prd-analyst → build-artifacts/spec-checklist.md
│   ├── @html-scout → build-artifacts/naver-html-guide.md
│   └── @translator → .ko.md pairs
│
├── Phase 2: PLANNING (sequential sub-agents)
│   ├── @code-architect → build-artifacts/implementation-design.md
│   ├── @reviewer → L2 adversarial review
│   ├── @translator → .ko.md pair
│   └── (human/autopilot) → approval gate
│
├── Phase 3: IMPLEMENTATION (Agent Team "war-room-impl" + TDD)
│   ├── @tdd-runner → war_situation_room/tests/ (7 test files)
│   ├── Stage 1: @infra-builder → config.py, storage/, requirements.txt
│   │   └── P1 validation: validate_prd_compliance.py
│   ├── Stage 2 (parallel):
│   │   ├── @crawler-builder → crawler/naver_news.py
│   │   │   └── P1 validation: validate_crawler_safety.py
│   │   └── @analyzer-builder → analyzer/war_start.py, timeline_builder.py
│   └── Stage 3: @integrator → main.py, /war-room command
│
├── Phase 4: VALIDATION (deterministic P1 scripts)
│   ├── validate_prd_compliance.py --check all
│   ├── validate_crawler_safety.py
│   ├── Full pytest suite
│   ├── @reviewer → final L2 review
│   └── @translator → validation-report.ko.md
│
└── Phase 5: ONBOARDING
    ├── README.md + README.ko.md
    ├── build-artifacts/ cleanup
    └── Completion message to user
```

---

## 3. Complete File Inventory

### Already Created (Infrastructure — ✅ Done)

| # | File | Purpose | Status |
|---|------|---------|--------|
| 1 | `.claude/settings.json` | Agent Teams env + 6 hooks (3 existing + 3 new) | ✅ Modified |
| 2 | `.claude/state.yaml` | SOT — workflow state, outputs, TDD, translation, fallback | ✅ Created |
| 3 | `.claude/hooks/scripts/validate_domain_usage.py` | PostToolUse — .py domain URL check (tests exempt) | ✅ Created |
| 4 | `.claude/hooks/scripts/verify_task_quality.py` | TaskCompleted — output size + pytest check | ✅ Created |
| 5 | `.claude/hooks/scripts/check_remaining_tasks.py` | TeammateIdle — SOT-based task reassignment | ✅ Created |
| 6 | `.claude/hooks/scripts/validate_prd_compliance.py` | P1 — 12 config constants, event map, requirements, structure, domain, encoding, Appendix A | ✅ Created |
| 7 | `.claude/hooks/scripts/validate_crawler_safety.py` | P1 — AST-based crawler safety (ALLOWED_DOMAINS, validate_url, timeout, delay) | ✅ Created |
| 8 | `.claude/agents/prd-analyst.md` | Research: PRD spec extraction (sonnet) | ✅ Created |
| 9 | `.claude/agents/html-scout.md` | Research: Naver HTML structure (sonnet) | ✅ Created |
| 10 | `.claude/agents/code-architect.md` | Planning: implementation design (opus, CCP/CAP) | ✅ Created |
| 11 | `.claude/agents/code-implementer.md` | Implementation: Python code (opus) | ✅ Created |
| 12 | `.claude/agents/tdd-runner.md` | TDD: test suite automation (sonnet) | ✅ Created |
| 13 | `.claude/commands/execute-workflow.md` | Orchestrator: full workflow execution | ✅ Created |
| 14 | `CLAUDE.md` | Updated: project structure + hook table | ✅ Modified |

### Already Existed (Reused — No Modification)

| # | File | Purpose |
|---|------|---------|
| 15 | `.claude/agents/translator.md` | @translator — English→Korean, glossary, pACS |
| 16 | `.claude/agents/reviewer.md` | @reviewer — L2 adversarial review |
| 17 | `.claude/agents/fact-checker.md` | @fact-checker — claim-by-claim verification |
| 18 | `translations/glossary.yaml` | 35 translation terms |
| 19 | `.claude/hooks/scripts/validate_translation.py` | T1-T9 translation validation |
| 20 | `coding-resource/PRD.md` | Product Requirements Document |
| 21 | `prompt/war-situation-room-builder.md` | Workflow definition (2-Phase) |

### To Be Created by Workflow Execution (Phase A)

| # | File | Created By | Step |
|---|------|-----------|------|
| 22 | `build-artifacts/spec-checklist.md` | @prd-analyst | 1 |
| 23 | `build-artifacts/spec-checklist.ko.md` | @translator | 1 |
| 24 | `build-artifacts/naver-html-guide.md` | @html-scout | 2 |
| 25 | `build-artifacts/naver-html-guide.ko.md` | @translator | 2 |
| 26 | `build-artifacts/implementation-design.md` | @code-architect | 3 |
| 27 | `build-artifacts/implementation-design.ko.md` | @translator | 3 |
| 28 | `war_situation_room/tests/__init__.py` | @tdd-runner | Pre-5 |
| 29 | `war_situation_room/tests/test_config.py` | @tdd-runner | Pre-5 |
| 30 | `war_situation_room/tests/test_result_manager.py` | @tdd-runner | Pre-5 |
| 31 | `war_situation_room/tests/test_naver_news.py` | @tdd-runner | Pre-5 |
| 32 | `war_situation_room/tests/test_war_start.py` | @tdd-runner | Pre-5 |
| 33 | `war_situation_room/tests/test_timeline_builder.py` | @tdd-runner | Pre-5 |
| 34 | `war_situation_room/tests/test_main.py` | @tdd-runner | Pre-5 |
| 35 | `war_situation_room/config.py` | @infra-builder | 5 |
| 36 | `war_situation_room/storage/__init__.py` | @infra-builder | 5 |
| 37 | `war_situation_room/storage/result_manager.py` | @infra-builder | 5 |
| 38 | `war_situation_room/crawler/__init__.py` | @infra-builder | 5 |
| 39 | `war_situation_room/analyzer/__init__.py` | @infra-builder | 5 |
| 40 | `war_situation_room/requirements.txt` | @infra-builder | 5 |
| 41 | `war_situation_room/crawler/naver_news.py` | @crawler-builder | 6 |
| 42 | `war_situation_room/analyzer/war_start.py` | @analyzer-builder | 7 |
| 43 | `war_situation_room/analyzer/timeline_builder.py` | @analyzer-builder | 7 |
| 44 | `war_situation_room/main.py` | @integrator | 8 |
| 45 | `.claude/commands/war-room.md` | @integrator | 9 |
| 46 | `build-artifacts/validation-report.md` | @code-implementer | 10 |
| 47 | `build-artifacts/validation-report.ko.md` | @translator | 10 |
| 48 | `war_situation_room/README.md` | @code-implementer | 11 |
| 49 | `war_situation_room/README.ko.md` | @translator | 11 |

---

## 4. Step-by-Step Execution Checklist

### INITIALIZATION
- [ ] Read `prompt/war-situation-room-builder.md`
- [ ] Read `coding-resource/PRD.md`
- [ ] Read `.claude/state.yaml`
- [ ] Create runtime directories (`mkdir -p build-artifacts autopilot-logs pacs-logs verification-logs review-logs translations war_situation_room/tests war_situation_room/output war_situation_room/crawler war_situation_room/analyzer war_situation_room/storage`)
- [ ] RESUME CHECK: If `current_step > 0`, skip to that step; verify preserved outputs exist

### Phase 1: RESEARCH (Steps 1-2)
- [ ] **Step 1**: Launch @prd-analyst (background) → `build-artifacts/spec-checklist.md`
- [ ] **Step 2**: Launch @html-scout (background) → `build-artifacts/naver-html-guide.md`
- [ ] Wait for both to complete
- [ ] Verify both files exist and ≥ 100 bytes
- [ ] Launch @translator → `spec-checklist.ko.md` + `naver-html-guide.ko.md`
- [ ] Update SOT: outputs.step-1, step-1-ko, step-2, step-2-ko, current_step=3
- [ ] SOT integrity check

### Phase 2: PLANNING (Steps 3-4)
- [ ] **Step 3**: Launch @code-architect → `build-artifacts/implementation-design.md`
- [ ] Launch @reviewer for L2 review
- [ ] Launch @translator → `implementation-design.ko.md`
- [ ] Update SOT: outputs.step-3, step-3-ko, current_step=4
- [ ] **Step 4**: Autopilot approval (or human review if critical issues)
- [ ] Log decision to `autopilot-logs/step-4-decision.md`
- [ ] Update SOT: current_phase=implementation, current_step=5
- [ ] SOT integrity check

### Phase 3: IMPLEMENTATION (Steps 5-9)
- [ ] **Pre-5 TDD**: Launch @tdd-runner → 7 test files in `war_situation_room/tests/`
- [ ] Update SOT: tdd.tests_written

**Agent Team "war-room-impl":**
- [ ] Create team with 4 teammates

**Stage 1 (@infra-builder):**
- [ ] T5a: config.py (12 constants, EVENT_TYPE_KEYWORD_MAP)
- [ ] T5b: storage/result_manager.py (3 API functions)
- [ ] T5c: requirements.txt + pip install
- [ ] T5d: pytest test_config + test_result_manager → all pass
- [ ] T5e: P1 validate_prd_compliance --check config + event-map + requirements → exit 0
- [ ] Update SOT: outputs.step-5

**Stage 2 (parallel — @crawler-builder + @analyzer-builder):**
- [ ] T6a: crawler/naver_news.py (validate_url, crawl, parse)
- [ ] T6b: pytest test_naver_news → all pass
- [ ] T6c: P1 validate_crawler_safety → exit 0
- [ ] Update SOT: outputs.step-6
- [ ] T7a: analyzer/war_start.py (infer_war_start)
- [ ] T7b: analyzer/timeline_builder.py (build_timeline)
- [ ] T7c: pytest test_war_start + test_timeline_builder → all pass
- [ ] Update SOT: outputs.step-7

**Stage 3 (@integrator):**
- [ ] T8a: main.py (argparse, pipeline, report generation)
- [ ] T8b: pytest test_main → all pass
- [ ] Update SOT: outputs.step-8
- [ ] T9a: .claude/commands/war-room.md (intent resolution, pipeline invocation)
- [ ] Update SOT: outputs.step-9

**Team Cleanup:**
- [ ] Full pytest suite: `python -m pytest war_situation_room/tests/ -v` → all pass
- [ ] Update SOT: tdd.tests_passed, tdd.modules_verified
- [ ] Shutdown all teammates → TeamDelete → SOT active_team=null

### Phase 4: VALIDATION (Step 10)
- [ ] Import chain: `python -c "from war_situation_room import main"`
- [ ] P1 full compliance: `validate_prd_compliance.py --check all` → exit 0
- [ ] P1 crawler safety: `validate_crawler_safety.py` → exit 0
- [ ] Verify `.claude/commands/war-room.md` exists
- [ ] Full test suite: `python -m pytest war_situation_room/tests/ -v` → all pass
- [ ] Launch @reviewer for final L2 review
- [ ] Generate `build-artifacts/validation-report.md`
- [ ] Launch @translator → `validation-report.ko.md`
- [ ] Update SOT: outputs.step-10, step-10-ko, current_step=11
- [ ] SOT integrity check

### Phase 5: ONBOARDING (Step 11)
- [ ] Generate `war_situation_room/README.md` (English)
- [ ] Launch @translator → `war_situation_room/README.ko.md`
- [ ] Clean up `build-artifacts/` (keep .ko.md in original locations)
- [ ] Update SOT: outputs.step-11, step-11-ko, translation.translated_steps=[1,2,3,10,11], status=completed
- [ ] Display BUILD COMPLETE message
- [ ] SOT integrity check

---

## 5. Fallback Strategy (Concrete API Sequence)

```
Attempt 1 — Retry:
  SendMessage(to: failed_teammate, content: error + "fix and retry")

Attempt 2 — Replace:
  SendMessage(to: failed, "shut down") → Agent(subagent_type: "general-purpose", model: "opus")

Attempt 3 — Sequential:
  TeamDelete → For each pending task: Agent(subagent_type: "general-purpose")
  SOT: fallback.triggered=true, fallback.mode="subagent_sequential"

Attempt 4 — Human:
  SOT: status="failed" → Display options to user → Wait for response
```

---

## 6. P1 Anti-Hallucination Checkpoints

| Checkpoint | Script | When | What |
|-----------|--------|------|------|
| Config constants | `validate_prd_compliance.py --check config` | After Step 5 | 12 constants exact values |
| Event type map | `validate_prd_compliance.py --check event-map` | After Step 5 | 17→5 keyword mapping |
| Requirements | `validate_prd_compliance.py --check requirements` | After Step 5 | 3 packages exact |
| Crawler safety | `validate_crawler_safety.py` | After Step 6 | AST: import, validate_url, timeout, delay |
| Full compliance | `validate_prd_compliance.py --check all` | Step 10 | All 7 checks combined |

**Rule**: LLM creates, Python verifies. If any P1 script returns exit 1, fix and re-run before proceeding.

---

## 7. SOT Schema Quick Reference

```yaml
workflow:
  name: "war-situation-room-builder"
  current_phase: pending|research|planning|implementation|validation|onboarding|completed
  current_step: 0-11
  status: pending|in_progress|completed|failed
  parent_genome: {source, version, inherited_dna[9]}
  outputs: {}                    # step-N: "path", step-N-ko: "path.ko.md"
  pending_human_action: {step, options}
  active_team: {name, status, tasks_completed, tasks_pending, completed_summaries}
  completed_teams: []
  tdd: {tests_written, tests_passed, tests_failed, modules_verified}
  verification: {last_verified_step, retries}
  pacs: {history}
  autopilot: {enabled, decision_log_dir, auto_approved_steps}
  translation: {enabled, glossary_path, translated_steps, pending_steps, exempt_steps, pacs_scores}
  fallback: {triggered, reason, fallback_mode}
```

---

## 8. Key Design Decisions Log

| Decision | Rationale | Alternatives Considered |
|----------|-----------|------------------------|
| Sub-agents for Research (not Team) | Only 2 independent tasks — Team overhead unjustified (official docs: 3-5 recommended) | Team with 2 members |
| Agent Team for Implementation (4 teammates) | Stage 2 has 2 independent module sets (crawler, analyzer) — parallel quality benefit | Sequential sub-agents |
| opus for code generation | Quality absolutism — code is the core output | sonnet (cost saving) |
| sonnet for research/TDD | Research and test writing don't benefit from opus-level reasoning | opus (consistency) |
| P1 deterministic validation | PRD values are enumerable ground truth — LLM self-assessment is a hallucination vector | LLM self-check checklists |
| /war-room slash command (not skill) | Explicit trigger, $ARGUMENTS parsing, no false activation | Skill auto-trigger |
| English-First execution | AI performance maximized in English | Korean throughout |
| TDD before implementation | Tests define expected behavior as contract — implementation follows | Test after code |
| SOT single-writer (Orchestrator only) | Prevents data inconsistency with multiple concurrent agents | Per-agent write access |
| Resume mechanism via SOT current_step | Crash recovery without re-doing completed work | Start from scratch |

---

## 9. Critical Invariants (NEVER Violate)

1. **SOT single writer**: Only Orchestrator writes `.claude/state.yaml` — all agents read-only
2. **Domain whitelist**: Only `search.naver.com` and `news.naver.com` — zero exceptions
3. **UTF-8 encoding**: Every `open()` call must specify `encoding='utf-8'`
4. **3 dependencies only**: `requests`, `beautifulsoup4`, `python-dateutil` — nothing else
5. **TDD first**: Tests written BEFORE implementation code
6. **P1 before proceed**: Deterministic validation scripts must exit 0 before next step
7. **Translation after verify**: English output passes L1 → then @translator → .ko.md pair
8. **RLM pattern preserved**: Context Preservation System (save/restore/context_guard) untouched
9. **Existing infrastructure untouched**: translator.md, reviewer.md, fact-checker.md, glossary.yaml — no modifications

---

## 10. Recovery Protocol

If this document is read after a context loss:

1. Read `.claude/state.yaml` → find `current_step` and `current_phase`
2. Read `outputs` section → verify which files exist
3. Read this checklist → find the first unchecked item at/after `current_step`
4. Resume from that point
5. All absolute criteria, invariants, and P1 checkpoints still apply

---
description: "워크플로우 시작 - '시작', 'start', '시작하자', '작업 시작' 등의 명령으로 트리거. 전쟁상황실 워크플로우로 자동 진입."
---

# Workflow Smart Router

The user has requested to start a workflow. This is the universal entry point
that routes to the correct workflow and presents user mode guidance.

## Step 1: Project Initialization Check

Before proceeding, verify the project state:

```bash
python -c "
import sys, os
sys.path.insert(0, '.')

# Check if war_situation_room exists (Phase A completed)
pipeline_ready = os.path.isdir('war_situation_room') and os.path.isfile('war_situation_room/main.py')

# Check SOT state
sot_exists = os.path.isfile('.claude/state.yaml')
sot_status = 'unknown'
if sot_exists:
    with open('.claude/state.yaml', 'r', encoding='utf-8') as f:
        content = f.read()
    if 'completed' in content:
        sot_status = 'completed'
    elif 'in_progress' in content:
        sot_status = 'in_progress'
    elif 'pending' in content:
        sot_status = 'pending'

# Check for existing results
import glob
existing_results = glob.glob('output/*/report.md')

print(f'PIPELINE_READY={pipeline_ready}')
print(f'SOT_STATUS={sot_status}')
print(f'EXISTING_RESULTS={len(existing_results)}')
for r in existing_results:
    pair = r.replace('output/', '').replace('output\\\\', '').split('/')[0].split('\\\\')[0]
    print(f'  - {pair}')
" "$ARGUMENTS"
```

## Step 2: Route to War Situation Room

Based on the initialization check results, present the following user mode guide to the user IN KOREAN:

---

Display this EXACTLY (fill in dynamic values from Step 1):

```
═══════════════════════════════════════════════════════════════
  전쟁상황실 (War Situation Room) - 워크플로우 시작
═══════════════════════════════════════════════════════════════

  시스템 상태: [PIPELINE_READY 결과에 따라 "준비 완료 ✓" 또는 "빌드 필요"]
  기존 분석 결과: [EXISTING_RESULTS 개수]건

─────────────────────────────────────────────────────────────
  사용자 모드 안내
─────────────────────────────────────────────────────────────

  [1] 새로운 전쟁 분석 실행
      두 교전국을 입력하면 자동으로 분석 보고서를 생성합니다.
      예: /war-room 이스라엘 이란
      예: /war-room 우크라이나 러시아 실행하라
      예: /war-room (대화형 - 국가명 질문)

  [2] 기존 분석 결과 조회
      이전에 분석한 결과를 다시 확인합니다.
      예: /war-room 이스라엘 이란 결과 확인

  [3] 기존 분석 업데이트 (재수집)
      최신 뉴스로 기존 분석을 갱신합니다.
      예: /war-room 이스라엘 이란 다시 분석

─────────────────────────────────────────────────────────────
  지원 기능
─────────────────────────────────────────────────────────────

  • 한국어/영어 국가명 모두 지원 (예: Israel, 이스라엘)
  • 모호한 입력 시 자동으로 질문 (P4 규칙: 최대 4질문, 3선택지)
  • 데이터 출처: 네이버 뉴스 (최근 30일)
  • 결과물: output/{국가1}_vs_{국가2}/report.md

═══════════════════════════════════════════════════════════════
  시작하려면 위 모드 중 하나를 선택하거나,
  바로 '/war-room 국가1 국가2' 를 입력하세요.
═══════════════════════════════════════════════════════════════
```

If EXISTING_RESULTS > 0, also show:
```
─────────────────────────────────────────────────────────────
  기존 분석 결과 목록
─────────────────────────────────────────────────────────────
  [list each existing result pair from Step 1 output]
─────────────────────────────────────────────────────────────
```

## Step 3: Wait for User Input

After displaying the mode guide, wait for the user's response:

- If user types a number (1, 2, 3): guide them to the corresponding mode
- If user types country names directly: invoke `/war-room` with those names
- If user types `/war-room ...`: let the command handle it directly
- If user asks a question: answer it and re-display options

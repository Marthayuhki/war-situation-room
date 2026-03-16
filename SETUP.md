# War Situation Room — Setup Guide

## Prerequisites

- Python 3.10+
- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) (recommended for full DNA workflow)

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Dashboard

```bash
streamlit run war_situation_room/dashboard.py
```

The dashboard opens at `http://localhost:8501`. Use the chat interface to analyze conflicts:
- Type two country names: `이스라엘 이란`
- Use region quick-select buttons in the sidebar

### 3. Run via CLI (without dashboard)

```bash
python -m war_situation_room.main --country1 "이스라엘" --country2 "이란"
```

Results are saved to `output/{country1}_vs_{country2}/`.

## Claude Code Integration

This project includes AgenticWorkflow DNA — hooks, agents, and validation scripts that ensure quality when working with Claude Code.

### Initialize Hooks

```bash
claude --init
```

This activates:
- **Safety hooks**: Destructive command blocking, secret filtering, security file guards
- **Quality gates**: P1 deterministic validation, pACS self-rating, adversarial review
- **Context preservation**: Automatic session save/restore

### Available Commands

| Command | Description |
|---------|-------------|
| `/start` | Launch workflow menu |
| `/war-room 국가1 국가2` | Run conflict analysis |

### Available Agents

| Agent | Role |
|-------|------|
| `@translator` | English-to-Korean translation with glossary |
| `@reviewer` | Adversarial code/output review |
| `@fact-checker` | Independent fact verification |

## Project Structure

```
war_situation_room/
  ├── main.py              # Pipeline entry point
  ├── config.py            # Constants and keywords
  ├── dashboard.py         # Streamlit dashboard
  ├── intent/
  │   └── argument_parser.py  # Deterministic country parsing (P1)
  ├── crawler/
  │   └── naver_news.py    # Naver News crawler
  ├── analyzer/
  │   ├── war_start.py     # War start date inference
  │   └── timeline_builder.py  # Event timeline builder
  └── storage/
      └── result_manager.py  # Atomic result save/load
```

## Running Tests

```bash
pytest tests/ -v
```

## Notes

- **Data source**: Naver News (Korean news portal) — last 30 days
- **No API keys required**: All crawling uses public web pages
- **Output directory**: Auto-created at `output/` (gitignored)
- **SOT state file**: Auto-created at `.claude/state.yaml` (gitignored) — see `state.yaml.example` for reference

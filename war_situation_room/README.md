# War Situation Room

## Overview

Two-country war analysis pipeline that crawls Naver News, infers war start dates, builds engagement timelines, and generates structured reports. The system searches Korean news articles for military conflict keywords, applies deterministic heuristics to infer when hostilities began, constructs a chronological timeline of engagements, and outputs a comprehensive markdown report with statistics.

## Prerequisites

- Python 3.9+
- pip

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### CLI Mode (Direct)

```bash
# With arguments
python -m war_situation_room.main --country1 "이스라엘" --country2 "이란"

# Interactive mode (prompts for country names)
python -m war_situation_room.main

# Force re-crawl (ignores cached results)
python -m war_situation_room.main --country1 "이스라엘" --country2 "이란" --refresh
```

### Claude Code Slash Command

```
/war-room 이스라엘 이란
/war-room 우크라이나 러시아 실행하라
/war-room (interactive — asks for countries)
```

## Output Structure

```
output/{country1}_vs_{country2}/
├── metadata.json       # Run metadata: timestamps, queries, date range
├── raw_articles.json   # All crawled articles with title, url, date, snippet
├── timeline.json       # Engagement timeline events
└── report.md           # Final markdown report
```

## Data Source Policy

- **ONLY source**: Naver News (`search.naver.com`, `news.naver.com`)
- No other domains are accessed
- Domain whitelist enforced programmatically via `validate_url()` in `crawler/naver_news.py`
- Allowed domains defined in `config.py` as `ALLOWED_DOMAINS`

## Project Structure

```
war_situation_room/
├── __init__.py                  # Package marker
├── config.py                    # Central configuration — all named constants
├── main.py                      # CLI entry point and pipeline orchestrator
├── requirements.txt             # Python dependencies
├── analyzer/
│   ├── __init__.py
│   ├── war_start.py             # War start date inference logic
│   └── timeline_builder.py      # Engagement timeline construction
├── crawler/
│   ├── __init__.py
│   └── naver_news.py            # Naver News crawler with domain validation
├── storage/
│   ├── __init__.py
│   └── result_manager.py        # Result persistence (save/load/check)
└── tests/
    ├── __init__.py
    ├── test_config.py            # Config constants tests
    ├── test_main.py              # CLI and pipeline tests
    ├── test_naver_news.py        # Crawler tests
    ├── test_result_manager.py    # Storage tests
    ├── test_timeline_builder.py  # Timeline builder tests
    └── test_war_start.py         # War start inference tests
```

## Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| requests | >= 2.28.0 | HTTP requests to Naver News |
| beautifulsoup4 | >= 4.12.0 | HTML parsing of news pages |
| python-dateutil | >= 2.8.0 | Date parsing from article metadata |

## Pipeline Flow

1. **Parse CLI arguments** or prompt interactively for country names
2. **Check for existing results** (skip if `--refresh` flag is set)
3. **Crawl Naver News** using Korean search queries (`{c1} {c2} 전쟁`, `공격`, `교전`)
4. **Infer war start date** from keyword frequency analysis across articles
5. **Build engagement timeline** classifying events into 5 types (attack, counter-attack, defense, negotiation, other)
6. **Generate markdown report** with overview, inference results, timeline table, and statistics
7. **Save results** to `output/{country1}_vs_{country2}/`

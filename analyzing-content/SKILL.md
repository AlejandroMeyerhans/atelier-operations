# Analyzing Content

> Part of [The Atelier](https://alejandromeyerhans.com/atelier/) by Alejandro Meyerhans
> **Category:** Operations

Reverse-engineers high-performing content into structural blueprints. Deconstructs YouTube videos and LinkedIn posts into reusable playbooks.

## Quick Start

1. Download this folder into your agent's skills directory
2. Set up a YouTube Data API key in `.env`: `YOUTUBE_API_KEY=AIzaSy...`
3. Install Python deps: `pip install google-api-python-client youtube-transcript-api`
4. Tell your agent: *"Analyze this YouTube video: [URL]"*

## When to Use

- "Analyze this YouTube video"
- "Create a playbook from these LinkedIn posts"
- "Deconstruct the structure of this script"
- "What makes this content work?"

## Workflow

### 1. Analyze Piece

**Input:** URL, Channel Handle, or file + Platform (YouTube or LinkedIn)

**YouTube:**
```bash
python scripts/fetch_youtube_data.py --input "<URL_OR_QUERY>"
# or for latest from a channel:
python scripts/fetch_youtube_data.py --input "latest" --channel "@handle"
```

The script returns JSON with `metadata` (format_type, duration, views) and `transcript_formatted`.

**Format-aware analysis:**
- **Short** (≤60s): Compressed analysis — Hook → Value → CTA
- **Long-form** (>60s): Full structural decomposition

**LinkedIn:** Read the provided text/markdown file directly.

### 2. Analyze Batch

**Input:** A list of URLs or a directory of files.

1. **Map Phase:** Run Analyze Piece on each item. Write each summary to a temporary file, discard raw transcripts between items (prevents token overload).
2. **Reduce Phase:** Feed only the saved summaries for pattern superimposition.
3. **Output:** A composite blueprint, segmented by format type.

### 3. Save Playbook

Saves the result to `resources/playbooks/<platform>_<name>.md`.

## Prerequisites

- YouTube Data API key (for video analysis)
- Python packages: `google-api-python-client`, `youtube-transcript-api`

## Resources

- `scripts/fetch_youtube_data.py` — Handles Data API and transcript extraction
- `resources/prompts/` — Platform-specific analysis prompts

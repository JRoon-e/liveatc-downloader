# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A Python CLI tool that downloads and processes archived ATC (Air Traffic Control) recordings from LiveATC.net. The project is marked WIP and may not work correctly for every airport.

## Setup

```bash
pip install -r requirements.txt
```

Dependencies: `requests`, `beautifulsoup4`, `pydub`, `noisereduce`, `numpy`.

## Running the tool

```bash
# List stations for an airport
python main.py stations KPDX

# Download the most recent archive for a station
python main.py download kpdx_app

# Download a specific date/time archive
python main.py download kpdx_app -d Oct-01-2021 -t 0000Z
```

Date format: `MMM-DD-YYYY` (e.g. `Oct-01-2021`). Time format: Zulu in 30-minute windows (e.g. `0000Z`, `0030Z`). LiveATC only retains archives for 30 days.

## Architecture

The project has two functional layers and one WIP module:

**CLI layer** (`cli.py` → `main.py`): `cli.py` defines the argparse subcommands (`stations`, `download`). `main.py` is the entry point that imports from both `cli.py` and `liveatc.py`, handles default date/time calculation (snapping to the last 30-minute Zulu boundary), and dispatches to the appropriate handler.

**Scraping layer** (`liveatc.py`): Scrapes `liveatc.net` HTML with BeautifulSoup to discover stations by ICAO code and to resolve the archive identifier needed to construct the MP3 download URL. The `get_stations()` function is a generator yielding dicts with `identifier`, `title`, `frequencies`, and `up` keys. The archive URL is constructed as `https://archive.liveatc.net/{icao_lower}/{archive_id}-{date}-{time}.mp3`.

**Audio processing** (`audio_utils.py`): Loads an MP3, splits it on silence into individual transmission chunks, normalizes amplitude to -24 dBFS, applies noise reduction via `noisereduce`, and exports both the original and noise-reduced WAV files to `/tmp/chunks/`. This module is **not yet integrated** into `main.py` — it currently runs as a standalone script with a hardcoded file path at the bottom.

## Known Issues / WIP Areas

- `liveatc.py:download_archive` has a hardcoded `kpdx` segment in the archive URL — it should be derived dynamically from the station identifier or ICAO code.
- `audio_utils.py` has a hardcoded invocation at the bottom of the file and writes output to a hardcoded `/tmp/chunks/` path; integration into the CLI `download` command is incomplete.
- No test suite exists.

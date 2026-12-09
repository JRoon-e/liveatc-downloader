# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A Python CLI tool that downloads and processes archived ATC (Air Traffic Control) recordings from LiveATC.net. The project is marked WIP and may not work correctly for every airport.

## Setup

```bash
pip install -r requirements.txt          # core: requests, beautifulsoup4
pip install -r requirements-audio.txt    # optional: pydub, noisereduce, numpy (also needs ffmpeg)
pip install -r requirements-dev.txt      # pytest
```

## Running the tool

```bash
python main.py stations KSFO
python main.py download ksfo_twr -o downloads
python main.py download ksfo_twr -d Dec-08-2026 -t 0000Z -o downloads [--icao ksfo] [--chunk [--denoise]]
python -m pytest
```

Date format: `MMM-DD-YYYY`. Time format: Zulu in 30-minute windows (`0000Z`, `0030Z`). LiveATC keeps archives for a limited time (its archive page says 7 days).

## Architecture

- `cli.py`: argparse definitions. `main.py`: entry point, date/time validation and defaults, error handling (`LiveATCError` -> `Error: ...`, exit 1).
- `liveatc.py`: scraping and download. `parse_stations` / `parse_archive_id` are pure functions over HTML (tested with fixtures). The archive URL is `https://archive.liveatc.net/{dir}/{archive_id}-{date}-{time}.mp3`. `{dir}` comes from the station name (`ksfo_twr` -> `ksfo`), with fallbacks and an `--icao` override. Downloads go to `--output-dir` through a `.part` file.
- `audio_utils.py`: optional chunking (`--chunk`), imported only when asked.
- LiveATC sits behind Cloudflare. Cloud IPs get a challenge page; the tool raises `BlockedError` and does not try to bypass it.

## Known limits

- The HTML parsers were written against the original page structure. Test fixtures are synthetic. Check them against a real page from a network that LiveATC serves.
- The archive folder rule is a best guess for stations whose name does not start with the airport code.
- No retry or rate limiting. Download one archive at a time.

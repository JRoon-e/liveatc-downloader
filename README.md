# LiveATC Downloader

Downloads archived ATC recordings from LiveATC.net.
Status: MVP. It works for any airport LiveATC lists, not only KPDX.

## Install

You need Python 3.9 or later.

Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks the activate script, run
`Set-ExecutionPolicy -Scope Process RemoteSigned` first.

## Run

List the stations for an airport:

```bash
python main.py stations KSFO
```

Download the last full 30-minute archive for a station:

```bash
python main.py download ksfo_twr -o downloads
```

Download a given date and time (Zulu, in 30-minute steps):

```bash
python main.py download ksfo_twr -d Dec-08-2026 -t 0000Z -o downloads
```

The tool saves the MP3 in the folder you give with `-o`.
It creates the folder if needed. The default is the current folder.
The file name is `<archive name>-<date>-<time>.mp3`.

Date format: `MMM-DD-YYYY`. Time format: `HHMMZ`, with minutes `00` or `30`.
LiveATC keeps archives for a limited time (its archive page says 7 days).

### Errors

The tool prints one line that starts with `Error:` and exits with code 1.
It does this when the station, date, or archive does not exist.
It also does this when LiveATC asks for a browser check (see below).

If the archive folder on LiveATC does not match the start of the station name,
add `--icao <folder>`, for example `--icao ksfo`.

### LiveATC browser check

LiveATC uses Cloudflare. Some networks (for example cloud servers) get a browser
check instead of the page. The tool does not try to get past it.
Run the tool from a home network. Send few requests.

## Optional: split audio into transmissions

This step is optional. It needs ffmpeg on your PATH and the audio packages:

```bash
pip install -r requirements-audio.txt
python main.py download ksfo_twr -o downloads --chunk
python main.py download ksfo_twr -o downloads --chunk --denoise
```

The tool splits the audio on silence. It writes WAV files to a
`<file name>-chunks` folder next to the MP3. `--denoise` also writes
noise-reduced copies. On Windows, install ffmpeg with `winget install ffmpeg`.

## Test

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests do not use the network. The audio test skips if the audio packages are missing.

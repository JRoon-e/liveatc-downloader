#!/usr/bin/env python3
import sys
from datetime import datetime, timedelta, timezone

from cli import get_args
from liveatc import LiveATCError, download_archive, get_stations


# Gets the last full Zulu period of 30 minutes
# E.g. if time is 10:35:00, it will return 10:00:00
def get_last_zulu_period(date, minutes=30):
  return date - timedelta(minutes=minutes) - (date - datetime.min) % timedelta(minutes=minutes)


def validate_date(value):
  try:
    parsed = datetime.strptime(value, '%b-%d-%Y')
  except ValueError:
    raise LiveATCError(f'Date "{value}" is not valid. Use MMM-DD-YYYY, for example Oct-01-2021.')
  return parsed.strftime('%b-%d-%Y')


def validate_time(value):
  try:
    parsed = datetime.strptime(value.upper(), '%H%MZ')
  except ValueError:
    raise LiveATCError(f'Time "{value}" is not valid. Use HHMMZ, for example 0000Z.')
  if parsed.minute not in (0, 30):
    raise LiveATCError(f'Time "{value}" is not valid. LiveATC archives start at :00 or :30.')
  return parsed.strftime('%H%MZ')


def resolve_date_time(date_arg, time_arg, now=None):
  now = now or datetime.now(timezone.utc).replace(tzinfo=None)
  last_period = get_last_zulu_period(now)

  if not date_arg and not time_arg:
    return last_period.strftime('%b-%d-%Y'), last_period.strftime('%H%MZ')

  date = validate_date(date_arg) if date_arg else now.strftime('%b-%d-%Y')
  time = validate_time(time_arg) if time_arg else last_period.strftime('%H%MZ')
  return date, time


def stations(args):
  for station in get_stations(args.icao):
    status = '' if station['up'] else ' (DOWN)'
    print(f"[{station['identifier']}] - {station['title']}{status}")

    for freq in station['frequencies']:
      print(f"\t{freq['title']} - {freq['frequency']}")

    print()


def download(args):
  date, time = resolve_date_time(args.date, args.time)
  path = download_archive(args.station, date, time, out_dir=args.output_dir, icao=args.icao)
  print(f'Saved {path}')

  if args.chunk:
    # Import here so the base tool works without the audio packages.
    from audio_utils import chunk_file
    chunk_dir = path.parent / (path.stem + '-chunks')
    count = chunk_file(path, chunk_dir, denoise=args.denoise)
    print(f'Wrote {count} chunks to {chunk_dir}')


def main(argv=None):
  args = get_args(argv)
  try:
    if args.command == 'stations':
      stations(args)
    elif args.command == 'download':
      download(args)
  except LiveATCError as err:
    print(f'Error: {err}', file=sys.stderr)
    return 1
  except ImportError as err:
    print(
      f'Error: audio packages are missing ({err}). '
      'Run: pip install -r requirements-audio.txt',
      file=sys.stderr,
    )
    return 1
  return 0


if __name__ == '__main__':
  sys.exit(main())

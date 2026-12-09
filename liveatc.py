"""Scrape LiveATC.net and download archived ATC audio."""

import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = 'https://www.liveatc.net'
ARCHIVE_URL = 'https://archive.liveatc.net'
USER_AGENT = 'liveatc-downloader/0.2 (personal use; low request rate)'
TIMEOUT = 30

STATION_RE = re.compile(r'^[A-Za-z0-9_]+$')
ICAO_RE = re.compile(r'^[A-Za-z0-9]{3,5}$')


class LiveATCError(Exception):
  """Base class. The message is safe to show to the user."""


class BlockedError(LiveATCError):
  """LiveATC asked for a browser check (Cloudflare) instead of the page."""


class StationNotFound(LiveATCError):
  pass


class ArchiveNotFound(LiveATCError):
  pass


def new_session():
  session = requests.Session()
  session.headers['User-Agent'] = USER_AGENT
  return session


def _check_blocked(response):
  # Cloudflare answers with 403/503 and a "cf-mitigated: challenge" header.
  if response.headers.get('cf-mitigated') == 'challenge' or (
    response.status_code in (403, 503) and 'Just a moment' in response.text[:2000]
  ):
    raise BlockedError(
      'LiveATC asked for a browser check, so this tool cannot read it from this network. '
      'Run the tool from a home network, or try again later.'
    )


def _get(session, url, **kwargs):
  try:
    response = session.get(url, timeout=TIMEOUT, **kwargs)
  except requests.RequestException as err:
    raise LiveATCError(f'Cannot reach LiveATC: {err}') from err
  _check_blocked(response)
  return response


def parse_stations(html):
  """Parse a LiveATC airport search page. Yield one dict per station."""
  soup = BeautifulSoup(html, 'html.parser')
  tables = soup.find_all('table', class_='body', border='0', padding=lambda x: x != '0')

  for table in tables:
    link = table.find('a', href=lambda x: x and x.startswith('/archive.php'))
    title = table.find('strong')
    if link is None or title is None:
      continue

    match = re.search(r'/archive.php\?m=([a-zA-Z0-9_]+)', link.attrs['href'])
    if not match:
      continue

    status = table.find('font')
    up = status is not None and status.text.strip() == 'UP'

    # The frequency table follows its station table. A station can have none.
    frequencies = []
    following = table.find_next('table')
    if following is not None and 'freqTable' in (following.get('class') or []):
      for row in following.find_all('tr')[1:]:
        cols = row.find_all('td')
        if len(cols) >= 2:
          frequencies.append({'title': cols[0].text.strip(), 'frequency': cols[1].text.strip()})

    yield {
      'identifier': match.group(1),
      'title': title.text.strip(),
      'frequencies': frequencies,
      'up': up,
    }


def get_stations(icao, session=None):
  if not ICAO_RE.match(icao):
    raise LiveATCError(f'"{icao}" is not a valid airport code. Use a code such as KSFO.')
  session = session or new_session()
  page = _get(session, f'{BASE_URL}/search/', params={'icao': icao.upper()})
  if page.status_code != 200:
    raise LiveATCError(f'LiveATC returned HTTP {page.status_code} for airport {icao.upper()}.')
  stations = list(parse_stations(page.content))
  if not stations:
    raise StationNotFound(f'LiveATC lists no stations for airport {icao.upper()}.')
  return stations


def parse_archive_id(html):
  """Return the archive name (for example KSFO-Twr) from an archive page."""
  soup = BeautifulSoup(html, 'html.parser')
  option = soup.find('option', selected=True)
  if option is None or not option.attrs.get('value'):
    return None
  return option.attrs['value']


def get_archive_id(station, session=None):
  if not STATION_RE.match(station):
    raise LiveATCError(f'"{station}" is not a valid station name. Use a name such as ksfo_twr.')
  session = session or new_session()
  page = _get(session, f'{BASE_URL}/archive.php', params={'m': station})
  if page.status_code != 200:
    raise LiveATCError(f'LiveATC returned HTTP {page.status_code} for station {station}.')
  archive_id = parse_archive_id(page.content)
  if archive_id is None:
    raise StationNotFound(
      f'LiveATC has no archive for station "{station}". '
      'Run the "stations" command to see valid names.'
    )
  return archive_id


def archive_dirs(station, icao=None):
  """Return the archive folder names to try, best guess first.

  LiveATC puts archives in a folder named after the airport, for example
  /ksfo/. The station name starts with that code: ksfo_twr -> ksfo.
  Some station names add a digit, for example klax7_twr. Try both.
  """
  candidates = []
  if icao:
    candidates.append(icao.lower())
  prefix = station.split('_')[0].lower()
  candidates.append(prefix)
  candidates.append(prefix.rstrip('0123456789'))
  seen = []
  for item in candidates:
    if item and item not in seen:
      seen.append(item)
  return seen


def archive_url(directory, archive_id, date, time):
  # Example: https://archive.liveatc.net/kpdx/KPDX-App-Dep-Oct-01-2021-0000Z.mp3
  return f'{ARCHIVE_URL}/{directory}/{archive_id}-{date}-{time}.mp3'


def download_archive(station, date, time, out_dir='.', icao=None, session=None, progress=print):
  """Download one 30-minute archive. Return the path of the saved file."""
  session = session or new_session()
  archive_id = get_archive_id(station, session)
  filename = f'{archive_id}-{date}-{time}.mp3'

  out_dir = Path(out_dir)
  out_dir.mkdir(parents=True, exist_ok=True)
  path = out_dir / filename
  part = out_dir / (filename + '.part')

  tried = []
  for directory in archive_dirs(station, icao):
    url = archive_url(directory, archive_id, date, time)
    tried.append(url)
    progress(url)
    try:
      response = session.get(url, stream=True, timeout=TIMEOUT)
    except requests.RequestException as err:
      raise LiveATCError(f'Cannot reach LiveATC archive: {err}') from err

    with response:
      _check_blocked(response)
      if response.status_code == 404:
        continue
      if response.status_code != 200:
        raise LiveATCError(f'LiveATC archive returned HTTP {response.status_code} for {url}')
      size = 0
      try:
        with open(part, 'wb') as handle:
          for block in response.iter_content(chunk_size=64 * 1024):
            handle.write(block)
            size += len(block)
      except requests.RequestException as err:
        part.unlink(missing_ok=True)
        raise LiveATCError(f'Download stopped early: {err}') from err

    if size == 0:
      part.unlink(missing_ok=True)
      raise LiveATCError(f'LiveATC sent an empty file for {url}')
    part.replace(path)
    return path

  raise ArchiveNotFound(
    f'No archive found for {station} at {date} {time}. '
    'LiveATC keeps archives for a limited time (about 7 days), and some stations are not archived. '
    'Tried: ' + ', '.join(tried)
  )

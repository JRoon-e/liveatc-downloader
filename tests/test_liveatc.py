import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import liveatc
import main as cli_main

# Synthetic page. It follows the structure the parser expects.
SEARCH_HTML = """
<html><body>
<table class="body" border="0" padding="2"><tr><td>
  <strong>KSFO Tower</strong> <font>UP</font>
  <a href="/archive.php?m=ksfo_twr">Archive Access</a>
</td></tr></table>
<table class="freqTable" colspan="2">
  <tr><th>Facility</th><th>Frequency</th></tr>
  <tr><td>San Francisco Tower</td><td>120.500</td></tr>
</table>
<table class="body" border="0" padding="2"><tr><td>
  <strong>SFO Fleet Week</strong> <font>DOWN</font>
  <a href="/archive.php?m=sfo_fleet">Archive Access</a>
</td></tr></table>
<table class="body" border="0" padding="2"><tr><td>
  <strong>KSFO Ground</strong> <font>UP</font>
  <a href="/archive.php?m=ksfo_gnd">Archive Access</a>
</td></tr></table>
<table class="freqTable" colspan="2">
  <tr><th>Facility</th><th>Frequency</th></tr>
  <tr><td>San Francisco Ground</td><td>121.800</td></tr>
</table>
</body></html>
"""

ARCHIVE_HTML = """
<select name="archive"><option value="KSFO-Gnd">x</option>
<option value="KSFO-Twr" selected>KSFO Tower</option></select>
"""


class FakeResponse:
  def __init__(self, status=200, content=b'', headers=None, text=''):
    self.status_code = status
    self.content = content
    self.headers = headers or {}
    self.text = text or content.decode('utf-8', 'ignore')

  def iter_content(self, chunk_size=1):
    for i in range(0, len(self.content), chunk_size):
      yield self.content[i:i + chunk_size]

  def __enter__(self):
    return self

  def __exit__(self, *args):
    return False


class FakeSession:
  """Maps URL substrings to responses. Records every request."""

  def __init__(self, routes):
    self.routes = routes
    self.requested = []

  def get(self, url, params=None, **kwargs):
    self.requested.append((url, params))
    for key, response in self.routes.items():
      if key in url:
        return response
    return FakeResponse(404)


class ParseTests(unittest.TestCase):
  def test_parse_stations(self):
    stations = list(liveatc.parse_stations(SEARCH_HTML))
    self.assertEqual([s['identifier'] for s in stations], ['ksfo_twr', 'sfo_fleet', 'ksfo_gnd'])
    self.assertTrue(stations[0]['up'])
    self.assertFalse(stations[1]['up'])
    self.assertEqual(stations[0]['frequencies'][0]['frequency'], '120.500')

  def test_station_without_frequencies_does_not_take_the_next_one(self):
    stations = list(liveatc.parse_stations(SEARCH_HTML))
    self.assertEqual(stations[1]['frequencies'], [])
    self.assertEqual(stations[2]['frequencies'][0]['title'], 'San Francisco Ground')

  def test_parse_archive_id(self):
    self.assertEqual(liveatc.parse_archive_id(ARCHIVE_HTML), 'KSFO-Twr')
    self.assertIsNone(liveatc.parse_archive_id('<html></html>'))


class UrlTests(unittest.TestCase):
  def test_directory_comes_from_station_not_kpdx(self):
    self.assertEqual(liveatc.archive_dirs('ksfo_twr'), ['ksfo'])
    self.assertEqual(liveatc.archive_dirs('klax7_twr'), ['klax7', 'klax'])
    self.assertEqual(liveatc.archive_dirs('ksfo_twr', icao='KOAK'), ['koak', 'ksfo'])

  def test_archive_url(self):
    self.assertEqual(
      liveatc.archive_url('ksfo', 'KSFO-Twr', 'Oct-01-2021', '0000Z'),
      'https://archive.liveatc.net/ksfo/KSFO-Twr-Oct-01-2021-0000Z.mp3',
    )


class DownloadTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)

  def test_download_uses_right_path_and_output_dir(self):
    session = FakeSession({
      'archive.php': FakeResponse(200, ARCHIVE_HTML.encode()),
      'archive.liveatc.net/ksfo/KSFO-Twr-Dec-01-2026-0030Z.mp3': FakeResponse(200, b'ID3data'),
    })
    out = Path(self.tmp.name) / 'a' / 'b'
    path = liveatc.download_archive(
      'ksfo_twr', 'Dec-01-2026', '0030Z', out_dir=out, session=session, progress=lambda m: None)
    self.assertEqual(path, out / 'KSFO-Twr-Dec-01-2026-0030Z.mp3')
    self.assertEqual(path.read_bytes(), b'ID3data')
    self.assertEqual(list(out.glob('*.part')), [])
    self.assertNotIn('kpdx', ' '.join(url for url, _ in session.requested))

  def test_missing_archive(self):
    session = FakeSession({'archive.php': FakeResponse(200, ARCHIVE_HTML.encode())})
    with self.assertRaises(liveatc.ArchiveNotFound) as ctx:
      liveatc.download_archive(
        'ksfo_twr', 'Dec-01-2026', '0030Z', out_dir=self.tmp.name,
        session=session, progress=lambda m: None)
    self.assertIn('No archive found', str(ctx.exception))
    self.assertEqual(list(Path(self.tmp.name).iterdir()), [])

  def test_unknown_station(self):
    session = FakeSession({'archive.php': FakeResponse(200, b'<html></html>')})
    with self.assertRaises(liveatc.StationNotFound):
      liveatc.get_archive_id('nope_xyz', session)

  def test_bad_station_name(self):
    with self.assertRaises(liveatc.LiveATCError):
      liveatc.get_archive_id('../etc/passwd', FakeSession({}))

  def test_cloudflare_block_has_clear_error(self):
    blocked = FakeResponse(403, b'<title>Just a moment...</title>', {'cf-mitigated': 'challenge'})
    with self.assertRaises(liveatc.BlockedError):
      liveatc.get_stations('KSFO', FakeSession({'search': blocked}))

  def test_no_stations(self):
    with self.assertRaises(liveatc.StationNotFound):
      liveatc.get_stations('KZZZ', FakeSession({'search': FakeResponse(200, b'<html></html>')}))


class DateTimeTests(unittest.TestCase):
  def test_default_is_last_full_window(self):
    now = datetime(2026, 12, 8, 10, 35)
    self.assertEqual(cli_main.resolve_date_time(None, None, now), ('Dec-08-2026', '1000Z'))
    now = datetime(2026, 12, 8, 0, 10)
    self.assertEqual(cli_main.resolve_date_time(None, None, now), ('Dec-07-2026', '2330Z'))

  def test_explicit_values(self):
    self.assertEqual(cli_main.resolve_date_time('Oct-01-2021', '0030z'), ('Oct-01-2021', '0030Z'))

  def test_bad_values(self):
    for date, time in [('2021-10-01', '0000Z'), ('Oct-01-2021', '0015Z'), ('Oct-01-2021', 'noon')]:
      with self.assertRaises(liveatc.LiveATCError):
        cli_main.resolve_date_time(date, time)


class MainTests(unittest.TestCase):
  def test_error_returns_one(self):
    with mock.patch('main.get_stations', side_effect=liveatc.StationNotFound('none')):
      self.assertEqual(cli_main.main(['stations', 'KZZZ']), 1)

  def test_download_command(self):
    with tempfile.TemporaryDirectory() as tmp, \
         mock.patch('main.download_archive', return_value=Path(tmp) / 'x.mp3') as dl:
      code = cli_main.main(['download', 'ksfo_twr', '-d', 'Dec-01-2026', '-t', '0000Z', '-o', tmp])
    self.assertEqual(code, 0)
    self.assertEqual(dl.call_args.args[:3], ('ksfo_twr', 'Dec-01-2026', '0000Z'))
    self.assertEqual(dl.call_args.kwargs['out_dir'], tmp)


if __name__ == '__main__':
  unittest.main()

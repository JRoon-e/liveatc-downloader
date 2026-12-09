import argparse

parser = argparse.ArgumentParser(
  prog='liveatc',
  description='List LiveATC stations and download archived ATC audio.',
)

commands = parser.add_subparsers(title='command', dest='command')
commands.required = True

parser_stations = commands.add_parser('stations', help='List stations for a given airport')
parser_stations.add_argument('icao', help='Airport ICAO code, e.g. KSFO')

parser_download = commands.add_parser('download', help='Download MP3 archive for a given station')
parser_download.add_argument('station', help='Station identifier, e.g. ksfo_twr')
parser_download.add_argument(
  '-d', '--date',
  help='Archive date, e.g. Oct-01-2021. Defaults to the current UTC date.',
)
parser_download.add_argument(
  '-t', '--time',
  help='Archive Zulu time in 30-minute steps, e.g. 0000Z or 0030Z. Defaults to the last full window.',
)
parser_download.add_argument(
  '-o', '--output-dir', default='.',
  help='Folder for the downloaded file. Default: current folder. The tool creates it if needed.',
)
parser_download.add_argument(
  '--icao',
  help='Archive folder on LiveATC, if it is not the start of the station name.',
)
parser_download.add_argument(
  '--chunk', action='store_true',
  help='Also split the audio on silence into WAV files. Needs requirements-audio.txt and ffmpeg.',
)
parser_download.add_argument(
  '--denoise', action='store_true',
  help='With --chunk: also write noise-reduced WAV files.',
)


def get_args(argv=None):
  return parser.parse_args(argv)

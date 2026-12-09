import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
  from pydub.generators import Sine
  from pydub import AudioSegment
  import audio_utils
  HAVE_AUDIO = True
except ImportError:
  HAVE_AUDIO = False


@unittest.skipUnless(HAVE_AUDIO, 'audio packages not installed')
class ChunkTests(unittest.TestCase):
  def test_two_bursts_make_two_chunks(self):
    tone = Sine(800).to_audio_segment(duration=800).apply_gain(-10)
    silence = AudioSegment.silent(duration=2500)
    audio = silence + tone + silence + tone + silence
    with tempfile.TemporaryDirectory() as tmp:
      count = audio_utils.chunk_audio(audio, Path(tmp) / 'out')
      self.assertEqual(count, 2)
      self.assertEqual(len(list((Path(tmp) / 'out').glob('*-orig.wav'))), 2)


if __name__ == '__main__':
  unittest.main()

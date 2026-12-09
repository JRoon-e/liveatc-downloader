"""Optional audio chunking. Needs requirements-audio.txt and ffmpeg (for MP3)."""

from pathlib import Path


def normalize_amplitude(chunk, target_dBFS):
  delta_dBFS = target_dBFS - chunk.dBFS
  return chunk.apply_gain(delta_dBFS)


def load_audio(filename):
  from pydub import AudioSegment
  return AudioSegment.from_file(str(filename))


def chunk_audio(audio, out_dir, min_silence_len=200, keep_silence=500, silence_thresh=-48,
                seek_step=2, denoise=False):
  """Split audio on silence. Write one normalized WAV per chunk. Return the chunk count."""
  from pydub.silence import split_on_silence

  out_dir = Path(out_dir)
  out_dir.mkdir(parents=True, exist_ok=True)

  chunks = split_on_silence(
    audio,
    min_silence_len=min_silence_len,
    keep_silence=keep_silence,
    silence_thresh=silence_thresh,
    seek_step=seek_step,
  )

  for i, chunk in enumerate(chunks):
    normalized = normalize_amplitude(chunk, -24.0)
    normalized.export(str(out_dir / f'chunk-{i:04d}-orig.wav'), format='wav')

    if denoise:
      import noisereduce as nr
      reduced = nr.reduce_noise(
        y=normalized.get_array_of_samples(),
        sr=normalized.frame_rate,
        prop_decrease=0.5,
      )
      cleaned = normalize_amplitude(normalized._spawn(reduced), -24.0)
      cleaned.export(str(out_dir / f'chunk-{i:04d}-nr.wav'), format='wav')

  return len(chunks)


def chunk_file(path, out_dir, denoise=False):
  return chunk_audio(load_audio(path), out_dir, denoise=denoise)

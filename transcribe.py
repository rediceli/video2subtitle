import sys
from faster_whisper import WhisperModel

_model_cache: dict = {}


def _fmt_time(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def transcribe(wav_path: str, model_name: str = "base", language: str = None, verbose: bool = False):
    """Transcribe WAV file using faster-whisper. Yields segment dicts."""
    if model_name not in _model_cache:
        _model_cache[model_name] = WhisperModel(model_name, device="cpu", compute_type="int8")
    model = _model_cache[model_name]

    kwargs = {}
    if language:
        kwargs["language"] = language

    segments_iter, info = model.transcribe(wav_path, **kwargs)
    duration = info.duration
    bar_width = 30

    for seg in segments_iter:
        text = seg.text.strip()
        if verbose:
            print(f"  [{seg.start:.2f}s -> {seg.end:.2f}s] {text}")
        elif duration > 0:
            pct = min(seg.end / duration, 1.0)
            filled = int(bar_width * pct)
            bar = "=" * filled + (">" if filled < bar_width else "") + " " * max(bar_width - filled - 1, 0)
            print(
                f"\r  [{bar}] {pct*100:5.1f}%  {_fmt_time(seg.end)} / {_fmt_time(duration)}",
                end="", file=sys.stderr, flush=True,
            )

        yield {"start": seg.start, "end": seg.end, "text": text}

    if not verbose and duration > 0:
        total_str = _fmt_time(duration)
        print(
            f"\r  [{'=' * bar_width}] 100.0%  {total_str} / {total_str}",
            file=sys.stderr, flush=True,
        )

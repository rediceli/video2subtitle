from faster_whisper import WhisperModel

_model_cache: dict = {}


def transcribe(wav_path: str, model_name: str = "base", language: str = None, verbose: bool = False) -> list:
    """Transcribe WAV file using faster-whisper. Returns list of segment dicts."""
    if model_name not in _model_cache:
        _model_cache[model_name] = WhisperModel(model_name, device="cpu", compute_type="int8")
    model = _model_cache[model_name]

    kwargs = {}
    if language:
        kwargs["language"] = language

    segments_iter, info = model.transcribe(wav_path, **kwargs)

    segments = []
    for seg in segments_iter:
        text = seg.text.strip()
        if verbose:
            print(f"  [{seg.start:.2f}s -> {seg.end:.2f}s] {text}")
        segments.append({
            "start": seg.start,
            "end": seg.end,
            "text": text,
        })
    return segments

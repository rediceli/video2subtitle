def format_timestamp(seconds: float) -> str:
    """Convert seconds to SRT timestamp format HH:MM:SS,mmm."""
    millis = int(round(seconds * 1000))
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1_000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


class SrtWriter:
    """Incrementally writes SRT segments to a file, flushing every `flush_every` segments."""

    def __init__(self, output_path: str, flush_every: int = 50):
        self._file = open(output_path, "w", encoding="utf-8")
        self._flush_every = flush_every
        self._buffer: list[str] = []
        self._index = 0

    def write(self, seg: dict) -> None:
        self._index += 1
        start = format_timestamp(seg["start"])
        end = format_timestamp(seg["end"])
        self._buffer.append(f"{self._index}\n{start} --> {end}\n{seg['text'].strip()}\n\n")
        if len(self._buffer) >= self._flush_every:
            self._flush()

    def _flush(self) -> None:
        if self._buffer:
            self._file.write("".join(self._buffer))
            self._file.flush()
            self._buffer.clear()

    def close(self) -> None:
        self._flush()
        self._file.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def write_srt(segments: list, output_path: str) -> None:
    """Write segments to an SRT file."""
    with SrtWriter(output_path) as writer:
        for seg in segments:
            writer.write(seg)

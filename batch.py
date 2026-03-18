from pathlib import Path

DEFAULT_EXTENSIONS = {"mp4", "mkv", "mov", "avi", "webm"}


def find_videos(directory: str, extensions=None) -> list:
    """Recursively find video files in a directory."""
    exts = set(extensions) if extensions else DEFAULT_EXTENSIONS
    root = Path(directory)
    videos = []
    for ext in exts:
        videos.extend(root.rglob(f"*.{ext}"))
        videos.extend(root.rglob(f"*.{ext.upper()}"))
    return sorted(set(str(p) for p in videos))


def resolve_output_path(video_path: str, output_dir: str = None, suffix: str = "") -> str:
    """Resolve .srt output path for a video file."""
    p = Path(video_path)
    stem = p.stem + suffix
    if output_dir:
        return str(Path(output_dir) / (stem + ".srt"))
    return str(p.parent / (stem + ".srt"))

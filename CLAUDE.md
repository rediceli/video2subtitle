# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

`video2srt` is a Python CLI tool that extracts audio from video files and generates SRT subtitle files using local Whisper speech recognition, with optional Claude-powered optimization and translation.

## Setup

```bash
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**System dependency:** `ffmpeg` must be on PATH.

## Running the Tool

```bash
python video2srt.py <input_video_or_directory> [options]

# Examples:
python video2srt.py video.mp4
python video2srt.py video.mp4 -m small -l zh
python video2srt.py video.mp4 --optimize --translate "English"
python video2srt.py ./videos/ -o ./subtitles/
```

**Key options:** `-m` (model: tiny/base/small/medium/large), `-l` (language hint), `--optimize` (Claude cleanup), `--translate LANG` (Claude translation), `--claude-model` (default: `claude-opus-4-5`).

Claude features require `ANTHROPIC_API_KEY` environment variable.

## Architecture

The pipeline flows through five focused modules:

```
video/directory → batch.find_videos() → audio.extract_audio() [ffmpeg, temp WAV]
  → transcribe.transcribe() [faster-whisper] → llm.optimize_segments() [optional]
  → llm.translate_segments() [optional] → srt.write_srt()
```

**Segment format** (shared data structure throughout): `{"start": float, "end": float, "text": str}`

**Module responsibilities:**
- `video2srt.py` — CLI parsing, validation (ffmpeg, API key), orchestration
- `audio.py` — ffmpeg audio extraction as context manager (auto-cleanup of temp WAV)
- `transcribe.py` — faster-whisper wrapper with model caching
- `llm.py` — Claude calls: formats segments as numbered lists, sends to Claude, parses back; timestamps are preserved, only `text` is mutated
- `srt.py` — timestamp formatting and SRT file writing
- `batch.py` — recursive video discovery, output path resolution

## Dependencies

- `faster-whisper>=1.0.0` — optimized Whisper implementation
- `anthropic>=0.34.0` — Claude API client

The `KMP_DUPLICATE_LIB_OK=TRUE` env var is set at startup (`video2srt.py:5-6`) to suppress a macOS OpenMP warning from PyTorch/onnxruntime.

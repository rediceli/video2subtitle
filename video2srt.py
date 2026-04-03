#!/usr/bin/env python3
"""video2srt — Extract audio from video and generate SRT subtitles using Whisper."""

import os
# Suppress OpenMP duplicate library warning on macOS (common with PyTorch + onnxruntime)
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import argparse
import shutil
import sys

__version__ = "0.1.0"


def process_single(video_path: str, args, anthropic_client=None) -> str:
    """Process a single video file and return the output SRT path."""
    from audio import extract_audio
    from transcribe import transcribe
    from srt import write_srt, SrtWriter
    from batch import resolve_output_path

    # Resolve output path
    if args.output and not os.path.isdir(args.output):
        output_path = args.output
    else:
        output_path = resolve_output_path(video_path, args.output if args.output else None)

    needs_llm = args.optimize or args.translate

    print(f"  Extracting audio from {os.path.basename(video_path)}...")
    with extract_audio(video_path) as wav_path:
        print(f"  Transcribing with Whisper ({args.model})...")
        seg_gen = transcribe(
            wav_path,
            model_name=args.model,
            language=args.language,
            verbose=args.verbose,
        )

        if needs_llm:
            # LLM rewrites all text — buffer everything first
            segments = list(seg_gen)
        else:
            # No post-processing: write to disk incrementally as segments arrive
            segments = []
            with SrtWriter(output_path) as writer:
                for seg in seg_gen:
                    writer.write(seg)
                    segments.append(seg)

    print(f"  Transcribed {len(segments)} segments.")

    if args.optimize:
        print("  Optimizing with Claude...")
        from llm import optimize_segments
        segments = optimize_segments(segments, anthropic_client, args.claude_model)

    if args.translate:
        print(f"  Translating to {args.translate} with Claude...")
        from llm import translate_segments
        segments = translate_segments(segments, args.translate, anthropic_client, args.claude_model)

    if needs_llm:
        write_srt(segments, output_path)

    print(f"  Wrote: {output_path}")
    return output_path


def main():
    parser = argparse.ArgumentParser(
        prog="video2srt",
        description="Extract audio from video and generate SRT subtitles using Whisper.",
    )
    parser.add_argument("input", metavar="INPUT", help="Video file or directory of videos")
    parser.add_argument("-o", "--output", metavar="PATH", help="Output SRT file or directory")
    parser.add_argument("-m", "--model", default="base",
                        choices=["tiny", "base", "small", "medium", "large"],
                        help="Whisper model (default: base)")
    parser.add_argument("-l", "--language", default=None,
                        help="Source language hint (e.g. en, zh). Default: auto-detect")
    parser.add_argument("--translate", metavar="LANG", default=None,
                        help="Translate subtitles via Claude (e.g. zh-CN)")
    parser.add_argument("--optimize", action="store_true",
                        help="Claude LLM pass to clean phrasing/punctuation")
    parser.add_argument("--claude-model", default="claude-opus-4-5",
                        help="Anthropic model ID (default: claude-opus-4-5)")
    parser.add_argument("-e", "--extensions", default="mp4,mkv,mov,avi,webm",
                        help="Comma-separated extensions for batch mode")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="Per-segment output during transcription")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    args = parser.parse_args()

    # Startup checks
    if not shutil.which("ffmpeg"):
        print("ERROR: ffmpeg not found. Please install ffmpeg and ensure it is on your PATH.", file=sys.stderr)
        sys.exit(1)

    if not os.path.exists(args.input):
        print(f"ERROR: Input path does not exist: {args.input}", file=sys.stderr)
        sys.exit(1)

    anthropic_client = None
    if args.translate or args.optimize:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            print("ERROR: ANTHROPIC_API_KEY environment variable not set (required for --translate/--optimize).", file=sys.stderr)
            sys.exit(1)
        import anthropic
        anthropic_client = anthropic.Anthropic(api_key=api_key)

    extensions = [e.strip().lstrip(".") for e in args.extensions.split(",")]

    if os.path.isdir(args.input):
        from batch import find_videos
        videos = find_videos(args.input, extensions)
        if not videos:
            print(f"No video files found in {args.input}", file=sys.stderr)
            sys.exit(1)

        total = len(videos)
        failed = 0
        for idx, video in enumerate(videos, start=1):
            print(f"[{idx}/{total}] {video}")
            try:
                process_single(video, args, anthropic_client)
            except Exception as e:
                print(f"[{idx}/{total}] FAILED: {e}", file=sys.stderr)
                failed += 1

        if failed:
            print(f"\nCompleted with {failed}/{total} failures.", file=sys.stderr)
            sys.exit(1)
        else:
            print(f"\nDone. Processed {total} file(s).")
    else:
        process_single(args.input, args, anthropic_client)


if __name__ == "__main__":
    main()

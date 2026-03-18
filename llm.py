import re


def _segments_to_numbered(segments: list) -> str:
    return "\n".join(f"{i+1}. {seg['text']}" for i, seg in enumerate(segments))


def _parse_numbered(response: str, segments: list) -> list:
    """Parse numbered list response back into segments, preserving timing."""
    parsed = {}
    for m in re.finditer(r"^(\d+)\.\s+(.*)", response, re.MULTILINE):
        parsed[int(m.group(1))] = m.group(2).strip()

    result = []
    for i, seg in enumerate(segments, start=1):
        result.append({
            "start": seg["start"],
            "end": seg["end"],
            "text": parsed.get(i, seg["text"]),
        })
    return result


def optimize_segments(segments: list, client, claude_model: str) -> list:
    """Use Claude to clean phrasing and punctuation of subtitle segments."""
    if not segments:
        return segments

    numbered = _segments_to_numbered(segments)
    prompt = (
        "You are a subtitle editor. Clean up the following subtitle segments: "
        "fix punctuation, capitalization, and awkward phrasing while preserving meaning. "
        "Return ONLY the same numbered list format with no extra commentary.\n\n"
        + numbered
    )

    message = client.messages.create(
        model=claude_model,
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )
    return _parse_numbered(message.content[0].text, segments)


def translate_segments(segments: list, target_lang: str, client, claude_model: str) -> list:
    """Use Claude to translate subtitle segments to target language."""
    if not segments:
        return segments

    numbered = _segments_to_numbered(segments)
    prompt = (
        f"Translate the following subtitle segments to {target_lang}. "
        "Return ONLY the same numbered list format with no extra commentary.\n\n"
        + numbered
    )

    message = client.messages.create(
        model=claude_model,
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )
    return _parse_numbered(message.content[0].text, segments)

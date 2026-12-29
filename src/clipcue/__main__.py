"""Search SRT captions and export an editable clip shortlist."""
import argparse
import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

TIME = re.compile(r"(?P<h>\d{2,}):(?P<m>[0-5]\d):(?P<s>[0-5]\d)[,.](?P<ms>\d{3})")
TIMING = re.compile(r"^\s*(\d{2,}:[0-5]\d:[0-5]\d[,.]\d{3})\s*-->\s*(\d{2,}:[0-5]\d:[0-5]\d[,.]\d{3})(?:\s+.*)?$")


@dataclass(frozen=True)
class Cue:
    start: int
    end: int
    text: str


def milliseconds(value):
    match = TIME.fullmatch(value)
    if not match:
        raise ValueError(f"Invalid timestamp: {value}")
    h, m, s, ms = map(int, match.groups())
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def timestamp(ms):
    h, rest = divmod(ms, 3600000)
    m, rest = divmod(rest, 60000)
    s, ms = divmod(rest, 1000)
    return f"{h:02}:{m:02}:{s:02}.{ms:03}"


def parse_srt(text):
    normalized = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").strip()
    cues = []
    for number, block in enumerate(re.split(r"\n[ \t]*\n+", normalized), 1):
        if not block:
            continue
        lines = block.splitlines()
        if lines[0].strip().isdigit():
            lines = lines[1:]
        match = TIMING.fullmatch(lines[0]) if lines else None
        if not match or len(lines) < 2:
            raise ValueError(f"Invalid SRT cue {number}")
        start, end = map(milliseconds, match.groups())
        if end <= start:
            raise ValueError(f"Cue {number} ends before or at its start")
        cues.append(Cue(start, end, " ".join(line.strip() for line in lines[1:])))
    return sorted(cues, key=lambda c: (c.start, c.end))


def shortlist(cues, query, padding_ms=3000, max_duration_ms=60000):
    if not query.strip():
        raise ValueError("Search query must not be empty")
    if padding_ms < 0 or max_duration_ms < 1:
        raise ValueError("Padding must be nonnegative and maximum duration positive")
    if not cues:
        return []
    end_of_video = max(c.end for c in cues)
    terms = query.casefold().split()
    windows = []
    for cue in cues:
        if not all(term in cue.text.casefold() for term in terms):
            continue
        start = max(0, cue.start - padding_ms)
        end = min(end_of_video, cue.end + padding_ms)
        if end - start > max_duration_ms:
            start = max(0, min(cue.start, start + (end - start - max_duration_ms) // 2))
            end = min(end_of_video, start + max_duration_ms)
        if windows and start <= windows[-1][1] and max(end, windows[-1][1]) - windows[-1][0] <= max_duration_ms:
            old_start, old_end, texts = windows[-1]
            windows[-1] = (old_start, max(old_end, end), texts + [cue.text])
        else:
            windows.append((start, end, [cue.text]))
    return windows


def safe_cell(text):
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captions", type=Path)
    parser.add_argument("--query", required=True)
    parser.add_argument("--padding", type=int, default=3, help="Seconds either side of hit")
    parser.add_argument("--max-duration", type=int, default=60, help="Maximum clip seconds")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        cues = parse_srt(args.captions.read_text(encoding="utf-8-sig"))
        windows = shortlist(cues, args.query, args.padding * 1000, args.max_duration * 1000)
        with args.output.open("x", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["start", "end", "duration_seconds", "matched_captions"])
            for start, end, texts in windows:
                writer.writerow([timestamp(start), timestamp(end), f"{(end-start)/1000:.3f}", safe_cell(" | ".join(texts))])
        print(f"Exported {len(windows)} suggested clip(s) to {args.output}")
        return 0
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

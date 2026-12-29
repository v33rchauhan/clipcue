# ClipCue

Turn SRT captions into timestamped editing shortlists.

Version 0.1.0. Developed with AI assistance for review and maintenance by the repository owner.

## What it does

ClipCue searches captions for words or phrases, adds configurable time before and after a match, combines overlapping suggestions when possible, and writes a CSV shortlist for an editor. It runs entirely offline and does not upload transcripts or require an AI API key.

## Quick start

Requires Python 3.10+. From the project directory:

```sh
python -m pip install .
clipcue examples/sample.srt --query project --padding 3 --max-duration 30 --output selections.csv
```

Use an SRT file you own or are authorized to process. Search terms are case-insensitive, and all words must appear within a single subtitle cue. The output includes start, end, duration in seconds and the matched caption text. Review all suggestions before cutting the source video.

The output file must not already exist. ClipCue never edits the SRT or creates video files.

## Tests

```sh
python -m pip install .
python -m unittest discover -s tests -v
```

For a no-install run on macOS/Linux, use `PYTHONPATH=src python -m clipcue --help`.

## Limitations

Only SRT captions are supported. Searches do not yet span multiple captions, and the final subtitle's end time is used as the observable media boundary. Shortlists are keyword-based, not predictions of virality. Review the timestamps in your editor.

## License

MIT license for the original code and documentation. See LICENSE.

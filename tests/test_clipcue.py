import tempfile
import unittest
from pathlib import Path
from clipcue.__main__ import parse_srt, shortlist, milliseconds, timestamp, main, safe_cell

SRT = """1
00:00:01,000 --> 00:00:03,000
The new project starts here.

2
00:00:04,000 --> 00:00:05,000
Project launch begins soon.

3
00:00:12,000 --> 00:00:14,000
Closing remarks.
"""

class CueTests(unittest.TestCase):
    def test_parse(self):
        cues = parse_srt(SRT)
        self.assertEqual(len(cues), 3)
        self.assertEqual(cues[0].start, 1000)
    def test_merge_nearby_hits(self):
        self.assertEqual(shortlist(parse_srt(SRT), "project", 2000, 10000)[0][:2], (0, 7000))
    def test_never_exceeds_maximum(self):
        for start, end, _ in shortlist(parse_srt(SRT), "project", 9000, 3000):
            self.assertLessEqual(end-start, 3000)
    def test_invalid_timing(self):
        with self.assertRaises(ValueError):
            parse_srt("1\n00:00:03,000 --> 00:00:01,000\nOops")
    def test_timestamp_roundtrip(self):
        value = 3723456
        self.assertEqual(milliseconds(timestamp(value)), value)
    def test_csv_export(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d)/"source.srt"; source.write_text(SRT)
            dest = Path(d)/"clips.csv"
            self.assertEqual(main([str(source), "--query", "closing", "--output", str(dest)]), 0)
            self.assertIn("Closing remarks.", dest.read_text())
    def test_formula_protection(self):
        self.assertEqual(safe_cell("=1+1"), "'=1+1")
    def test_empty_query(self):
        with self.assertRaises(ValueError):
            shortlist(parse_srt(SRT), " ")

"""Regression tests for coverage and partial evidence in both render reports."""
import unittest

from quality_control.text_safe import summarize_caption_frames


def clean(**overrides):
    return {
        "f": 1, "t": 0.5, "captionExpected": True,
        "captionQa": {"format": "landscape", "safe": True, "complete": True, "clipped": False},
        **overrides,
    }


class CaptionSafeAreaTest(unittest.TestCase):
    def test_mixed_old_and_new_jsonl_rows_cannot_pass(self):
        # Older segments have no caption measurement field, even on a captioned frame.
        rows = [clean(), {"f": 2, "t": 0.55, "sub": {"chars": 220}}]
        r = summarize_caption_frames(iter(rows))
        self.assertIsNone(r["pass"])
        self.assertEqual((r["measured_frames"], r["unmeasured_frames"]), (1, 1))
        self.assertEqual(r["examples"], [{"t": 0.55, "format": None, "issues": ["unmeasured"]}])

    def test_expected_caption_without_measurement_cannot_pass(self):
        r = summarize_caption_frames([clean(), clean(captionQa=None)])
        self.assertIsNone(r["pass"])
        self.assertEqual(r["unmeasured_frames"], 1)

    def test_null_old_row_does_not_prove_no_caption(self):
        r = summarize_caption_frames([clean(), {"captionQa": None}])
        self.assertIsNone(r["pass"])
        self.assertEqual(r["unmeasured_frames"], 1)

    def test_no_caption_or_zero_opacity_is_not_missing_evidence(self):
        off = {"captionExpected": False, "captionQa": None}
        r = summarize_caption_frames([off, clean(), off])
        self.assertIs(r["pass"], True)
        self.assertEqual((r["measured_frames"], r["unmeasured_frames"], r["no_caption_frames"]), (1, 0, 2))
        self.assertIsNone(summarize_caption_frames([off])["pass"])
        self.assertIsNone(summarize_caption_frames([])["pass"])

    def test_missing_or_nonboolean_flags_cannot_pass(self):
        for cap in (123, {"safe": True}, {"safe": 1, "complete": True, "clipped": False}):
            with self.subTest(cap=cap):
                r = summarize_caption_frames([clean(), clean(captionQa=cap)])
                self.assertIsNone(r["pass"])
                self.assertEqual(r["unmeasured_frames"], 1)

    def test_confirmed_text_loss_is_reported_even_when_metrics_are_missing(self):
        bad = clean(captionQa={"format": "portrait", "safe": None, "clipped": None, "complete": False})
        r = summarize_caption_frames([clean(), bad])
        self.assertIs(r["pass"], False)
        self.assertEqual((r["truncated_frames"], r["unmeasured_frames"]), (1, 1))
        self.assertEqual(r["examples"][0]["issues"], ["truncated_text", "unmeasured"])

    def test_measured_failures_are_still_counted(self):
        r = summarize_caption_frames([clean(captionQa={"safe": False, "complete": True, "clipped": True})])
        self.assertIs(r["pass"], False)
        self.assertEqual((r["clipped_frames"], r["outside_safe_area_frames"]), (1, 1))


if __name__ == "__main__":
    unittest.main()

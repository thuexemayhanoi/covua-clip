"""Aggregate renderer caption evidence without changing release gates."""


def summarize_caption_frames(rows):
    measured = missing = no_caption = clipped = incomplete = risky = 0
    first = []
    for row in rows:
        cap = row.get("captionQa")
        expected = row.get("captionExpected")
        # Only explicit no-caption evidence can rule out a coverage gap.
        # Older segments do not carry this marker and can be mixed with newer ones.
        if expected is False and "captionQa" in row and cap is None:
            no_caption += 1
            continue
        cap = cap if isinstance(cap, dict) else {}
        safe, complete, clip = cap.get("safe"), cap.get("complete"), cap.get("clipped")
        issues = []
        if clip is True:
            clipped += 1
            issues.append("clipped")
        if complete is False:
            incomplete += 1
            issues.append("truncated_text")
        if safe is False:
            risky += 1
            issues.append("outside_safe_area")
        # Even a partial measurement can prove a failure, but it cannot prove a pass.
        if expected is False or any(type(flag) is not bool for flag in (safe, complete, clip)):
            missing += 1
            issues.append("unmeasured")
        else:
            measured += 1
        if issues and len(first) < 8:
            first.append({"t": row.get("t"), "format": cap.get("format"), "issues": issues})
    status = False if clipped or incomplete or risky else True if measured and not missing else None
    return {"measured_frames": measured, "unmeasured_frames": missing,
            "no_caption_frames": no_caption, "clipped_frames": clipped,
            "truncated_frames": incomplete, "outside_safe_area_frames": risky,
            "examples": first, "pass": status}

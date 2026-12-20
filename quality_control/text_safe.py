"""Aggregate measured renderer caption diagnostics without changing release gates."""
def summarize_caption_frames(rows):
    measured, missing, clipped, incomplete, risky = 0, 0, 0, 0, 0
    first = []
    for row in rows:
        cap = row.get("captionQa")
        if not isinstance(cap, dict):
            continue
        if cap.get("safe") is None:
            missing += 1
            continue
        measured += 1
        issues = []
        if cap["clipped"]:
            clipped += 1
            issues.append("clipped")
        if not cap["complete"]:
            incomplete += 1
            issues.append("truncated_text")
        if not cap["safe"]:
            risky += 1
            issues.append("outside_safe_area")
        if issues and len(first) < 8:
            first.append({"t": row.get("t"), "format": cap.get("format"), "issues": issues})
    return {"measured_frames": measured, "unmeasured_frames": missing,
            "clipped_frames": clipped, "truncated_frames": incomplete,
            "outside_safe_area_frames": risky, "examples": first,
            "pass": (not bool(clipped or incomplete or risky)) if measured and not missing else None}

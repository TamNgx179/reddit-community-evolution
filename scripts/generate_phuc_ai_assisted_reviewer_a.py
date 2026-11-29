"""Generate a disclosed AI-assisted reviewer-A draft from blinded cases.

This script reads only ``reviewer/cases.json``.  It never opens the tracker
answer key or reviewer-B form.  The output is a draft for human review, not a
locked independent submission.
"""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


LABELS = {"stable", "grow", "shrink", "merge", "split", "dissolve", "unresolved"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _target_metrics(case):
    source = set(case["current_groups"]["source-0"])
    result = []
    for target_id, members in case["next_overlapping_groups"].items():
        target = set(members)
        overlap = len(source & target)
        others = [
            len(set(previous) & target)
            for group_id, previous in case["current_groups"].items()
            if group_id != "source-0" and set(previous) & target
        ]
        result.append({
            "target_id": target_id,
            "target_size": len(target),
            "overlap": overlap,
            "source_retention": overlap / len(source),
            "target_share": overlap / len(target),
            "other_groups": sum(value > 0 for value in others),
            "max_other_share": max((value / len(target) for value in others), default=0.0),
        })
    return len(source), result


def classify(case):
    """Return a conservative label, confidence and evidence rationale."""
    source_size, targets = _target_metrics(case)
    if not targets:
        return (
            "unresolved", "low",
            "Không có successor chia sẻ thành viên; phạm vi chỉ là mạng reply "
            "quan sát được nên chưa đủ điều kiện kết luận dissolve.",
        )

    if len(targets) > 1:
        strong = [
            target for target in targets
            if target["source_retention"] >= 0.25 and target["target_share"] >= 0.10
        ]
        if len(strong) >= 2:
            return (
                "split", "medium",
                f"Có {len(targets)} successor; {len(strong)} nhánh giữ tiếp nối "
                "đủ rõ theo member overlap, phù hợp split quan sát được.",
            )
        return (
            "unresolved", "medium",
            f"Có {len(targets)} successor nhưng chỉ {len(strong)} nhánh đạt "
            "bằng chứng tiếp nối rõ; phân tán/many-to-many chưa đủ xác nhận split.",
        )

    target = targets[0]
    ratio = target["target_size"] / source_size
    if target["source_retention"] >= 0.80 and target["target_share"] >= 0.50:
        if 0.80 <= ratio <= 1.25:
            label = "stable"
        elif ratio > 1.25:
            label = "grow"
        else:
            label = "shrink"
        return (
            label, "medium",
            f"Một successor {target['target_id']} giữ {target['overlap']}/{source_size} "
            f"thành viên nguồn và nhận {target['overlap']}/{target['target_size']} "
            f"thành viên đích; tỷ lệ kích thước {ratio:.3f} hỗ trợ {label}.",
        )

    if (target["source_retention"] >= 0.50 and target["other_groups"] >= 2
            and target["max_other_share"] >= 0.10):
        return (
            "merge", "medium",
            f"Một successor nhận {target['overlap']}/{source_size} thành viên nguồn "
            f"và có ít nhất {target['other_groups']} nhóm tiền nhiệm khác đóng góp; "
            "đây là bằng chứng merge quan sát được.",
        )

    return (
        "unresolved", "medium",
        f"Một successor giữ {target['overlap']}/{source_size} thành viên nguồn, "
        f"chiếm {target['target_share']:.3f} nhóm đích; topology chưa đủ rõ để "
        "chọn stable/grow/shrink/merge.",
    )


def generate(cases_path: Path, output: Path):
    cases_path = Path(cases_path).resolve()
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError("Cases must be a non-empty JSON list")

    rows = []
    for case in cases:
        label, confidence, rationale = classify(case)
        if label not in LABELS or not rationale:
            raise ValueError(f"Invalid generated judgment for {case.get('case_id')}")
        rows.append({
            "case_id": case["case_id"],
            "reviewer": "reviewer_a",
            "human_label": label,
            "confidence": confidence,
            "rationale": rationale,
        })

    output.mkdir(parents=True, exist_ok=False)
    csv_path = output / "reviewer_a.csv"
    with csv_path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("case_id", "reviewer", "human_label", "confidence", "rationale"))
        writer.writeheader()
        writer.writerows(rows)

    provenance = output / "provenance.md"
    provenance.write_text(
        """# Reviewer A — AI-assisted draft

- Reviewer role: `reviewer_a` (Phúc)
- Rubric: `frozen_v1.1` (`docs/REVIEW-RUBRIC-V1.1.md`)
- Status: **draft; not locked and not submitted**
- Source read: blinded `reviewer/cases.json` only
- Tracker answer key read before draft: no
- Reviewer-B labels read before draft: no
- AI assistance: yes; deterministic conservative rule implemented in
  `scripts/generate_phuc_ai_assisted_reviewer_a.py`
- Important provenance limitation: the assistant had previously inspected the
  existence/metadata of a reviewer-B ZIP in this conversation. Therefore this
  draft must not be presented as unassisted human agreement or as a completely
  independent AI assessment.
- Human adoption required: Phúc must inspect every row, change any judgment he
  disagrees with, record actual submission time, and only then compute a final
  SHA-256.

The rule treats absent observed successors as `unresolved`, never as social
dissolution. It uses only membership overlap and predecessor topology exposed
in the blinded case payload.
""", encoding="utf-8")
    metadata = {
        "status": "unsubmitted_ai_assisted_draft",
        "reviewer": "reviewer_a",
        "cases": len(rows),
        "rubric": "frozen_v1.1",
        "source_cases_sha256": sha256(cases_path),
        "draft_sha256": sha256(csv_path),
        "ai_assistance": True,
        "human_judgments_claimed": 0,
        "eligible_for_unassisted_human_agreement": False,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
    }
    metadata_path = output / "metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    files = (csv_path, provenance, metadata_path)
    (output / "SHA256SUMS.txt").write_text(
        "".join(f"{sha256(path)}  {path.name}\n" for path in files), encoding="utf-8"
    )
    return metadata


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    print(json.dumps(generate(args.cases, args.output), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

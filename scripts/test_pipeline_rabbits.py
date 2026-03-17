"""
Quick pipeline sanity check using rabbit test images.

Expected intent:
- `rabbit_1.jpg` contains ~1 rabbit
- `rabbits_3.jpg` contains ~3 rabbits

This script does not enforce exact counts (zero-shot similarity is approximate),
but it prints outputs and flags obvious regressions.

Run:
  venv\Scripts\python.exe scripts\test_pipeline_rabbits.py
"""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.app.services.safety import is_military_content
from backend.app.services.pipeline import count_objects


def run_case(image_path: Path, label: str) -> dict:
    restricted = is_military_content(str(image_path))
    count, confidence = count_objects(
        image_path=str(image_path),
        object_name="rabbit",
        mode="zero-shot",
    )
    return {
        "label": label,
        "restricted": restricted,
        "count": count,
        "confidence": confidence,
    }


def main() -> int:
    data_dir = ROOT / "scripts" / "test_data" / "pipeline"
    one_rabbit = data_dir / "rabbit_1.jpg"
    three_rabbits = data_dir / "rabbits_3.jpg"

    missing = [p for p in [one_rabbit, three_rabbits] if not p.exists()]
    if missing:
        print("Missing test image(s):")
        for path in missing:
            print(f"  - {path}")
        return 1

    result_one = run_case(one_rabbit, "rabbit_1")
    result_three = run_case(three_rabbits, "rabbits_3")

    print("\nPipeline rabbit sanity check")
    print("-" * 40)
    for result in [result_one, result_three]:
        print(
            f"{result['label']}: restricted={result['restricted']}, "
            f"count={result['count']}, confidence={result['confidence']}"
        )

    ok = True
    if result_one["restricted"] or result_three["restricted"]:
        print("\nFAIL: Rabbit test images should not be blocked by safety filter.")
        ok = False

    if result_three["count"] < result_one["count"]:
        print("\nWARN: 3-rabbit image count is lower than 1-rabbit image count.")
        print("      This can happen with zero-shot thresholds; consider threshold tuning.")

    if ok:
        print("\nPASS: Pipeline executed successfully on both rabbit test images.")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())

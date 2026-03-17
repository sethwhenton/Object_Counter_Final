"""
build_safety_image_embeddings.py
-------------------------------
Builds similarity-based safety embeddings from curated military images.

Input folders:
  models/safety/tanks/
  models/safety/weapons/

Outputs:
  models/safety/military_image_embeddings.npy
  models/safety/military_image_labels.txt
  models/safety/military_image_sources.txt
"""

import os
import sys
from pathlib import Path
import numpy as np


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.app.services.embeddings import extract_image_embedding


SAFETY_DIR = ROOT / "models" / "safety"
CATEGORIES = {
    "tanks": SAFETY_DIR / "tanks",
    "weapons": SAFETY_DIR / "weapons",
}

OUT_EMB = SAFETY_DIR / "military_image_embeddings.npy"
OUT_LABELS = SAFETY_DIR / "military_image_labels.txt"
OUT_SOURCES = SAFETY_DIR / "military_image_sources.txt"

VALID_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".avif"}


def iter_images(folder: Path):
    if not folder.exists():
        return []
    items = []
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.suffix.lower() in VALID_EXTS:
            items.append(path)
    return items


def main():
    SAFETY_DIR.mkdir(parents=True, exist_ok=True)

    embeddings = []
    labels = []
    sources = []

    total_candidates = 0
    for label, folder in CATEGORIES.items():
        files = iter_images(folder)
        total_candidates += len(files)
        print(f"[{label}] {len(files)} image(s) found")
        for image_path in files:
            emb = extract_image_embedding(str(image_path))
            if emb is None:
                print(f"  ✗ skipped: {image_path.name}")
                continue
            embeddings.append(emb)
            labels.append(label)
            sources.append(str(image_path.relative_to(ROOT)).replace('\\\\', '/'))
            print(f"  ✓ embedded: {image_path.name}")

    if not embeddings:
        print("No safety images could be embedded. Nothing saved.")
        sys.exit(1)

    emb_array = np.stack(embeddings)
    np.save(OUT_EMB, emb_array)
    OUT_LABELS.write_text("\n".join(labels), encoding="utf-8")
    OUT_SOURCES.write_text("\n".join(sources), encoding="utf-8")

    print("\nDone")
    print(f"Candidates: {total_candidates}")
    print(f"Embedded:   {len(embeddings)}")
    print(f"Saved:      {OUT_EMB}")


if __name__ == "__main__":
    main()

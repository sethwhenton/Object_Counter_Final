"""
pipeline.py
-----------
Main object counting pipeline.

Flow:
  1. Load image
  2. Segment into regions using SAM (Segment Anything Model)
  3. For each region: extract ResNet-50 embedding
  4. Zero-shot: compare region embeddings vs BERT text embedding
     Few-shot:  compare region embeddings vs stored prototype embedding
  5. Count regions above similarity threshold
  6. Return (count, confidence)

Falls back gracefully if SAM is not available (uses whole-image grid patches).
"""

import os
import numpy as np
from PIL import Image
from typing import Optional, Tuple, Any

from .embeddings import (
    extract_image_embedding,
    extract_text_embedding,
    cosine_similarity,
)

# Similarity threshold for a region to count as a match
MATCH_THRESHOLD = 0.35

# SAM model path
_MODELS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "models")
)
_SAM_CHECKPOINT = os.path.join(_MODELS_DIR, "sam", "sam_vit_b_01ec64.pth")

# ─── Lazy SAM singleton ───────────────────────────────────────────────────────
_sam_predictor = None


def _get_sam_predictor():
    global _sam_predictor
    if _sam_predictor is not None:
        return _sam_predictor

    if not os.path.exists(_SAM_CHECKPOINT):
        print("[pipeline] SAM checkpoint not found — using grid-patch fallback")
        return None

    try:
        from segment_anything import sam_model_registry, SamAutomaticMaskGenerator
        sam = sam_model_registry["vit_b"](checkpoint=_SAM_CHECKPOINT)
        _sam_predictor = SamAutomaticMaskGenerator(
            sam,
            points_per_side=16,          # 16×16 grid = 256 candidate points
            pred_iou_thresh=0.88,         # quality filter
            stability_score_thresh=0.95,
            min_mask_region_area=500,     # ignore tiny noise regions
        )
        print("[pipeline] SAM loaded successfully")
        return _sam_predictor
    except Exception as e:
        print(f"[pipeline] SAM load failed: {e} — using grid-patch fallback")
        return None


# ─── Region extraction ────────────────────────────────────────────────────────

def _segment_with_sam(image_path: str) -> list[dict[str, Any]]:
    """Returns region candidates as dicts: {crop, bbox}."""
    mask_gen = _get_sam_predictor()
    if mask_gen is None:
        return []

    try:
        img_rgb = np.array(Image.open(image_path).convert("RGB"))
    except Exception:
        return []

    masks = mask_gen.generate(img_rgb)

    regions: list[dict[str, Any]] = []
    for m in masks:
        seg = m["segmentation"]            # bool mask (H, W)
        bbox = m["bbox"]                   # [x, y, w, h]
        x, y, w, h = [int(v) for v in bbox]
        if w < 16 or h < 16:              # skip tiny regions
            continue
        crop = img_rgb[y:y+h, x:x+w]
        regions.append({"crop": crop, "bbox": [x, y, w, h]})

    return regions


def _grid_patch_fallback(image_path: str, n_patches: int = 16) -> list[dict[str, Any]]:
    """
    Fallback when SAM is unavailable.
    Divides image into an n×n grid and returns non-overlapping patches.
    """
    img = np.array(Image.open(image_path).convert("RGB"))
    H, W = img.shape[:2]
    side = int(np.sqrt(n_patches))
    ph, pw = H // side, W // side

    patches: list[dict[str, Any]] = []
    for r in range(side):
        for c in range(side):
            y0 = r * ph
            x0 = c * pw
            p = img[y0:(y0+ph), x0:(x0+pw)]
            patches.append({"crop": p, "bbox": [x0, y0, pw, ph]})
    return patches


def _regions_to_embeddings(regions: list[dict[str, Any]]) -> list[tuple[dict[str, Any], np.ndarray]]:
    """Extract ResNet embedding for each region candidate."""
    import tempfile
    embeddings: list[tuple[dict[str, Any], np.ndarray]] = []
    for region in regions:
        try:
            pil = Image.fromarray(region["crop"].astype(np.uint8))
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
                pil.save(f.name)
                emb = extract_image_embedding(f.name)
            os.unlink(f.name)
            if emb is not None:
                embeddings.append((region, emb))
        except Exception:
            pass
    return embeddings


def _score_regions(
    region_embs: list[tuple[dict[str, Any], np.ndarray]],
    object_name: str,
    mode: str,
    embedding_path: Optional[str],
) -> list[tuple[dict[str, Any], float]]:
    if mode == "zero-shot":
        query_emb = extract_text_embedding(object_name)
        if query_emb is None:
            return []

        def project(emb: np.ndarray) -> np.ndarray:
            proj = emb[:768] if emb.shape[0] >= 768 else np.pad(emb, (0, 768 - emb.shape[0]))
            n = np.linalg.norm(proj)
            return proj / n if n > 0 else proj

        return [(region, cosine_similarity(project(emb), query_emb)) for region, emb in region_embs]

    if embedding_path is None or not os.path.exists(embedding_path):
        return []

    proto_emb = np.load(embedding_path)
    norm = np.linalg.norm(proto_emb)
    if norm > 0:
        proto_emb = proto_emb / norm
    return [(region, cosine_similarity(emb, proto_emb)) for region, emb in region_embs]


def _build_segment_previews(
    scored_regions: list[tuple[dict[str, Any], float]],
    threshold: float,
    max_segments: int,
) -> list[dict[str, Any]]:
    positives = [(region, score) for region, score in scored_regions if score >= threshold]
    ranked = sorted(positives or scored_regions, key=lambda item: item[1], reverse=True)

    previews: list[dict[str, Any]] = []
    for idx, (region, score) in enumerate(ranked[:max_segments], start=1):
        previews.append(
            {
                "index": idx,
                "score": round(float(score), 4),
                "bbox": region.get("bbox", [0, 0, 0, 0]),
                "crop": region.get("crop"),
            }
        )
    return previews


# ─── Main pipeline ────────────────────────────────────────────────────────────

def count_objects(
    image_path: str,
    object_name: str,
    mode: str,
    embedding_path: Optional[str] = None,
    threshold: float = MATCH_THRESHOLD,
) -> Tuple[int, float]:
    """
    Returns (predicted_count, confidence_pct).
    confidence_pct is a float 0–100.
    """
    count, confidence, _ = count_objects_with_segments(
        image_path=image_path,
        object_name=object_name,
        mode=mode,
        embedding_path=embedding_path,
        threshold=threshold,
        max_segments=0,
    )
    return count, confidence


def count_objects_with_segments(
    image_path: str,
    object_name: str,
    mode: str,
    embedding_path: Optional[str] = None,
    threshold: float = MATCH_THRESHOLD,
    max_segments: int = 8,
) -> Tuple[int, float, list[dict[str, Any]]]:
    """Returns (predicted_count, confidence_pct, segment_previews)."""
    regions = _segment_with_sam(image_path)
    if not regions:
        regions = _grid_patch_fallback(image_path)

    if not regions:
        return 0, 0.0, []

    region_embs = _regions_to_embeddings(regions)
    if not region_embs:
        return 0, 0.0, []

    scored_regions = _score_regions(region_embs, object_name, mode, embedding_path)
    if not scored_regions:
        return 0, 0.0, []

    sims = [score for _, score in scored_regions]
    matches = [s for s in sims if s >= threshold]
    count = len(matches)

    if matches:
        confidence = float(np.mean(matches)) * 100.0
    else:
        confidence = 0.0

    if max_segments <= 0:
        return count, round(confidence, 1), []

    previews = _build_segment_previews(scored_regions, threshold, max_segments)
    return count, round(confidence, 1), previews

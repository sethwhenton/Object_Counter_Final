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
from typing import Optional, Tuple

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

def _segment_with_sam(image_path: str) -> list[np.ndarray]:
    """Returns a list of cropped region arrays (H, W, 3) from SAM masks."""
    mask_gen = _get_sam_predictor()
    if mask_gen is None:
        return []

    try:
        img_rgb = np.array(Image.open(image_path).convert("RGB"))
    except Exception:
        return []

    masks = mask_gen.generate(img_rgb)

    regions = []
    for m in masks:
        seg = m["segmentation"]            # bool mask (H, W)
        bbox = m["bbox"]                   # [x, y, w, h]
        x, y, w, h = [int(v) for v in bbox]
        if w < 16 or h < 16:              # skip tiny regions
            continue
        crop = img_rgb[y:y+h, x:x+w]
        regions.append(crop)

    return regions


def _grid_patch_fallback(image_path: str, n_patches: int = 16) -> list[np.ndarray]:
    """
    Fallback when SAM is unavailable.
    Divides image into an n×n grid and returns non-overlapping patches.
    """
    img = np.array(Image.open(image_path).convert("RGB"))
    H, W = img.shape[:2]
    side = int(np.sqrt(n_patches))
    ph, pw = H // side, W // side

    patches = []
    for r in range(side):
        for c in range(side):
            p = img[r*ph:(r+1)*ph, c*pw:(c+1)*pw]
            patches.append(p)
    return patches


def _regions_to_embeddings(regions: list[np.ndarray]) -> list[np.ndarray]:
    """Save each region as a temp file and extract its ResNet embedding."""
    import tempfile
    embeddings = []
    for region in regions:
        try:
            pil = Image.fromarray(region.astype(np.uint8))
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
                pil.save(f.name)
                emb = extract_image_embedding(f.name)
            os.unlink(f.name)
            if emb is not None:
                embeddings.append(emb)
        except Exception:
            pass
    return embeddings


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
    # --- 1. Get image regions ---
    regions = _segment_with_sam(image_path)
    if not regions:
        regions = _grid_patch_fallback(image_path)

    if not regions:
        return 0, 0.0

    # --- 2. Embed all regions ---
    region_embs = _regions_to_embeddings(regions)
    if not region_embs:
        return 0, 0.0

    # --- 3. Get query embedding ---
    if mode == "zero-shot":
        query_emb = extract_text_embedding(object_name)
        if query_emb is None:
            return 0, 0.0

        # Cross-modal: project image embeddings (2048) to text space (768)
        def project(emb: np.ndarray) -> np.ndarray:
            proj = emb[:768] if emb.shape[0] >= 768 else np.pad(emb, (0, 768 - emb.shape[0]))
            n = np.linalg.norm(proj)
            return proj / n if n > 0 else proj

        sims = [cosine_similarity(project(r), query_emb) for r in region_embs]

    else:  # few-shot
        if embedding_path is None or not os.path.exists(embedding_path):
            return 0, 0.0
        proto_emb = np.load(embedding_path)
        norm = np.linalg.norm(proto_emb)
        if norm > 0:
            proto_emb = proto_emb / norm
        sims = [cosine_similarity(r, proto_emb) for r in region_embs]

    # --- 4. Count matches above threshold ---
    matches = [s for s in sims if s >= threshold]
    count = len(matches)

    # --- 5. Confidence = mean similarity of matching regions (0–100) ---
    if matches:
        confidence = float(np.mean(matches)) * 100.0
    else:
        confidence = 0.0

    return count, round(confidence, 1)

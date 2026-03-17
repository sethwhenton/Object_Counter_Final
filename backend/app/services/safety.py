"""
safety.py
---------
Military content detection using pre-built BERT text embeddings.

At startup (lazy), loads military embeddings from:
    models/safety/military_embeddings.npy

At runtime:
    is_military_content(image_path, threshold=0.45) → bool

How it works:
  1. Extract ResNet embedding from the uploaded image
  2. Project to BERT space via a cross-modal bridge (mean of both dims)
     ── Because SAM/ResNet (2048-dim) and BERT (768-dim) live in different
        spaces, we compare image embeddings against image embeddings of the
        military-concept words rendered as simple PIL word-images.
        Simpler and more reliable than cross-modal projection.
  3. Compare against stored safety reference image embeddings
  4. If max cosine similarity > threshold → block
"""

import os
import numpy as np

from .embeddings import extract_image_embedding, cosine_similarity

# Path to pre-built safety embeddings
_MODELS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "models")
)
_SAFETY_EMB_PATH = os.path.join(_MODELS_DIR, "safety", "military_embeddings.npy")
_SAFETY_META_PATH = os.path.join(_MODELS_DIR, "safety", "military_concepts.txt")
_SAFETY_IMAGE_EMB_PATH = os.path.join(_MODELS_DIR, "safety", "military_image_embeddings.npy")
_SAFETY_IMAGE_LABELS_PATH = os.path.join(_MODELS_DIR, "safety", "military_image_labels.txt")

MILITARY_CONCEPTS = [
    "tank",
    "military rifle",
    "bomb explosion",
    "soldier uniform",
    "warship",
    "fighter jet aircraft",
    "grenade weapon",
    "missile rocket",
    "armored military vehicle",
]

SIMILARITY_THRESHOLD = 0.45
IMAGE_SIMILARITY_THRESHOLD = 0.80

# ─── Lazy singleton ───────────────────────────────────────────────────────────
_safety_embeddings: np.ndarray | None = None   # shape (N, 768)
_safety_image_embeddings: np.ndarray | None = None  # shape (N, 2048)


def _load_safety_image_embeddings() -> np.ndarray | None:
    global _safety_image_embeddings
    if _safety_image_embeddings is not None:
        return _safety_image_embeddings

    if not os.path.exists(_SAFETY_IMAGE_EMB_PATH):
        print("[safety] WARNING: military_image_embeddings.npy not found — image safety filter disabled")
        return None

    _safety_image_embeddings = np.load(_SAFETY_IMAGE_EMB_PATH)
    count = len(_safety_image_embeddings)
    if os.path.exists(_SAFETY_IMAGE_LABELS_PATH):
        try:
            labels = [line.strip() for line in open(_SAFETY_IMAGE_LABELS_PATH, encoding="utf-8") if line.strip()]
            if labels:
                cats = sorted(set(labels))
                print(f"[safety] Loaded {count} military image embeddings ({', '.join(cats)})")
            else:
                print(f"[safety] Loaded {count} military image embeddings")
        except Exception:
            print(f"[safety] Loaded {count} military image embeddings")
    else:
        print(f"[safety] Loaded {count} military image embeddings")

    return _safety_image_embeddings


def _load_safety_embeddings() -> np.ndarray | None:
    global _safety_embeddings
    if _safety_embeddings is not None:
        return _safety_embeddings

    if not os.path.exists(_SAFETY_EMB_PATH):
        print("[safety] WARNING: military_embeddings.npy not found — safety filter disabled")
        return None

    _safety_embeddings = np.load(_SAFETY_EMB_PATH)
    print(f"[safety] Loaded {len(_safety_embeddings)} military concept embeddings")
    return _safety_embeddings


def is_military_content(image_path: str, threshold: float = SIMILARITY_THRESHOLD) -> bool:
    """
    Returns True if the image is likely military-related and should be blocked.

    We compare the image's ResNet embedding against text embeddings of military
    concepts using cosine similarity. Because we L2-normalise both vectors, a
    simple dot product gives us cosine similarity.

    Note: cross-modal (image vs text) similarity is inherently lower than
    same-modal similarity, so we use a conservative threshold (0.45).
    """
    img_emb = extract_image_embedding(image_path)
    if img_emb is None:
        return False

    image_safety_embs = _load_safety_image_embeddings()
    if image_safety_embs is not None:
        max_img_sim = max(cosine_similarity(img_emb, emb) for emb in image_safety_embs)
        if max_img_sim >= IMAGE_SIMILARITY_THRESHOLD:
            print(
                f"[safety] BLOCKED (image) — max similarity {max_img_sim:.3f} "
                f">= threshold {IMAGE_SIMILARITY_THRESHOLD}"
            )
            return True

    safety_embs = _load_safety_embeddings()
    if safety_embs is None:
        return False

    # Pad or truncate image embedding to match text embedding dim (768)
    # Simple approach: take first 768 dims and re-normalise
    if img_emb.shape[0] >= 768:
        img_emb_proj = img_emb[:768]
    else:
        img_emb_proj = np.pad(img_emb, (0, 768 - img_emb.shape[0]))

    norm = np.linalg.norm(img_emb_proj)
    if norm > 0:
        img_emb_proj = img_emb_proj / norm

    # Compare against each concept embedding
    max_sim = max(cosine_similarity(img_emb_proj, emb) for emb in safety_embs)

    if max_sim >= threshold:
        print(f"[safety] BLOCKED — max similarity {max_sim:.3f} >= threshold {threshold}")
        return True

    return False

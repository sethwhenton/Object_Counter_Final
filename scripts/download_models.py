"""
download_models.py
------------------
Downloads all required AI model weights into the models/ directory.

Usage:
    python scripts/download_models.py

What it downloads:
  1. SAM ViT-B checkpoint (~375MB) from Meta
  2. ResNet-50 weights (via torchvision — auto-cached)
  3. BERT base (uncased) (via HuggingFace — auto-cached to models/bert/)
  4. Builds military safety embeddings from BERT text embeddings
"""

import os
import sys
import urllib.request

# ─── Resolve project root ─────────────────────────────────────────────────────
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
MODELS_DIR = os.path.join(ROOT, "models")

SAM_DIR = os.path.join(MODELS_DIR, "sam")
BERT_DIR = os.path.join(MODELS_DIR, "bert")
SAFETY_DIR = os.path.join(MODELS_DIR, "safety")
USER_MODELS_DIR = os.path.join(MODELS_DIR, "user_models")

# SAM ViT-B checkpoint URL (Meta official)
SAM_URL = "https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth"
SAM_CHECKPOINT = os.path.join(SAM_DIR, "sam_vit_b_01ec64.pth")
SAM_EXPECTED_SIZE = 375_042_383  # bytes (~375 MB)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def mkdir(path):
    os.makedirs(path, exist_ok=True)
    print(f"  {path}")


def download_file(url: str, dest: str, expected_size: int = 0):
    """Download with progress bar."""
    print(f"\n⬇Downloading {os.path.basename(dest)} …")
    print(f"   URL: {url}")

    downloaded = [0]

    def reporthook(count, block_size, total_size):
        downloaded[0] += block_size
        if total_size > 0:
            pct = min(100, downloaded[0] * 100 // total_size)
            bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
            sys.stdout.write(f"\r   [{bar}] {pct}%  ")
            sys.stdout.flush()

    urllib.request.urlretrieve(url, dest, reporthook=reporthook)
    print(f"\n   Saved to {dest}")

    if expected_size and os.path.getsize(dest) < expected_size * 0.95:
        print(f"   WARNING: file size looks smaller than expected ({os.path.getsize(dest):,} bytes)")


# ─── 1. SAM ───────────────────────────────────────────────────────────────────

def download_sam():
    print("\n─── [1/4] SAM ViT-B ───────────────────────────────────────────")
    mkdir(SAM_DIR)
    if os.path.exists(SAM_CHECKPOINT):
        size = os.path.getsize(SAM_CHECKPOINT)
        if size > SAM_EXPECTED_SIZE * 0.95:
            print(f"  Already downloaded ({size:,} bytes) — skipping")
            return
        else:
            print(f"  Incomplete file ({size:,} bytes) — re-downloading")

    download_file(SAM_URL, SAM_CHECKPOINT, SAM_EXPECTED_SIZE)


# ─── 2. ResNet-50 ─────────────────────────────────────────────────────────────

def download_resnet():
    print("\n─── [2/4] ResNet-50 ────────────────────────────────────────────")
    print("  Downloading via torchvision (cached automatically) …")
    try:
        from torchvision import models
        _ = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)
        print("  ResNet-50 ready")
    except Exception as e:
        print(f"  ResNet-50 download failed: {e}")
        raise


# ─── 3. BERT ──────────────────────────────────────────────────────────────────

def download_bert():
    print("\n─── [3/4] BERT base (uncased) ──────────────────────────────────")
    mkdir(BERT_DIR)
    try:
        from transformers import BertTokenizer, BertModel
        print("  Downloading BERT tokenizer …")
        tokenizer = BertTokenizer.from_pretrained("bert-base-uncased", cache_dir=BERT_DIR)
        print("  Downloading BERT model …")
        model = BertModel.from_pretrained("bert-base-uncased", cache_dir=BERT_DIR)
        print("  BERT ready")
    except Exception as e:
        print(f"  BERT download failed: {e}")
        raise


# ─── 4. Safety embeddings ──────────────────────────────────────────────────────

MILITARY_CONCEPTS = [
    "tank",
    "military rifle",
    "bomb explosion",
    "soldier in uniform",
    "warship battleship",
    "fighter jet aircraft",
    "hand grenade weapon",
    "missile rocket",
    "armored military vehicle",
]


def build_safety_embeddings():
    print("\n─── [4/4] Safety embeddings ────────────────────────────────────")
    mkdir(SAFETY_DIR)
    emb_path = os.path.join(SAFETY_DIR, "military_embeddings.npy")
    meta_path = os.path.join(SAFETY_DIR, "military_concepts.txt")

    if os.path.exists(emb_path):
        import numpy as np
        existing = np.load(emb_path)
        if len(existing) == len(MILITARY_CONCEPTS):
            print(f"  Already built ({len(existing)} concepts) — skipping")
            return

    print(f"  Building embeddings for {len(MILITARY_CONCEPTS)} military concepts …")
    try:
        from transformers import BertTokenizer, BertModel
        import torch
        import numpy as np

        tokenizer = BertTokenizer.from_pretrained("bert-base-uncased", cache_dir=BERT_DIR)
        model = BertModel.from_pretrained("bert-base-uncased", cache_dir=BERT_DIR)
        model.eval()

        embeddings = []
        for concept in MILITARY_CONCEPTS:
            inputs = tokenizer(concept, return_tensors="pt",
                               truncation=True, max_length=32, padding=True)
            with torch.no_grad():
                outputs = model(**inputs)
            cls_vec = outputs.last_hidden_state[:, 0, :].squeeze().numpy()
            norm = float(np.linalg.norm(cls_vec))
            embeddings.append(cls_vec / norm if norm > 0 else cls_vec)

            print(f"    ✓ {concept}")

        emb_array = np.stack(embeddings)
        np.save(emb_path, emb_array)

        with open(meta_path, "w") as f:
            f.write("\n".join(MILITARY_CONCEPTS))

        print(f"  Saved {len(embeddings)} embeddings to {emb_path}")
    except Exception as e:
        print(f"  Safety embedding build failed: {e}")
        raise


# ─── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("  Smart Object Counter — Model Download Script")
    print("=" * 60)

    for path in [SAM_DIR, BERT_DIR, SAFETY_DIR, USER_MODELS_DIR]:
        mkdir(path)

    try:
        download_sam()
        download_resnet()
        download_bert()
        build_safety_embeddings()
    except Exception as e:
        print(f"\nSetup failed: {e}")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("  All models downloaded successfully!")
    print("  Run: python scripts/verify_models.py to confirm")
    print("=" * 60)

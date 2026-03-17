"""
verify_models.py
----------------
Checks that all required model files are present and loadable.

Usage:
    python scripts/verify_models.py

Exit code 0 = all OK, exit code 1 = something is missing or broken.
"""

import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
MODELS_DIR = os.path.join(ROOT, "models")

SAM_CHECKPOINT = os.path.join(MODELS_DIR, "sam", "sam_vit_b_01ec64.pth")
BERT_DIR = os.path.join(MODELS_DIR, "bert")
SAFETY_EMB = os.path.join(MODELS_DIR, "safety", "military_embeddings.npy")
SAFETY_META = os.path.join(MODELS_DIR, "safety", "military_concepts.txt")

all_ok = True


def check(label: str, fn):
    global all_ok
    try:
        fn()
        print(f"  {label}")
    except Exception as e:
        print(f"  {label}\n     Error: {e}")
        all_ok = False


print("=" * 60)
print("  Smart Object Counter — Model Verification")
print("=" * 60)

# ─── 1. SAM ───────────────────────────────────────────────────────────────────

def verify_sam():
    assert os.path.exists(SAM_CHECKPOINT), f"Not found: {SAM_CHECKPOINT}"
    size = os.path.getsize(SAM_CHECKPOINT)
    assert size > 300_000_000, f"File too small ({size:,} bytes), likely corrupt"
    from segment_anything import sam_model_registry
    sam = sam_model_registry["vit_b"](checkpoint=SAM_CHECKPOINT)
    assert sam is not None

check("SAM ViT-B checkpoint found and loadable", verify_sam)


# ─── 2. ResNet-50 ─────────────────────────────────────────────────────────────

def verify_resnet():
    from torchvision import models
    import torch
    m = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)
    assert m is not None
    m.eval()
    dummy = torch.zeros(1, 3, 224, 224)
    with torch.no_grad():
        out = m(dummy)
    assert out.shape[-1] == 1000

check("ResNet-50 loaded and forward pass OK", verify_resnet)


# ─── 3. BERT ──────────────────────────────────────────────────────────────────

def verify_bert():
    from transformers import BertTokenizer, BertModel
    tokenizer = BertTokenizer.from_pretrained("bert-base-uncased", cache_dir=BERT_DIR)
    model = BertModel.from_pretrained("bert-base-uncased", cache_dir=BERT_DIR)
    model.eval()
    inputs = tokenizer("test", return_tensors="pt")
    import torch
    with torch.no_grad():
        out = model(**inputs)
    assert out.last_hidden_state.shape[-1] == 768

check("BERT tokenizer + model loaded and forward pass OK", verify_bert)


# ─── 4. Safety embeddings ──────────────────────────────────────────────────────

def verify_safety():
    assert os.path.exists(SAFETY_EMB), f"Not found: {SAFETY_EMB}"
    import numpy as np
    embs = np.load(SAFETY_EMB)
    assert embs.ndim == 2, "Expected 2D array of embeddings"
    assert embs.shape[1] == 768, f"Expected 768-dim embeddings, got {embs.shape[1]}"
    assert embs.shape[0] >= 1, "No embeddings found"
    with open(SAFETY_META) as f:
        concepts = f.read().strip().splitlines()
    assert len(concepts) == embs.shape[0], "Embedding count doesn't match concepts"
    print(f"     ({embs.shape[0]} concepts: {', '.join(concepts[:3])} …)")

check(f"Safety embeddings found and valid", verify_safety)


# ─── Summary ──────────────────────────────────────────────────────────────────

print("=" * 60)
if all_ok:
    print("  All models ready! You can start the backend.")
else:
    print("  Some checks failed. Run: python scripts/download_models.py")
print("=" * 60)

sys.exit(0 if all_ok else 1)

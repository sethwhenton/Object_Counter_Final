"""
embeddings.py
-------------
Feature extraction utilities using ResNet-50 and BERT.

- extract_image_embedding(image_path) → np.ndarray (2048-dim)
- extract_text_embedding(text) → np.ndarray (768-dim)
- cosine_similarity(a, b) → float
"""

import numpy as np
from PIL import Image
import torch
import torch.nn as nn
from torchvision import models, transforms

# ─── Lazy singletons ─────────────────────────────────────────────────────────
_resnet = None
_bert_tokenizer = None
_bert_model = None


def _get_resnet():
    global _resnet
    if _resnet is None:
        base = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)
        # Strip the final classification head → output 2048-dim vectors
        _resnet = nn.Sequential(*list(base.children())[:-1])
        _resnet.eval()
    return _resnet


def _get_bert():
    global _bert_tokenizer, _bert_model
    if _bert_model is None:
        from transformers import BertTokenizer, BertModel
        _bert_tokenizer = BertTokenizer.from_pretrained("bert-base-uncased")
        _bert_model = BertModel.from_pretrained("bert-base-uncased")
        _bert_model.eval()
    return _bert_tokenizer, _bert_model


# ─── Image preprocessing ─────────────────────────────────────────────────────
_preprocess = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406],
                         std=[0.229, 0.224, 0.225]),
])


def extract_image_embedding(image_path: str) -> np.ndarray | None:
    """
    Run image through ResNet-50 (no classification head).
    Returns a 2048-dim L2-normalised numpy vector.
    """
    try:
        img = Image.open(image_path).convert("RGB")
        tensor = _preprocess(img).unsqueeze(0)   # (1, 3, 224, 224)

        resnet = _get_resnet()
        with torch.no_grad():
            features = resnet(tensor)             # (1, 2048, 1, 1)
        vec = features.squeeze().numpy()          # (2048,)
        norm = np.linalg.norm(vec)
        return vec / norm if norm > 0 else vec
    except Exception as e:
        print(f"[embeddings] Image embedding failed for {image_path}: {e}")
        return None


def extract_text_embedding(text: str) -> np.ndarray | None:
    """
    Run text through BERT and pool the [CLS] token.
    Returns a 768-dim L2-normalised numpy vector.
    """
    try:
        tokenizer, model = _get_bert()
        inputs = tokenizer(text, return_tensors="pt",
                           truncation=True, max_length=32, padding=True)
        with torch.no_grad():
            outputs = model(**inputs)
        cls_vec = outputs.last_hidden_state[:, 0, :].squeeze().numpy()  # (768,)
        norm = np.linalg.norm(cls_vec)
        return cls_vec / norm if norm > 0 else cls_vec
    except Exception as e:
        print(f"[embeddings] Text embedding failed for '{text}': {e}")
        return None


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Dot product of two L2-normalised vectors = cosine similarity."""
    if a is None or b is None:
        return 0.0
    return float(np.dot(a, b))

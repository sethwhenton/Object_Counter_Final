# AI Pipeline Configuration

The AI pipeline in the Object Counting application is fully configurable via a YAML file and environment variables. This allows for easy swapping of models (e.g., SAM variants, classifiers) and adjustment of parameters without changing the code.

## Configuration File

The default configuration is located at `backend/models/pipeline_config.yaml`.

```yaml
pipeline:
  device_preference: "cuda"  # "cuda" or "cpu"
  
  segmentation:
    type: "sam"
    variant: "vit_b"  # vit_b, vit_l, vit_h
    checkpoint_path: "sam_vit_b_01ec64.pth"
    download_url: "https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth"
    hyperparameters:
      points_per_side: 16
      pred_iou_thresh: 0.7
      stability_score_thresh: 0.85
      min_mask_region_area: 500
      
  classification:
    type: "resnet50"
    model_id: "microsoft/resnet-50"
    
  label_mapping:
    type: "zero_shot"
    model_id: "typeform/distilbert-base-uncased-mnli"
    candidate_labels:
      - "person"
      - "car"
      - "bus"
      # ...
```

## Environment Variables

Any configuration value can be overridden using environment variables. The naming convention is `PIPELINE__<SECTION>__<KEY>` (double underscores as separators).

### Examples

**1. Swap to a larger SAM model (ViT-Huge):**

```bash
export PIPELINE__SEGMENTATION__VARIANT=vit_h
export PIPELINE__SEGMENTATION__CHECKPOINT_PATH=sam_vit_h_4b8939.pth
export PIPELINE__SEGMENTATION__DOWNLOAD_URL=https://dl.fbaipublicfiles.com/segment_anything/sam_vit_h_4b8939.pth
```

**2. Disable GPU:**

```bash
export PIPELINE__DEVICE_PREFERENCE=cpu
```

**3. Change Confidence Threshold:**

```bash
export PIPELINE__PROCESSING__CONFIDENCE_THRESHOLD=0.85
```

**4. Change Candidate Labels:**

```bash
export PIPELINE__LABEL_MAPPING__CANDIDATE_LABELS="person,vehicle,animal"
```

## Adding New Models

The modular architecture supports adding new types of segmenters, classifiers, and label mappers.

1.  **Segmenters**: Add a new class in `backend/models/segmenters/` and update `_setup_components` in `backend/models/pipeline.py`.
2.  **Classifiers**: Add a new class in `backend/models/classifiers/`.
3.  **Label Mappers**: Add a new class in `backend/models/label_mappers/`.

## Troubleshooting

-   **Pipeline fails to initialize**: Check `backend/models/pipeline_config.yaml` is valid and model paths are correct.
-   **GPU not used**: Ensure `device_preference` is "cuda" and PyTorch with CUDA support is installed. Check logs for "Rocket GPU detected".
-   **Performance**: Adjust `top_n_segments` in `processing` config to balance speed and accuracy.

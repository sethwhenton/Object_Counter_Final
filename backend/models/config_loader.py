import yaml
import os
import logging

logger = logging.getLogger(__name__)

def load_config(config_path="backend/models/pipeline_config.yaml"):
    """
    Load pipeline configuration from YAML file and environment variables.
    
    Args:
        config_path (str): Path to the YAML configuration file.
        
    Returns:
        dict: Configuration dictionary.
    """
    # Default config structure
    config = {
        "pipeline": {
            "device_preference": "cuda",
            "segmentation": {
                "type": "sam",
                "variant": "vit_b",
                "checkpoint_path": "sam_vit_b_01ec64.pth",
                "download_url": "https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth",
                "hyperparameters": {
                    "points_per_side": 16,
                    "pred_iou_thresh": 0.7,
                    "stability_score_thresh": 0.85,
                    "min_mask_region_area": 500
                }
            },
            "classification": {
                "type": "resnet50",
                "model_id": "microsoft/resnet-50"
            },
            "label_mapping": {
                "type": "zero_shot",
                "model_id": "typeform/distilbert-base-uncased-mnli",
                "candidate_labels": [
                    "person", "car", "bus", "bicycle", "motorcycle",
                    "dog", "cat", "bird", "tree", "building", 
                    "road", "sky"
                ]
            },
            "processing": {
                "top_n_segments": 10,
                "confidence_threshold": 0.7,
                "min_segments_for_quality": 5
            }
        }
    }

    # Load from YAML file if exists
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r') as f:
                yaml_config = yaml.safe_load(f)
                if yaml_config:
                    _recursive_update(config, yaml_config)
            logger.info(f"Loaded configuration from {config_path}")
        except Exception as e:
            logger.error(f"Error loading config file {config_path}: {e}")
    else:
        logger.warning(f"Config file {config_path} not found. Using defaults.")

    # Override from Environment Variables
    # Format: PIPELINE__<SECTION>__<KEY> (double underscore separator)
    # Example: PIPELINE__SEGMENTATION__VARIANT=vit_h
    
    for key, value in os.environ.items():
        if key.startswith("PIPELINE__"):
            parts = key.lower().split("__")[1:]
            _set_nested_value(config["pipeline"], parts, value)
            
    return config

def _recursive_update(d, u):
    """Recursively update dictionary d with values from u."""
    for k, v in u.items():
        if isinstance(v, dict):
            d[k] = _recursive_update(d.get(k, {}), v)
        else:
            d[k] = v
    return d

def _set_nested_value(d, path, value):
    """Set value in nested dictionary using a list of keys."""
    for key in path[:-1]:
        d = d.setdefault(key, {})
    
    # Type conversion for terminal value
    current_value = d.get(path[-1])
    if isinstance(current_value, bool):
         value = value.lower() in ('true', '1', 't')
    elif isinstance(current_value, int):
        try:
            value = int(value)
        except ValueError:
            pass
    elif isinstance(current_value, float):
        try:
            value = float(value)
        except ValueError:
            pass
    elif isinstance(current_value, list):
         # Handle list passed as comma-separated string
         if isinstance(value, str):
             value = [item.strip() for item in value.split(',')]

    d[path[-1]] = value

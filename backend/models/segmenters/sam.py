from segment_anything import SamAutomaticMaskGenerator, sam_model_registry
import torch
import os
import urllib.request
import numpy as np

class SAMSegmenter:
    def __init__(self, config, device):
        self.config = config
        self.device = device
        self.sam = None
        self.mask_generator = None
        self._setup_model()

    def _setup_model(self):
        """Setup Segment Anything Model"""
        print("Setting up SAM model...")
        
        variant = self.config.get("variant", "vit_b")
        checkpoint_path = self.config.get("checkpoint_path", f"sam_{variant}.pth")
        download_url = self.config.get("download_url")
        
        if not os.path.exists(checkpoint_path):
            if download_url:
                print(f"Downloading SAM checkpoint from {download_url}...")
                urllib.request.urlretrieve(download_url, checkpoint_path)
            else:
                 print(f"Warning: Checkpoint {checkpoint_path} not found and no download URL provided.")

        try:
            self.sam = sam_model_registry[variant](checkpoint=checkpoint_path)
            self.sam.to(self.device)
            
            hyperparameters = self.config.get("hyperparameters", {})
            
            self.mask_generator = SamAutomaticMaskGenerator(
                model=self.sam,
                points_per_side=hyperparameters.get("points_per_side", 16),
                pred_iou_thresh=hyperparameters.get("pred_iou_thresh", 0.7),
                stability_score_thresh=hyperparameters.get("stability_score_thresh", 0.85),
                min_mask_region_area=hyperparameters.get("min_mask_region_area", 500),
            )
            print(f"SAM model ({variant}) ready!")
        except Exception as e:
            print(f"Error initializing SAM model: {e}")
            raise e

    def generate_masks(self, image):
        """
        Generate masks for the given image.
        
        Args:
            image (PIL.Image or np.ndarray): Input image.
            
        Returns:
            list: List of mask dictionaries.
        """
        return self.mask_generator.generate(np.array(image))

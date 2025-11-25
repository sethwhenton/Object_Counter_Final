import unittest
from unittest.mock import MagicMock, patch
import os
import sys

# Add backend directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models.config_loader import load_config
from models.pipeline import ObjectCountingPipeline

class TestConfigLoader(unittest.TestCase):
    def test_load_default_config(self):
        config = load_config("backend/models/pipeline_config.yaml")
        self.assertIn("pipeline", config)
        self.assertEqual(config["pipeline"]["segmentation"]["type"], "sam")
        self.assertEqual(config["pipeline"]["segmentation"]["variant"], "vit_b")

    def test_env_override(self):
        os.environ["PIPELINE__SEGMENTATION__VARIANT"] = "vit_h"
        os.environ["PIPELINE__PROCESSING__TOP_N_SEGMENTS"] = "20"
        
        config = load_config("backend/models/pipeline_config.yaml")
        
        self.assertEqual(config["pipeline"]["segmentation"]["variant"], "vit_h")
        self.assertEqual(config["pipeline"]["processing"]["top_n_segments"], 20)
        
        # Cleanup
        del os.environ["PIPELINE__SEGMENTATION__VARIANT"]
        del os.environ["PIPELINE__PROCESSING__TOP_N_SEGMENTS"]

class TestPipelineConfig(unittest.TestCase):
    @patch("models.segmenters.sam.sam_model_registry")
    @patch("models.segmenters.sam.SamAutomaticMaskGenerator")
    @patch("models.classifiers.resnet.AutoImageProcessor")
    @patch("models.classifiers.resnet.AutoModelForImageClassification")
    @patch("models.label_mappers.zero_shot.pipeline")
    @patch("torch.cuda.is_available", return_value=False)
    def test_pipeline_initialization(self, mock_cuda, mock_hf_pipeline, mock_cls_model, mock_processor, mock_sam_gen, mock_sam_registry):
        # Mock returns
        mock_sam = MagicMock()
        mock_sam_registry.__getitem__.return_value.return_value = mock_sam
        
        config = {
            "pipeline": {
                "device_preference": "cpu",
                "segmentation": {
                    "type": "sam",
                    "variant": "vit_l",
                    "checkpoint_path": "dummy_path.pth",
                    "hyperparameters": {"points_per_side": 32}
                },
                "classification": {
                    "type": "resnet50",
                    "model_id": "dummy/resnet"
                },
                "label_mapping": {
                    "type": "zero_shot",
                    "model_id": "dummy/bert",
                    "candidate_labels": ["a", "b"]
                },
                "processing": {}
            }
        }
        
        with patch("os.path.exists", return_value=True):
            pipeline = ObjectCountingPipeline(config)
            
        # Verify SAM initialization with config
        mock_sam_registry.__getitem__.assert_called_with("vit_l")
        mock_sam_gen.assert_called()
        call_kwargs = mock_sam_gen.call_args[1]
        self.assertEqual(call_kwargs["points_per_side"], 32)
        
        # Verify Classifier initialization
        mock_processor.from_pretrained.assert_called_with("dummy/resnet")
        mock_cls_model.from_pretrained.assert_called_with("dummy/resnet")
        
        # Verify Label Mapper initialization
        mock_hf_pipeline.assert_called_with("zero-shot-classification", model="dummy/bert", device=-1)

if __name__ == '__main__':
    unittest.main()

from transformers import AutoImageProcessor, AutoModelForImageClassification
import torch
import torch.nn.functional as F

class ResNetClassifier:
    def __init__(self, config, device):
        self.config = config
        self.device = device
        self.image_processor = None
        self.class_model = None
        self._setup_model()

    def _setup_model(self):
        """Setup Classification Model"""
        print("Setting up Classification model...")
        model_id = self.config.get("model_id", "microsoft/resnet-50")
        
        try:
            self.image_processor = AutoImageProcessor.from_pretrained(model_id)
            self.class_model = AutoModelForImageClassification.from_pretrained(model_id)
            self.class_model.to(self.device)
            print(f"Classification model ({model_id}) ready on {self.device}!")
        except Exception as e:
            print(f"Error initializing classification model: {e}")
            raise e

    def classify_batch(self, segments):
        """
        Classify a batch of image segments.
        
        Args:
            segments (list): List of image segments (tensors).
            
        Returns:
            tuple: (predicted_classes, confidence_scores)
        """
        predicted_classes = []
        confidence_scores = []
        
        if not segments:
            return predicted_classes, confidence_scores

        for segment in segments:
            inputs = self.image_processor(images=segment, return_tensors="pt")
            
            # Move inputs to GPU if available
            if self.device == "cuda":
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            with torch.no_grad():
                outputs = self.class_model(**inputs)
                logits = outputs.logits
                
                # Apply softmax to get probabilities
                probabilities = F.softmax(logits, dim=-1)
                max_prob, predicted_class_idx = torch.max(probabilities, dim=-1)
                
                predicted_class = self.class_model.config.id2label[predicted_class_idx.item()]
                confidence = max_prob.item()
                
                predicted_classes.append(predicted_class)
                confidence_scores.append(confidence)
                
        # Clean up GPU memory after classification (optional, but good for memory constrained envs)
        if self.device == "cuda":
            torch.cuda.empty_cache()
            
        return predicted_classes, confidence_scores

from transformers import pipeline

class ZeroShotLabelMapper:
    def __init__(self, config, device):
        self.config = config
        self.device = device
        self.label_classifier = None
        self.candidate_labels = config.get("candidate_labels", [])
        self._setup_model()

    def _setup_model(self):
        """Setup Zero-Shot Label Mapper"""
        print("Setting up Zero-Shot Label Mapper...")
        model_id = self.config.get("model_id", "typeform/distilbert-base-uncased-mnli")
        
        # Setup with GPU device if available (pipeline uses int for device index, -1 for CPU)
        device_id = 0 if self.device == "cuda" else -1
        
        try:
            self.label_classifier = pipeline(
                "zero-shot-classification", 
                model=model_id,
                device=device_id
            )
            print(f"Zero-shot classifier ({model_id}) ready on {self.device}!")
        except Exception as e:
            print(f"Error initializing zero-shot classifier: {e}")
            raise e

    def map_labels(self, predicted_classes, classification_confidences):
        """
        Map classification predictions to candidate labels.
        
        Args:
            predicted_classes (list): List of class names from the classifier.
            classification_confidences (list): List of confidence scores.
            
        Returns:
            tuple: (mapped_labels, final_confidences)
        """
        labels = []
        final_confidences = []
        
        if not self.candidate_labels:
             # If no candidate labels, return original classes
             return predicted_classes, classification_confidences

        for predicted_class, class_confidence in zip(predicted_classes, classification_confidences):
            result = self.label_classifier(predicted_class, candidate_labels=self.candidate_labels)
            label = result['labels'][0]  # Get the most confident label
            mapping_confidence = result['scores'][0]  # Get confidence of mapping
            
            # Combine classification and mapping confidences
            combined_confidence = (class_confidence + mapping_confidence) / 2
            
            labels.append(label)
            final_confidences.append(combined_confidence)
        
        return labels, final_confidences

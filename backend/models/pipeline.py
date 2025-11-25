from PIL import Image
import numpy as np
import os
import time
import torch
import torch.nn.functional as F
import torchvision.transforms as tf
from models.config_loader import load_config
from models.segmenters.sam import SAMSegmenter
from models.classifiers.resnet import ResNetClassifier
from models.label_mappers.zero_shot import ZeroShotLabelMapper

# Import performance monitor for stage tracking
try:
    from performance_monitor import get_performance_monitor
    PERFORMANCE_MONITORING = True
except ImportError:
    PERFORMANCE_MONITORING = False
    print("⚠️  Performance monitoring not available")

class ObjectCountingPipeline:
    """
    AI Pipeline for counting objects in images using configurable components:
    1. Segmentation (Default: SAM)
    2. Classification (Default: ResNet-50)
    3. Label Mapping (Default: DistilBERT zero-shot)
    """
    
    def __init__(self, config=None):
        """Initialize all models and components"""
        print("Initializing Object Counting Pipeline...")
        
        # Load configuration if not provided
        if config is None:
            self.config = load_config()
        else:
            self.config = config
            
        self.pipeline_config = self.config.get("pipeline", {})
        self.processing_config = self.pipeline_config.get("processing", {})
        
        # Configuration
        self.TOP_N = self.processing_config.get("top_n_segments", 10)
        self.CONFIDENCE_THRESHOLD = self.processing_config.get("confidence_threshold", 0.7)
        self.MIN_SEGMENTS_FOR_QUALITY = self.processing_config.get("min_segments_for_quality", 5)
        
        # GPU setup with memory management
        self._setup_device()
        
        # Predefined object categories
        self.candidate_labels = self.pipeline_config.get("label_mapping", {}).get("candidate_labels", [])
        
        # Initialize models with error handling
        try:
            self._setup_components()
            print("✅ Pipeline initialization complete!")
        except Exception as e:
            print(f"❌ Pipeline initialization failed: {e}")
            # Fallback to CPU if GPU fails
            if self.device == "cuda":
                print("🔄 Falling back to CPU...")
                self.device = "cpu"
                self._setup_components()
                print("✅ Pipeline initialized on CPU!")
            else:
                raise e
    
    def _setup_device(self):
        """Setup device with GPU memory management"""
        preference = self.pipeline_config.get("device_preference", "cuda")
        
        if preference == "cuda" and torch.cuda.is_available():
            self.device = "cuda"
            # Clear GPU cache
            torch.cuda.empty_cache()
            # Get GPU info
            gpu_name = torch.cuda.get_device_name(0)
            gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1e9
            print(f"🚀 GPU detected: {gpu_name} ({gpu_memory:.1f}GB)")
            print(f"   Using device: {self.device}")
        else:
            self.device = "cpu"
            print(f"💻 Using device: {self.device}")

    def _setup_components(self):
        """Setup pipeline components"""
        # Segmentation
        seg_config = self.pipeline_config.get("segmentation", {})
        if seg_config.get("type") == "sam":
            self.segmenter = SAMSegmenter(seg_config, self.device)
        else:
            raise ValueError(f"Unknown segmentation type: {seg_config.get('type')}")
            
        # Classification
        class_config = self.pipeline_config.get("classification", {})
        if class_config.get("type") == "resnet50":
            self.classifier = ResNetClassifier(class_config, self.device)
        else:
             raise ValueError(f"Unknown classification type: {class_config.get('type')}")

        # Label Mapping
        label_config = self.pipeline_config.get("label_mapping", {})
        if label_config.get("type") == "zero_shot":
            self.label_mapper = ZeroShotLabelMapper(label_config, self.device)
        else:
             raise ValueError(f"Unknown label mapping type: {label_config.get('type')}")

    def segment_image(self, image):
        """
        Step 1: Segment image using Segmenter
        
        Args:
            image (PIL.Image): Input image
            
        Returns:
            tuple: (segmented_map, segments_list)
        """
        height, width = image.size[1], image.size[0]
        
        # Generate masks using Segmenter
        masks = self.segmenter.generate_masks(image)
        masks_sorted = sorted(masks, key=lambda x: x['area'], reverse=True)
        
        # Create panoptic segmentation map
        predicted_panoptic_map = np.zeros((height, width), dtype=np.int32)
        for idx, mask_data in enumerate(masks_sorted[:self.TOP_N]):
            predicted_panoptic_map[mask_data['segmentation']] = idx + 1
        
        predicted_panoptic_map = torch.from_numpy(predicted_panoptic_map)
        
        # Extract individual segments
        transform = tf.Compose([tf.PILToTensor()])
        img_tensor = transform(image)
        
        segments = []
        for label in predicted_panoptic_map.unique():
            if label == 0:  # Skip background
                continue
                
            y_start, y_end = self._get_mask_box(predicted_panoptic_map == label)
            x_start, x_end = self._get_mask_box((predicted_panoptic_map == label).T)
            
            if y_start is None or x_start is None:
                continue
            
            cropped_tensor = img_tensor[:, y_start:y_end+1, x_start:x_end+1]
            cropped_mask = predicted_panoptic_map[y_start:y_end+1, x_start:x_end+1] == label
            
            segment = cropped_tensor * cropped_mask.unsqueeze(0)
            segment[:, ~cropped_mask] = 188  # Set background to gray
            
            segments.append(segment)
        
        return predicted_panoptic_map, segments
    
    def _get_mask_box(self, tensor):
        """
        Get bounding box of non-zero elements in tensor
        
        Args:
            tensor (torch.Tensor): Input tensor
            
        Returns:
            tuple: (first_index, last_index)
        """
        non_zero_indices = torch.nonzero(tensor, as_tuple=True)[0]
        if non_zero_indices.shape[0] == 0:
            return None, None
        
        first_n = non_zero_indices[:1].item()
        last_n = non_zero_indices[-1:].item()
        
        return first_n, last_n
    
    def classify_segments(self, segments):
        """
        Step 2: Classify each segment using Classifier
        
        Args:
            segments (list): List of image segments
            
        Returns:
            tuple: (predicted_classes, confidence_scores)
        """
        return self.classifier.classify_batch(segments)
    
    def map_to_categories(self, predicted_classes, classification_confidences):
        """
        Step 3: Map predictions to predefined categories using Label Mapper
        
        Args:
            predicted_classes (list): Predicted class names
            classification_confidences (list): Confidence scores from classification
            
        Returns:
            tuple: (mapped_labels, final_confidences)
        """
        return self.label_mapper.map_labels(predicted_classes, classification_confidences)
    
    def apply_confidence_threshold(self, segments, labels, confidences, threshold=None):
        """
        Filter segments by confidence threshold
        
        Args:
            segments (list): List of image segments
            labels (list): Predicted labels
            confidences (list): Confidence scores
            threshold (float): Confidence threshold (uses default if None)
            
        Returns:
            tuple: (filtered_segments, filtered_labels, filtered_confidences)
        """
        if threshold is None:
            threshold = self.CONFIDENCE_THRESHOLD
        
        filtered_segments = []
        filtered_labels = []
        filtered_confidences = []
        
        for segment, label, confidence in zip(segments, labels, confidences):
            if confidence > threshold:
                filtered_segments.append(segment)
                filtered_labels.append(label)
                filtered_confidences.append(confidence)
        
        return filtered_segments, filtered_labels, filtered_confidences
    
    def aggregate_confidences(self, confidences):
        """
        Calculate aggregated confidence metrics
        
        Args:
            confidences (list): List of confidence scores
            
        Returns:
            dict: Aggregated confidence metrics
        """
        if not confidences:
            return {
                "average_confidence": 0.0,
                "min_confidence": 0.0,
                "max_confidence": 0.0,
                "median_confidence": 0.0,
                "confidence_std": 0.0
            }
        
        import statistics
        
        return {
            "average_confidence": sum(confidences) / len(confidences),
            "min_confidence": min(confidences),
            "max_confidence": max(confidences),
            "median_confidence": statistics.median(confidences),
            "confidence_std": statistics.stdev(confidences) if len(confidences) > 1 else 0.0
        }
    
    def generate_quality_flags(self, avg_confidence, total_segments, filtered_segments):
        """
        Generate quality assessment flags
        
        Args:
            avg_confidence (float): Average confidence score
            total_segments (int): Total number of segments processed
            filtered_segments (int): Number of segments after confidence filtering
            
        Returns:
            dict: Quality assessment flags and scores
        """
        # Calculate quality metrics
        confidence_quality = "high" if avg_confidence > 0.8 else "medium" if avg_confidence > 0.6 else "low"
        segment_quality = "sufficient" if total_segments >= self.MIN_SEGMENTS_FOR_QUALITY else "insufficient"
        filtering_ratio = filtered_segments / total_segments if total_segments > 0 else 0
        filtering_quality = "good" if filtering_ratio > 0.7 else "moderate" if filtering_ratio > 0.4 else "poor"
        
        # Overall quality score (0-1)
        quality_score = (avg_confidence * 0.4 + 
                        (1 if segment_quality == "sufficient" else 0.5) * 0.3 + 
                        filtering_ratio * 0.3)
        
        return {
            "high_confidence": avg_confidence > 0.8,
            "sufficient_segments": total_segments >= self.MIN_SEGMENTS_FOR_QUALITY,
            "good_filtering": filtering_ratio > 0.7,
            "confidence_quality": confidence_quality,
            "segment_quality": segment_quality,
            "filtering_quality": filtering_quality,
            "quality_score": quality_score,
            "filtering_ratio": filtering_ratio,
            "recommendations": self._get_quality_recommendations(confidence_quality, segment_quality, filtering_quality)
        }
    
    def _get_quality_recommendations(self, confidence_quality, segment_quality, filtering_quality):
        """
        Generate recommendations based on quality assessment
        
        Args:
            confidence_quality (str): Confidence quality level
            segment_quality (str): Segment quality level
            filtering_quality (str): Filtering quality level
            
        Returns:
            list: List of recommendations
        """
        recommendations = []
        
        if confidence_quality == "low":
            recommendations.append("Consider using higher resolution images or different lighting conditions")
        
        if segment_quality == "insufficient":
            recommendations.append("Image may have too few distinct objects for reliable counting")
        
        if filtering_quality == "poor":
            recommendations.append("Many segments were filtered out - consider adjusting confidence threshold")
        
        if not recommendations:
            recommendations.append("Quality assessment indicates good results")
        
        return recommendations
    
    def count_objects(self, image_file, target_object_type, confidence_threshold=None):
        """
        Main pipeline: Count objects of specified type in image with enhanced confidence processing
        
        Args:
            image_file: Image file from Flask request
            target_object_type (str): Type of object to count
            confidence_threshold (float): Optional confidence threshold override
            
        Returns:
            dict: Results including count, confidence metrics, and quality assessment
        """
        start_time = time.time()
        
        # Load image
        image = Image.open(image_file).convert('RGB')
        
        # Step 1: Segment image
        segmentation_map, segments = self.segment_image(image)
        total_segments = len(segments)
        
        # Step 2: Classify segments with confidence scores
        predicted_classes, classification_confidences = self.classify_segments(segments)
        
        # Step 3: Map to categories with combined confidence scores
        final_labels, final_confidences = self.map_to_categories(predicted_classes, classification_confidences)
        
        # Step 4: Apply confidence threshold filtering
        filtered_segments, filtered_labels, filtered_confidences = self.apply_confidence_threshold(
            segments, final_labels, final_confidences, confidence_threshold
        )
        
        # Step 5: Count target objects (using filtered results)
        target_count = filtered_labels.count(target_object_type)
        
        # Step 6: Calculate confidence aggregation
        confidence_metrics = self.aggregate_confidences(filtered_confidences)
        
        # Step 7: Generate quality assessment
        quality_flags = self.generate_quality_flags(
            confidence_metrics["average_confidence"], 
            total_segments, 
            len(filtered_segments)
        )
        
        processing_time = time.time() - start_time
        
        return {
            "count": target_count,
            "total_segments": total_segments,
            "filtered_segments": len(filtered_segments),
            "all_detected_objects": filtered_labels,  # Use filtered results
            "processing_time": round(processing_time, 2),
            "confidence_metrics": confidence_metrics,
            "quality_assessment": quality_flags,
            "confidence_threshold_used": confidence_threshold or self.CONFIDENCE_THRESHOLD
        }
    
    def count_all_objects(self, image_file, confidence_threshold=None):
        """
        Main pipeline: Detect and count ALL objects in image with enhanced confidence processing
        
        Args:
            image_file: Image file from Flask request
            confidence_threshold (float): Optional confidence threshold override
            
        Returns:
            dict: Results including counts for all detected object types with confidence metrics
        """
        start_time = time.time()
        
        # Update performance monitor if available
        monitor = None
        if PERFORMANCE_MONITORING:
            try:
                monitor = get_performance_monitor()
                if monitor.is_monitoring:
                    monitor.update_stage("loading_image")
            except:
                pass
        
        # Load image
        image = Image.open(image_file).convert('RGB')
        
        # Step 1: Segment image
        if monitor and monitor.is_monitoring:
            monitor.update_stage("segmenting")
        segmentation_map, segments = self.segment_image(image)
        total_segments = len(segments)
        
        # Step 2: Classify segments with confidence scores
        if monitor and monitor.is_monitoring:
            monitor.update_stage("classifying")
        predicted_classes, classification_confidences = self.classify_segments(segments)
        
        # Step 3: Map to categories with combined confidence scores
        if monitor and monitor.is_monitoring:
            monitor.update_stage("mapping_categories")
        final_labels, final_confidences = self.map_to_categories(predicted_classes, classification_confidences)
        
        # Step 4: Apply confidence threshold filtering
        if monitor and monitor.is_monitoring:
            monitor.update_stage("filtering_confidence")
        filtered_segments, filtered_labels, filtered_confidences = self.apply_confidence_threshold(
            segments, final_labels, final_confidences, confidence_threshold
        )
        
        # Count all object types (using filtered results)
        if monitor and monitor.is_monitoring:
            monitor.update_stage("counting_objects")
        
        object_counts = {}
        for label in filtered_labels:
            object_counts[label] = object_counts.get(label, 0) + 1
        
        # Convert to list format for frontend
        objects_list = [
            {"type": obj_type, "count": count} 
            for obj_type, count in object_counts.items()
        ]
        
        # Sort by count (descending)
        objects_list.sort(key=lambda x: x['count'], reverse=True)
        
        # Calculate confidence aggregation
        confidence_metrics = self.aggregate_confidences(filtered_confidences)
        
        # Generate quality assessment
        quality_flags = self.generate_quality_flags(
            confidence_metrics["average_confidence"], 
            total_segments, 
            len(filtered_segments)
        )
        
        processing_time = time.time() - start_time
        
        return {
            "objects": objects_list,
            "total_segments": total_segments,
            "filtered_segments": len(filtered_segments),
            "processing_time": round(processing_time, 2),
            "confidence_metrics": confidence_metrics,
            "quality_assessment": quality_flags,
            "confidence_threshold_used": confidence_threshold or self.CONFIDENCE_THRESHOLD
        }

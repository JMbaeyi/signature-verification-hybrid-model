import torch
import torch.nn.functional as F
import numpy as np
import cv2
from typing import List, Tuple, Optional


class GradCAM:
    """
    Gradient-weighted Class Activation Map (Grad-CAM) for CNN visualization.
    
    Helps understand which regions of the signature image are most important
    for the model's decision.
    
    Args:
        model: PyTorch model
        target_layer: Name of the layer to visualize (default: 'backbone.block4')
    """
    
    def __init__(self, model, target_layer_name: str = 'backbone.block4'):
        self.model = model
        self.target_layer_name = target_layer_name
        self.activations = None
        self.gradients = None
        
        # Register hooks
        self._register_hooks()
    
    def _register_hooks(self):
        """Register forward and backward hooks to capture activations and gradients."""
        def forward_hook(module, input, output):
            self.activations = output.detach()
        
        def backward_hook(module, grad_input, grad_output):
            self.gradients = grad_output[0].detach()
        
        # Get the target layer
        target_layer = self._get_layer(self.target_layer_name)
        
        if target_layer is not None:
            target_layer.register_forward_hook(forward_hook)
            target_layer.register_backward_hook(backward_hook)
    
    def _get_layer(self, layer_name: str):
        """Get layer by name from the model."""
        layers = dict(self.model.named_modules())
        return layers.get(layer_name)
    
    def __call__(self, input_tensor: torch.Tensor, class_idx: Optional[int] = None) -> np.ndarray:
        """
        Generate Grad-CAM heatmap.
        
        Args:
            input_tensor: Input image tensor (1, C, H, W)
            class_idx: Target class index (default: predicted class)
            
        Returns:
            heatmap: Grad-CAM heatmap (H, W)
        """
        # Forward pass
        self.model.eval()
        output = self.model(input_tensor)
        
        # If model returns (logits, features), take logits
        if isinstance(output, tuple):
            output = output[0]
        
        # Get target class
        if class_idx is None:
            class_idx = output.argmax(dim=1).item()
        
        # Backward pass
        self.model.zero_grad()
        score = output[:, class_idx]
        score.backward(retain_graph=True)
        
        # Compute Grad-CAM
        gradients = self.gradients[0]  # (C, H, W)
        activations = self.activations[0]  # (C, H, W)
        
        # Channel-wise gradient average
        weights = gradients.mean(dim=(1, 2))  # (C,)
        
        # Weighted activation sum
        heatmap = (weights.view(-1, 1, 1) * activations).sum(dim=0)
        heatmap = F.relu(heatmap)
        
        # Normalize
        heatmap_min = heatmap.min()
        heatmap_max = heatmap.max()
        if heatmap_max - heatmap_min > 0:
            heatmap = (heatmap - heatmap_min) / (heatmap_max - heatmap_min)
        
        return heatmap.cpu().numpy()


class SaliencyMap:
    """
    Generate saliency maps showing which pixels are most important.
    
    Saliency maps are computed as the maximum gradient across color channels.
    """
    
    @staticmethod
    def compute_saliency(input_tensor: torch.Tensor, model, target_class: Optional[int] = None) -> np.ndarray:
        """
        Compute saliency map for input.
        
        Args:
            input_tensor: Input image (1, C, H, W)
            model: Model to use
            target_class: Target class for gradient computation
            
        Returns:
            saliency_map: Saliency map (H, W)
        """
        input_tensor.requires_grad = True
        
        # Forward pass
        output = model(input_tensor)
        if isinstance(output, tuple):
            output = output[0]
        
        # Get class index
        if target_class is None:
            target_class = output.argmax(dim=1).item()
        
        # Backward pass
        model.zero_grad()
        score = output[:, target_class]
        score.backward()
        
        # Compute saliency as max gradient across channels
        saliency = input_tensor.grad[0].max(dim=0)[0]
        saliency = F.relu(saliency)
        
        # Normalize
        saliency_min = saliency.min()
        saliency_max = saliency.max()
        if saliency_max - saliency_min > 0:
            saliency = (saliency - saliency_min) / (saliency_max - saliency_min)
        
        return saliency.detach().cpu().numpy()


class AttentionVisualizer:
    """
    Visualize attention weights from attention layers in hybrid models.
    """
    
    @staticmethod
    def extract_attention_weights(model, input_tensor: torch.Tensor) -> Optional[np.ndarray]:
        """
        Extract attention weights from model forward pass.
        
        Args:
            model: Model with attention mechanism
            input_tensor: Input image
            
        Returns:
            attention_weights: Attention weights array
        """
        # This is a placeholder - specific implementation depends on model architecture
        # For hybrid models, you would need to modify forward to return attention weights
        
        model.eval()
        with torch.no_grad():
            # Forward pass
            if hasattr(model, 'head') and hasattr(model.head, 'attention'):
                # Hook into attention layer
                attention_weights = None
                
                def hook(module, input, output):
                    nonlocal attention_weights
                    if isinstance(output, tuple):
                        attention_weights = output[1]  # Assuming (output, weights)
                    else:
                        attention_weights = output
                
                model.head.attention.register_forward_hook(hook)
                _ = model(input_tensor)
                
                if attention_weights is not None:
                    return attention_weights.cpu().numpy()
        
        return None


def overlay_heatmap_on_image(image: np.ndarray, heatmap: np.ndarray, alpha: float = 0.4, colormap=cv2.COLORMAP_JET) -> np.ndarray:
    """
    Overlay heatmap on original image.
    
    Args:
        image: Original image (H, W) or (H, W, C)
        heatmap: Heatmap (H, W), values in [0, 1]
        alpha: Transparency of overlay
        colormap: OpenCV colormap to use
        
    Returns:
        overlaid: Image with overlaid heatmap
    """
    # Ensure image is uint8
    if image.dtype != np.uint8:
        if image.max() <= 1.0:
            image = (image * 255).astype(np.uint8)
        else:
            image = image.astype(np.uint8)
    
    # Convert grayscale to BGR if needed
    if len(image.shape) == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    
    # Resize heatmap to match image
    heatmap_resized = cv2.resize(heatmap, (image.shape[1], image.shape[0]))
    
    # Apply colormap
    heatmap_colored = cv2.applyColorMap((heatmap_resized * 255).astype(np.uint8), colormap)
    
    # Blend images
    overlaid = cv2.addWeighted(image, 1 - alpha, heatmap_colored, alpha, 0)
    
    return overlaid


def create_comparison_image(original: np.ndarray, heatmap: np.ndarray, 
                          overlaid: np.ndarray, title: str = "Model Explanation") -> np.ndarray:
    """
    Create a comparison image showing original, heatmap, and overlay.
    
    Args:
        original: Original image
        heatmap: Heatmap visualization
        overlaid: Overlaid image
        title: Title for the comparison
        
    Returns:
        comparison: Combined image
    """
    # Ensure all images are uint8 and same shape
    if original.dtype != np.uint8:
        original = (original * 255).astype(np.uint8) if original.max() <= 1 else original.astype(np.uint8)
    
    if len(original.shape) == 2:
        original = cv2.cvtColor(original, cv2.COLOR_GRAY2BGR)
    
    if heatmap.dtype != np.uint8:
        heatmap = (heatmap * 255).astype(np.uint8)
    if len(heatmap.shape) == 2:
        heatmap = cv2.cvtColor(heatmap, cv2.COLOR_GRAY2BGR)
    
    if overlaid.dtype != np.uint8:
        overlaid = (overlaid * 255).astype(np.uint8) if overlaid.max() <= 1 else overlaid.astype(np.uint8)
    
    # Resize to match
    h, w = original.shape[:2]
    heatmap = cv2.resize(heatmap, (w, h))
    overlaid = cv2.resize(overlaid, (w, h))
    
    # Concatenate horizontally
    comparison = np.hstack([original, heatmap, overlaid])
    
    return comparison


class ExplainabilityGenerator:
    """
    Main class for generating multiple explainability visualizations.
    """
    
    def __init__(self, model, device='cpu'):
        self.model = model.to(device)
        self.device = device
        self.gradcam = GradCAM(model)
    
    def explain_prediction(self, image_tensor: torch.Tensor, image_np: np.ndarray) -> dict:
        """
        Generate comprehensive explanation for a prediction.
        
        Args:
            image_tensor: Tensor version of image (1, C, H, W)
            image_np: NumPy version of image (H, W) or (H, W, C)
            
        Returns:
            explanations: Dictionary containing various visualizations
        """
        image_tensor = image_tensor.to(self.device)
        
        # Generate Grad-CAM
        gradcam_heatmap = self.gradcam(image_tensor)
        
        # Generate saliency map
        saliency = SaliencyMap.compute_saliency(image_tensor, self.model)
        
        # Create overlays
        gradcam_overlay = overlay_heatmap_on_image(image_np, gradcam_heatmap, alpha=0.5)
        saliency_overlay = overlay_heatmap_on_image(image_np, saliency, alpha=0.5)
        
        # Create comparison image
        comparison = create_comparison_image(image_np, gradcam_heatmap, gradcam_overlay)
        
        return {
            'gradcam_heatmap': gradcam_heatmap,
            'gradcam_overlay': gradcam_overlay,
            'saliency_map': saliency,
            'saliency_overlay': saliency_overlay,
            'comparison': comparison
        }
    
    def explain_comparison(self, img1_tensor: torch.Tensor, img1_np: np.ndarray,
                          img2_tensor: torch.Tensor, img2_np: np.ndarray) -> dict:
        """
        Generate explanations for a pair of images (e.g., query vs reference).
        
        Args:
            img1_tensor: First image tensor
            img1_np: First image numpy
            img2_tensor: Second image tensor
            img2_np: Second image numpy
            
        Returns:
            explanations: Dictionary with explanations for both images
        """
        return {
            'first_image': self.explain_prediction(img1_tensor, img1_np),
            'second_image': self.explain_prediction(img2_tensor, img2_np)
        }

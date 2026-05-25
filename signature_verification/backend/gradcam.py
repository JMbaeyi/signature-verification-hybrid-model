"""
Grad-CAM computation for backend inference.

Generates heatmap overlays showing which signature regions
the hybrid model focuses on during verification.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
import cv2
import base64
from io import BytesIO
from PIL import Image


class InferenceGradCAM:
    """
    Lightweight Grad-CAM for real-time inference in the backend.
    Targets the CNN backbone's last convolutional layer.
    """

    def __init__(self, model):
        self.model = model
        self.activations = None
        self.gradients = None
        self._hooks = []
        self._register_hooks()

    def _register_hooks(self):
        """Register hooks on the last Conv2d layer in the backbone."""
        target_layer = None

        # Walk the backbone to find the very last Conv2d
        backbone = getattr(self.model, 'backbone', self.model)
        if backbone is not None:
            for module in backbone.modules():
                if isinstance(module, nn.Conv2d):
                    target_layer = module

        if target_layer is not None:
            h1 = target_layer.register_forward_hook(self._fwd_hook)
            h2 = target_layer.register_full_backward_hook(self._bwd_hook)
            self._hooks.extend([h1, h2])

    def _fwd_hook(self, module, input, output):
        self.activations = output.clone().detach()

    def _bwd_hook(self, module, grad_input, grad_output):
        self.gradients = grad_output[0].clone().detach()

    def generate_heatmap(self, input_tensor: torch.Tensor) -> np.ndarray:
        """
        Generate a Grad-CAM heatmap.

        Args:
            input_tensor: (1, 1, H, W) preprocessed image tensor

        Returns:
            heatmap: (H, W) numpy array in [0, 1]
        """
        # cuDNN RNN backward requires training mode, so temporarily switch
        was_training = self.model.training
        self.model.train()

        # CRITICAL: clone the tensor and enable gradients outside any no_grad context
        inp = input_tensor.detach().clone().requires_grad_(True)

        output = self.model(inp)
        logits = output[0] if isinstance(output, tuple) else output

        self.model.zero_grad()
        logits.sum().backward()

        # Restore original mode
        if not was_training:
            self.model.eval()

        if self.activations is None or self.gradients is None:
            return np.zeros((input_tensor.shape[2], input_tensor.shape[3]))

        weights = self.gradients[0].mean(dim=(1, 2))
        heatmap = (weights.view(-1, 1, 1) * self.activations[0]).sum(dim=0)
        heatmap = F.relu(heatmap)

        hmin, hmax = heatmap.min(), heatmap.max()
        if hmax - hmin > 1e-8:
            heatmap = (heatmap - hmin) / (hmax - hmin)
        else:
            heatmap = torch.zeros_like(heatmap)

        return heatmap.cpu().numpy()

    def generate_overlay(self, input_tensor: torch.Tensor,
                         original_image: np.ndarray,
                         alpha: float = 0.4) -> np.ndarray:
        """
        Generate overlay of Grad-CAM heatmap on original image.

        Returns:
            overlay: BGR numpy array
        """
        heatmap = self.generate_heatmap(input_tensor)

        h, w = original_image.shape[:2]
        heatmap_resized = cv2.resize(heatmap, (w, h))
        heatmap_colored = cv2.applyColorMap(
            (heatmap_resized * 255).astype(np.uint8), cv2.COLORMAP_JET)

        if len(original_image.shape) == 2:
            img_bgr = cv2.cvtColor(original_image, cv2.COLOR_GRAY2BGR)
        else:
            img_bgr = original_image

        overlay = cv2.addWeighted(img_bgr, 1 - alpha, heatmap_colored, alpha, 0)
        return overlay

    def cleanup(self):
        """Remove hooks."""
        for h in self._hooks:
            h.remove()
        self._hooks.clear()


def generate_gradcam_base64(model, input_tensor: torch.Tensor,
                            original_image_np: np.ndarray) -> str:
    """
    Generate Grad-CAM overlay and return as base64 encoded PNG string.

    Args:
        model: The loaded HybridCNNRNN model
        input_tensor: Preprocessed (1, 1, H, W) tensor
        original_image_np: Original image as numpy array (grayscale)

    Returns:
        base64-encoded PNG string of the Grad-CAM overlay
    """
    try:
        gradcam = InferenceGradCAM(model)
        overlay = gradcam.generate_overlay(input_tensor, original_image_np)
        gradcam.cleanup()

        # Convert BGR to RGB
        overlay_rgb = cv2.cvtColor(overlay, cv2.COLOR_BGR2RGB)

        # Encode to base64
        pil_img = Image.fromarray(overlay_rgb)
        buffer = BytesIO()
        pil_img.save(buffer, format='PNG')
        b64_str = base64.b64encode(buffer.getvalue()).decode('utf-8')

        return b64_str
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Grad-CAM generation failed: {e}")
        return ""

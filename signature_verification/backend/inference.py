"""
Model inference logic for the Signature Verification API.

Handles single-image prediction and pair-based verification.
Includes Grad-CAM heatmap generation for inference results.
"""

import time
import logging
import torch
import numpy as np
from PIL import Image
from typing import List, Dict, Any, Optional
from pathlib import Path
import sys

# Add src to path
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from preprocessing import get_preprocessing_pipeline
from torchvision import transforms
import torchvision.transforms.functional as F

logger = logging.getLogger(__name__)

# Import Grad-CAM
try:
    from gradcam import generate_gradcam_base64
    GRADCAM_AVAILABLE = True
    print("[Inference] [SUCCESS] Grad-CAM module loaded successfully")
except Exception as e:
    GRADCAM_AVAILABLE = False
    print(f"[Inference] [ERROR] Grad-CAM module NOT available: {e}")
    import traceback
    traceback.print_exc()


# ---------------------------------------------------------------------------
# Preprocessing for inference (220x220 to match training)
# ---------------------------------------------------------------------------

class ResizeWithPadding:
    """Resize maintaining aspect ratio with padding."""
    def __init__(self, output_size, fill=255):
        if isinstance(output_size, int):
            self.output_size = (output_size, output_size)
        else:
            self.output_size = output_size
        self.fill = fill

    def __call__(self, img):
        h, w = img.height, img.width
        th, tw = self.output_size
        ratio = min(tw / w, th / h)
        new_w, new_h = int(w * ratio), int(h * ratio)
        img = F.resize(img, [new_h, new_w])
        pad_w = tw - new_w
        pad_h = th - new_h
        padding = [pad_w // 2, pad_h // 2, pad_w - (pad_w // 2), pad_h - (pad_h // 2)]
        return F.pad(img, padding, self.fill, 'constant')


def get_inference_transform(img_size=220):
    """Get the inference preprocessing pipeline (must match training)."""
    return transforms.Compose([
        ResizeWithPadding((img_size, img_size), fill=255),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.5], std=[0.5]),
    ])


# ---------------------------------------------------------------------------
# Single Image Prediction
# ---------------------------------------------------------------------------

def predict_signature_batch(
    images: List[Image.Image],
    model: torch.nn.Module,
    threshold: float = 0.75,
    device: str = 'cpu'
) -> List[Dict[str, Any]]:
    """
    Make predictions on a batch of signatures.

    Args:
        images: List of PIL Image objects (grayscale)
        model: PyTorch model
        threshold: Confidence threshold for classification
        device: Device to run on

    Returns:
        List of prediction dictionaries
    """
    results = []
    preprocess = get_inference_transform(img_size=220)

    for image in images:
        try:
            start_time = time.time()

            if image.mode != 'L':
                image = image.convert('L')

            image_tensor = preprocess(image)
            image_tensor = image_tensor.to(device).unsqueeze(0)

            with torch.no_grad():
                out = model(image_tensor)

            if isinstance(out, tuple):
                logits = out[0]
            else:
                logits = out

            if logits is None:
                results.append({
                    'is_genuine': False,
                    'confidence': 0.0,
                    'status': 'Unknown'
                })
                continue

            if logits.dim() == 2 and logits.size(1) > 1:
                score = torch.sigmoid(logits[:, 0]).item()
            elif logits.dim() == 1 or (logits.dim() == 2 and logits.size(1) == 1):
                score = torch.sigmoid(logits).item()
            else:
                emb = logits
                if emb.dim() == 2:
                    norm = emb.norm(p=2, dim=1).item()
                    score = float(torch.sigmoid(torch.tensor((norm - 1.0))))
                else:
                    score = 0.0

            is_genuine = score >= threshold
            proc_time = int((time.time() - start_time) * 1000)

            results.append({
                'is_genuine': is_genuine,
                'confidence': float(score),
                'status': 'Genuine' if is_genuine else 'Forged',
                'processing_time_ms': proc_time
            })
        except Exception as e:
            logger.error(f"Error processing image: {e}")
            results.append({
                'is_genuine': False,
                'confidence': 0.0,
                'status': f'Error: {str(e)}'
            })

    return results


# ---------------------------------------------------------------------------
# Pair Verification
# ---------------------------------------------------------------------------

def verify_signature_pair(
    reference_image: Image.Image,
    test_image: Image.Image,
    model: torch.nn.Module,
    device: str = 'cpu',
    threshold: float = 0.75,
    generate_gradcam: bool = True
) -> Dict[str, Any]:
    """
    Verify a test signature against a reference signature.

    Uses the hybrid model to independently classify both signatures,
    then combines the results with a similarity score.

    Args:
        reference_image: Reference (genuine) signature image
        test_image: Test signature to verify
        model: Loaded HybridCNNRNN model
        device: Device for inference
        threshold: Decision threshold
        generate_gradcam: Whether to generate Grad-CAM heatmap

    Returns:
        Dict with result, confidence, similarity_score, gradcam_heatmap, processing_time_ms
    """
    start_time = time.time()
    preprocess = get_inference_transform(img_size=220)

    # Convert to grayscale
    if reference_image.mode != 'L':
        reference_image = reference_image.convert('L')
    if test_image.mode != 'L':
        test_image = test_image.convert('L')

    # Preprocess
    ref_tensor = preprocess(reference_image).to(device).unsqueeze(0)
    test_tensor = preprocess(test_image).to(device).unsqueeze(0)

    # Run model
    model.eval()
    with torch.no_grad():
        ref_out = model(ref_tensor)
        test_out = model(test_tensor)

    # Extract logits and features
    if isinstance(ref_out, tuple):
        ref_logits, ref_features = ref_out[0], ref_out[1]
        test_logits, test_features = test_out[0], test_out[1]
    else:
        ref_logits = ref_out
        test_logits = test_out
        ref_features = ref_logits
        test_features = test_logits

    # Compute confidence (from test image classification)
    test_score = torch.sigmoid(test_logits).item()

    # Compute similarity between feature embeddings
    ref_feat = ref_features.flatten()
    test_feat = test_features.flatten()
    cos_sim = torch.nn.functional.cosine_similarity(
        ref_feat.unsqueeze(0), test_feat.unsqueeze(0)
    ).item()
    similarity = (cos_sim + 1) / 2  # Normalize to [0, 1]

    # Combined confidence: heavily weight the pairwise similarity, as this is true verification.
    # The absolute classification score is a secondary heuristic.
    combined_confidence = 0.1 * test_score + 0.9 * similarity
    is_genuine = combined_confidence >= threshold

    # Grad-CAM heatmap
    gradcam_b64 = ""
    print(f"[Inference] Grad-CAM check: GRADCAM_AVAILABLE={GRADCAM_AVAILABLE}, generate_gradcam={generate_gradcam}")
    if generate_gradcam and GRADCAM_AVAILABLE:
        try:
            test_np = np.array(test_image.resize((220, 220)))
            print(f"[Inference] Generating Grad-CAM overlay... test_np shape={test_np.shape}, test_tensor shape={test_tensor.shape}")
            gradcam_b64 = generate_gradcam_base64(model, test_tensor, test_np)
            print(f"[Inference] Grad-CAM result: {'[SUCCESS] Generated' if gradcam_b64 else '[ERROR] Empty string'} (len={len(gradcam_b64)})")
        except Exception as e:
            print(f"[Inference] [ERROR] Grad-CAM exception: {e}")
            import traceback
            traceback.print_exc()

    proc_time = int((time.time() - start_time) * 1000)

    if proc_time > 500:
        logger.warning(f"Slow inference: {proc_time}ms")

    return {
        'result': 'Genuine' if is_genuine else 'Forged',
        'confidence': round(combined_confidence, 4),
        'similarity_score': round(similarity, 4),
        'far_threshold': threshold,
        'gradcam_heatmap': gradcam_b64,
        'processing_time_ms': proc_time,
    }


# ---------------------------------------------------------------------------
# Embedding Computation (kept for backward compatibility)
# ---------------------------------------------------------------------------

def compute_embedding(
    image: Image.Image,
    model: torch.nn.Module,
    device: str = 'cpu'
) -> Optional[np.ndarray]:
    """Compute embedding for a signature."""
    try:
        preprocess = get_inference_transform(img_size=220)

        if image.mode != 'L':
            image = image.convert('L')

        image_tensor = preprocess(image)
        image_tensor = image_tensor.to(device).unsqueeze(0)

        with torch.no_grad():
            out = model(image_tensor)

        if isinstance(out, tuple):
            emb = out[1] if len(out) > 1 else out[0]
        else:
            emb = out

        if emb.dim() > 2:
            emb = emb.reshape(emb.size(0), -1)

        return emb.squeeze(0).cpu().numpy()
    except Exception as e:
        logger.error(f"Error computing embedding: {e}")
        return None


def batch_compute_embeddings(
    images: List[Image.Image],
    model: torch.nn.Module,
    device: str = 'cpu'
) -> List[Optional[np.ndarray]]:
    """Compute embeddings for a batch of signatures."""
    return [compute_embedding(img, model, device=device) for img in images]
